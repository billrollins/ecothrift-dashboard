"""The numbered candidates the AI chooses from (Bill 2026-12-08: "we pull the similar products, and the AI reviews
them"): this truck's lines first, then every product on file.

- **Lines.** Every line of the truck carries the product standard written at preprocessing (its vector text,
  category and key specs). The AI's vector text is embedded with the same model as the product vectors
  (``product_vectors.embed_texts``) and compared to the lines' own text; the lines' vectors are kept in this process
  after the first use. Lines that share the most telling words are added, so a line is still found when the two
  texts are worded apart.
- **Products.** The nearest stored product vectors (pgvector), merged-away products standing for their survivor.
- **Codes.** A line or product that carries a scanned or read code comes first, marked "same code".

Embedding needs the fastembed model in this process (the same one check-in already loads when a product takes its
standard). When it cannot load, the words alone find the lines: a question is never lost to it.
"""
from __future__ import annotations

import hashlib
import logging
import math
import re
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)

OPEN_STATUSES = ('pending', 'partial')
NEAR_LINES = 8            # lines taken by meaning
WORD_LINES = 4            # more lines taken by shared words
NEAR_PRODUCTS = 5         # products taken by meaning
LINE_FLOOR = 0.55         # how close in meaning a line must be
PRODUCT_FLOOR = 0.80      # how close in meaning a product must be (the house floor in product_find)
WORD_FLOOR = 0.34         # share of the telling words a line must hold
MAX_CANDIDATES = 16
LINES_KEEP_SECONDS = 20   # the truck's lines are read again after this (other people check lines in meanwhile)
VECTORS_KEEP = 3000        # line vectors kept in this process (about 12 KB each); past this the oldest truck's go

WHY_CODE = 'same code'
WHY_NEAR = 'close in meaning'
WHY_WORDS = 'same words'

_STOP = {'the', 'and', 'for', 'with', 'of', 'in', 'a', 'an', 'to', 'by', 'set', 'pack', 'new', 'inch', 'pcs'}
_TOKEN = re.compile(r'[a-z0-9]+')

_lock = threading.Lock()
_embed_lock = threading.Lock()     # the truck's lines are embedded once, not by every question that arrives cold
_lines_kept: dict[int, tuple[float, list[dict]]] = {}
_vectors_kept: dict[str, list[float]] = {}


def _money(value) -> str:
    return '' if value is None else f'{value:.2f}'


def line_text(standard: dict, title: str, brand: str) -> str:
    """What a line embeds: its product standard's vector text with category and subcategory (the same shape a
    standardized product embeds), else its brand and title."""
    if standard.get('vector_text'):
        return ' | '.join(p for p in (standard.get('vector_text'), standard.get('category'),
                                      standard.get('subcategory')) if p and p != 'none')
    return ' '.join(p for p in (brand, title) if p).lower()


