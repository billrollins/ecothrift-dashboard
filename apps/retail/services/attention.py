"""Retail > Needs attention (owner 2026-12-24, rulebook P12): what sat 30 days at one Price without selling.

An item needs attention once its ThriftBucks hold at 10% at the Price it has now. Nothing is stored for it: a new
Price, a sale or THE BINS takes it off at once. Consignment, White Elephant gifts and items in THE BINS are never on it.

The list has one row per product and Price (identical units get one decision), made in a few set-based queries.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, time, timedelta
from decimal import Decimal
from typing import Any, Iterable

from django.core.cache import cache
from django.db import connection
from django.db.models import Count, F, Max, Min, Q, QuerySet
from django.db.models.functions import Greatest
from django.utils import timezone

from apps.inventory.models import Item, ManifestRow, Product
from apps.pos.models import BinItem
from apps.retail.models import Pick
from apps.thriftplus.models import ItemReward, RewardEvent

PAGE = 100
SOLD_DAYS = 90
ACTIVE = ('intake', 'processing', 'on_shelf', 'returned')  # what still can be sold (as Quick reprice)
COUNT_KEY = 'retail.attention.count'
COUNT_SECONDS = 180
SKU_RE = re.compile(r'^(?:BN-)?(ITM[A-Z0-9]{7,})$', re.I)

# The day an item got the Price it has: the day it reached the floor, or its last new Price.
SINCE = Greatest('thrift_reward__floor_date', 'thrift_reward__reset_on')

SORTS = {
    'money': lambda r: r['units'] * r['price'],
    'units': lambda r: r['units'],
    'price': lambda r: r['price'],
    'days': lambda r: r['days'],
}


# ── The flag ───────────────────────────────────────────────────────────────────


def shelf_units() -> QuerySet:
    """Every unit a new Price on a row changes: on the shelf with a Price, ours, not in THE BINS, not a wrapped gift."""
    return (Item.objects.filter(status='on_shelf', price__gt=0, bin_item__isnull=True, wrapped_gift__isnull=True)
            .exclude(source='consignment'))


def flagged() -> QuerySet:
    """Those that need attention: ThriftBucks at 10% on the Price they have now (a new Price today takes them off)."""
    return shelf_units().filter(thrift_reward__status=ItemReward.STATUS_CAPPED, thrift_reward__starting_price=F('price'))


def days_at_price(item) -> int | None:
    """Days since the item got the Price it has. None when it has no ThriftBucks clock (not seen on the floor)."""
    s = ItemReward.objects.filter(pk=item.pk).first()
    if s is None or s.status in (ItemReward.STATUS_CLOSED, ItemReward.STATUS_EXCLUDED):
        return None
    if s.starting_price != item.price:  # its Price changed since last night
        return 0
    return (timezone.localdate() - max(s.floor_date, s.reset_on or s.floor_date)).days


def mark(item) -> dict | None:
    """The item card's mark: days at this Price and its ThriftBucks. None when it does not need attention."""
    row = flagged().filter(pk=item.pk).values_list(SINCE, 'thrift_reward__reward').first()
    return {'days': (timezone.localdate() - row[0]).days, 'thriftbucks': f'{row[1]:.2f}'} if row else None


# ── Facts about many products at once ──────────────────────────────────────────


def groups() -> list[dict]:
    """The list's rows with the numbers a query can group: ``units``, ``since`` (the oldest), ``retail``, and ``unit``,
    one of the items (its category is the row's)."""
    return list(flagged().values('product_id', 'price').annotate(
        units=Count('pk'), since=Min(SINCE), retail=Max('retail'), unit=Max('pk')).order_by())


