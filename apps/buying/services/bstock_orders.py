"""
Load B-Stock orders (Dash #269): the owner's won B-Stock orders become purchase orders.

A new kind of call on the owner's B-Stock account, approved by him on 2026-12-08 with these
limits. Only on his click, only with the login he handed over (``BStockToken``) while it is
live, direct (never SOCKS5), never on a schedule, never retried:

- **preview**: 1 call to B-Stock's orders list (the call B-Stock's own orders page makes).
  Orders whose number is already a PO are left out; at most ``MAX_PER_LOAD`` are shown.
- **create**: for each order he ticks, the PO (status ordered) and 1 manifest download
  (``order-process manifests/{lotId}``, the call the manifest pull already makes).

Nothing here needs an ``Auction`` row (Costco lots never have one). A second click skips
orders that are already POs, so repeats are harmless.
"""
from __future__ import annotations

import base64
import csv
import io
import json
import logging
import re
import time
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

import requests
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from apps.buying.models import Marketplace
from apps.buying.services import bstock_calls, scraper
from apps.buying.services.bstock_token_store import clear_token, current_token
from apps.buying.services.condition import condition_group
from apps.buying.services.manifest_requests import paused_reason
from apps.buying.services.normalize import normalize_manifest_row
from apps.buying.services.shipping_formula import pallets_from_text
from apps.buying.services.won_to_po import PO_CONDITION, vendor_named
from apps.inventory.models import PurchaseOrder, Vendor
from apps.inventory.services.intake_test_reset import upload_manifest_from_bytes
from apps.inventory.services.po_defaults import get_default_po_est_shrink

logger = logging.getLogger(__name__)

CENT = Decimal('0.01')

# Orders older than this are history (POs typed by hand under other numbers), not new wins.
RECENT_DAYS = 60

NO_LOGIN = 'No fresh B-Stock login. Send your login from B-Stock, then load again.'
NOTHING_MADE = 'Nothing was created.'

# B-Stock order numbers start with the seller's code; our vendors by that code.
ORDER_PREFIX_VENDOR = {
    'AMZ0N': 'AMZ',
    'C5TC0': 'CST',
    'HMDPT': 'HMD',
    'NFMRT': 'NFMRT',
    'TRGET': 'TRGET',
    'WLMRT': 'WAL',
    'WAYFR': 'WFR',
}


class OrdersError(Exception):
    """Shown to the owner as is."""

    def __init__(self, message: str, *, code: str = 'error', status: int = 400):
        super().__init__(message)
        self.code = code
        self.status = status


@dataclass
class BStockOrder:
    order_number: str
    lot_id: str
    lot_label: str
    seller: str
    storefront_id: str
    title: str
    ordered_date: str | None
    paid_date: str | None
    bid: str
    fees: str
    shipping: str
    total: str
    retail: str | None
    pallets: int | None
    condition: str
    vendor_code: str
    vendor_name: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


# ── Reading B-Stock's orders list ────────────────────────────────────────────

# B-Stock's orders service (``SERVICE_HOST_ORDERS`` in its own pages). Its orders page asks it for
# ``buyerOrders`` with exactly these settings (seen in that page's data on 2026-12-08).
ORDERS_URL = 'https://order.bstock.com/v1/orders'
# One order with its listing and lot (title, retail, condition, lot id); the page calls it buyerOrderDetails.
ORDER_DETAILS_URL = 'https://order.bstock.com/v1/orders/{order_id}'
DETAILS_TIMEOUT = 10  # seconds for one details call
DETAILS_BUDGET_SECONDS = 15  # all details calls of one load (Heroku drops a request at 30 s)
PLAIN_ID = re.compile(r'^[A-Za-z0-9_-]{6,64}$')  # the only order ids that get a call
# One page, newest first: enough for every order since the last load.
ORDERS_LIMIT = 50


def _get(obj: Any, path: str) -> Any:
    cur = obj
    for part in path.split('.'):
        if isinstance(cur, list):
            cur = cur[0] if cur else None
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


def _pick(obj: Any, *paths: str) -> Any:
    for p in paths:
        v = _get(obj, p)
        if v not in (None, '', [], {}):
            return v
    return None


def _text(value: Any) -> str:
    """A picked value as text; B-Stock sends many ids as one-item lists."""
    if isinstance(value, list):
        value = value[0] if value else ''
    return '' if value is None else str(value).strip()


