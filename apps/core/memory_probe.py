"""Memory probe (Dash row #283): what grows a web worker, and is it anonymous or file-backed memory.

Off by default. AppSetting ``core.memory_probe`` (read at most every 30 seconds per worker) turns it on: "on" = on with
the single-request bar at 5 MB; a number ("2", "on 2", "2.5") = on with that bar in MB; anything else = off. While on,
each request reads this worker's memory from /proc/self/status before and after, and the worker writes three kinds of
line to the log (stderr):

1. A request after which the worker is GREW MB or more bigger (resident + swap), as before, now with the anonymous and
   file-backed parts of the change:
       memory_probe grew=+23.4MB now=612MB anon=+21.0MB file=+2.4MB pid=9 inflight=2 ms=1534 status=200 GET /api/inventory/orders/N/processing-workspace/
2. At most once a minute, the worker as a whole:
       memory_probe_worker pid=9 rss=612MB anon=540MB file=70MB shmem=2MB swap=0MB threads=30 requests=1234 last_trim_s=12
   ``requests`` = requests this worker served while the probe was on; ``last_trim_s`` = seconds since the last
   malloc_trim that ran in this worker (``-`` if none yet). Then glibc's own count (``mallinfo2``, all arenas):
       malloc_arena=180MB malloc_used=150MB malloc_free=30MB malloc_mmap=12MB py_blocks=1203344 gc_objects=812345
   ``malloc_used`` growing = something C-side is kept; ``malloc_free`` growing = fragmentation; neither growing while
   anon grows = memory outside malloc (pymalloc arenas, thread stacks). ``py_blocks`` (sys.getallocatedblocks) and
   ``gc_objects`` flat while anon grows = not Python objects. Each is ``-`` where it cannot be read (no glibc).
3. Every PATHS_EVERY seconds, the running sums per request type since the last such report (then they start again),
   the top PATHS_TOP by net growth, and one total line:
       memory_probe_paths pid=9 window_s=300 rank=1 n=92 shared=40 net=+31.2MB anon=+29.0MB file=+2.2MB grew=+40.1MB max=+6.2MB GET /api/inventory/orders/N/processing-workspace/
       memory_probe_paths pid=9 window_s=300 total n=461 net=+78.0MB anon=+70.1MB file=+7.9MB worker_change=+74.0MB paths=37
   ``net`` sums every request's after - before (shrinks count too), ``grew`` only the growth, ``max`` the largest one.
   This is what catches a smooth creep that never crosses the single-request bar. ``worker_change`` is the worker's
   own change over the window: net sums above it mean growth that later went back (a trim between requests).
   ``shared`` counts that path's requests that ended while another request was running in the same worker: their
   before/after also holds the other request's memory, so a path with a high ``shared`` share is blurred, and the
   same growth can be counted on two paths. At about one request in flight (most of the day) the sums are clean.

Paths have every part that holds a digit (an id, a SKU like ITM0159099, a hashed file name) or runs past 40
characters replaced by N, and no query string. The table keeps PATHS_MAX request types; more go under "(other)".
Where /proc is missing (Windows, a Mac) nothing runs and no setting is read. Off, the cost is one cached check per
request. Nothing here ever raises into a request.
"""
from __future__ import annotations

import ctypes
import gc
import os
import re
import sys
import threading
import time

SWITCH_KEY = 'core.memory_probe'
SWITCH_SECONDS = 30
GREW_MB = 5.0
WORKER_EVERY = 60
PATHS_EVERY = 300
PATHS_TOP = 10
PATHS_MAX = 200

_STATUS = '/proc/self/status'
# A path part with a digit in it, or a long one (a token, a slug): an id, never a route word.
_ID_PART = re.compile(r'/(?:[^/]*\d[^/]*|[^/]{41,})(?=/|$)')
_FIELDS = {'VmRSS:': 'rss', 'RssAnon:': 'anon', 'RssFile:': 'file', 'RssShmem:': 'shmem', 'VmSwap:': 'swap',
           'Threads:': 'threads'}
_switch: tuple[float, float] | None = None  # (bar in MB, 0 = off; valid until)
_lock = threading.Lock()
_inflight = 0
_served = 0
_paths: dict[str, list[float]] = {}  # key -> [n, shared, net, anon, file, grew, max]
_window: dict[str, float] = {}  # 'started', 'mb' (worker at the window's start)
_last_worker_line = [0.0]


