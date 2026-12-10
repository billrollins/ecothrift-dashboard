"""Gunicorn reads this file by itself (./gunicorn.conf.py); the Procfile's flags still set workers, threads and timeouts.

Web memory (Dash row #283), after each request in a worker:
1. Freed memory goes back to the system (``malloc_trim(0)``, apps/core/memory_trim.py), at most once every
   TRIM_EVERY_SECONDS per worker. With MALLOC_ARENA_MAX=2 (the Procfile web line) a trim takes about 2 ms; since
   PYTHONMALLOC=malloc joined that line (Python's small objects now live in glibc's heap, so a trim frees them too)
   5 to 15 ms after a burst of big jobs (one-off dyno, 12-10).
2. Recycle by memory: a worker whose resident memory is still over WEB_WORKER_MAX_MB after a trim finishes the requests
   it is serving and is replaced by a fresh one; the other worker serves meanwhile. This and Heroku's daily restart are
   the only replacements: the Procfile has no --max-requests (gunicorn's own count-based recycle stops a worker by
   itself, outside everything below, and both workers boot together at a deploy, so they would retire together).
   A floor stops a loop of replacements: never before the worker has lived WEB_WORKER_MIN_MINUTES and served
   WEB_WORKER_MIN_REQUESTS requests. Each retirement writes one line:
   worker_recycle pid= rss_mb= limit_mb= requests= minutes= reason=cap|ceiling
3. One at a time: a retiring worker holds an flock on RETIRE_LOCK until it exits (the kernel drops it when the process
   dies), and a retirement may only begin WEB_WORKER_RETIRE_GAP_SECONDS after the last one began (the 30 s graceful
   wait plus a boot), so the other worker is always accepting. A worker kept waiting logs at most once every
   WAIT_LOG_SECONDS: worker_recycle_wait pid= rss_mb= limit_mb= reason=busy|gap seconds_since_last=
   Over WEB_WORKER_CEILING_MB it retires regardless of the lock and the gap.
4. Close at a quiet moment: gunicorn decides a response's keep-alive before the app runs, and a worker told to stop
   (worker.alive = False) closes every connection still serving one with a 2 s linger each, on its main thread. A
   response that promised keep-alive then has its connection closed under the client, and the requests behind it
   wait. So a retirement is decided after a request (as above) but the worker is told to stop only when it serves
   nothing (how=quiet), or at the start of a request when that request is the only one (how=request: its answer says
   Connection: close), or after WEB_WORKER_CLOSE_WAIT_SECONDS whatever it is doing (how=deadline, as before). One line:
   worker_recycle_close pid= waited_ms= busy= how=quiet|request|deadline
   A worker that is not gunicorn's gthread worker is told at once, as before.
Reading memory costs one small file read (/proc/self/statm). Where there is no /proc, glibc or fcntl (Windows) none of
this does anything, and importing this file outside gunicorn has no effect.
"""
import os
import threading
import time

TRIM_EVERY_SECONDS = 30
WAIT_LOG_SECONDS = 30


def _number(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name) or default)
    except ValueError:
        return default


# 2 x 470 + the master (about 50) stays under the dyno's 1,024 MB.
MAX_MB = _number('WEB_WORKER_MAX_MB', 470)
# The floor only has to stop a loop: a fresh worker is ~420 MB once the model is in (12-10 live), under the cap, so it
# cannot retire straight away. 5 minutes / 100 requests lets a fast grower go near the cap instead of 10 minutes on.
MIN_MINUTES = _number('WEB_WORKER_MIN_MINUTES', 5)
MIN_REQUESTS = _number('WEB_WORKER_MIN_REQUESTS', 100)
# graceful_timeout (30 s) + a boot (about 2 s) + margin: the replacement is accepting before the next one may go.
RETIRE_GAP_SECONDS = _number('WEB_WORKER_RETIRE_GAP_SECONDS', 60)
# While one worker retires (about 490 MB), the waiting one may reach this: 490 + 560 + the master (~50) - ~119 counted
# twice by statm (shared pages; 919 on the dyno vs 1,038 summed, 12-10 live) = ~981 MB of the dyno's 1,024. Past it,
# two at once beats running out of memory.
CEILING_MB = _number('WEB_WORKER_CEILING_MB', 560)
# A retiring worker waits at most this long for a moment with nothing in flight before it is told to stop anyway.
CLOSE_WAIT_SECONDS = _number('WEB_WORKER_CLOSE_WAIT_SECONDS', 10)
WATCH_SECONDS = 0.05
RETIRE_LOCK = '/tmp/ecothrift-web-retire.lock'
_STATM = '/proc/self/statm'
_born: dict[int, float] = {}
_page_mb: list[float] = []
_held: list[int] = []  # the lock's file descriptor, kept open (and so held) until this worker exits
_last_wait_log: list[float] = [0.0]
_decide = threading.Lock()  # one request thread at a time decides; the others see the retirement already set
_retire: dict = {}  # set once a retirement is decided: {'at': monotonic time, 'told': bool}
_tell = threading.Lock()  # telling the worker to stop, and reading how busy it is, happen under this


def rss_mb() -> float:
    """This process's resident memory in MB (0 when it cannot be read)."""
    try:
        with open(_STATM, encoding='ascii') as f:
            pages = int(f.read().split()[1])
    except (OSError, ValueError, IndexError):
        return 0.0
    if not _page_mb:
        _page_mb.append(os.sysconf('SC_PAGE_SIZE') / 2**20)
    return pages * _page_mb[0]


def _trim(every: float) -> None:
    try:
        from apps.core.memory_trim import trim

        trim(every=every)
    except Exception:  # noqa: BLE001 - never let a trim touch a request
        pass


