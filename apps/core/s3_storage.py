"""S3 storage with one boto3 connection per worker process, not one per thread (Dash row #283, 2026-12-10).

django-storages 1.14.4's ``S3Storage`` keeps its boto3 Session + S3 resource in a ``threading.local``: each of a web
worker's 8 request threads builds its own the first time it touches S3 (a photo link, an upload). Measured on a
one-off dyno: about +12 MB per thread, kept for the worker's life (+95.5 MB for 8 threads, after gc and malloc_trim),
and 459 to 488 ms each when 4 threads build at once (a page asking for 11 photo links). With one connection shared by
the 8 threads: +13 MB once, 1 ms for every other thread's first link. Signing a link costs the same either way.

Why sharing is safe here. boto3 documents low-level clients as thread safe and resource objects as not; Sessions are
not either. So:
- The Session and the resource are built once, under a lock, and never changed after.
- Every call the backend makes goes through the shared client or makes a new resource object for that call:
  ``connection.meta.client.head_object / get_paginator / generate_presigned_url`` (the client), and
  ``bucket.Object(name)`` (a new Object for each call, used by one thread only: ``.load()``, ``.content_length``,
  ``.delete()``, ``.upload_fileobj()``, ``.put()``, ``.get()`` in S3File). The ``Bucket`` resource itself is already
  shared across threads by stock 1.14.4 (``self._bucket`` is cached on the instance, not per thread); only its
  ``.name`` and ``.Object()`` factory are used, neither of which changes it.
- The connection remembers the process that built it; a forked child (gunicorn has no --preload here, and nothing
  builds a connection at import, so this is a safeguard) builds its own instead of sharing sockets with its parent.
- Pickling drops the shared connection, as stock drops the per-thread one.

Dev and tests use local files (USE_S3 off): this class is only named in settings when USE_S3 is on.
"""
from __future__ import annotations

import os
import threading

from storages.backends.s3 import S3Storage

_build = threading.Lock()


class SharedConnectionS3Storage(S3Storage):
    """``S3Storage`` whose ``connection`` and ``unsigned_connection`` are one per process (see the module notes)."""

    def _shared(self, attr: str, build):
        held = self.__dict__.get(attr)
        if held is not None and held[0] == os.getpid():
            return held[1]
        with _build:
            held = self.__dict__.get(attr)
            if held is None or held[0] != os.getpid():
                held = (os.getpid(), build())
                self.__dict__[attr] = held
        return held[1]

    def _build_signed(self):
        self._connections.connection = None  # stock caches per thread; a forked child must not get the parent's back
        return S3Storage.connection.fget(self)

    def _build_unsigned(self):
        self._unsigned_connections.connection = None
        return S3Storage.unsigned_connection.fget(self)

    @property
    def connection(self):
        return self._shared('_shared_connection', self._build_signed)

    @property
    def unsigned_connection(self):
        return self._shared('_shared_unsigned_connection', self._build_unsigned)

    @property
    def bucket(self):
        # Stock caches the Bucket on the instance (built from the shared connection); rebuilt in a forked child.
        held = self.__dict__.get('_shared_bucket')
        if held is not None and held[0] == os.getpid():
            return held[1]
        conn = self.connection  # outside the lock: it takes the lock itself
        with _build:
            held = self.__dict__.get('_shared_bucket')
            if held is None or held[0] != os.getpid():
                held = (os.getpid(), conn.Bucket(self.bucket_name))
                self.__dict__['_shared_bucket'] = held
                self._bucket = held[1]
        return held[1]

    def __getstate__(self):
        state = super().__getstate__()
        for attr in ('_shared_connection', '_shared_unsigned_connection', '_shared_bucket'):
            state.pop(attr, None)
        return state