def _money(value: Any, *, cents: bool = False) -> Decimal | None:
    if value is None or value == '':
        return None
    if isinstance(value, dict):
        value = value.get('amount', value.get('value'))
    try:
        d = Decimal(str(value).replace('$', '').replace(',', '').strip())
    except (InvalidOperation, ValueError):
        return None
    if cents:
        d = d / 100
    return d.quantize(CENT)


def _day(value: Any) -> str | None:
    if not value:
        return None
    s = str(value).strip()
    dt = parse_datetime(s)
    if dt is not None:
        if timezone.is_aware(dt):
            dt = timezone.localtime(dt)
        return dt.date().isoformat()
    d = parse_date(s[:10])
    return d.isoformat() if d else None


def po_condition(displayed: str) -> str:
    """B-Stock's lot condition (``USED_FAIR``) as a PO condition; mixed when unknown."""
    return PO_CONDITION.get(condition_group(str(displayed or '').replace('_', ' ')), 'mixed')


def _vendor_for(storefront_id: str, order_number: str) -> tuple[str, str]:
    """(code, name) of the vendor this order belongs to; ('', seller) when there is none yet."""
    prefix = (order_number or '').split('-', 1)[0].upper()
    code = ORDER_PREFIX_VENDOR.get(prefix)
    if code:
        v = Vendor.objects.filter(code=code).first()
        if v:
            return v.code, v.name
    mp = Marketplace.objects.filter(external_id=storefront_id).first() if storefront_id else None
    name = mp.name if mp else ''
    if name:
        v = (
            Vendor.objects.filter(name__iexact=name)
            .annotate(n=Count('orders'))
            .order_by('-n', 'pk')
            .first()
        )
        if v:
            return v.code, v.name
    return '', name or 'B-Stock'


# Money on an order is in cents, one line item per kind (PAYMENT lines are the payment itself).
BID_CATEGORIES = {'LISTING'}
FEE_CATEGORIES = {'FEE'}
SHIPPING_CATEGORIES = {'SHIPPING'}


def parse_order(raw: dict[str, Any]) -> BStockOrder | None:
    """One order from B-Stock's list; None without an order number, or when it was cancelled."""
    number = _text(raw.get('formattedPrettyId'))
    if not number or raw.get('isCanceled'):
        return None
    listing = raw.get('listing') if isinstance(raw.get('listing'), dict) else {}
    lot = listing.get('lot') if isinstance(listing.get('lot'), dict) else {}
    title = _text(lot.get('title'))
    sums = {'bid': Decimal('0'), 'fees': Decimal('0'), 'shipping': Decimal('0')}
    for li in raw.get('lineItems') or []:
        if not isinstance(li, dict):
            continue
        amount = _money(li.get('amount'), cents=True) or Decimal('0')
        category = str(li.get('category') or '').upper()
        if category in BID_CATEGORIES:
            sums['bid'] += amount
        elif category in FEE_CATEGORIES:
            sums['fees'] += amount
        elif category in SHIPPING_CATEGORIES:
            sums['shipping'] += amount
    bid, fees, shipping = sums['bid'], sums['fees'], sums['shipping']
    total = _money(raw.get('totalAmount'), cents=True)
    if total is None:
        total = bid + fees + shipping
    elif bid + fees + shipping != total:
        # The total is what left the account: whatever is not bid or freight is a fee
        # (Target adds a 3% card fee on top of its 5%).
        fees = max(total - bid - shipping, Decimal('0'))
    storefront_id = _text(raw.get('storeFrontId') or listing.get('storefrontId'))
    code, vendor_name = _vendor_for(storefront_id, number)
    payment = raw.get('payment') if isinstance(raw.get('payment'), dict) else {}
    paid = _day(payment.get('updatedAt')) if str(payment.get('status') or '').upper() not in ('', 'FAILED', 'UNPAID') else None
    retail = _money(lot.get('retailValue'), cents=True)
    return BStockOrder(
        order_number=number,
        lot_id=_text(listing.get('lotId') or lot.get('_id')),
        lot_label=_text(lot.get('sellerLotId')),
        seller=vendor_name,
        storefront_id=storefront_id,
        title=title,
        ordered_date=_day(raw.get('createdAt')),
        paid_date=paid,
        bid=str(bid.quantize(CENT)),
        fees=str(fees.quantize(CENT)),
        shipping=str(shipping.quantize(CENT)),
        total=str(total.quantize(CENT)),
        retail=str(retail) if retail else None,
        pallets=pallets_from_text(title),
        condition=po_condition(_text(lot.get('displayedCondition'))),
        vendor_code=code,
        vendor_name=vendor_name,
    )


