"""Give freed memory back to the system (Dash row #283).

On Linux, glibc keeps memory that Python and ONNX free and does not hand it back. A web worker running 8 request threads
plus ONNX's threads kept 559 MB with only 153 MB in use (measured on a one-off dyno, 12-10). ``malloc_trim(0)`` hands
the free part back: with ``MALLOC_ARENA_MAX=2`` (the Procfile web line) the same worker went from 462 MB to 185 MB.

``trim()`` calls it at most once every few seconds per process, never raises, and does nothing where there is no glibc
(Windows, a Mac). No Django import: gunicorn.conf.py uses it too.
"""
from __future__ import annotations

import ctypes
import sys
import threading
import time

EVERY_SECONDS = 5.0

_lock = threading.Lock()
_last = 0.0
_malloc_trim = None  # None: not looked up yet; False: not available here


def _function():
    global _malloc_trim
    if _malloc_trim is None:
        _malloc_trim = False
        if sys.platform.startswith('linux'):
            try:
                fn = ctypes.CDLL('libc.so.6').malloc_trim
                fn.argtypes = [ctypes.c_size_t]
                fn.restype = ctypes.c_int
                _malloc_trim = fn
            except (OSError, AttributeError):
                _malloc_trim = False
    return _malloc_trim


def trim(*, force: bool = False, every: float = EVERY_SECONDS) -> bool:
    """``malloc_trim(0)`` unless one ran in this process less than ``every`` seconds ago (``force`` skips that wait).
    Returns True when it ran. Never raises; a thread that finds another one trimming just goes on."""
    global _last
    fn = _function()
    if not fn:
        return False
    now = time.monotonic()
    if not force and now - _last < every:
        return False
    if not _lock.acquire(blocking=False):
        return False
    try:
        _last = now
        fn(0)
        return True
    except Exception:  # noqa: BLE001 - a trim is a saving, never a failure
        return False
    finally:
        _lock.release()


def seconds_since_last() -> float | None:
    """Seconds since a trim last ran in this process; None if none has (the memory probe's worker line)."""
    return time.monotonic() - _last if _last else None
