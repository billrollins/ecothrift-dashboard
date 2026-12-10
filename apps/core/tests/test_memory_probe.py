"""Dash row #283: the memory probe and the light box's capped caches."""
from __future__ import annotations

import sys
import types
from pathlib import Path
from unittest import mock

from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from apps.core import memory_probe


def status(total: float, anon: float = 0.0, file: float = 0.0) -> dict:
    """A /proc/self/status reading (MB): resident = total, no swap."""
    return {'rss': total, 'anon': anon, 'file': file, 'shmem': 1.0, 'swap': 0.0, 'threads': 30}


class MemoryProbeTests(SimpleTestCase):
    def setUp(self):
        self.clock = [1000.0]
        self.reset()
        self.addCleanup(self.reset)
        self.request = RequestFactory().get('/api/inventory/orders/461/processing-workspace/?search=lamp')

    def reset(self):
        memory_probe._switch = None
        memory_probe._inflight = 0
        memory_probe._served = 0
        memory_probe._paths.clear()
        memory_probe._window.clear()
        memory_probe._last_worker_line[0] = 0.0

    def run_probe(self, *, bar: float = 5.0, readings: list, request=None, app=None):
        """One request; ``readings`` = the before and after /proc readings. Returns the lines written."""
        middleware = memory_probe.MemoryProbeMiddleware(app or (lambda request: HttpResponse('ok')))
        with mock.patch.object(memory_probe, 'probe_bar', return_value=bar), \
                mock.patch.object(memory_probe, 'read_status', side_effect=readings), \
                mock.patch.object(memory_probe.time, 'monotonic', side_effect=lambda: self.clock[0]), \
                mock.patch('builtins.print') as printed:
            response = middleware(request or self.request)
        self.assertEqual(response.status_code, 200)
        for call in printed.call_args_list:
            self.assertIs(call.kwargs['file'], sys.stderr)
        return [call.args[0] for call in printed.call_args_list]

    def only(self, lines, prefix):
        return [line for line in lines if line.startswith(prefix + ' ')]

    def test_off_reads_nothing_and_logs_nothing(self):
        self.assertEqual(self.run_probe(bar=0.0, readings=[]), [])

    def test_growth_over_the_bar_logs_one_line_with_anon_and_file_without_ids_or_query(self):
        lines = self.only(self.run_probe(readings=[status(400, 300, 80), status(423.4, 321, 82.4)]), 'memory_probe')
        self.assertEqual(len(lines), 1)
        line = lines[0]
        self.assertIn('memory_probe grew=+23.4MB now=423MB anon=+21.0MB file=+2.4MB', line)
        self.assertIn('inflight=1', line)
        self.assertTrue(line.endswith('GET /api/inventory/orders/N/processing-workspace/'), line)
        self.assertNotIn('461', line)
        self.assertNotIn('lamp', line)
        self.assertEqual(memory_probe._inflight, 0)

    def test_small_growth_logs_no_request_line(self):
        self.assertEqual(self.only(self.run_probe(readings=[status(400), status(404)]), 'memory_probe'), [])

    def test_the_bar_comes_from_the_setting(self):
        self.assertEqual(len(self.only(self.run_probe(bar=1.0, readings=[status(400), status(402)]), 'memory_probe')), 1)
        for value, bar in (('on', 5.0), ('ON', 5.0), (True, 5.0), ({'value': 'on'}, 5.0), ('on 2', 2.0), ('2.5', 2.5),
                           ('off', 0.0), ('', 0.0), (None, 0.0), ('0', 0.0), ('-1', 0.0), ('lots', 0.0)):
            self.assertEqual(memory_probe._bar(value), bar, value)

    def test_without_proc_it_is_off_and_reads_no_setting(self):
        with mock.patch.object(memory_probe, '_read_setting') as read, \
                mock.patch.object(memory_probe.os.path, 'exists', return_value=False):
            self.assertFalse(memory_probe.probe_on())
        read.assert_not_called()

    def test_the_worker_line_at_most_once_a_minute(self):
        first = self.only(self.run_probe(readings=[status(400), status(401, 330, 60)]), 'memory_probe_worker')
        self.assertEqual(len(first), 1)
        self.assertIn('rss=401MB anon=330MB file=60MB shmem=1MB swap=0MB threads=30 requests=1 last_trim_s=', first[0])
        self.clock[0] += 59
        self.assertEqual(self.only(self.run_probe(readings=[status(401), status(401)]), 'memory_probe_worker'), [])
        self.clock[0] += 1
        again = self.only(self.run_probe(readings=[status(401), status(402)]), 'memory_probe_worker')
        self.assertIn('requests=3', again[0])

    def test_the_worker_line_ends_with_malloc_and_python_counts_read_outside_the_lock(self):
        held = []

        def tail():
            held.append(memory_probe._lock.locked())
            return 'malloc_arena=180MB malloc_used=150MB malloc_free=30MB malloc_mmap=12MB py_blocks=7 gc_objects=9'

        with mock.patch.object(memory_probe, '_worker_tail', side_effect=tail):
            line = self.only(self.run_probe(readings=[status(400), status(401)]), 'memory_probe_worker')[0]
        self.assertTrue(line.endswith(' malloc_free=30MB malloc_mmap=12MB py_blocks=7 gc_objects=9'), line)
        self.assertEqual(held, [False])

    def test_malloc_numbers_from_glibc_and_dashes_without_it(self):
        info = memory_probe._MallInfo2(arena=180 * 2**20, uordblks=150 * 2**20, fordblks=30 * 2**20, hblkhd=12 * 2**20)
        with mock.patch.object(memory_probe, '_mallinfo_fn', [lambda: info]):
            self.assertEqual(memory_probe.malloc_numbers(), {'arena': 180.0, 'used': 150.0, 'free': 30.0, 'mmap': 12.0})
            self.assertIn('malloc_arena=180MB malloc_used=150MB malloc_free=30MB malloc_mmap=12MB',
                          memory_probe._worker_tail())
        with mock.patch.object(memory_probe, '_mallinfo_fn', []), mock.patch.object(memory_probe.sys, 'platform', 'win32'):
            self.assertEqual(memory_probe.malloc_numbers(), {})
            self.assertIn('malloc_arena=- malloc_used=- malloc_free=- malloc_mmap=-', memory_probe._worker_tail())
        with mock.patch.object(memory_probe, '_mallinfo_fn', [mock.Mock(side_effect=OSError)]):
            self.assertEqual(memory_probe.malloc_numbers(), {})
        py = memory_probe.python_numbers()
        self.assertGreater(py['blocks'], 0)
        self.assertGreater(py['objects'], 0)

    def test_path_sums_catch_a_creep_under_the_bar_and_start_again(self):
        work = RequestFactory().get('/api/inventory/orders/461/processing-workspace/')
        mine = RequestFactory().get('/api/routines/runs/mine/')
        self.run_probe(readings=[status(400), status(401)], request=RequestFactory().get('/api/texting/status/'))  # opens the window at 401
        for i in range(10):
            self.run_probe(readings=[status(401 + i), status(402 + i, 0.8, 0.2)], request=work)  # +1 MB, under the bar
        self.run_probe(readings=[status(411), status(410.5)], request=mine)  # a shrink counts in net
        self.clock[0] += memory_probe.PATHS_EVERY
        lines = self.only(self.run_probe(readings=[status(410.5), status(410.5)], request=mine), 'memory_probe_paths')
        self.assertIn('rank=1 n=10 shared=0 net=+10.0MB anon=+8.0MB file=+2.0MB grew=+10.0MB max=+1.0MB '
                      'GET /api/inventory/orders/N/processing-workspace/', lines[0])
        self.assertTrue(any('net=-0.5MB' in line and line.endswith('GET /api/routines/runs/mine/') for line in lines))
        total = lines[-1]
        self.assertIn('total n=13 net=+10.5MB', total)
        self.assertIn('worker_change=+9.5MB paths=3', total)
        self.assertFalse(any('461' in line for line in lines))
        self.assertEqual(memory_probe._paths, {})

    def test_the_table_is_bounded(self):
        with mock.patch.object(memory_probe, 'PATHS_MAX', 2):
            for path in ('/a/', '/b/', '/c/', '/d/'):
                self.run_probe(readings=[status(400), status(401)], request=RequestFactory().get(path))
        self.assertEqual(set(memory_probe._paths), {'GET /a/', 'GET /b/', '(other)'})
        self.assertEqual(memory_probe._paths['(other)'][0], 2)

    def test_a_request_ending_while_another_runs_is_counted_as_shared(self):
        memory_probe._inflight = 1  # another thread's request is running
        lines = self.run_probe(readings=[status(400), status(410)])
        self.assertIn('inflight=2', self.only(lines, 'memory_probe')[0])
        self.assertEqual(memory_probe._paths['GET /api/inventory/orders/N/processing-workspace/'][1], 1)
        self.assertEqual(memory_probe._inflight, 1)

    def test_a_failing_probe_never_touches_the_request(self):
        with mock.patch.object(memory_probe, '_record', side_effect=RuntimeError('boom')):
            self.assertEqual(self.run_probe(readings=[status(400), status(430)]), [])
        self.assertEqual(memory_probe._inflight, 0)

    def test_path_keys_hold_no_ids_codes_or_tokens(self):
        rf = RequestFactory()
        cases = {
            '/api/inventory/orders/461/processing-workspace/': 'GET /api/inventory/orders/N/processing-workspace/',
            '/api/thriftplus/public/tag/ITM0159099/': 'GET /api/thriftplus/public/tag/N/',
            '/api/items/12/photos/34': 'GET /api/items/N/photos/N',
            '/static/assets/index-B3x9QfZa.js': 'GET /static/assets/N',
            '/api/links/' + 'a' * 41 + '/': 'GET /api/links/N/',
            '/api/inventory/processing-rows/': 'GET /api/inventory/processing-rows/',
        }
        for path, key in cases.items():
            self.assertEqual(memory_probe._path_key(rf.get(path)), key, path)

    def test_read_status_parses_proc_and_worker_mb_adds_swap(self):
        text = ('Name:\tgunicorn\nVmRSS:\t  409600 kB\nRssAnon:\t  307200 kB\nRssFile:\t   81920 kB\n'
                'RssShmem:\t    1024 kB\nVmSwap:\t   10240 kB\nThreads:\t30\n')
        with mock.patch('builtins.open', mock.mock_open(read_data=text)):
            got = memory_probe.read_status()
            self.assertEqual(got, {'rss': 400.0, 'anon': 300.0, 'file': 80.0, 'shmem': 1.0, 'swap': 10.0, 'threads': 30})
            self.assertEqual(memory_probe.worker_mb(), 410.0)
        self.assertEqual(memory_probe.read_status(), {})  # no /proc here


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


