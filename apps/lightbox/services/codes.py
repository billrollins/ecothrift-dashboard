"""Codes: every place a scanned or read code can be found (Bill 2026-12-08: "consider ALL UPC we have on file and
any open UPC barcode look ups").

In order:
1. This truck's lines (``line_hits``): the line's UPC, item number and other identifiers, and its model number.
2. Every product on file (``product_hits``): tag, product number, identifiers, model, and the barcodes of products
   that were merged into another (the survivor's alias UPCs).
3. Every past manifest line (``past_line_hits``): lines of other trucks, including ones that never became a product.
4. An outside lookup (``outside_lookup``) for a barcode that is on file nowhere: UPCitemdb's free plan (no key,
   100 lookups a day and 6 a minute for our server's address). Only the barcode's digits are sent. The answer is
   kept for 30 days so a code is asked once. Switch: AppSetting ``lightbox_outside_upc_lookup`` (on unless set false).

Barcodes are compared without their leading zeros: a manifest writes 36000216066 where the box reads 036000216066.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Iterable

logger = logging.getLogger(__name__)

LINE_ID_KEYS = ('upc', 'ean', 'gtin', 'item_number', 'sku', 'asin', 'tcin', 'mpn')
OUTSIDE_URL = 'https://api.upcitemdb.com/prod/trial/lookup'
OUTSIDE_SWITCH = 'lightbox_outside_upc_lookup'
OUTSIDE_TIMEOUT = 4.0
OUTSIDE_KEEP = 30 * 24 * 3600         # a found code is kept this long
OUTSIDE_KEEP_MISS = 7 * 24 * 3600     # so is "not found"
OUTSIDE_PAUSE = 10 * 60               # after "too many requests", ask nothing for this long (or what it says)
MAX_CODES = 12


def clean(code: Any) -> str:
    """A scanned or typed code as text: a tag link becomes its SKU, spaces and dashes inside digits go. A web link
    (a box's own QR to a manual or a store page) is no code: it comes back empty."""
    from apps.inventory.services.scan_code import sku_from_scan

    text = sku_from_scan(str(code or '').strip())
    if '://' in text or text.lower().startswith('www.') or len(text) > 40:
        return ''
    squeezed = re.sub(r'[\s-]', '', text)
    return squeezed if squeezed.isdigit() else text


def clean_list(codes: Iterable[Any]) -> list[str]:
    out: list[str] = []
    for c in codes or []:
        c = clean(c)
        if len(c) >= 4 and c not in out:
            out.append(c)
    return out[:MAX_CODES]


def is_barcode(code: str) -> bool:
    return code.isdigit() and 8 <= len(code) <= 14


def core(code: Any) -> str:
    """What two spellings of one code share: digits without leading zeros; other codes in capitals, letters and
    digits only."""
    text = clean(code)
    if text.isdigit():
        return text.lstrip('0')
    return re.sub(r'[^A-Z0-9]', '', text.upper())


def same_code(a: Any, b: Any) -> bool:
    """Pure, so it is tested on its own. Two barcodes are also the same when one only lacks the other's last
    (check) digit: some manifests cut it."""
    ca, cb = core(a), core(b)
    if not ca or not cb:
        return False
    if ca == cb:
        return True
    if ca.isdigit() and cb.isdigit() and min(len(ca), len(cb)) >= 10 and abs(len(ca) - len(cb)) == 1:
        longer, shorter = (ca, cb) if len(ca) > len(cb) else (cb, ca)
        return longer[:-1] == shorter
    return False


def line_codes(line: dict) -> list[str]:
    """Every code a manifest line carries."""
    ids = line.get('identifiers') if isinstance(line.get('identifiers'), dict) else {}
    out = [str(ids[k]).strip() for k in LINE_ID_KEYS if ids.get(k) not in (None, '', '-1')]
    model = str(line.get('model') or '').strip()
    if len(model) >= 4 and any(ch.isdigit() for ch in model):
        out.append(model)
    return out


def line_hits(lines: list[dict], codes: Iterable[str]) -> list[tuple[dict, str]]:
    """(line, the code that found it) for this truck's lines. The first code's lines come first (the code scanned
    first is the item's own; a later one may be a part number shared with another product); within a code, open
    lines first, in manifest order."""
    hits: list[tuple[dict, str]] = []
    seen: set[int] = set()
    for code in codes:
        found = [line for line in lines
                 if line['id'] not in seen and any(same_code(code, c) for c in line_codes(line))]
        found.sort(key=lambda line: (not line.get('open'), line.get('row_number') or 0))
        for line in found:
            seen.add(line['id'])
            hits.append((line, code))
    return hits


def product_hits(codes: Iterable[str]) -> list[tuple[int, str]]:
    """(product id, the code that found it) over every product on file.

    A product merged into another keeps its own barcode on its own (now inactive) row: found there, it stands for
    the product that survives. That is the same set of codes as the survivors' alias UPCs, read through the index on
    product identifiers (searching every profile's aliases took over a second a code in production).
    """
    from django.db.models import Q

    from apps.inventory.models import Product, ProductProfile
    from apps.inventory.services.add_item import BARCODE_KEYS, _barcode_variants, _exact

    out: list[tuple[int, str]] = []
    seen: set[int] = set()

    def add(pid: int, code: str) -> None:
        if pid not in seen:
            seen.add(pid)
            out.append((pid, code))

    for code in codes:
        for pid, _kind, _sku in _exact(code):
            add(pid, code)
        if not is_barcode(code):
            continue
        cond = Q()
        for variant in _barcode_variants(code):
            for key in BARCODE_KEYS:
                cond |= Q(identifiers__contains={key: variant})
        merged = list(Product.objects.filter(cond, is_active=False).values_list('pk', flat=True)[:10])
        for _hop in range(4):          # a survivor may itself have been merged later
            if not merged:
                break
            into = dict(ProductProfile.objects.filter(product_id__in=merged, merged_into__isnull=False)
                        .values_list('product_id', 'merged_into_id'))
            still = set(ProductProfile.objects.filter(product_id__in=list(into.values()), merged_into__isnull=False)
                        .values_list('product_id', flat=True))
            for survivor in into.values():
                if survivor not in still:
                    add(survivor, code)
            merged = list(still)
    return out


def past_line_hits(codes: Iterable[str], *, not_order: int | None = None, limit: int = 3) -> list[dict]:
    """Lines of other trucks that carry one of these barcodes: what that code was called before."""
    from django.db.models import Q

    from apps.inventory.models import ManifestRow
    from apps.inventory.services.add_item import _barcode_variants

    out: list[dict] = []
    for code in codes:
        if not is_barcode(code):
            continue
        cond = Q()
        for variant in _barcode_variants(code):
            for key in ('upc', 'ean'):
                cond |= Q(identifiers__contains={key: variant})
        qs = ManifestRow.objects.filter(cond)
        if not_order:
            qs = qs.exclude(purchase_order_id=not_order)
        for row in qs.order_by('-id').values('id', 'title', 'brand', 'model', 'unit_retail', 'purchase_order_id',
                                             'matched_product_id')[:limit]:
            out.append({**row, 'code': code, 'unit_retail': str(row['unit_retail'] or '')})
    return out


# --- the outside lookup -------------------------------------------------------------------------------------------


def outside_on() -> bool:
    from apps.core.models import AppSetting

    try:
        value = AppSetting.objects.filter(key=OUTSIDE_SWITCH).values_list('value', flat=True).first()
    except Exception:  # noqa: BLE001 - no table yet (a unit test)
        return False
    return value is None or value is True or str(value).lower() in ('true', '1', 'on', 'yes')


def _outside_item(data: dict) -> dict | None:
    """The first item of a UPCitemdb answer, cut to what we use. Pure, so it is tested on its own."""
    items = data.get('items') if isinstance(data, dict) else None
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        return None
    it = items[0]

    def text(key: str, limit: int) -> str:
        return ' '.join(str(it.get(key) or '').split())[:limit]

    title = text('title', 200)
    if not title:
        return None
    return {'title': title, 'brand': text('brand', 80), 'model': text('model', 80), 'category': text('category', 160),
            'size': text('size', 60), 'color': text('color', 40),
            'retail_low': it.get('lowest_recorded_price') or None,
            'retail_high': it.get('highest_recorded_price') or None, 'source': 'upcitemdb'}


def outside_lookup(code: str) -> dict | None:
    """What an outside barcode list calls this code, or None. Never raises; never waits long."""
    from django.core.cache import cache

    if not is_barcode(code) or not outside_on():
        return None
    key = f'lightbox:upc:{core(code)}'
    try:
        kept = cache.get(key)
        if kept is not None:
            return kept or None
        if cache.get('lightbox:upc:paused'):
            return None
    except Exception:  # noqa: BLE001 - no cache: ask without it
        cache = None
    import requests

    try:
        resp = requests.get(OUTSIDE_URL, params={'upc': code.zfill(12)}, timeout=OUTSIDE_TIMEOUT,
                            headers={'Accept': 'application/json', 'Accept-Encoding': 'gzip'})
    except requests.RequestException:
        return None
    found: dict | None = None
    keep = 0
    if resp.status_code == 200:
        try:
            found = _outside_item(resp.json())
        except ValueError:
            found = None
        keep = OUTSIDE_KEEP if found else OUTSIDE_KEEP_MISS
    elif resp.status_code in (400, 404):
        keep = OUTSIDE_KEEP_MISS
    elif resp.status_code == 429 and cache is not None:
        try:
            pause = int(resp.headers.get('Retry-After') or OUTSIDE_PAUSE)
        except ValueError:
            pause = OUTSIDE_PAUSE
        cache.set('lightbox:upc:paused', True, max(60, min(pause, 24 * 3600)))
    if keep and cache is not None:
        try:
            cache.set(key, found or {}, keep)
        except Exception:  # noqa: BLE001 - the cache is a saving, not a need
            logger.warning('Light box: outside lookup for a code not kept', exc_info=True)
    return found