def order_lines(order_id: int, *, fresh: bool = False) -> list[dict]:
    """Every line of the truck, in manifest order, each with its codes, units left and the text it embeds."""
    from apps.inventory.models import PreprocessingRow, ProcessingRow

    now = time.monotonic()
    with _lock:
        kept = _lines_kept.get(order_id)
        if kept and not fresh and now - kept[0] < LINES_KEEP_SECONDS:
            return kept[1]
    rows = list(ProcessingRow.objects.filter(purchase_order_id=order_id).order_by('row_number').values(
        'id', 'row_number', 'title', 'brand', 'model', 'identifiers', 'quantity', 'qty_dispositioned',
        'queue_status', 'shelf_price', 'unit_retail', 'matched_product_id', 'preprocessing_row_id', 'row_kind'))
    pre_ids = [r['preprocessing_row_id'] for r in rows if r['preprocessing_row_id']]
    standards: dict[int, dict] = {}
    for pid, status in PreprocessingRow.objects.filter(pk__in=pre_ids).values_list('id', 'ai_status'):
        standard = status.get('standard') if isinstance(status, dict) else None
        if isinstance(standard, dict):
            standards[pid] = standard
    out = []
    for r in rows:
        standard = standards.get(r['preprocessing_row_id'], {})
        ids = r['identifiers'] if isinstance(r['identifiers'], dict) else {}
        specs = standard.get('key_specs') if isinstance(standard.get('key_specs'), dict) else {}
        out.append({
            'id': r['id'], 'row_number': r['row_number'], 'title': r['title'] or '', 'brand': r['brand'] or '',
            'model': r['model'] or '', 'identifiers': ids, 'upc': str(ids.get('upc') or ''),
            'quantity': r['quantity'] or 0, 'left': max(0, (r['quantity'] or 0) - (r['qty_dispositioned'] or 0)),
            'open': r['queue_status'] in OPEN_STATUSES, 'price': _money(r['shelf_price']),
            'retail': _money(r['unit_retail']), 'matched_product_id': r['matched_product_id'],
            'short_name': str(standard.get('short_name') or ''), 'specs': specs,
            'text': line_text(standard, r['title'] or '', r['brand'] or ''),
        })
    with _lock:
        for stale in [k for k, (at, _) in _lines_kept.items() if now - at >= LINES_KEEP_SECONDS]:
            del _lines_kept[stale]  # other trucks' lines are read again anyway; keeping them only grows the worker
        _lines_kept[order_id] = (now, out)
    return out


def forget_lines(order_id: int | None = None) -> None:
    with _lock:
        if order_id is None:
            _lines_kept.clear()
        else:
            _lines_kept.pop(order_id, None)


# --- by meaning ---------------------------------------------------------------------------------------------------


def _embed(texts: list[str]) -> list[list[float]]:
    from apps.inventory.services.product_vectors import embed_texts

    return embed_texts([t[:400] for t in texts])


def _line_vectors(lines: list[dict]) -> dict[int, list[float]]:
    """{line id: vector}, embedding only texts this process has not seen."""
    keys = {ln['id']: hashlib.sha1(ln['text'].encode('utf-8')).hexdigest() for ln in lines if ln['text']}
    with _embed_lock:
        with _lock:
            missing = sorted({k for k in keys.values() if k not in _vectors_kept})
        if missing:
            by_key = {keys[ln['id']]: ln['text'] for ln in lines if ln['id'] in keys}
            vectors = _embed([by_key[k] for k in missing])
            with _lock:
                _vectors_kept.update(zip(missing, vectors))
                extra = len(_vectors_kept) - VECTORS_KEEP
                if extra > 0:  # oldest first (a dict keeps insertion order), never this truck's own
                    wanted = set(keys.values())
                    for k in [k for k in _vectors_kept if k not in wanted][:extra]:
                        del _vectors_kept[k]
    with _lock:
        return {lid: _vectors_kept[k] for lid, k in keys.items() if k in _vectors_kept}


def warm(order_id: int) -> None:
    """Load the embedding model and the truck's line vectors before the first item, in the background."""
    def _go():
        from django.db import connection

        try:
            _line_vectors([ln for ln in order_lines(order_id) if ln['open']])
        except Exception:  # noqa: BLE001 - warming is a saving, not a need
            logger.warning('Light box: could not warm the line vectors', exc_info=True)
        finally:
            connection.close()

    threading.Thread(target=_go, name='lightbox-warm', daemon=True).start()


def _dot(a, b) -> float:
    return float(sum(x * y for x, y in zip(a, b)))


def near_lines(query_vecs: list[list[float]], lines: list[dict], *, count: int = NEAR_LINES) -> list[tuple[dict, float]]:
    """The lines closest in meaning to any of the query vectors, closest first."""
    if not query_vecs or not lines:
        return []
    vectors = _line_vectors(lines)
    scored = []
    for ln in lines:
        vec = vectors.get(ln['id'])
        if vec is None:
            continue
        sim = max(_dot(q, vec) for q in query_vecs)
        if sim >= LINE_FLOOR:
            scored.append((ln, round(sim, 3)))
    scored.sort(key=lambda s: -s[1])
    return scored[:count]