def names(unit_ids: Iterable[int]) -> dict[int, dict]:
    """{item id: title, brand, number, category}. The category is the store's effective rule, as on the website."""
    from apps.buying.services.taxonomy_bucket_sql import taxonomy_bucket_case_sql

    # OFFSET 0 looks each product and manifest line up by its id; joined, both whole tables are read (3 times as long).
    with connection.cursor() as cur:
        cur.execute(f"""
SELECT i.id, p.title, p.brand, COALESCE(p.product_number, ''), {taxonomy_bucket_case_sql()}
FROM {Item._meta.db_table} i
CROSS JOIN LATERAL (SELECT * FROM {Product._meta.db_table} WHERE id = i.product_id OFFSET 0) p
LEFT JOIN LATERAL (SELECT * FROM {ManifestRow._meta.db_table} WHERE id = i.manifest_row_id OFFSET 0) mr ON TRUE
WHERE i.id = ANY(%s)""", [list(unit_ids)])
        return {pk: {'title': title, 'brand': '' if (brand or '').strip().lower() == 'generic' else brand or '',
                     'number': number, 'category': category} for pk, title, brand, number, category in cur.fetchall()}


def stock(product_ids: Iterable[int]) -> dict[int, dict]:
    """What the store has and sold of each product, in three queries: ``units`` not sold (what THE BINS count,
    ``bins.units_of``), ``for_sale`` (those less the scrapped and lost), ``sold_90``, ``last_sold``, ``in_bins``,
    ``room`` (how many more THE BINS take, ``bins.cap_for``; an 18+ product: none) and ``age_18``."""
    from apps.thriftplus.services.restricted import products_18

    ids = set(product_ids)
    since = day_start() - timedelta(days=SOLD_DAYS)
    sold = Q(status='sold')
    rows = Item.objects.filter(product_id__in=ids).values('product_id').annotate(
        units=Count('pk', filter=~sold), for_sale=Count('pk', filter=Q(status__in=ACTIVE)),
        sold_90=Count('pk', filter=sold & Q(sold_at__gte=since)), last_sold=Max('sold_at', filter=sold)).order_by()
    in_bins = dict(BinItem.objects.filter(item__product_id__in=ids).exclude(item__status='sold')
                   .values_list('item__product_id').annotate(n=Count('pk')))
    age_18 = products_18(ids)
    out = {}
    for r in rows:
        pid, now = r['product_id'], in_bins.get(r['product_id'], 0)
        room = 0 if pid in age_18 else max(0, max(10, math.ceil(r['units'] * 0.10)) - now)
        out[pid] = {**r, 'in_bins': now, 'room': room, 'age_18': pid in age_18}
    return out


def day_start() -> datetime:
    """Midnight this morning, store time."""
    return timezone.make_aware(datetime.combine(timezone.localdate(), time.min))


# ── The list ───────────────────────────────────────────────────────────────────


def _wanted(q: str):
    """The search: a scanned tag finds its product, words are all in the title, brand or product number."""
    from apps.inventory.services.scan_code import sku_from_scan

    code = SKU_RE.match(sku_from_scan(q))
    if code:
        product = Item.objects.filter(sku=code.group(1).upper()).values_list('product_id', flat=True).first()
        return lambda r: r['product_id'] == product
    words = q.lower().split()
    return lambda r: all(w in r['text'] for w in words)


def _rows() -> list[dict]:
    """Every row of the store with its name, category and pick."""
    today = timezone.localdate()
    rows = groups()
    named = names(r['unit'] for r in rows)
    picks = {(p['product_id'], p['price']): p for p in Pick.objects.values(
        'product_id', 'price', 'action', 'new_price', 'why', 'source')}
    for r in rows:
        r.update(named[r['unit']], days=(today - r['since']).days, pick=picks.get((r['product_id'], r['price'])))
        r['text'] = f"{r['title']} {r['brand']} {r['number']}".lower()
    return rows


