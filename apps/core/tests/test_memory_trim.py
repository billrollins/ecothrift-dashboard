"""Dash row #283: handing freed memory back to the system (malloc_trim) and where it is called."""
from __future__ import annotations

import runpy
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from apps.core import memory_trim


class TrimTests(SimpleTestCase):
    def setUp(self):
        self.saved = (memory_trim._malloc_trim, memory_trim._last)
        memory_trim._last = 0.0

    def tearDown(self):
        memory_trim._malloc_trim, memory_trim._last = self.saved

    def test_no_glibc_here_means_nothing_runs(self):
        memory_trim._malloc_trim = None
        with mock.patch.object(memory_trim.sys, 'platform', 'win32'):
            self.assertFalse(memory_trim.trim(force=True))
        self.assertIs(memory_trim._malloc_trim, False)

    def test_on_linux_it_finds_malloc_trim_in_libc(self):
        memory_trim._malloc_trim = None
        libc = mock.Mock()
        with mock.patch.object(memory_trim.sys, 'platform', 'linux'), \
                mock.patch.object(memory_trim.ctypes, 'CDLL', return_value=libc) as cdll:
            self.assertTrue(memory_trim.trim(force=True))
        cdll.assert_called_once_with('libc.so.6')
        libc.malloc_trim.assert_called_once_with(0)

    def test_a_missing_libc_is_not_an_error(self):
        memory_trim._malloc_trim = None
        with mock.patch.object(memory_trim.sys, 'platform', 'linux'), \
                mock.patch.object(memory_trim.ctypes, 'CDLL', side_effect=OSError('no libc')):
            self.assertFalse(memory_trim.trim(force=True))

    def test_at_most_once_every_few_seconds_unless_forced(self):
        fn = memory_trim._malloc_trim = mock.Mock()
        self.assertTrue(memory_trim.trim())
        self.assertFalse(memory_trim.trim())  # within EVERY_SECONDS
        self.assertTrue(memory_trim.trim(force=True))
        memory_trim._last -= 60
        self.assertTrue(memory_trim.trim(every=30))
        self.assertEqual(fn.call_count, 3)

    def test_it_never_raises(self):
        memory_trim._malloc_trim = mock.Mock(side_effect=RuntimeError('boom'))
        self.assertFalse(memory_trim.trim(force=True))

    def test_a_trim_already_running_is_not_waited_for(self):
        fn = memory_trim._malloc_trim = mock.Mock()
        with memory_trim._lock:
            self.assertFalse(memory_trim.trim(force=True))
        fn.assert_not_called()


class GunicornHookTests(SimpleTestCase):
    def setUp(self):
        self.conf = runpy.run_path(str(Path(settings.BASE_DIR) / 'gunicorn.conf.py'))

    def test_after_a_request_the_worker_trims_at_most_every_30_seconds(self):
        with mock.patch('apps.core.memory_trim.trim') as trim:
            self.conf['post_request'](mock.Mock(), None, {}, None)
        trim.assert_called_once_with(every=30)

    def test_a_failing_trim_never_touches_the_request(self):
        with mock.patch('apps.core.memory_trim.trim', side_effect=RuntimeError('boom')):
            self.conf['post_request'](mock.Mock(), None, {}, None)

    def test_the_procfile_web_line_limits_glibc_to_two_arenas(self):
        web = [line for line in (Path(settings.BASE_DIR) / 'Procfile').read_text().splitlines() if line.startswith('web:')]
        self.assertIn(' MALLOC_ARENA_MAX=2 ', web[0].split(' gunicorn ')[0] + ' ')

    def test_the_procfile_web_line_turns_off_pythons_small_object_allocator(self):
        # Dash row #283: with pymalloc, bursts of big concurrent jobs left a worker 134 MB bigger after 10 rounds
        # (one-off dyno, 12-10); with PYTHONMALLOC=malloc the trims hand it back (+6 MB).
        web = [line for line in (Path(settings.BASE_DIR) / 'Procfile').read_text().splitlines() if line.startswith('web:')]
        self.assertTrue(web[0].startswith('web: MALLOC_ARENA_MAX=2 PYTHONMALLOC=malloc gunicorn '))

    def test_the_procfile_web_line_has_no_request_count_recycle(self):
        # Dash row #283 (12-10): gunicorn's --max-requests stops a worker by itself, outside the lock, the gap and the
        # quiet close in gunicorn.conf.py, and both workers boot together at a deploy, so they would retire together.
        # Workers are replaced by memory (the cap) and by Heroku's daily restart.
        web = [line for line in (Path(settings.BASE_DIR) / 'Procfile').read_text().splitlines() if line.startswith('web:')]
        self.assertNotIn('--max-requests', web[0])
