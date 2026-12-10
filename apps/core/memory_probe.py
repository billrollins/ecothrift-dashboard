"""Memory probe (Dash row #283): name the requests that grow a web worker.

Off by default. With AppSetting ``core.memory_probe`` = "on" (read at most every 30 seconds per worker), each request
reads the worker's memory (resident + swapped, from /proc) before and after, and a request after which the worker is
5 MB or more bigger writes one line to the log:

    memory_probe grew=+23.4MB now=612MB pid=9 inflight=2 ms=1534 status=200 GET /api/inventory/orders/N/processing-workspace/

The path has its numbers replaced by N and no query string. ``inflight`` counts the requests this worker was serving at
the end, this one included: above 1, part of the growth may belong to another thread's request. Where /proc is missing
(Windows, a Mac) it does nothing. Reading it costs one small file read per request, only while the switch is on.
"""
from __future__ import annotations

import os
import re
import sys
import threading
import time

SWITCH_KEY = 'core.memory_probe'
SWITCH_SECONDS = 30
GREW_MB = 5.0

_STATUS = '/proc/self/status'
_NUMBER = re.compile(r'/\d+(?=/|$)')
_switch: tuple[bool, float] | None = None
_lock = threading.Lock()
_inflight = 0


def probe_on() -> bool:
    global _switch
    now = time.monotonic()
    if _switch is not None and now < _switch[1]:
        return _switch[0]
    from apps.core.middleware import _read_switch

    on = os.path.exists(_STATUS) and _read_switch(SWITCH_KEY)  # no /proc: no query either
    _switch = (on, now + SWITCH_SECONDS)
    return on


def worker_mb() -> float:
    """Resident plus swapped memory of this process, in MB (0 when it cannot be read)."""
    kb = 0
    try:
        with open(_STATUS, encoding='ascii') as f:
            for line in f:
                if line.startswith(('VmRSS:', 'VmSwap:')):
                    kb += int(line.split()[1])
    except (OSError, ValueError, IndexError):
        return 0.0
    return kb / 1024


class MemoryProbeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not probe_on():
            return self.get_response(request)
        global _inflight
        with _lock:
            _inflight += 1
        before, started = worker_mb(), time.monotonic()
        status = 500
        try:
            response = self.get_response(request)
            status = response.status_code
            return response
        finally:
            after = worker_mb()
            with _lock:
                inflight = _inflight
                _inflight -= 1
            if before and after - before >= GREW_MB:
                path = _NUMBER.sub('/N', request.path)[:120]
                print(f'memory_probe grew=+{after - before:.1f}MB now={after:.0f}MB pid={os.getpid()} '
                      f'inflight={inflight} ms={(time.monotonic() - started) * 1000:.0f} status={status} '
                      f'{request.method} {path}', file=sys.stderr, flush=True)