def _record(kind: str, status: Any, started: float, rows: int | None = None) -> None:
    bstock_calls.record(kind, status, ms=(time.monotonic() - started) * 1000, rows=rows, note='signed in, #269')


def buyer_account_id(token: str) -> str:
    """The buyer account the login belongs to (a claim in the token; read, never verified)."""
    parts = (token or '').split('.')
    if len(parts) < 2:
        return ''
    try:
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + '=' * (-len(parts[1]) % 4)).decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return ''
    return _text(claims.get(ACCOUNT_CLAIM)) if isinstance(claims, dict) else ''


ACCOUNT_CLAIM = 'accountId'


def fetch_orders(token: str) -> list[dict[str, Any]]:
    """
    One GET of B-Stock's orders list with the handed-over login. Direct, one attempt, no retry.

    A 401 forgets that login (the owner sends a fresh one); a 403 or 429 starts the shared
    back-off, so no B-Stock call goes out for a while.
    """
    account = buyer_account_id(token)
    if not account:
        raise OrdersError('That B-Stock login does not name your buyer account. Send it again.', code='no_login', status=409)
    headers = scraper._headers_for_request('GET', False)
    headers['Authorization'] = f'Bearer {token}'
    params = {
        'limit': ORDERS_LIMIT,
        'offset': 0,
        'sortBy': 'createdAt',
        'sortOrder': 'desc',
        'buyerAccountId': account,
    }
    started = time.monotonic()
    try:
        resp = requests.get(ORDERS_URL, params=params, headers=headers, timeout=30, proxies={})
    except requests.RequestException as exc:
        _record('orders', 'ERR', started)
        raise OrdersError(f'B-Stock did not answer. {NOTHING_MADE}', code='bstock_down', status=502) from exc
    _record('orders', resp.status_code, started)
    if resp.status_code == 401:
        clear_token(token)
        raise OrdersError(NO_LOGIN, code='no_login', status=409)
    if resp.status_code in (403, 429):
        raise OrdersError(f'B-Stock refused the call; Dash pauses B-Stock calls for a while. {NOTHING_MADE}', code='bstock_refused', status=502)
    if resp.status_code >= 400:
        raise OrdersError(f'B-Stock did not return your orders (HTTP {resp.status_code}). {NOTHING_MADE}', code='bstock_http', status=502)
    try:
        data = resp.json()
    except ValueError as exc:
        raise OrdersError(f'B-Stock did not return your orders. {NOTHING_MADE}', code='bstock_shape', status=502) from exc
    orders = data.get('orders') if isinstance(data, dict) else None
    if not isinstance(orders, list):
        raise OrdersError(f'B-Stock did not return your orders. {NOTHING_MADE}', code='bstock_shape', status=502)
    return [o for o in orders if isinstance(o, dict)]


# ── Preview ──────────────────────────────────────────────────────────────────

def max_per_load() -> int:
    from apps.buying.services.buying_settings import get_manifest_pull_max_per_run

    return get_manifest_pull_max_per_run()


def _live_token() -> str:
    token = current_token()
    if not token:
        raise OrdersError(NO_LOGIN, code='no_login', status=409)
    why = paused_reason()
    if why:
        raise OrdersError(why, code='paused', status=409)
    return token


def _known_numbers(numbers: list[str]) -> set[str]:
    """The order numbers (lower case) that are already POs, whatever case they were typed in."""
    if not numbers:
        return set()
    return set(
        PurchaseOrder.objects.annotate(lo=Lower('order_number'))
        .filter(lo__in={n.lower() for n in numbers})
        .values_list('lo', flat=True)
    )


def _listing_id(raw: dict[str, Any]) -> str:
    listing = raw.get('listing') if isinstance(raw.get('listing'), dict) else {}
    return _text(listing.get('_id') or listing.get('listingId') or raw.get('listingId'))


