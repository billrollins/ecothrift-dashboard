"""apps/core/s3_storage.py: one S3 connection per worker process (Dash row #283, 2026-12-10).

Builds real boto3 objects with made-up keys: building a Session, a resource and signing a link need no network. Nothing
here talks to S3 or writes to the database.
"""
from __future__ import annotations

import pickle
import re
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, storages
from django.test import SimpleTestCase, override_settings
from django.utils.module_loading import import_string

from apps.core.s3_storage import SharedConnectionS3Storage
from storages.backends.s3 import S3Storage


def make() -> SharedConnectionS3Storage:
    return SharedConnectionS3Storage(access_key='made-up-key-id', secret_key='made-up', bucket_name='made-up-bucket',
                                     region_name='us-east-2', querystring_auth=True)


class SharedConnectionTests(SimpleTestCase):
    def counted(self, storage, delay: float = 0.0):
        """Counts Session builds; ``delay`` widens the race window."""
        builds = []
        real = S3Storage._create_session

        def create(this):
            builds.append(threading.get_ident())
            time.sleep(delay)
            return real(this)

        patcher = mock.patch.object(S3Storage, '_create_session', create)
        patcher.start()
        self.addCleanup(patcher.stop)
        return builds

    def in_threads(self, fn, n: int = 8):
        start = threading.Barrier(n)
        out: list = [None] * n

        def run(i):
            start.wait(timeout=5)
            out[i] = fn()

        threads = [threading.Thread(target=run, args=(i,)) for i in range(n)]
        [t.start() for t in threads]
        [t.join(timeout=20) for t in threads]
        return out

    def test_eight_threads_share_one_connection_built_once_under_a_race(self):
        storage = make()
        builds = self.counted(storage, delay=0.05)
        conns = self.in_threads(lambda: storage.connection)
        self.assertEqual(len(builds), 1)
        self.assertTrue(all(c is conns[0] for c in conns))

    def test_stock_builds_one_per_thread(self):
        """What this replaces: stock 1.14.4 builds a Session per thread (the cause of the climb)."""
        storage = S3Storage(access_key='made-up-key-id', secret_key='made-up', bucket_name='made-up-bucket',
                            region_name='us-east-2')
        builds = self.counted(storage)
        conns = self.in_threads(lambda: storage.connection)
        self.assertEqual(len(builds), 8)
        self.assertEqual(len({id(c) for c in conns}), 8)

    def test_unsigned_connection_and_bucket_are_shared_too(self):
        storage = make()
        builds = self.counted(storage, delay=0.02)
        unsigned = self.in_threads(lambda: storage.unsigned_connection)
        buckets = self.in_threads(lambda: storage.bucket)
        self.assertEqual(len(builds), 2)  # one signed, one unsigned
        self.assertTrue(all(u is unsigned[0] for u in unsigned))
        self.assertTrue(all(b is buckets[0] for b in buckets))
        self.assertIs(buckets[0].meta.client, storage.connection.meta.client)
        self.assertEqual(buckets[0].name, 'made-up-bucket')

    def test_links_signed_from_eight_threads_at_once_are_all_valid(self):
        storage = make()
        urls = self.in_threads(lambda: storage.url(f'photos/{threading.get_ident()}.jpg'))
        for url in urls:
            self.assertTrue(url.startswith('https://made-up-bucket.s3'), url)
            self.assertRegex(url, r'X-Amz-Signature=[0-9a-f]{64}')
        self.assertEqual(len(set(urls)), 8)

    def test_a_forked_child_builds_its_own(self):
        storage = make()
        builds = self.counted(storage)
        parent = storage.connection
        parent_bucket = storage.bucket
        with mock.patch('apps.core.s3_storage.os.getpid', return_value=-1):
            child = storage.connection
            child_bucket = storage.bucket
        self.assertIsNot(child, parent)
        self.assertIsNot(child_bucket, parent_bucket)
        self.assertEqual(len(builds), 2)

    def test_pickling_drops_the_shared_connection(self):
        storage = make()
        storage.connection, storage.bucket, storage.unsigned_connection
        copy = pickle.loads(pickle.dumps(storage))
        for attr in ('_shared_connection', '_shared_unsigned_connection', '_shared_bucket'):
            self.assertNotIn(attr, copy.__dict__)
        self.assertEqual(copy.bucket_name, 'made-up-bucket')


class StorageSettingsTests(SimpleTestCase):
    def test_the_s3_branch_names_the_shared_class(self):
        text = (Path(settings.BASE_DIR) / 'ecothrift' / 'settings.py').read_text(encoding='utf-8')
        branch = text[text.index('if USE_S3:'):text.index('else:', text.index('if USE_S3:'))]
        backend = re.search(r"'BACKEND': '([^']+)'", branch).group(1)
        self.assertEqual(backend, 'apps.core.s3_storage.SharedConnectionS3Storage')
        self.assertTrue(issubclass(import_string(backend), S3Storage))

    def test_without_s3_a_fresh_storage_still_works_with_local_files(self):
        text = (Path(settings.BASE_DIR) / 'ecothrift' / 'settings.py').read_text(encoding='utf-8')
        start = text.index('if USE_S3:')
        branch = text[text.index('else:', start):text.index('# ──', start)]
        backend = re.search(r"'BACKEND': '([^']+)'", branch).group(1)
        self.assertEqual(backend, 'django.core.files.storage.FileSystemStorage')
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            fresh = storages.create_storage({'BACKEND': backend})
            self.assertIsInstance(fresh, FileSystemStorage)
            name = fresh.save('p283/check.txt', ContentFile(b'ok'))
            with fresh.open(name) as f:
                self.assertEqual(f.read(), b'ok')
            fresh.delete(name)
