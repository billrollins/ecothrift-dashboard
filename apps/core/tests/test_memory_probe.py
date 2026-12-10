"""Dash row #283: the memory probe and the light box's capped caches."""
from __future__ import annotations

import sys
from unittest import mock

from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from apps.core import memory_probe


class MemoryProbeTests(SimpleTestCase):
    def setUp(self):
        memory_probe._switch = None
        self.request = RequestFactory().get('/api/inventory/orders/461/processing-workspace/?search=lamp')

    def tearDown(self):
        memory_probe._switch = None

    def run_probe(self, *, on: bool, readings: list[float]):
        middleware = memory_probe.MemoryProbeMiddleware(lambda request: HttpResponse('ok'))
        with mock.patch.object(memory_probe, 'probe_on', return_value=on), \
                mock.patch.object(memory_probe, 'worker_mb', side_effect=readings), \
                mock.patch('builtins.print') as printed:
            response = middleware(self.request)
        self.assertEqual(response.status_code, 200)
        return printed

    def test_off_reads_nothing_and_logs_nothing(self):
        printed = self.run_probe(on=False, readings=[])
        printed.assert_not_called()

    def test_growth_over_the_bar_logs_one_line_without_ids_or_query(self):
        printed = self.run_probe(on=True, readings=[400.0, 423.4])
        line = printed.call_args.args[0]
        self.assertIn('memory_probe grew=+23.4MB now=423MB', line)
        self.assertIn('GET /api/inventory/orders/N/processing-workspace/', line)
        self.assertNotIn('461', line)
        self.assertNotIn('lamp', line)
        self.assertIs(printed.call_args.kwargs['file'], sys.stderr)
        self.assertEqual(memory_probe._inflight, 0)

    def test_small_growth_logs_nothing(self):
        printed = self.run_probe(on=True, readings=[400.0, 404.0])
        printed.assert_not_called()

    def test_switch_is_off_without_proc(self):
        with mock.patch('apps.core.middleware._read_switch', return_value=True), \
                mock.patch.object(memory_probe.os.path, 'exists', return_value=False):
            self.assertFalse(memory_probe.probe_on())


class LightBoxCacheTests(SimpleTestCase):
    def test_vectors_keep_a_cap_but_never_drop_this_trucks_own(self):
        from apps.lightbox.services import candidates

        old = {f'old{i}': [0.0] for i in range(5)}
        lines = [{'id': i, 'text': f'line {i}'} for i in range(3)]
        with mock.patch.object(candidates, 'VECTORS_KEEP', 4), \
                mock.patch.dict(candidates._vectors_kept, old, clear=True), \
                mock.patch.object(candidates, '_embed', side_effect=lambda texts: [[1.0] for _ in texts]):
            got = candidates._line_vectors(lines)
            self.assertEqual(sorted(got), [0, 1, 2])
            self.assertEqual(len(candidates._vectors_kept), 4)
            self.assertIn('old4', candidates._vectors_kept)  # the newest old one stays

    def test_other_trucks_stale_lines_are_dropped(self):
        from apps.lightbox.services import candidates

        stale = {99: (0.0, [{'id': 1}])}
        with mock.patch.dict(candidates._lines_kept, stale, clear=True), \
                mock.patch('apps.inventory.models.ProcessingRow.objects') as rows, \
                mock.patch('apps.inventory.models.PreprocessingRow.objects') as pre:
            rows.filter.return_value.order_by.return_value.values.return_value = []
            pre.filter.return_value.values_list.return_value = []
            candidates.order_lines(5)
            self.assertEqual(list(candidates._lines_kept), [5])


class WorkerRecycleTests(SimpleTestCase):
    """gunicorn.conf.py's post_request hook (gunicorn reads the file by itself on the dyno)."""

    def setUp(self):
        import runpy
        from pathlib import Path

        from django.conf import settings

        self.conf = runpy.run_path(str(Path(settings.BASE_DIR) / 'gunicorn.conf.py'))
        self.hook_globals = self.conf['post_request'].__globals__

    def worker(self, served: int):
        log = mock.Mock()
        return mock.Mock(alive=True, nr=served, log=log)

    def run_hook(self, *, rss, minutes: float, served: int):
        """``rss``: one reading, or a list read in turn (before and after the trim)."""
        import os
        import time

        readings = iter(rss if isinstance(rss, list) else [rss] * 2)
        worker = self.worker(served)
        self.hook_globals['_born'][os.getpid()] = time.monotonic() - minutes * 60
        with mock.patch.dict(self.hook_globals, {'rss_mb': lambda: next(readings)}), \
                mock.patch('apps.core.memory_trim.trim') as self.trim:
            self.conf['post_request'](worker, None, {}, None)
        return worker

    def test_importing_it_here_does_nothing_and_reads_no_memory(self):
        self.assertEqual(self.conf['rss_mb'](), 0.0)  # no /proc on this PC
        self.assertEqual(self.conf['MAX_MB'], 470)

    def test_an_old_busy_worker_over_the_limit_is_replaced_with_one_line(self):
        worker = self.run_hook(rss=700, minutes=30, served=900)
        self.assertFalse(worker.alive)
        line = worker.log.info.call_args.args
        self.assertIn('worker_recycle', line[0])
        self.assertEqual(line[2:4], (700, 470))
        self.assertEqual(self.trim.call_args_list, [mock.call(every=30), mock.call(every=5)])

    def test_a_worker_the_trim_brings_under_the_limit_stays(self):
        worker = self.run_hook(rss=[520, 300], minutes=30, served=900)
        self.assertTrue(worker.alive)
        worker.log.info.assert_not_called()

    def test_under_the_limit_it_stays(self):
        self.assertTrue(self.run_hook(rss=460, minutes=30, served=900).alive)

    def test_the_floor_keeps_a_young_or_quiet_worker(self):
        self.assertTrue(self.run_hook(rss=900, minutes=5, served=900).alive)
        self.assertTrue(self.run_hook(rss=900, minutes=30, served=50).alive)

    def test_a_worker_gunicorn_did_not_start_is_left_alone(self):
        worker = self.worker(900)
        self.hook_globals['_born'].clear()
        self.conf['post_request'](worker, None, {}, None)
        self.assertTrue(worker.alive)