def buyer_records(pairs: list[tuple[dict[str, Any], BStockOrder]]) -> list[tuple[dict[str, Any], BStockOrder]]:
    """
    One record per order number. B-Stock lists the same order once for each party (carrier,
    seller, B-Stock's own cut and the buyer); the buyer pays all of it, so the buyer's record
    is the one with the largest total. The others are never shown or stored.
    """
    best: dict[str, tuple[dict[str, Any], BStockOrder]] = {}
    order: list[str] = []
    for raw, o in pairs:
        key = o.order_number.lower()
        if key not in best:
            order.append(key)
            best[key] = (raw, o)
        elif Decimal(o.total) > Decimal(best[key][1].total):
            best[key] = (raw, o)
    return [best[k] for k in order]


def fill_lot_from_listing(raw: dict[str, Any], o: BStockOrder) -> BStockOrder:
    """Lot title, retail, pallets and condition from the listing Dash already keeps, when the order lacks them."""
    from django.db.models import Q

    from apps.buying.models import Auction

    lot_id, listing_id = o.lot_id, _listing_id(raw)
    q = Q()
    if lot_id:
        q |= Q(lot_id=lot_id)
    if listing_id:
        q |= Q(external_id=listing_id)
    if not q:
        return o
    a = Auction.objects.filter(q).order_by('-pk').first()
    if a is None:
        return o
    if not o.title:
        o.title = a.title or ''
    if not o.lot_id:
        o.lot_id = a.lot_id or ''
    if not o.retail and a.total_retail_value:
        o.retail = str(Decimal(a.total_retail_value).quantize(CENT))
    if not o.pallets:
        o.pallets = a.pallet_count or pallets_from_text(o.title)
    if o.condition == 'mixed' and a.condition_summary:
        o.condition = PO_CONDITION.get(condition_group(a.condition_summary), 'mixed')
    return o


def fetch_order_details(token: str, order_id: str) -> dict[str, Any] | None:
    """
    One GET of a single order (listing and lot included). One attempt, no retry; None when it
    did not work, so the row still shows with its money. A 401 forgets the login.
    """
    headers = scraper._headers_for_request('GET', False)
    headers['Authorization'] = f'Bearer {token}'
    started = time.monotonic()
    try:
        resp = requests.get(ORDER_DETAILS_URL.format(order_id=order_id), headers=headers, timeout=DETAILS_TIMEOUT, proxies={})
    except requests.RequestException:
        _record('order_detail', 'ERR', started)
        return None
    _record('order_detail', resp.status_code, started)
    if resp.status_code == 401:
        clear_token(token)
        return None
    if resp.status_code >= 400:
        return None
    try:
        data = resp.json()
    except ValueError:
        return None
    if isinstance(data, dict) and isinstance(data.get('order'), dict):
        data = data['order']
    return data if isinstance(data, dict) else None


def merge_details(o: BStockOrder, details: dict[str, Any]) -> BStockOrder:
    """Lot facts from the order's own details fill what the list left blank; money stays from the list."""
    d = parse_order({**details, 'isCanceled': False, 'formattedPrettyId': o.order_number})
    if d is None:
        return o
    for field in ('title', 'lot_id', 'lot_label', 'retail', 'pallets'):
        if not getattr(o, field) and getattr(d, field):
            setattr(o, field, getattr(d, field))
    if o.condition == 'mixed' and d.condition != 'mixed':
        o.condition = d.condition
    return o


def _lacks_lot(o: BStockOrder) -> bool:
    return not (o.title and o.lot_id and o.retail)