def _bar(value) -> float:
    """The single-request bar in MB from the setting's value; 0 = off."""
    if isinstance(value, dict):
        value = value.get('value', value.get('mode'))
    if value is True:
        return GREW_MB
    text = str(value or '').strip().lower()
    if text == 'on':
        return GREW_MB
    if text.startswith('on '):
        text = text[3:].strip()
    try:
        mb = float(text)
    except ValueError:
        return 0.0
    return mb if mb > 0 else 0.0


def _read_setting() -> float:
    try:
        from apps.core.models import AppSetting

        return _bar(AppSetting.objects.filter(key=SWITCH_KEY).values_list('value', flat=True).first())
    except Exception:  # noqa: BLE001 - missing table, no database: off
        return 0.0


def probe_bar() -> float:
    """The single-request bar in MB while the probe is on; 0 while it is off (cached 30 s per worker)."""
    global _switch
    now = time.monotonic()
    if _switch is not None and now < _switch[1]:
        return _switch[0]
    bar = _read_setting() if os.path.exists(_STATUS) else 0.0  # no /proc: no query either
    _switch = (bar, now + SWITCH_SECONDS)
    return bar


def probe_on() -> bool:
    return probe_bar() > 0


def read_status() -> dict[str, float]:
    """This process's memory from /proc/self/status, in MB (threads as a count); {} when it cannot be read."""
    out: dict[str, float] = {}
    try:
        with open(_STATUS, encoding='ascii') as f:
            for line in f:
                key = _FIELDS.get(line.split(None, 1)[0]) if line.strip() else None
                if key:
                    n = int(line.split()[1])
                    out[key] = n if key == 'threads' else n / 1024
    except (OSError, ValueError, IndexError):
        return {}
    return out


def worker_mb() -> float:
    """Resident plus swapped memory of this process, in MB (0 when it cannot be read)."""
    s = read_status()
    return s.get('rss', 0.0) + s.get('swap', 0.0)


class _MallInfo2(ctypes.Structure):
    _fields_ = [(name, ctypes.c_size_t) for name in (
        'arena', 'ordblks', 'smblks', 'hblks', 'hblkhd', 'usmblks', 'fsmblks', 'uordblks', 'fordblks', 'keepcost')]


class _MallInfo(ctypes.Structure):  # glibc before 2.33: int fields (wrap past 2 GB; fine for a 1 GB dyno)
    _fields_ = [(name, ctypes.c_int) for name in (
        'arena', 'ordblks', 'smblks', 'hblks', 'hblkhd', 'usmblks', 'fsmblks', 'uordblks', 'fordblks', 'keepcost')]


_mallinfo_fn: list = []  # [] not looked up yet; [None] not available; [function]


def _mallinfo_function():
    if not _mallinfo_fn:
        fn = None
        if sys.platform.startswith('linux'):
            try:
                libc = ctypes.CDLL('libc.so.6')
                for name, struct in (('mallinfo2', _MallInfo2), ('mallinfo', _MallInfo)):
                    candidate = getattr(libc, name, None)
                    if candidate is not None:
                        candidate.argtypes = []
                        candidate.restype = struct
                        fn = candidate
                        break
            except (OSError, AttributeError):
                fn = None
        _mallinfo_fn.append(fn)
    return _mallinfo_fn[0]


def malloc_numbers() -> dict[str, float]:
    """glibc's count across all arenas, in MB: arena (heap from sbrk/arenas), used, free, mmap; {} without glibc."""
    try:
        fn = _mallinfo_function()
        if fn is None:
            return {}
        m = fn()
        return {'arena': m.arena / 2**20, 'used': m.uordblks / 2**20, 'free': m.fordblks / 2**20,
                'mmap': m.hblkhd / 2**20}
    except Exception:  # noqa: BLE001
        return {}


def python_numbers() -> dict[str, int]:
    """Python's own counts: allocated blocks and objects the collector tracks; {} if either fails."""
    try:
        return {'blocks': sys.getallocatedblocks(), 'objects': len(gc.get_objects())}
    except Exception:  # noqa: BLE001
        return {}


def _worker_tail() -> str:
    m, py = malloc_numbers(), python_numbers()

    def mb(key):
        return f'{m[key]:.0f}MB' if key in m else '-'

    return (f'malloc_arena={mb("arena")} malloc_used={mb("used")} malloc_free={mb("free")} malloc_mmap={mb("mmap")} '
            f'py_blocks={py.get("blocks", "-")} gc_objects={py.get("objects", "-")}')


