"""Dash row #283: the embedding model's memory settings, its one shared copy and its batch size."""
from __future__ import annotations

import sys
import threading
import time
import types
from unittest import mock

from django.test import SimpleTestCase

from apps.inventory.services import product_vectors
from apps.prep_steps.services import match  # imported here: the sys.modules patch below drops modules first imported inside it


class FakeEmbedding:
    built = 0

    def __init__(self, name, **options):
        time.sleep(0.05)  # a slow load, so two cold threads overlap
        type(self).built += 1
        self.name, self.options, self.batches = name, options, []

    def embed(self, texts, batch_size):
        self.batches.append(batch_size)
        return [types.SimpleNamespace(tolist=lambda t=t: [float(len(t))]) for t in texts]


class SharedModelTests(SimpleTestCase):
    def setUp(self):
        FakeEmbedding.built = 0
        self.fake = types.ModuleType('fastembed')
        self.fake.TextEmbedding = FakeEmbedding
        self.modules = mock.patch.dict(sys.modules, {'fastembed': self.fake})
        self.modules.start()
        self.reset()

    def tearDown(self):
        self.modules.stop()
        self.reset()

    @staticmethod
    def reset():
        product_vectors._model.cache_clear()
        product_vectors._loaded = None

    def test_the_model_loads_with_the_onnx_pool_off_and_capped_threads(self):
        model = product_vectors._model()
        self.assertEqual(model.name, product_vectors.MODEL_NAME)
        self.assertEqual(model.options, {'threads': product_vectors.ONNX_THREADS, 'enable_cpu_mem_arena': False})

    def test_nothing_loads_until_first_use(self):
        self.assertEqual(FakeEmbedding.built, 0)
        self.assertEqual(product_vectors._model.cache_info().currsize, 0)

    def test_eight_cold_threads_load_one_model(self):
        got = []
        threads = [threading.Thread(target=lambda: got.append(product_vectors._model())) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(FakeEmbedding.built, 1)
        self.assertEqual(len({id(m) for m in got}), 1)

    def test_embeds_run_in_small_batches(self):
        product_vectors.embed_texts(['lamp', 'desk lamp'])
        self.assertEqual(product_vectors._model().batches, [product_vectors.EMBED_BATCH])
        self.assertEqual(product_vectors.EMBED_BATCH, 32)

    def test_prep_steps_use_the_same_model(self):
        self.assertEqual(match.embed(['lamp']), [[4.0]])
        self.assertEqual(FakeEmbedding.built, 1)
        self.assertIs(product_vectors._model(), product_vectors._loaded)


class TrimCallTests(SharedModelTests):
    """Dash row #283: freed memory goes back after the model loads and after embeds (memory_trim; Linux only)."""

    def test_the_model_load_trims_once(self):
        with mock.patch('apps.core.memory_trim.trim') as trim:
            product_vectors._model()
            product_vectors._model()
        trim.assert_called_once_with(force=True)

    def test_every_embed_call_trims(self):
        product_vectors._model()
        with mock.patch('apps.core.memory_trim.trim') as trim:
            product_vectors.embed_texts(['lamp'])
            product_vectors.embed_texts([f'lamp {i}' for i in range(40)])
            product_vectors.embed_texts([])
        self.assertEqual(trim.call_args_list, [mock.call(force=True), mock.call(force=True)])

    def test_the_load_trim_runs_outside_the_load_lock(self):
        held = []
        with mock.patch('apps.core.memory_trim.trim', side_effect=lambda **_: held.append(product_vectors._load_lock.locked())):
            product_vectors._model()
        self.assertEqual(held, [False])


class ModelLoadLineTests(SharedModelTests):
    def test_one_line_per_load_after_the_trim_with_the_arena_limit(self):
        readings = iter([300.0, 512.0])
        with mock.patch('apps.core.memory_probe.worker_mb', side_effect=lambda: next(readings)), \
                mock.patch.dict('os.environ', {'MALLOC_ARENA_MAX': '2'}), \
                mock.patch('apps.core.memory_trim.trim') as trim, \
                mock.patch('builtins.print', side_effect=lambda *a, **k: self.assertTrue(trim.called)) as printed:
            product_vectors._model()
            product_vectors._model()
        printed.assert_called_once()
        line = printed.call_args.args[0]
        self.assertIn('embedding_model_loaded', line)
        self.assertIn('before=300MB after=512MB grew=+212MB', line)
        self.assertTrue(line.endswith(' arena_max=2'), line)

    def test_the_line_says_unset_when_there_is_no_limit(self):
        readings = iter([300.0, 512.0])
        with mock.patch('apps.core.memory_probe.worker_mb', side_effect=lambda: next(readings)), \
                mock.patch.dict('os.environ'), mock.patch('builtins.print') as printed:
            import os
            os.environ.pop('MALLOC_ARENA_MAX', None)
            product_vectors._model()
        self.assertTrue(printed.call_args.args[0].endswith(' arena_max=unset'))

    def test_no_line_without_proc(self):
        with mock.patch('apps.core.memory_probe.worker_mb', return_value=0.0), mock.patch('builtins.print') as printed:
            product_vectors._model()
        printed.assert_not_called()