def preview() -> dict[str, Any]:
    """
    The owner's B-Stock orders that are not POs yet, newest first. One list call, then one
    details call for each new order shown whose lot facts the list left out (capped).
    """
    token = _live_token()
    raw_orders = fetch_orders(token)
    pairs = [(r, o) for r, o in ((r, parse_order(r)) for r in raw_orders) if o is not None]
    pairs = buyer_records(pairs)
    if pairs:
        # Field names only (never values), so a missing lot detail can be traced in the log.
        raw0 = pairs[0][0]
        listing0 = raw0.get('listing') if isinstance(raw0.get('listing'), dict) else {}
        logger.info('B-Stock orders #269: order fields %s; listing fields %s', sorted(raw0.keys()), sorted(listing0.keys()))
    known = _known_numbers([o.order_number for _, o in pairs])
    today = timezone.localdate()
    fresh = []
    for r, o in pairs:
        if o.order_number.lower() in known:
            continue
        if o.ordered_date and (today - date.fromisoformat(o.ordered_date)).days > RECENT_DAYS:
            continue
        fresh.append((r, o))
    cap = max_per_load()
    shown = []
    details_ok = True
    budget_ends = time.monotonic() + DETAILS_BUDGET_SECONDS
    for r, o in fresh[:cap]:
        order_id = _text(r.get('_id'))
        if details_ok and time.monotonic() >= budget_ends:
            details_ok = False  # time is up: the rest show with their money only
        if details_ok and PLAIN_ID.match(order_id) and _lacks_lot(o):
            details = fetch_order_details(token, order_id)
            if details is not None:
                o = merge_details(o, details)
            else:
                details_ok = False  # one failed details call ends them for this load: no retry, no spray
        shown.append(fill_lot_from_listing(r, o))
    return {
        'orders': [o.as_dict() for o in shown],
        'already_pos': len(known),
        'more': max(len(fresh) - cap, 0),
    }


# ── Create ───────────────────────────────────────────────────────────────────

def _dec(value: Any, field: str) -> Decimal:
    d = _money(value)
    if d is None or d < 0:
        raise OrdersError(f'{field} is missing.', code='bad_order')
    return d


def _date_or_today(value: Any) -> date:
    d = parse_date(str(value or '')[:10]) if value else None
    return d or timezone.localdate()


def manifest_csv_from_items(items: list[dict[str, Any]], lot_label: str) -> tuple[bytes, int, Decimal]:
    """
    The manifest in B-Stock's Download CSV columns (the file Costco POs already carry), from the
    order-process API lines. Returns (file, units, retail).
    """
    headers = [
        'Lot ID', 'Item Description', 'Qty', 'Unit Retail', 'Ext. Retail', 'Item #', 'UPC',
        'Vendor', 'Brand', 'Category', 'Seller Category', 'Condition', 'Notes/Comments', 'Pallet ID',
    ]
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(headers)
    units = 0
    retail = Decimal('0')
    for raw in items:
        n = normalize_manifest_row(raw, whole_numbers_are_cents=True)
        qty = n.get('quantity') if isinstance(n.get('quantity'), int) and n.get('quantity') > 0 else 1
        unit = n.get('retail_value')
        ext = (unit * qty).quantize(CENT) if unit is not None else None
        units += qty
        retail += ext or Decimal('0')
        item_no = _text(_pick(raw, 'uniqueIds.itemNumber', 'attributes.ids.itemNumber', 'itemNumber')) or n.get('sku') or ''
        vendor = _text(_pick(raw, 'attributes.vendor', 'attributes.vendorName', 'vendor', 'vendorName'))
        seller_cat = _text(_pick(raw, 'customAttributes.subCategory', 'subCategory'))
        writer.writerow([
            lot_label,
            n.get('title') or '',
            qty,
            '' if unit is None else f'{unit:.2f}',
            '' if ext is None else f'{ext:.2f}',
            item_no,
            n.get('upc') or '',
            vendor,
            n.get('brand') or '',
            n.get('category') or '',
            seller_cat,
            n.get('condition') or '',
            n.get('notes') or '',
            _text(_pick(raw, 'palletId', 'attributes.palletId')),
        ])
    return out.getvalue().encode('utf-8'), units, retail.quantize(CENT)


