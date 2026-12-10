"""Gunicorn reads this file by itself (./gunicorn.conf.py); the Procfile's flags still set workers, threads and timeouts.

Web memory (Dash row #283), after each request in a worker:
1. Freed memory goes back to the system (``malloc_trim(0)``, apps/core/memory_trim.py), at most once every
   TRIM_EVERY_SECONDS per worker. With MALLOC_ARENA_MAX=2 (the Procfile web line) a trim takes about 2 ms.
2. Recycle by memory: a worker whose resident memory is still over WEB_WORKER_MAX_MB after a trim finishes the requests
   it is serving and is replaced by a fresh one (the same path --max-requests uses); the other worker serves meanwhile.
   A floor stops a loop of replacements: never before the worker has lived WEB_WORKER_MIN_MINUTES and served
   WEB_WORKER_MIN_REQUESTS requests. Each retirement writes one line:
   worker_recycle pid= rss_mb= limit_mb= requests= minutes=
Reading memory costs one small file read (/proc/self/statm). Where there is no /proc or glibc (Windows) both do nothing,
and importing this file outside gunicorn has no effect.
"""
import os
import time

TRIM_EVERY_SECONDS = 30


def _number(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name) or default)
    except ValueError:
        return default


# 2 x 470 + the master (about 50) stays under the dyno's 1,024 MB.
MAX_MB = _number('WEB_WORKER_MAX_MB', 470)
MIN_MINUTES = _number('WEB_WORKER_MIN_MINUTES', 10)
MIN_REQUESTS = _number('WEB_WORKER_MIN_REQUESTS', 200)
_STATM = '/proc/self/statm'
_born: dict[int, float] = {}
_page_mb: list[float] = []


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


def post_worker_init(worker):
    _born[os.getpid()] = time.monotonic()


def post_request(worker, req, environ, resp):
    _trim(TRIM_EVERY_SECONDS)
    pid = os.getpid()
    if not worker.alive or pid not in _born:
        return
    minutes = (time.monotonic() - _born[pid]) / 60
    served = getattr(worker, 'nr', 0)
    if minutes < MIN_MINUTES or served < MIN_REQUESTS:
        return
    if rss_mb() <= MAX_MB:
        return
    _trim(5)  # over the cap: hand back what is free before deciding
    mb = rss_mb()
    if mb > MAX_MB:
        worker.log.info('worker_recycle pid=%s rss_mb=%.0f limit_mb=%.0f requests=%s minutes=%.0f',
                        pid, mb, MAX_MB, served, minutes)
        worker.alive = False
