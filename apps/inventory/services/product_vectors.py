"""
Product embeddings (product_intelligence Phase 2, step 6; owner 2026-09-24: pgvector local and Heroku).

- Model: ``BAAI/bge-small-en-v1.5`` through fastembed (ONNX, no PyTorch), 384 dimensions,
  about 400 titles a second on a laptop CPU. It downloads once (about 130 MB) into the fastembed cache.
- The text embedded per product: brand + title, plus the profile's category and subcategory when
  set (``product_text``). ``text_hash`` skips products whose text has not changed.
- Similar products: a pgvector cosine query (HNSW index), with plain SQL filters.
Vectors from different models are never compared: every query filters on ``model_name``.
"""
from __future__ import annotations

import hashlib
import os
import sys
import threading
import time
from contextlib import contextmanager
from functools import lru_cache
from typing import Iterable, Sequence

from django.db.models import Count, Q, Sum
from pgvector.django import CosineDistance

from apps.core import memory_trim
from apps.inventory.models import Product, ProductProfile, ProductVector
from apps.inventory.services.product_profile import canonical_brand

MODEL_NAME = 'BAAI/bge-small-en-v1.5'


# Small batches: a batch of 256 pads every title to the longest one, so it is slower and its working memory is large.
EMBED_BATCH = 32
# ONNX sizes its thread pool from the machine's cores; two web workers each running 8 request threads gain nothing past 4
# (an 800-line embed: 22 s on 16 threads, 24 s on 4, 31 s on 2; the memory is the same).
ONNX_THREADS = 4
# ONNX's graph level (Dash row #283, 12-11). fastembed always asks for ALL, whose layout rewrites keep a second, re-packed
# copy of the weights: the session took 123 MB at ALL and 82 MB at EXTENDED on a PC. The vectors stay the same (lowest
# cosine to the stored ALL vectors 0.9999995 on 403 titles, same nearest neighbours); an embed runs about 20% slower.
GRAPH_LEVEL = 'extended'

_load_lock = threading.Lock()
_loaded = None


@contextmanager
def _graph_level(level: str):
    """While inside, ONNX sessions are built at ``level`` (basic, extended or all). fastembed builds its session itself
    and offers no setting for this. Only used under the load lock; nothing else in the process builds ONNX sessions."""
    import onnxruntime as ort

    wanted = {'basic': ort.GraphOptimizationLevel.ORT_ENABLE_BASIC,
              'extended': ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED,
              'all': ort.GraphOptimizationLevel.ORT_ENABLE_ALL}.get(level)
    real = ort.InferenceSession

    def build(*args, sess_options=None, **kwargs):
        if sess_options is not None and wanted is not None:
            sess_options.graph_optimization_level = wanted
        return real(*args, sess_options=sess_options, **kwargs)

    ort.InferenceSession = build
    try:
        yield
    finally:
        ort.InferenceSession = real


def _load():
    global _loaded
    with _load_lock:  # two request threads arriving cold load one model, not two
        if _loaded is not None:
            return _loaded
        from apps.core.memory_probe import worker_mb

        before, started = worker_mb(), time.monotonic()
        from fastembed import TextEmbedding

        with _graph_level(GRAPH_LEVEL):
            _loaded = model = TextEmbedding(MODEL_NAME, threads=ONNX_THREADS, enable_cpu_mem_arena=False)
    memory_trim.trim(force=True)  # outside the lock: loading leaves freed scratch behind on Linux
    if before:  # one line per worker (Dash row #283): what the model costs on the server, after the trim
        after = worker_mb()
        print(f'embedding_model_loaded pid={os.getpid()} before={before:.0f}MB after={after:.0f}MB '
              f'grew=+{after - before:.0f}MB seconds={time.monotonic() - started:.1f} graph={GRAPH_LEVEL} '
              f'arena_max={os.environ.get("MALLOC_ARENA_MAX") or "unset"}', file=sys.stderr, flush=True)
    return model


@lru_cache(maxsize=1)
def _model():
    """The process's one model, loaded on first use (never at boot). ONNX's own memory pool is off: it kept the largest
    batch it ever ran and never gave it back (Dash row #283: one 800-line embed left a process 950 MB bigger; with the
    pool off, 15 MB). Using it from several threads at once is safe (one ONNX session, read-only)."""
    return _load()


def embed_texts(texts: Sequence[str], batch_size: int = EMBED_BATCH) -> list[list[float]]:
    """Unit-length vectors for ``texts`` (bge-small output is already normalized)."""
    if not texts:
        return []
    vectors = [v.tolist() for v in _model().embed(list(texts), batch_size=batch_size)]
    # Hand the run's freed buffers back after every call (Linux; a no-op elsewhere). With MALLOC_ARENA_MAX=2 (Procfile)
    # a one-off dyno stayed flat at 239 MB through 451 calls, 2.2 ms a trim (Dash row #283).
    memory_trim.trim(force=True)
    return vectors