def near_products(query_vec: list[float] | None, *, count: int = NEAR_PRODUCTS) -> list[tuple[int, float]]:
    """(product id, similarity) of the nearest stored product vectors; a merged-away product gives its survivor."""
    if query_vec is None:
        return []
    from pgvector.django import CosineDistance

    from apps.inventory.models import Product, ProductProfile, ProductVector
    from apps.inventory.services.product_vectors import MODEL_NAME

    # The bare nearest-first query walks the HNSW index; the model name is checked on what comes back.
    rows = (ProductVector.objects.annotate(distance=CosineDistance('embedding', query_vec))
            .order_by('distance').values_list('product_id', 'model_name', 'distance')[:count * 3])
    scored = [(pid, 1 - float(d)) for pid, model, d in rows if model == MODEL_NAME and 1 - float(d) >= PRODUCT_FLOOR]
    merged = dict(ProductProfile.objects.filter(product_id__in=[p for p, _ in scored], merged_into__isnull=False)
                  .values_list('product_id', 'merged_into_id'))
    out: list[tuple[int, float]] = []
    seen: set[int] = set()
    for pid, sim in scored:
        pid = merged.get(pid, pid)
        if pid not in seen:
            seen.add(pid)
            out.append((pid, round(sim, 3)))
    active = set(Product.objects.filter(pk__in=[p for p, _ in out], is_active=True).values_list('pk', flat=True))
    return [(pid, sim) for pid, sim in out if pid in active][:count]


# --- by words -----------------------------------------------------------------------------------------------------


def words(text: str) -> list[str]:
    out: list[str] = []
    for w in _TOKEN.findall((text or '').lower()):
        if len(w) > 1 and w not in _STOP and w not in out:
            out.append(w)
    return out


def word_lines(query: str, lines: list[dict], *, count: int = WORD_LINES) -> list[tuple[dict, float]]:
    """Lines sharing the query's most telling words (a word few lines hold says more). Pure on its inputs."""
    want = words(query)
    if not want or not lines:
        return []
    bags = {ln['id']: set(words(f"{ln['brand']} {ln['title']} {ln['model']} {ln['text']}")) for ln in lines}
    n = len(lines)
    weight = {w: 1.0 + math.log((n + 1) / (1 + sum(1 for bag in bags.values() if w in bag))) for w in want}
    total = sum(weight.values()) or 1.0
    scored = []
    for ln in lines:
        share = sum(weight[w] for w in want if w in bags[ln['id']]) / total
        if share >= WORD_FLOOR:
            scored.append((ln, round(share, 3)))
    scored.sort(key=lambda s: -s[1])
    return scored[:count]


# --- the list -----------------------------------------------------------------------------------------------------


def line_candidate(ln: dict, why: str, sim: float | None = None) -> dict[str, Any]:
    return {'kind': 'line', 'id': ln['id'], 'row_number': ln['row_number'], 'title': ln['title'],
            'brand': ln['brand'], 'model': ln['model'], 'upc': ln['upc'], 'retail': ln['retail'],
            'price': ln['price'], 'left': ln['left'], 'quantity': ln['quantity'], 'open': ln['open'],
            'specs': ln['specs'], 'why': why, 'sim': sim}


def product_candidates(pairs: list[tuple[int, str, float | None]]) -> list[dict[str, Any]]:
    """Products as candidates: [(product id, why, similarity)] in, the same order out."""
    from apps.inventory.models import Product

    ids = [pid for pid, _w, _s in pairs]
    products = {p.pk: p for p in Product.objects.filter(pk__in=ids).select_related('profile').defer('search_text')}
    out = []
    for pid, why, sim in pairs:
        p = products.get(pid)
        if p is None:
            continue
        profile = getattr(p, 'profile', None)
        idents = p.identifiers if isinstance(p.identifiers, dict) else {}
        retail = profile.retail_estimate if profile is not None else None
        out.append({
            'kind': 'product', 'id': p.pk, 'row_number': None,
            'title': (profile.display_title if profile and profile.display_title else p.title) or '',
            'brand': (profile.brand if profile and profile.brand else p.brand) or '', 'model': p.model or '',
            'upc': str(idents.get('upc') or ''), 'retail': _money(retail), 'price': '', 'left': None,
            'quantity': None, 'open': None,
            'specs': profile.key_specs if profile and isinstance(profile.key_specs, dict) else {},
            'why': why, 'sim': sim,
        })
    return out