def _claim_turn():
    """(True, None, since) when this worker may retire now: it holds the lock and stamped the start time.
    (False, 'busy' | 'gap', since) when another worker is retiring or the last retirement began too recently.
    Anything that goes wrong (no fcntl, no /tmp) answers True: the cap then works as it did before, one worker alone."""
    try:
        import fcntl
    except ImportError:
        return True, None, None
    fd = None
    try:
        fd = os.open(RETIRE_LOCK, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False, 'busy', None
        now = time.time()
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            last = float(os.read(fd, 64).decode('ascii').strip() or 0)
        except (OSError, ValueError, UnicodeDecodeError):
            last = 0.0
        if last > now + 5:  # a stamp from the future is stale
            last = 0.0
        since = now - last if last else None
        if since is not None and since < RETIRE_GAP_SECONDS:
            os.close(fd)  # closing drops the lock
            return False, 'gap', since
        os.ftruncate(fd, 0)
        os.lseek(fd, 0, os.SEEK_SET)
        os.write(fd, f'{now:.3f}'.encode('ascii'))
        _held.append(fd)  # never closed: the kernel drops the lock when this worker exits
        return True, None, since
    except Exception:  # noqa: BLE001 - never let coordination stop a retirement or touch a request
        if fd is not None and fd not in _held:
            try:
                os.close(fd)
            except OSError:
                pass
        return True, None, None


def post_worker_init(worker):
    _born[os.getpid()] = time.monotonic()


def _busy(worker):
    """Connections this gthread worker is serving now: accepted or read, not yet back among the idle kept-open ones.
    None when the worker is not gthread (no such counts)."""
    try:
        return int(worker.nr_conns) - len(worker.keepalived_conns) - len(worker.pending_conns)
    except (AttributeError, TypeError):
        return None


def _tell_stop(worker, how, busy):
    """Tell the worker to stop (caller holds _tell). Once only. alive goes False before ``told`` is set: pre_request
    skips the lock once it sees ``told``, so by then gunicorn must already read alive False. The line comes last."""
    if _retire.get('told'):
        return
    worker.alive = False
    _retire['told'] = True
    waited = (time.monotonic() - _retire['at']) * 1000
    worker.log.info('worker_recycle_close pid=%s waited_ms=%.0f busy=%s how=%s',
                    os.getpid(), waited, '-' if busy is None else busy, how)


def _watch(worker):
    """Waits for a moment with nothing in flight, at most CLOSE_WAIT_SECONDS."""
    try:
        deadline = _retire['at'] + CLOSE_WAIT_SECONDS
        while True:
            with _tell:
                if _retire.get('told'):
                    return
                if not worker.alive:  # gunicorn stopped it first (a deploy's SIGTERM): no line
                    _retire['told'] = True
                    return
                busy = _busy(worker)
                if busy == 0:
                    _tell_stop(worker, 'quiet', busy)
                    return
                if time.monotonic() >= deadline:
                    _tell_stop(worker, 'deadline', busy)
                    return
            time.sleep(WATCH_SECONDS)
    except Exception:  # noqa: BLE001 - whatever happens, the worker still retires
        worker.alive = False


def _retire_soon(worker):
    _retire['at'] = time.monotonic()
    if _busy(worker) is None:
        worker.alive = False  # not gthread: as before
        _retire['told'] = True
        return
    try:
        threading.Thread(target=_watch, args=(worker,), name='retire-watch', daemon=True).start()
    except Exception:  # noqa: BLE001 - no thread: stop now, as before
        worker.alive = False
        _retire['told'] = True


def pre_request(worker, req):
    """A retiring worker whose only request is this one stops now: gunicorn reads worker.alive right after this hook,
    so this answer says Connection: close and the client closes the connection itself."""
    if not _retire or _retire.get('told'):
        return
    try:
        with _tell:
            busy = _busy(worker)
            if busy is not None and busy <= 1:
                _tell_stop(worker, 'request', busy)
    except Exception:  # noqa: BLE001 - never touch a request
        pass


def post_request(worker, req, environ, resp):
    _trim(TRIM_EVERY_SECONDS)
    pid = os.getpid()
    if not worker.alive or _retire or pid not in _born:
        return
    minutes = (time.monotonic() - _born[pid]) / 60
    served = getattr(worker, 'nr', 0)
    if minutes < MIN_MINUTES or served < MIN_REQUESTS:
        return
    if rss_mb() <= MAX_MB:
        return
    _trim(5)  # over the cap: hand back what is free before deciding
    with _decide:
        if worker.alive and not _retire:
            _decide_retirement(worker, pid, served, minutes)


def _decide_retirement(worker, pid, served, minutes):
    mb = rss_mb()
    if mb <= MAX_MB:
        return
    if mb > CEILING_MB:
        _claim_turn()  # best effort: if the lock is free, the other worker now waits behind this one
        reason = 'ceiling'
    else:
        ok, why, since = _claim_turn()
        if not ok:
            now = time.monotonic()
            if now - _last_wait_log[0] >= WAIT_LOG_SECONDS:
                _last_wait_log[0] = now
                worker.log.info('worker_recycle_wait pid=%s rss_mb=%.0f limit_mb=%.0f reason=%s seconds_since_last=%s',
                                pid, mb, MAX_MB, why, '-' if since is None else f'{since:.0f}')
            return
        reason = 'cap'
    worker.log.info('worker_recycle pid=%s rss_mb=%.0f limit_mb=%.0f requests=%s minutes=%.0f reason=%s',
                    pid, mb, MAX_MB, served, minutes, reason)
    _retire_soon(worker)