def _attach_manifest(po: PurchaseOrder, order: dict[str, Any], token: str, user) -> str:
    """Download the lot's manifest (1 B-Stock call a page) and attach it. '' when it is on the PO."""
    lot_id = str(order.get('lot_id') or '').strip()
    if not lot_id:
        return 'B-Stock gave no lot id for this order; upload its manifest by hand.'
    why = paused_reason()
    if why:
        return f'{why} Manifest not loaded; upload it by hand or load again later.'
    started = time.monotonic()
    try:
        fetched = scraper.fetch_manifest_items(lot_id, bearer=token, page_delay_seconds=0.5)
    except scraper.BStockAuthError:
        _record('order_manifest', 401, started)
        clear_token(token)
        return 'B-Stock refused the login. Send a fresh login, then load the manifest on the order.'
    except Exception as exc:  # noqa: BLE001 - the PO stays; say why the file is missing
        _record('order_manifest', getattr(exc, 'status_code', 'ERR'), started)
        logger.warning('Load B-Stock orders: manifest for %s failed: %s', po.order_number, exc)
        return f'Manifest not loaded ({exc}); upload it by hand.'
    _record('order_manifest', 200, started, rows=len(fetched.items))
    if not fetched.complete or not fetched.items:
        return 'B-Stock sent an incomplete manifest; upload it by hand.'
    label = str(order.get('lot_label') or '') or po.order_number
    raw_csv, units, retail = manifest_csv_from_items(fetched.items, label)
    try:
        upload_manifest_from_bytes(po, filename=f'bstock-{label}.csv', raw=raw_csv, uploaded_by=user)
    except Exception as exc:  # noqa: BLE001 - storage trouble: keep the PO
        logger.exception('Load B-Stock orders: manifest save failed for %s', po.order_number)
        return f'Manifest did not save ({exc}); upload it by hand.'
    updates = ['item_count']
    po.item_count = units
    if retail > 0:
        po.retail_value = retail
        updates.append('retail_value')
    po.save(update_fields=updates)
    return ''


def create_po(order: dict[str, Any], *, user) -> dict[str, Any]:
    """
    One previewed order becomes a PO (status ordered) with its manifest. Skips an order whose
    number is already a PO, so a double click or a second load is harmless.
    """
    number = str(order.get('order_number') or '').strip()
    if not number:
        raise OrdersError('Order number is missing.', code='bad_order')
    existing = PurchaseOrder.objects.filter(order_number__iexact=number).first()
    if existing:
        return {'order_number': number, 'po_id': existing.pk, 'skipped': True, 'manifest_note': ''}
    token = _live_token()
    po, made = make_po(order, user=user)
    if not made:
        return {'order_number': number, 'po_id': po.pk if po else None, 'skipped': True, 'manifest_note': ''}
    note = _attach_manifest(po, order, token, user)
    return {'order_number': number, 'po_id': po.pk, 'skipped': False, 'manifest_note': note}


def make_po(order: dict[str, Any], *, user, note: str = '') -> tuple[PurchaseOrder | None, bool]:
    """
    The PO row (status ordered) for one previewed order: (po, made). No B-Stock call and no
    manifest here. ``made`` is False when its number is already a PO (that PO is returned).
    Shared by Load B-Stock orders (#269) and Grok intake (#321).
    """
    number = str(order.get('order_number') or '').strip()
    if not number:
        raise OrdersError('Order number is missing.', code='bad_order')
    existing = PurchaseOrder.objects.filter(order_number__iexact=number).first()
    if existing:
        return existing, False
    bid = _dec(order.get('bid'), 'Purchase')
    fees = _dec(order.get('fees') or 0, 'Fees')
    shipping = _dec(order.get('shipping') or 0, 'Shipping')
    total = (bid + fees + shipping).quantize(CENT)
    seller = str(order.get('seller') or '').strip()
    code = str(order.get('vendor_code') or '').strip()
    vendor = Vendor.objects.filter(code=code).first() if code else None
    vendor = vendor or vendor_named(seller or str(order.get('vendor_name') or ''))
    ordered = _date_or_today(order.get('ordered_date'))
    paid = _date_or_today(order.get('paid_date') or order.get('ordered_date'))
    title = str(order.get('title') or '').strip()
    retail = _money(order.get('retail'))
    condition = str(order.get('condition') or '')
    pallets = order.get('pallets')
    try:
        pallets = int(pallets) if pallets not in (None, '') else None
    except (TypeError, ValueError):
        pallets = None
    try:
        with transaction.atomic():
            po = PurchaseOrder.objects.create(
                created_by=user,
                est_shrink=get_default_po_est_shrink(),
                vendor=vendor,
                order_number=number,
                status='ordered',
                ordered_date=ordered,
                paid_date=paid,
                purchase_cost=bid,
                fees=fees,
                shipping_cost=shipping,
                total_cost=total,
                retail_value=retail,
                condition=condition if condition in dict(PurchaseOrder.CONDITION_CHOICES) else 'mixed',
                description=title[:500],
                pallet_count=pallets,
                notes=note or f'Loaded from B-Stock order {number}.',
            )
    except IntegrityError:
        return PurchaseOrder.objects.filter(order_number__iexact=number).first(), False
    return po, True
