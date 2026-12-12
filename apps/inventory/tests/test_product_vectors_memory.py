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


class GraphLevelTests(SharedModelTests):
    """Dash row #283 (12-11): the model's ONNX session is built at graph level EXTENDED (-41 MB a model on a PC)."""

    def test_the_session_is_built_at_extended_while_loading_and_onnx_is_restored(self):
        import onnxruntime as ort

        real = ort.InferenceSession
        seen = []

        def session(path, sess_options=None, providers=None):
            seen.append(sess_options.graph_optimization_level)
            return 'session'

        class BuildsASession(FakeEmbedding):
            def __init__(self, name, **options):
                super().__init__(name, **options)
                so = ort.SessionOptions()
                so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL  # what fastembed asks for
                self.session = ort.InferenceSession('model.onnx', sess_options=so, providers=['CPUExecutionProvider'])

        self.fake.TextEmbedding = BuildsASession
        with mock.patch.object(ort, 'InferenceSession', session):
            model = product_vectors._model()
            self.assertIs(ort.InferenceSession, session)  # put back after the load
        self.assertEqual(model.session, 'session')
        self.assertEqual(seen, [ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED])
        self.assertIs(ort.InferenceSession, real)
        self.assertEqual(product_vectors.GRAPH_LEVEL, 'extended')

    def test_onnx_is_restored_when_the_load_fails(self):
        import onnxruntime as ort

        real = ort.InferenceSession

        class Fails(FakeEmbedding):
            def __init__(self, name, **options):
                raise RuntimeError('no model file')

        self.fake.TextEmbedding = Fails
        with self.assertRaises(RuntimeError):
            product_vectors._model()
        self.assertIs(ort.InferenceSession, real)
        self.assertIsNone(product_vectors._loaded)

    def test_the_load_line_names_the_graph_level(self):
        readings = iter([300.0, 420.0])
        with mock.patch('apps.core.memory_probe.worker_mb', side_effect=lambda: next(readings)), \
                mock.patch('builtins.print') as printed:
            product_vectors._model()
        self.assertIn(' graph=extended arena_max=', printed.call_args.args[0])


class FastembedStillBuildsItsSessionThisWay(SimpleTestCase):
    """The graph level only works while fastembed builds its session through ``ort.InferenceSession(..., sess_options=)``:
    a fastembed upgrade that changes this fails here instead of quietly going back to ALL."""

    def test_fastembed_source(self):
        import inspect

        import fastembed.common.onnx_model as onnx_model

        source = inspect.getsource(onnx_model.OnnxModel._load_onnx_model)
        self.assertIn('ort.InferenceSession(', source)
        self.assertIn('sess_options=so', source)