def _total(s: dict) -> float:
    return s.get('rss', 0.0) + s.get('swap', 0.0)


def _path_key(request) -> str:
    return f'{request.method} {_ID_PART.sub("/N", request.path)[:120]}'


def _log(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def _record(key: str, shared: bool, net: float, anon: float, file: float, now: float, after: dict) -> list[str]:
    """Add one request to the table (under _lock); returns the lines due now."""
    global _served
    _served += 1
    if key not in _paths and len(_paths) >= PATHS_MAX:
        key = '(other)'
    row = _paths.setdefault(key, [0, 0, 0.0, 0.0, 0.0, 0.0, 0.0])
    row[0] += 1
    row[1] += 1 if shared else 0
    row[2] += net
    row[3] += anon
    row[4] += file
    row[5] += max(net, 0.0)
    row[6] = max(row[6], net)
    lines = []
    pid = os.getpid()
    if now - _last_worker_line[0] >= WORKER_EVERY:
        _last_worker_line[0] = now
        from apps.core import memory_trim

        since = memory_trim.seconds_since_last()
        lines.append(f'memory_probe_worker pid={pid} rss={after.get("rss", 0):.0f}MB anon={after.get("anon", 0):.0f}MB '
                     f'file={after.get("file", 0):.0f}MB shmem={after.get("shmem", 0):.0f}MB '
                     f'swap={after.get("swap", 0):.0f}MB threads={after.get("threads", 0):.0f} requests={_served} '
                     f'last_trim_s={"-" if since is None else f"{since:.0f}"}')  # + _worker_tail(), outside the lock
    if not _window:
        _window.update(started=now, mb=_total(after))
    elif now - _window['started'] >= PATHS_EVERY:
        window_s = now - _window['started']
        rows = sorted(_paths.items(), key=lambda kv: -kv[1][2])
        for rank, (k, r) in enumerate(rows[:PATHS_TOP], 1):
            lines.append(f'memory_probe_paths pid={pid} window_s={window_s:.0f} rank={rank} n={r[0]:.0f} '
                         f'shared={r[1]:.0f} net={r[2]:+.1f}MB anon={r[3]:+.1f}MB file={r[4]:+.1f}MB '
                         f'grew=+{r[5]:.1f}MB max={r[6]:+.1f}MB {k}')
        tot = [sum(r[i] for r in _paths.values()) for i in range(5)]
        lines.append(f'memory_probe_paths pid={pid} window_s={window_s:.0f} total n={tot[0]:.0f} net={tot[2]:+.1f}MB '
                     f'anon={tot[3]:+.1f}MB file={tot[4]:+.1f}MB worker_change={_total(after) - _window["mb"]:+.1f}MB '
                     f'paths={len(_paths)}')
        _paths.clear()
        _window.update(started=now, mb=_total(after))
    return lines


class MemoryProbeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        bar = probe_bar()
        if not bar:
            return self.get_response(request)
        global _inflight
        with _lock:
            _inflight += 1
        before, started = read_status(), time.monotonic()
        status = 500
        try:
            response = self.get_response(request)
            status = response.status_code
            return response
        finally:
            try:
                self._after(request, before, started, status, bar)
            except Exception:  # noqa: BLE001 - the probe never touches a request
                pass

    def _after(self, request, before, started, status, bar):
        global _inflight
        after = read_status()
        now = time.monotonic()
        with _lock:
            inflight = _inflight
            _inflight -= 1
            if not before or not after:
                return
            net = _total(after) - _total(before)
            anon = after.get('anon', 0.0) - before.get('anon', 0.0)
            file = after.get('file', 0.0) - before.get('file', 0.0)
            key = _path_key(request)
            lines = _record(key, inflight > 1, net, anon, file, now, after)
        if net >= bar:
            path = key.split(' ', 1)[1]
            lines.insert(0, f'memory_probe grew=+{net:.1f}MB now={_total(after):.0f}MB anon={anon:+.1f}MB '
                            f'file={file:+.1f}MB pid={os.getpid()} inflight={inflight} ms={(now - started) * 1000:.0f} '
                            f'status={status} {request.method} {path}')
        for line in lines:
            if line.startswith('memory_probe_worker '):
                line = f'{line} {_worker_tail()}'  # gc.get_objects() takes a while: never under _lock
            _log(line)