def build(*, lines: list[dict], query_texts: list[str], word_query: str, code_lines: list[dict],
          code_products: list[int]) -> list[dict[str, Any]]:
    """The numbered list: lines with a matching code, lines by meaning, lines by words, then products.

    ``query_texts``: what to look up by meaning (the AI's vector text first, then what a code is called on file).
    ``word_query``: the words to look up (brand, title, model). Only open lines are searched by meaning and words;
    a closed line enters only through its code.
    """
    open_lines = [ln for ln in lines if ln['open']]
    out: list[dict[str, Any]] = [line_candidate(ln, WHY_CODE) for ln in code_lines]
    have_lines = {c['id'] for c in out}

    query_vecs: list[list[float]] = []
    texts = [t for t in query_texts if t]
    if texts:
        try:
            query_vecs = _embed(texts)
        except Exception:  # noqa: BLE001 - no embedding model here: the words still find the lines
            logger.warning('Light box: could not embed the query; using words only', exc_info=True)
    # A product found by its code may sit on this truck under a line with no code of its own.
    for ln in open_lines:
        if ln['matched_product_id'] in code_products and ln['id'] not in have_lines:
            have_lines.add(ln['id'])
            out.append(line_candidate(ln, WHY_CODE))
    try:
        near = near_lines(query_vecs, open_lines)
    except Exception:  # noqa: BLE001
        logger.warning('Light box: nearest lines failed; using words only', exc_info=True)
        near = []
    for ln, sim in near:
        if ln['id'] not in have_lines:
            have_lines.add(ln['id'])
            out.append(line_candidate(ln, WHY_NEAR, sim))
    for ln, share in word_lines(word_query, open_lines, count=WORD_LINES if near else NEAR_LINES):
        if ln['id'] not in have_lines:
            have_lines.add(ln['id'])
            out.append(line_candidate(ln, WHY_WORDS, share))

    on_truck = {ln['matched_product_id'] for ln in lines if ln['matched_product_id'] and ln['id'] in have_lines}
    pairs: list[tuple[int, str, float | None]] = [(pid, WHY_CODE, None) for pid in code_products if pid not in on_truck]
    try:
        for pid, sim in near_products(query_vecs[0] if query_vecs else None):
            if pid not in on_truck and all(pid != p for p, _w, _s in pairs):
                pairs.append((pid, WHY_NEAR, sim))
    except Exception:  # noqa: BLE001
        logger.warning('Light box: nearest products failed', exc_info=True)
    out.extend(product_candidates(pairs))
    out = out[:MAX_CANDIDATES]
    for n, c in enumerate(out, start=1):
        c['n'] = n
    return out


def search_lines(order_id: int, q: str, *, limit: int = 20) -> list[dict[str, Any]]:
    """The truck's lines for typed words, a row number or a code (the person's own search after No)."""
    from apps.lightbox.services import codes

    lines = order_lines(order_id)
    q = (q or '').strip()
    if not q:
        return []
    found: list[dict] = []
    if q.lstrip('#').isdigit() and len(q.lstrip('#')) <= 5:
        found = [ln for ln in lines if ln['row_number'] == int(q.lstrip('#'))]
    if not found and len(q) >= 5 and any(ch.isdigit() for ch in q) and ' ' not in q:
        found = [ln for ln, _code in codes.line_hits(lines, [codes.clean(q)])]
    if not found:
        want = words(q) or [q.lower()]
        for ln in lines:
            hay = f"{ln['brand']} {ln['title']} {ln['model']} {ln['short_name']} {ln['upc']}".lower()
            if all(w in hay for w in want):
                found.append(ln)
        found.sort(key=lambda ln: (not ln['open'], ln['row_number']))
    return [line_candidate(ln, '') for ln in found[:limit]]