def product_text(product: Product, profile: ProductProfile | None = None) -> str:
    # A standardized product embeds its vector text (product specs in, item details out), with the canon
    # category, so dedupe and matching compare like with like (.ai/extended/product-standard.md).
    if profile and profile.vector_text:
        return ' | '.join(p for p in (profile.vector_text, profile.category, profile.subcategory) if p)
    brand = (profile.brand if profile and profile.brand else '') or canonical_brand(product.brand)
    parts = [brand, product.title]
    if profile and profile.category and not profile.category.startswith('Mixed'):
        parts.append(profile.category)
        if profile.subcategory:
            parts.append(profile.subcategory)
    return ' | '.join(p.strip() for p in parts if p and p.strip())


def text_hash(text: str) -> str:
    return hashlib.sha1(f'{MODEL_NAME}\n{text}'.encode('utf-8')).hexdigest()


def embed_products(products: Iterable[Product], *, batch_size: int = EMBED_BATCH) -> dict[str, int]:
    """Create or refresh vectors for ``products``; unchanged text is skipped."""
    products = list(products)
    ids = [p.pk for p in products]
    profiles = {pr.product_id: pr for pr in ProductProfile.objects.filter(product_id__in=ids)}
    existing = {
        v.product_id: v for v in ProductVector.objects.filter(product_id__in=ids, model_name=MODEL_NAME)
    }
    todo = []
    for p in products:
        text = product_text(p, profiles.get(p.pk))
        h = text_hash(text)
        old = existing.get(p.pk)
        if old is None or old.text_hash != h:
            todo.append((p, text, h, old))
    vectors = embed_texts([t for _, t, _, _ in todo], batch_size=batch_size)
    new, changed = [], []
    for (p, _text, h, old), vec in zip(todo, vectors):
        if old is None:
            new.append(ProductVector(product_id=p.pk, model_name=MODEL_NAME, embedding=vec, text_hash=h))
        else:
            old.embedding, old.text_hash = vec, h
            changed.append(old)
    ProductVector.objects.bulk_create(new, batch_size=1000)
    if changed:
        ProductVector.objects.bulk_update(changed, ['embedding', 'text_hash', 'updated_at'], batch_size=1000)
    return {'created': len(new), 'updated': len(changed), 'skipped': len(products) - len(todo)}


def similar_products(
    *,
    product: Product | None = None,
    text: str | None = None,
    limit: int = 10,
    category: str | None = None,
    sold_only: bool = False,
) -> list[dict]:
    """
    Nearest products by meaning, closest first: from a product's stored vector, or from free
    text (a new manifest line). Each row carries its profile category and sales so the caller
    can say how similar things sold.
    """
    if product is not None:
        own = ProductVector.objects.filter(product=product, model_name=MODEL_NAME).first()
        if own is None:
            return []
        query_vec = own.embedding
    elif text:
        query_vec = embed_texts([text])[0]
    else:
        raise ValueError('Give a product or text.')
    qs = ProductVector.objects.filter(model_name=MODEL_NAME, product__is_active=True)
    if product is not None:
        qs = qs.exclude(product=product)
    if category:
        qs = qs.filter(product__profile__category=category)
    if sold_only:
        qs = qs.filter(product__items__sold_for__gt=0).distinct()
    rows = list(
        qs.annotate(distance=CosineDistance('embedding', query_vec))
        .order_by('distance')
        .values('product_id', 'distance')[:limit]
    )
    ids = [r['product_id'] for r in rows]
    stats = {
        s['id']: s
        for s in Product.objects.filter(pk__in=ids).annotate(
            sold_count=Count('items', filter=Q(items__sold_for__gt=0)),
            sold_dollars=Sum('items__sold_for', filter=Q(items__sold_for__gt=0)),
        ).values('id', 'title', 'brand', 'sold_count', 'sold_dollars', 'profile__category', 'profile__subcategory')
    }
    out = []
    for r in rows:
        s = stats.get(r['product_id'], {})
        out.append({
            'product_id': r['product_id'],
            'title': s.get('title', ''),
            'brand': s.get('brand', ''),
            'category': s.get('profile__category') or '',
            'subcategory': s.get('profile__subcategory') or '',
            'similarity': round(1 - float(r['distance']), 3),
            'sold_count': s.get('sold_count') or 0,
            'sold_dollars': format(s.get('sold_dollars') or 0, 'f'),
        })
    return out