class FakeFcntl:
    LOCK_EX, LOCK_NB = 2, 4

    def __init__(self):
        self.holder = None

    def flock(self, fd, op):
        if self.holder is not None and self.holder != fd:
            raise BlockingIOError('held by another worker')
        self.holder = fd


class WorkerRecycleTests(SimpleTestCase):
    """gunicorn.conf.py's post_request hook (gunicorn reads the file by itself on the dyno)."""

    def setUp(self):
        import runpy
        from pathlib import Path

        from django.conf import settings

        self.conf = runpy.run_path(str(Path(settings.BASE_DIR) / 'gunicorn.conf.py'))
        self.hook_globals = self.conf['post_request'].__globals__
        # The retirement lock: a temp file, and a stand-in for fcntl (Windows has none; the kernel's flock is proved on
        # a one-off dyno). ``self.fcntl.holder`` is the fd holding the lock; -1 = the other worker.
        import tempfile

        self.tmp = tempfile.mkdtemp()
        self.hook_globals['RETIRE_LOCK'] = str(Path(self.tmp) / 'retire.lock')
        self.fcntl = FakeFcntl()
        patcher = mock.patch.dict(sys.modules, {'fcntl': self.fcntl})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.release)

    def release(self):
        import os
        import shutil

        for fd in self.hook_globals['_held']:
            os.close(fd)
        self.hook_globals['_held'].clear()
        self.fcntl.holder = None
        shutil.rmtree(self.tmp, ignore_errors=True)

    def worker(self, served: int):
        log = mock.Mock()
        return mock.Mock(alive=True, nr=served, log=log)

    def run_hook(self, *, rss, minutes: float, served: int):
        """``rss``: one reading, or a list read in turn (before and after the trim)."""
        import os
        import time

        readings = iter(rss if isinstance(rss, list) else [rss] * 2)
        worker = self.worker(served)
        self.hook_globals['_retire'].clear()  # each call stands for another worker process
        self.hook_globals['_born'][os.getpid()] = time.monotonic() - minutes * 60
        with mock.patch.dict(self.hook_globals, {'rss_mb': lambda: next(readings)}), \
                mock.patch('apps.core.memory_trim.trim') as self.trim:
            self.conf['post_request'](worker, None, {}, None)
        return worker

    def test_importing_it_here_does_nothing_and_reads_no_memory(self):
        self.assertEqual(self.conf['rss_mb'](), 0.0)  # no /proc on this PC
        self.assertEqual(self.conf['MAX_MB'], 470)

    def test_an_old_busy_worker_over_the_limit_is_replaced_with_one_line(self):
        worker = self.run_hook(rss=520, minutes=30, served=900)
        self.assertFalse(worker.alive)
        line = worker.log.info.call_args.args
        self.assertIn('worker_recycle', line[0])
        self.assertEqual(line[2:4], (520, 470))
        self.assertEqual(line[-1], 'cap')
        self.assertEqual(self.trim.call_args_list, [mock.call(every=30), mock.call(every=5)])
        self.assertEqual(len(self.hook_globals['_held']), 1)  # it keeps the lock until it exits

    def test_a_worker_the_trim_brings_under_the_limit_stays(self):
        worker = self.run_hook(rss=[520, 300], minutes=30, served=900)
        self.assertTrue(worker.alive)
        worker.log.info.assert_not_called()

    def test_under_the_limit_it_stays(self):
        self.assertTrue(self.run_hook(rss=460, minutes=30, served=900).alive)

    def test_the_floor_keeps_a_young_or_quiet_worker(self):
        self.assertTrue(self.run_hook(rss=900, minutes=4.9, served=900).alive)
        self.assertTrue(self.run_hook(rss=900, minutes=30, served=99).alive)
        self.assertEqual((self.conf['MIN_MINUTES'], self.conf['MIN_REQUESTS']), (5, 100))

    def test_a_worker_gunicorn_did_not_start_is_left_alone(self):
        worker = self.worker(900)
        self.hook_globals['_born'].clear()
        self.conf['post_request'](worker, None, {}, None)
        self.assertTrue(worker.alive)

    # One at a time (review note 2): a lock held until exit, a gap between starts, a ceiling past both.

    def stamp(self, text: str):
        Path(self.hook_globals['RETIRE_LOCK']).write_text(text)

    def test_two_workers_over_the_cap_at_once_only_one_retires(self):
        first = self.run_hook(rss=520, minutes=30, served=900)
        second = self.run_hook(rss=510, minutes=30, served=900)
        self.assertFalse(first.alive)
        self.assertTrue(second.alive)
        line = second.log.info.call_args.args
        self.assertIn('worker_recycle_wait', line[0])
        self.assertEqual(line[4], 'busy')

    def test_after_the_first_exits_the_next_waits_out_the_gap(self):
        import time

        self.assertFalse(self.run_hook(rss=520, minutes=30, served=900).alive)
        self.release_lock_only()  # the first worker exited: the kernel dropped its lock
        waiting = self.run_hook(rss=510, minutes=30, served=900)
        self.assertTrue(waiting.alive)
        self.assertEqual(waiting.log.info.call_args.args[4], 'gap')
        self.stamp(f'{time.time() - 61:.3f}')  # 61 s after the first one began
        self.assertFalse(self.run_hook(rss=510, minutes=30, served=900).alive)

    def test_over_the_ceiling_it_retires_even_while_the_other_one_is_retiring(self):
        self.fcntl.holder = -1
        worker = self.run_hook(rss=600, minutes=30, served=900)
        self.assertFalse(worker.alive)
        self.assertEqual(worker.log.info.call_args.args[-1], 'ceiling')
        self.assertEqual(self.conf['CEILING_MB'], 560)
        self.assertEqual(self.conf['RETIRE_GAP_SECONDS'], 60)

    def test_over_the_ceiling_with_the_lock_free_it_takes_the_lock(self):
        self.assertFalse(self.run_hook(rss=600, minutes=30, served=900).alive)
        self.assertTrue(self.run_hook(rss=520, minutes=30, served=900).alive)  # the other one waits behind it

    def test_a_missing_garbled_or_future_lock_file_does_not_block(self):
        import time

        self.assertFalse(self.run_hook(rss=520, minutes=30, served=900).alive)  # missing: created
        for text in ('not a time', '', f'{time.time() + 3600:.3f}'):
            self.release_lock_only()
            self.stamp(text)
            self.assertFalse(self.run_hook(rss=520, minutes=30, served=900).alive, text)

    def test_without_fcntl_the_cap_works_alone(self):
        with mock.patch.dict(sys.modules, {'fcntl': None}):
            self.assertFalse(self.run_hook(rss=520, minutes=30, served=900).alive)
            self.assertFalse(self.run_hook(rss=520, minutes=30, served=900).alive)

    def test_a_lock_file_that_cannot_be_opened_does_not_block(self):
        self.hook_globals['RETIRE_LOCK'] = str(Path(self.tmp) / 'no-such-folder' / 'retire.lock')
        self.assertFalse(self.run_hook(rss=520, minutes=30, served=900).alive)

    def test_the_wait_line_is_written_at_most_every_30_seconds(self):
        self.fcntl.holder = -1
        workers = [self.run_hook(rss=520, minutes=30, served=900) for _ in range(3)]
        self.assertEqual(sum(w.log.info.call_count for w in workers), 1)
        self.hook_globals['_last_wait_log'][0] -= 31
        self.assertEqual(self.run_hook(rss=520, minutes=30, served=900).log.info.call_count, 1)

    def test_threads_of_one_worker_over_the_ceiling_write_one_line(self):
        import os
        import threading
        import time

        worker = self.worker(900)
        self.hook_globals['_born'][os.getpid()] = time.monotonic() - 30 * 60
        both_past_the_check = threading.Barrier(5)

        def trim(every):
            if every == 5:
                both_past_the_check.wait(timeout=5)  # all five threads are past "worker.alive" before any decides

        with mock.patch.dict(self.hook_globals, {'rss_mb': lambda: 600.0, '_trim': trim}):
            threads = [threading.Thread(target=self.conf['post_request'], args=(worker, None, {}, None)) for _ in range(5)]
            [t.start() for t in threads]
            [t.join(timeout=10) for t in threads]
        self.assertFalse(worker.alive)
        recycle = [c for c in worker.log.info.call_args_list if c.args[0].startswith('worker_recycle ')]
        self.assertEqual(len(recycle), 1)

    # Close at a quiet moment (12-10 smoke test): a gthread worker is told to stop only when it serves nothing, at the
    # start of a request that is its only one, or at the deadline.

    def gthread_worker(self, *, busy: int, idle: int = 2):
        from collections import deque

        return types.SimpleNamespace(alive=True, nr=900, log=mock.Mock(), nr_conns=busy + idle,
                                     keepalived_conns=deque(range(idle)), pending_conns=deque())

    def decide(self, worker):
        import os
        import time

        self.hook_globals['_born'][os.getpid()] = time.monotonic() - 30 * 60
        with mock.patch.dict(self.hook_globals, {'rss_mb': lambda: 520.0, '_trim': lambda every: None}):
            self.conf['post_request'](worker, None, {}, None)

    def lines(self, worker, kind):
        return [c.args for c in worker.log.info.call_args_list if c.args[0].startswith(kind + ' ')]

    def wait_for(self, check, seconds=3.0):
        import time

        end = time.monotonic() + seconds
        while not check() and time.monotonic() < end:
            time.sleep(0.01)
        return check()

    def test_a_busy_gthread_worker_is_told_to_stop_once_it_serves_nothing(self):
        import time

        worker = self.gthread_worker(busy=3)
        self.decide(worker)
        self.assertEqual(len(self.lines(worker, 'worker_recycle')), 1)
        time.sleep(0.2)
        self.assertTrue(worker.alive)  # three still in flight: their answers promised keep-alive
        self.assertEqual(self.lines(worker, 'worker_recycle_close'), [])
        worker.keepalived_conns.extend([7, 8, 9])  # all three answered and back among the idle ones
        self.assertTrue(self.wait_for(lambda: not worker.alive))
        [close] = self.lines(worker, 'worker_recycle_close')
        self.assertEqual(close[3:], (0, 'quiet'))

    def test_a_request_that_is_the_only_one_says_close_itself(self):
        worker = self.gthread_worker(busy=2)
        self.decide(worker)
        self.conf['pre_request'](worker, None)
        self.assertTrue(worker.alive)  # another one is still in flight
        worker.keepalived_conns.append(9)  # that one is answered; this request is the only one (busy 1, never 0)
        self.conf['pre_request'](worker, None)
        self.assertFalse(worker.alive)
        [close] = self.lines(worker, 'worker_recycle_close')
        self.assertEqual(close[3:], (1, 'request'))

    def test_a_worker_that_never_goes_quiet_is_told_at_the_deadline(self):
        worker = self.gthread_worker(busy=4)
        with mock.patch.dict(self.hook_globals, {'CLOSE_WAIT_SECONDS': 0.2}):
            self.decide(worker)
            self.assertTrue(self.wait_for(lambda: not worker.alive))
        [close] = self.lines(worker, 'worker_recycle_close')
        self.assertEqual(close[3:], (4, 'deadline'))
        self.assertEqual(self.conf['CLOSE_WAIT_SECONDS'], 10)

    def test_while_a_retirement_waits_no_second_one_is_decided(self):
        worker = self.gthread_worker(busy=3)
        with mock.patch.dict(self.hook_globals, {'CLOSE_WAIT_SECONDS': 5}):
            self.decide(worker)
            self.decide(worker)
            self.conf['pre_request'](worker, None)  # busy 3: not yet
        self.assertEqual(len(self.lines(worker, 'worker_recycle')), 1)
        self.assertTrue(worker.alive)
        worker.keepalived_conns.extend([7, 8, 9])
        self.assertTrue(self.wait_for(lambda: not worker.alive))

    def test_alive_is_false_before_told_is_set_and_before_the_line(self):
        """pre_request skips the lock once it sees ``told``: by then gunicorn must already read alive False."""
        for how in ('quiet', 'request'):
            self.release_lock_only()  # each pass stands for a new worker: the last one exited, long ago
            self.stamp('')
            worker = self.gthread_worker(busy=3 if how == 'quiet' else 2)
            seen = []
            retire = self.hook_globals['_retire']

            class Watched(dict):
                def __setitem__(self, key, value):
                    if key == 'told' and value:
                        seen.append(('told', worker.alive))
                    super().__setitem__(key, value)

            watched = Watched(retire)
            worker.log.info.side_effect = lambda *a: seen.append((a[0].split()[0], worker.alive))
            with mock.patch.dict(self.hook_globals, {'_retire': watched}):
                self.decide(worker)
                if how == 'quiet':
                    worker.keepalived_conns.extend([7, 8, 9])
                    self.assertTrue(self.wait_for(lambda: ('worker_recycle_close', False) in seen))
                else:
                    worker.keepalived_conns.append(9)
                    self.conf['pre_request'](worker, None)
            self.assertIn(('told', False), seen, how)
            self.assertIn(('worker_recycle_close', False), seen, how)

    def test_a_worker_gunicorn_stopped_first_writes_no_close_line(self):
        worker = self.gthread_worker(busy=3)
        self.decide(worker)
        worker.alive = False  # --max-requests or a deploy's SIGTERM, while the retirement waits
        worker.keepalived_conns.extend([7, 8, 9])
        self.assertTrue(self.wait_for(lambda: self.hook_globals['_retire'].get('told')))
        self.assertEqual(self.lines(worker, 'worker_recycle_close'), [])

    def test_pre_request_without_a_retirement_does_nothing(self):
        worker = self.gthread_worker(busy=1)
        self.conf['pre_request'](worker, None)
        self.assertTrue(worker.alive)
        worker.log.info.assert_not_called()

    def test_gunicorn_reads_alive_after_pre_request(self):
        """The quiet close leans on this order in gunicorn's gthread worker: pre_request, then the keep-alive check."""
        import importlib.util

        source = Path(importlib.util.find_spec('gunicorn').submodule_search_locations[0], 'workers', 'gthread.py')
        text = source.read_text(encoding='utf-8')
        body = text[text.index('def handle_request(self, req, conn):'):]
        self.assertLess(body.index('self.cfg.pre_request(self, req)'), body.index('if not self.alive or not self.cfg.keepalive:'))
        for name in ('self.nr_conns', 'self.keepalived_conns', 'self.pending_conns'):
            self.assertIn(name, text)

    def release_lock_only(self):
        import os

        for fd in self.hook_globals['_held']:
            os.close(fd)
        self.hook_globals['_held'].clear()
        self.fcntl.holder = None