def listing(*, q: str = '', category: str = '', pick: str = '', sort: str = 'money', start: int = 0) -> dict:
    """``PAGE`` rows of the list from ``start`` on (``GET /api/retail/attention/``), with the whole store's numbers and
    categories. A row to start from, not a page: rows done on one page have left the list when the next one is asked for."""
    rows = _rows()
    categories: dict[str, list[int]] = {}
    for r in rows:
        c = categories.setdefault(r['category'], [0, 0])
        c[0] += r['units']
        c[1] += 1
    out: dict[str, Any] = {
        'totals': {'units': sum(r['units'] for r in rows), 'products': len({r['product_id'] for r in rows}),
                   'money': f"{sum((r['units'] * r['price'] for r in rows), Decimal('0')):.2f}",
                   'done_today': done_today()},
        'categories': [{'name': name, 'units': units, 'rows': n}
                       for name, (units, n) in sorted(categories.items(), key=lambda kv: (-kv[1][0], kv[0]))],
    }
    if q.strip():
        rows = list(filter(_wanted(q), rows))
    if category:
        rows = [r for r in rows if r['category'] == category]
    out['picks'] = {a: sum(1 for r in rows if r['pick'] and r['pick']['action'] == a) for a in (Pick.BINS, Pick.PRICE)}
    if pick:
        rows = [r for r in rows if r['pick'] and r['pick']['action'] == pick]
    by = SORTS.get(sort, SORTS['money'])
    rows.sort(key=lambda r: (-by(r), -r['units'] * r['price'], r['product_id'], r['price']))
    if start >= len(rows):  # past the end: the last page
        start = max(0, (len(rows) - 1) // PAGE * PAGE)
    return {**out, 'count': len(rows), 'start': start, 'rows': _page(rows[start:start + PAGE])}


def _page(rows: list[dict]) -> list[dict]:
    """The rows as the page shows them, with what is only read for these."""
    from apps.inventory.services.product_find import photo_urls

    ids = {r['product_id'] for r in rows}
    if not ids:
        return []
    at_price = {(pid, price): n for pid, price, n in shelf_units().filter(product_id__in=ids)
                .values_list('product_id', 'price').annotate(n=Count('pk')).order_by()}
    have, photos = stock(ids), photo_urls(ids)
    out = []
    for r in rows:
        s, p = have[r['product_id']], r['pick']
        out.append({
            'key': f"{r['product_id']}:{r['price']:.2f}", 'product_id': r['product_id'], 'title': r['title'],
            'brand': r['brand'], 'category': r['category'], 'photo': photos.get(r['product_id']),
            'price': f"{r['price']:.2f}", 'retail': f"{r['retail']:.2f}" if r['retail'] else None,
            'units': r['units'], 'units_all': max(r['units'], at_price.get((r['product_id'], r['price']), 0)),
            'days': r['days'], 'sold_90': s['sold_90'], 'in_bins': s['in_bins'], 'bins_room': s['room'], 'age_18': s['age_18'],
            'pick': {'action': p['action'], 'new_price': f"{p['new_price']:.2f}" if p['new_price'] is not None else None,
                     'why': p['why'], 'source': p['source']} if p else None,
        })
    return out


# ── Counts ─────────────────────────────────────────────────────────────────────


def done_today() -> int:
    """Units that got a new Price or went in THE BINS today, each once; what was undone does not count."""
    binned = BinItem.objects.filter(created_at__gte=day_start()).values_list('item_id', flat=True)
    # run is null: done by a person today, not found by the night run.
    resets = dict(RewardEvent.objects.filter(run__isnull=True, on=timezone.localdate(), reason__in=('markdown_reset', 'reset_undone'))
                  .order_by('pk').values_list('item_reward_id', 'reason'))
    return len({*binned, *(pk for pk, reason in resets.items() if reason == 'markdown_reset')})


def count() -> dict:
    """Units and products on the list, for the menu badge: every staff screen asks, so it is kept a few minutes."""
    return cache.get_or_set(COUNT_KEY, lambda: flagged().aggregate(
        units=Count('pk'), products=Count('product_id', distinct=True)), COUNT_SECONDS)
