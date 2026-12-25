"""
Grok intake (Dash #321): Grok Bot reads the owner's B-Stock account and sends what it finds.

Dash makes no B-Stock call here. Every file is untrusted input:

- it is saved whole (``IntakeUpload``) before anything is read from it;
- every field is checked for type and length, and a record that fails is refused with the reason;
- a file changes only the intake's own rows (``IntakeOrder`` = B-Stock's side of an order). A
  purchase order is made on the owner's click or, since his 2026-12-24 order, by the daily buying
  round (``daily_buying``); it is changed only on his click (``create_po``, ``apply_to_po``);
- loading is idempotent: the same file again changes nothing, and orders are keyed on B-Stock's
  own order number.

Feed (a) Wins: orders (JSON) and one manifest per order (B-Stock's Download CSV, unchanged).
The preview follows Load B-Stock orders (#269): not already a PO, not cancelled, not older than
60 days; older ones sit in their own list (the one-time backfill needs no flag from Grok).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.db.models import Exists, F, OuterRef
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from apps.buying.models import Auction, IntakeOrder, IntakeUpload
from apps.buying.services import bstock_orders
from apps.buying.services.condition import condition_group
from apps.buying.services.shipping_formula import pallets_from_text
from apps.buying.services.won_to_po import PO_CONDITION, link_order
from apps.inventory.models import PurchaseOrder, Vendor

logger = logging.getLogger(__name__)

CENT = Decimal('0.01')

MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_ORDERS_PER_FILE = 500
MAX_MANIFEST_BYTES = 5 * 1024 * 1024
MAX_MANIFEST_LINES = 10_000
MAX_ERRORS_KEPT = 200
MAX_MONEY = Decimal('9999999.99')
MAX_COUNT = 1_000_000

# B-Stock's order number: the seller's code, then 3 and 4 characters (C5TC0-OEN-0QGE).
ORDER_NUMBER = re.compile(r'^[A-Z0-9]{5}-[A-Z0-9]{3}-[A-Z0-9]{4}$')
PLAIN_ID = re.compile(r'^[A-Za-z0-9_-]{1,64}$')
CONTROL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')

RECENT_DAYS = bstock_orders.RECENT_DAYS


class IntakeError(Exception):
    """A whole file (or a click) refused; the message is shown as is."""

    def __init__(self, message: str, *, code: str = 'bad_file', status: int = 400):
        super().__init__(message)
        self.code = code
        self.status = status


class FieldError(Exception):
    """One record refused; the message names the field and why."""


# ── Field cleaning ───────────────────────────────────────────────────────────

def _key(name: Any) -> str:
    return re.sub(r'[^a-z0-9]', '', str(name).lower())


# The fixed shape (left) and the other names a record may use for the same thing (right, as
# written by B-Stock or by Grok's first files). Unknown keys are ignored.
ALIASES: dict[str, tuple[str, ...]] = {
    'order_number': ('order_number', 'order_no', 'order', 'formattedPrettyId', 'pretty_id'),
    'order_id': ('order_id', 'id', '_id'),
    'listing_id': ('listing_id', 'listing'),
    'lot_id': ('lot_id', 'lot'),
    'seller': ('seller', 'seller_name', 'marketplace', 'vendor'),
    'title': ('title', 'lot_title', 'listing_title', 'description'),
    'units': ('units', 'unit_count', 'quantity', 'qty'),
    'pallets': ('pallets', 'pallet_count'),
    'retail': ('retail', 'retail_value', 'ext_retail', 'total_retail'),
    'condition': ('condition', 'displayed_condition'),
    'bid': ('bid', 'won_at_amount', 'won_at', 'winning_bid', 'bid_amount', 'purchase', 'purchase_price'),
    'fee': ('fee', 'bstock_fee', 'fees', 'buyer_fee', 'buyers_premium', 'buyer_premium'),
    'shipping': ('shipping', 'shipping_cost', 'freight'),
    'total': ('total', 'total_amount', 'order_total'),
    'ordered_date': ('ordered_date', 'placed_date', 'order_date', 'created_at', 'date', 'won_date'),
    'paid': ('paid', 'is_paid'),
    'payment_status': ('payment_status',),
    'payment_date': ('payment_date', 'paid_date', 'paid_at'),
    'payment_due': ('payment_due', 'payment_due_date', 'due_date'),
    'shipment_status': ('shipment_status', 'shipping_status', 'delivery_status'),
    'carrier': ('carrier', 'carrier_name'),
    'tracking': ('tracking', 'tracking_number', 'pro_number'),
    'shipped_date': ('shipped_date', 'ship_date', 'shipped_at', 'pickup_date'),
    'delivery_date': ('delivery_date', 'delivered_date', 'estimated_delivery', 'expected_delivery', 'eta'),
    'cancelled': ('cancelled', 'canceled', 'is_canceled', 'is_cancelled'),
}
_ALIAS_KEYS = {field: tuple(_key(n) for n in names) for field, names in ALIASES.items()}
_KNOWN_KEYS = {k for keys in _ALIAS_KEYS.values() for k in keys}
MAX_IGNORED_NAMES = 30


def alias_keys(aliases: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    return {field: tuple(_key(n) for n in names) for field, names in aliases.items()}


def unknown_fields(record: dict[str, Any], known: set[str] | None = None) -> set[str]:
    """Names (never values) of a record's keys that are not in the shape. They are not read or kept."""
    known = _KNOWN_KEYS if known is None else known
    return {
        CONTROL.sub('', str(name))[:40] for name in record
        if _key(name) not in known
    }


def ignored_note(names: set[str]) -> dict[str, str]:
    """One reason line naming the fields a file carried that are not in the shape."""
    listed = sorted(names)
    more = f' and {len(listed) - MAX_IGNORED_NAMES} more' if len(listed) > MAX_IGNORED_NAMES else ''
    return {
        'record': '', 'reason': f"Not in the shape, ignored: {', '.join(listed[:MAX_IGNORED_NAMES])}{more}. Leave them out.",
    }


def _raw_fields(record: dict[str, Any], aliases: dict[str, tuple[str, ...]] | None = None) -> dict[str, Any]:
    """The record's values under the fixed names; the first alias that carries a value wins."""
    by_key = {}
    for name, value in record.items():
        by_key.setdefault(_key(name), value)
    out = {}
    for field, keys in (_ALIAS_KEYS if aliases is None else aliases).items():
        for k in keys:
            value = by_key.get(k)
            if value is not None and value != '':
                out[field] = value
                break
    return out


def _text(value: Any, field: str, max_len: int, *, cut: bool = False) -> str:
    if isinstance(value, (dict, list)):
        raise FieldError(f'{field}: text expected.')
    s = CONTROL.sub('', str(value)).strip()
    s = re.sub(r'\s+', ' ', s)
    if len(s) > max_len:
        if not cut:
            raise FieldError(f'{field}: longer than {max_len} characters.')
        s = s[:max_len]
    return s


def _plain_id(value: Any, field: str) -> str:
    s = _text(value, field, 64)
    if not PLAIN_ID.match(s):
        raise FieldError(f'{field}: letters, digits, - and _ only.')
    return s


def clean_order_number(value: Any) -> str:
    s = CONTROL.sub('', str(value if value is not None else '')).strip().upper()
    if not ORDER_NUMBER.match(s):
        raise FieldError("order_number: not a B-Stock order number (like C5TC0-OEN-0QGE).")
    return s


def _money(value: Any, field: str) -> Decimal:
    if isinstance(value, bool) or isinstance(value, (dict, list)):
        raise FieldError(f'{field}: a dollar amount expected.')
    s = str(value).replace('$', '').replace(',', '').strip()
    try:
        d = Decimal(s)
    except (InvalidOperation, ValueError) as exc:
        raise FieldError(f'{field}: a dollar amount expected.') from exc
    if not d.is_finite() or d < 0 or d > MAX_MONEY:
        raise FieldError(f'{field}: out of range.')
    return d.quantize(CENT)


def _count(value: Any, field: str) -> int:
    if isinstance(value, bool) or isinstance(value, (dict, list)):
        raise FieldError(f'{field}: a whole number expected.')
    s = str(value).replace(',', '').strip()
    try:
        d = Decimal(s)
    except (InvalidOperation, ValueError) as exc:
        raise FieldError(f'{field}: a whole number expected.') from exc
    if not d.is_finite() or d != d.to_integral_value() or d < 0 or d > MAX_COUNT:
        raise FieldError(f'{field}: a whole number expected.')
    return int(d)


DATE_FORMATS = ('%m/%d/%Y', '%m/%d/%y', '%b %d, %Y', '%B %d, %Y', '%b %d %Y', '%B %d %Y')
# B-Stock's pages write "Wed, Dec 9, 2026 2:01 PM CST": the day is the part that is kept.
WORDED_DAY = re.compile(r'\b([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})\b')
SLASHED_DAY = re.compile(r'^\d{1,2}/\d{1,2}/\d{2,4}')


def _date(value: Any, field: str) -> date:
    if isinstance(value, (bool, dict, list, int, float)):
        raise FieldError(f'{field}: a date expected (YYYY-MM-DD).')
    s = CONTROL.sub('', str(value)).strip()
    found: date | None = None
    try:
        dt = parse_datetime(s)
    except ValueError:
        dt = None
    if dt is not None:
        found = (timezone.localtime(dt) if timezone.is_aware(dt) else dt).date()
    if found is None:
        try:
            found = parse_date(s[:10]) if re.match(r'^\d{4}-\d{2}-\d{2}', s) else None
        except ValueError:
            found = None
    if found is None:
        worded, slashed = WORDED_DAY.search(s), SLASHED_DAY.match(s)
        if worded:
            s = f'{worded.group(1)} {worded.group(2)}, {worded.group(3)}'
        elif slashed:
            s = slashed.group(0)
        for fmt in DATE_FORMATS:
            try:
                found = datetime.strptime(s, fmt).date()
                break
            except ValueError:
                continue
    if found is None:
        raise FieldError(f'{field}: a date expected (YYYY-MM-DD).')
    today = timezone.localdate()
    if found.year < 2015 or found.year > today.year + 2:
        raise FieldError(f'{field}: the year is out of range.')
    return found


TRUE_WORDS = {'true', 'yes', 'y', '1', 'paid', 'cancelled', 'canceled'}
FALSE_WORDS = {'false', 'no', 'n', '0', 'unpaid', 'pending', 'due', 'active', 'open'}


def _bool(value: Any, field: str) -> bool:
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in TRUE_WORDS:
        return True
    if s in FALSE_WORDS:
        return False
    raise FieldError(f'{field}: true or false expected.')


CONDITION_PART = re.compile(
    r'^(?:brand\s+)?new$|^like\s+new$|^used\s*-?\s*(?:good|fair)$|^salvage$|^scratch\s*(?:and|&)\s*dent$|^damaged$|^open\s+box$',
    re.IGNORECASE,
)


def condition_from(text: str) -> str:
    """A PO condition from a condition phrase or a lot title's own condition part; mixed when none."""
    for part in str(text or '').replace('_', ' ').split(','):
        if CONDITION_PART.match(part.strip()):
            return PO_CONDITION.get(condition_group(part), 'mixed')
    return 'mixed'


TEXT_FIELDS = {'seller': 120, 'shipment_status': 60, 'carrier': 120, 'tracking': 120}
ID_FIELDS = ('order_id', 'listing_id', 'lot_id')
MONEY_FIELDS = ('retail', 'bid', 'fee', 'shipping', 'total')
COUNT_FIELDS = ('units', 'pallets')
DATE_FIELDS = ('ordered_date', 'payment_date', 'payment_due', 'shipped_date', 'delivery_date')
ORDER_FIELDS = (
    'order_id', 'listing_id', 'lot_id', 'seller', 'title', 'units', 'pallets', 'retail', 'bid', 'fee',
    'shipping', 'total', 'ordered_date', 'paid', 'payment_date', 'payment_due', 'shipment_status',
    'carrier', 'tracking', 'condition', 'shipped_date', 'delivery_date', 'cancelled',
)


def clean_order(record: Any) -> dict[str, Any]:
    """
    One order record, checked. Returns only the fields the record carries (a field left out keeps
    what Dash holds). Raises ``FieldError`` naming the first bad field.
    """
    if not isinstance(record, dict):
        raise FieldError('An order must be an object.')
    raw = _raw_fields(record)
    number = raw.get('order_number')
    if number is None:
        # B-Stock's page labels the order number "Order ID" in places.
        number = raw.pop('order_id', None)
    elif 'order_id' in raw and ORDER_NUMBER.match(str(raw['order_id']).strip().upper()):
        raw.pop('order_id')
    out: dict[str, Any] = {'order_number': clean_order_number(number)}
    for field in ID_FIELDS:
        if field in raw:
            out[field] = _plain_id(raw[field], field)
    for field, max_len in TEXT_FIELDS.items():
        if field in raw:
            out[field] = _text(raw[field], field, max_len)
    if 'title' in raw:
        out['title'] = _text(raw['title'], 'title', 500, cut=True)
    for field in MONEY_FIELDS:
        if field in raw:
            out[field] = _money(raw[field], field)
    for field in COUNT_FIELDS:
        if field in raw:
            out[field] = _count(raw[field], field)
    for field in DATE_FIELDS:
        if field in raw:
            out[field] = _date(raw[field], field)
    if 'paid' in raw:
        out['paid'] = _bool(raw['paid'], 'paid')
    elif 'payment_status' in raw:
        out['paid'] = _text(raw['payment_status'], 'payment_status', 40).lower() in ('paid', 'complete', 'completed', 'succeeded')
    if 'cancelled' in raw:
        out['cancelled'] = _bool(raw['cancelled'], 'cancelled')
    if 'condition' in raw:
        out['condition'] = _text(raw['condition'], 'condition', 60)
    return out


# ── Storing a file ───────────────────────────────────────────────────────────

def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _finish(upload: IntakeUpload, status: str, counts: dict[str, Any], errors: list[dict[str, str]]) -> IntakeUpload:
    upload.status = status
    upload.counts = counts
    upload.errors = errors[:MAX_ERRORS_KEPT]
    upload.finished_at = timezone.now()
    upload.save(update_fields=['status', 'counts', 'errors', 'finished_at'])
    return upload


def _reject(upload: IntakeUpload, reason: str, *, code: str = 'bad_file', status: int = 400) -> None:
    _finish(upload, IntakeUpload.STATUS_REJECTED, {'records': 0}, [{'record': '', 'reason': reason}])
    raise IntakeError(reason, code=code, status=status)


def receive(*, kind: str, raw: bytes, user, via: str, filename: str = '', subject: str = '', max_bytes: int) -> tuple[IntakeUpload, str | None]:
    """
    Log one file as received, before it is read. Returns (upload, text); text is None when the
    file is a repeat of one already loaded (the upload is then finished as a duplicate).
    Raises ``IntakeError`` (after logging) for a file too big or not text.
    """
    size = len(raw)
    upload = IntakeUpload.objects.create(
        kind=kind,
        sent_by=user if getattr(user, 'pk', None) else None,
        via=via,
        subject=subject[:100],
        filename=_text(filename or '', 'filename', 255, cut=True),
        size=size,
        sha256=_sha(raw) if size <= max_bytes else '',
    )
    if size == 0:
        _reject(upload, 'The file is empty.')
    if size > max_bytes:
        _reject(upload, f'The file is too big ({size:,} bytes; the limit is {max_bytes:,}).', code='too_big', status=413)
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        _reject(upload, 'The file is not UTF-8 text.')
    if '\x00' in text:
        _reject(upload, 'The file is not text.')
    earlier = (
        IntakeUpload.objects.filter(
            kind=kind, sha256=upload.sha256, subject=upload.subject,
            status__in=(IntakeUpload.STATUS_LOADED, IntakeUpload.STATUS_PARTLY),
        )
        .exclude(pk=upload.pk)
        .order_by('pk')
        .first()
    )
    if earlier is not None:
        upload.duplicate_of = earlier
        upload.save(update_fields=['duplicate_of'])
        _finish(upload, IntakeUpload.STATUS_DUPLICATE, {'records': 0, 'same_file_as': earlier.pk}, [])
        return upload, None
    upload.raw = text
    upload.save(update_fields=['raw'])
    return upload, text


# ── Orders (JSON) ────────────────────────────────────────────────────────────

def _known_po_numbers(numbers: list[str]) -> dict[str, PurchaseOrder]:
    """order number (upper case) -> its PO, whatever case the PO's number was typed in."""
    if not numbers:
        return {}
    rows = _with_rows(PurchaseOrder.objects.annotate(lo=Lower('order_number')).filter(lo__in={n.lower() for n in numbers}))
    return {po.order_number.upper(): po for po in rows}


def _with_rows(qs):
    """POs marked with whether manifest lines are stored for them (older POs have lines and no file)."""
    from apps.inventory.models import ManifestRow

    return qs.annotate(has_manifest_rows=Exists(ManifestRow.objects.filter(purchase_order_id=OuterRef('pk'))))


def _po_has_manifest(po: PurchaseOrder) -> bool:
    """A manifest file, a counted upload, or stored manifest lines: Dash has this order's manifest."""
    if po.manifest_id or po.manifest_row_count:
        return True
    has_rows = getattr(po, 'has_manifest_rows', None)
    if has_rows is None:
        has_rows = po.manifest_rows.exists()
    return bool(has_rows)


def manifest_state(order: IntakeOrder | None, po: PurchaseOrder | None) -> str:
    """on_po (Dash has it), held (sent, waiting for the PO) or wanted."""
    if po is not None and _po_has_manifest(po):
        return 'on_po'
    if order is not None and order.manifest_upload_id:
        return 'held'
    return 'wanted'


def load_orders(*, raw: bytes, user, via: str, filename: str = '') -> dict[str, Any]:
    """One orders file: logged, checked, then B-Stock's side of each order is stored or refreshed."""
    upload, text = receive(
        kind=IntakeUpload.KIND_ORDERS, raw=raw, user=user, via=via, filename=filename, max_bytes=MAX_JSON_BYTES,
    )
    if text is None:
        return _upload_out(upload, results=[], detail='This exact file was loaded before. Nothing changed.')
    try:
        doc = json.loads(text)
    except (ValueError, RecursionError):
        _reject(upload, 'The file is not valid JSON.')
    records = doc.get('orders') if isinstance(doc, dict) else doc
    if not isinstance(records, list):
        _reject(upload, 'Send {"orders": [...]}: a list of orders.')
    if len(records) > MAX_ORDERS_PER_FILE:
        _reject(upload, f'Too many orders in one file ({len(records)}; the limit is {MAX_ORDERS_PER_FILE}).', code='too_many')

    errors: list[dict[str, str]] = []
    cleaned: dict[str, dict[str, Any]] = {}
    ignored: set[str] = set()
    for i, record in enumerate(records, start=1):
        label = f'#{i}'
        try:
            if isinstance(record, dict):
                ignored |= unknown_fields(record)
                guess = _raw_fields(record).get('order_number')
                if guess is not None:
                    label = _text(guess, 'order_number', 40, cut=True) or label
            row = clean_order(record)
        except FieldError as exc:
            errors.append({'record': label, 'reason': str(exc)})
            continue
        number = row['order_number']
        seen = cleaned.get(number)
        # B-Stock lists one order once per party; the buyer's record has the largest total (#269).
        if seen is None or (row.get('total') or Decimal('0')) > (seen.get('total') or Decimal('0')):
            cleaned[number] = row

    counts = {'records': len(records), 'new': 0, 'changed': 0, 'same': 0, 'rejected': len(errors)}
    results: list[dict[str, Any]] = []
    now = timezone.now()
    pos = _known_po_numbers(list(cleaned))
    with transaction.atomic():
        existing = {o.order_number: o for o in IntakeOrder.objects.select_for_update().filter(order_number__in=list(cleaned))}
        for number, row in cleaned.items():
            order = existing.get(number)
            if order is None:
                order = IntakeOrder(order_number=number, first_upload=upload)
                result = 'new'
            else:
                result = 'same'
            changed = [f for f in ORDER_FIELDS if f in row and getattr(order, f) != row[f]]
            for f in changed:
                setattr(order, f, row[f])
            if result == 'same' and changed:
                result = 'changed'
            if result != 'same':
                order.changed_at = now
                order.last_upload = upload
            order.seen_at = now
            po = pos.get(number)
            if po is not None and order.purchase_order_id is None:
                order.purchase_order = po
            order.save()
            counts[result] += 1
            results.append({
                'order_number': number,
                'result': result,
                'in_dash': po is not None,
                'manifest': manifest_state(order, po),
            })
    status = IntakeUpload.STATUS_LOADED
    if errors:
        status = IntakeUpload.STATUS_PARTLY if results else IntakeUpload.STATUS_REJECTED
    if ignored:
        # Said by name only, so Grok can stop sending them. Nothing of theirs is read into an order.
        counts['ignored_fields'] = len(ignored)
        errors = [*errors, ignored_note(ignored)]
    _finish(upload, status, counts, errors)
    return _upload_out(upload, results=results)


# ── Order manifests (B-Stock's Download CSV, unchanged) ──────────────────────

def parse_manifest(text: str) -> tuple[list[str], list[list[str]]]:
    """Header and data rows of a manifest file; raises ``IntakeError`` when it is not one."""
    head = text[:2048].lstrip().lower()
    if head.startswith('<') or '<html' in head:
        raise IntakeError("That is a web page, not B-Stock's Download CSV.")
    first = text.split('\n', 1)[0]
    delimiter = '\t' if first.count('\t') > first.count(',') else ','
    try:
        reader = csv.reader(io.StringIO(text), delimiter=delimiter)
        header = next(reader, [])
        rows = []
        for row in reader:
            if any(cell.strip() for cell in row):
                rows.append(row)
                if len(rows) > MAX_MANIFEST_LINES:
                    raise IntakeError(f'The manifest has more than {MAX_MANIFEST_LINES:,} lines.', code='too_many')
    except csv.Error as exc:
        raise IntakeError(f'The file does not read as a CSV ({exc}).') from exc
    header = [h.strip() for h in header]
    if len([h for h in header if h]) < 2:
        raise IntakeError('The file has no header row of columns.')
    if not rows:
        raise IntakeError('The manifest has no lines.')
    return header, rows


QTY_HEADERS = ('qty', 'quantity', 'units', 'unitqty', 'itemqty', 'shippedqty')
EXT_RETAIL_HEADERS = ('extretail', 'extendedretail', 'totalretail', 'extretailprice', 'totalmsrp', 'extmsrp')
UNIT_RETAIL_HEADERS = ('unitretail', 'retail', 'retailprice', 'msrp', 'unitmsrp', 'unitprice')


def _number(cell: str) -> Decimal | None:
    s = str(cell or '').replace('$', '').replace(',', '').strip()
    if not s:
        return None
    try:
        d = Decimal(s)
    except (InvalidOperation, ValueError):
        return None
    return d if d.is_finite() and d >= 0 else None


def manifest_totals(header: list[str], rows: list[list[str]]) -> tuple[int | None, Decimal | None]:
    """(units, retail) from a manifest's own quantity and retail columns; None for what it lacks."""
    keys = [_key(h) for h in header]

    def col(names: tuple[str, ...]) -> int | None:
        for name in names:
            if name in keys:
                return keys.index(name)
        return None

    qty_i, ext_i, unit_i = col(QTY_HEADERS), col(EXT_RETAIL_HEADERS), col(UNIT_RETAIL_HEADERS)
    units: int | None = 0 if qty_i is not None else None
    retail: Decimal | None = Decimal('0') if (ext_i is not None or unit_i is not None) else None
    for row in rows:
        qty = _number(row[qty_i]) if qty_i is not None and qty_i < len(row) else None
        if units is not None:
            units += int(qty) if qty is not None else 1
        if retail is not None:
            ext = _number(row[ext_i]) if ext_i is not None and ext_i < len(row) else None
            if ext is None and unit_i is not None and unit_i < len(row):
                unit = _number(row[unit_i])
                ext = unit * (qty if qty is not None else 1) if unit is not None else None
            retail += ext or Decimal('0')
    return units, (retail.quantize(CENT) if retail is not None else None)


def load_order_manifest(*, order_number: str, raw: bytes, user, via: str, filename: str = '') -> dict[str, Any]:
    """
    One order's manifest file: logged, checked and held for the order. Never replaces a manifest
    a PO already has; the held file goes onto a PO only on a click.
    """
    try:
        number = clean_order_number(order_number)
    except FieldError as exc:
        raise IntakeError(str(exc), code='bad_order') from exc
    upload, text = receive(
        kind=IntakeUpload.KIND_ORDER_MANIFEST, raw=raw, user=user, via=via, filename=filename, subject=number,
        max_bytes=MAX_MANIFEST_BYTES,
    )
    if text is None:
        return _upload_out(upload, detail='This exact file was loaded before. Nothing changed.')
    po = _known_po_numbers([number]).get(number)
    order = IntakeOrder.objects.filter(order_number=number).first()
    if po is None and order is None:
        _reject(upload, f'Dash does not know order {number}. Send the order first.', code='unknown_order', status=404)
    try:
        header, rows = parse_manifest(text)
    except IntakeError as exc:
        _reject(upload, str(exc), code=exc.code)
    counts = {'records': 1, 'lines': len(rows), 'columns': len([h for h in header if h])}
    if po is not None and _po_has_manifest(po):
        upload.raw = ''
        upload.save(update_fields=['raw'])
        _finish(upload, IntakeUpload.STATUS_SKIPPED, counts, [])
        return _upload_out(upload, detail=f'Dash already has the manifest for {number}. Nothing changed.')
    with transaction.atomic():
        if order is None:
            order = IntakeOrder(order_number=number, first_upload=upload, purchase_order=po)
        order.manifest_upload = upload
        order.manifest_rows = len(rows)
        order.changed_at = timezone.now()
        order.save()
    _finish(upload, IntakeUpload.STATUS_LOADED, counts, [])
    return _upload_out(upload, detail=f'Manifest held for {number}: {len(rows):,} lines.')


def _upload_out(upload: IntakeUpload, *, results: list[dict[str, Any]] | None = None, detail: str = '') -> dict[str, Any]:
    out: dict[str, Any] = {
        'upload_id': upload.pk,
        'status': upload.status,
        'counts': upload.counts,
        'errors': upload.errors,
    }
    if detail:
        out['detail'] = detail
    if results is not None:
        out['results'] = results
        out['manifests_wanted'] = [r['order_number'] for r in results if r['manifest'] == 'wanted']
    return out


# ── What Dash holds (the read Grok starts every run with) ────────────────────

def _money_out(value: Decimal | None) -> str | None:
    return None if value is None else str(Decimal(value).quantize(CENT))


def _day_out(value: date | None) -> str | None:
    return value.isoformat() if value else None


def bstock_pos() -> list[PurchaseOrder]:
    """Every PO whose number is a B-Stock order number, newest first."""
    rows = _with_rows(PurchaseOrder.objects.select_related('vendor')).order_by('-ordered_date', '-pk')
    return [po for po in rows if ORDER_NUMBER.match((po.order_number or '').strip().upper())]


def lots_wanted(limit: int = 40) -> list[dict[str, Any]]:
    """
    Live lots Dash would like a manifest for: what the Auctions page wants most (his lots, then the
    shortlist), then every live lot of a signed-in seller. `needs` is always ["manifest"]: Dash
    never asks Grok for freight, because no file can give it (a lots file's shipping figure is
    shown only, never the lot's pallet freight).
    """
    from apps.buying.models import ManifestRow, WatchlistEntry
    from apps.buying.services.live_lots import manifests_wanted

    now = timezone.now()
    out: dict[int, dict[str, Any]] = {}

    def row(a: Auction) -> dict[str, Any]:
        return out.setdefault(a.pk, {
            'listing_id': a.external_id or '',
            'lot_id': a.lot_id or '',
            'seller': a.marketplace.name if a.marketplace_id else '',
            'title': a.title or '',
            'url': a.url or '',
            'ends_at': a.end_time.isoformat() if a.end_time else None,
            'needs': [],
        })

    ids = [r['id'] for r in manifests_wanted()[:limit]]
    lots = Auction.objects.select_related('marketplace').in_bulk(ids)
    for pk in ids:
        row(lots[pk])['needs'].append('manifest')
    # A signed-in seller's lots come only from Grok's files and carry no B-Stock lot id, so Dash's
    # own shortlist never holds them: every live one with no manifest lines is wanted, watched first.
    signed_in = (
        Auction.objects.filter(
            marketplace__requires_login=True,
            marketplace__is_active=True,
            status__in=[Auction.STATUS_OPEN, Auction.STATUS_CLOSING],
            end_time__gt=now,
            archived_at__isnull=True,
        )
        .annotate(
            has_rows=Exists(ManifestRow.objects.filter(auction_id=OuterRef('pk'))),
            watched=Exists(WatchlistEntry.objects.filter(auction_id=OuterRef('pk'))),
        )
        .filter(has_rows=False)
        .exclude(watchlist_entry__status=WatchlistEntry.STATUS_PASSED)
        .select_related('marketplace')
        .order_by('-watched', F('priority').desc(nulls_last=True), 'end_time', 'pk')[:limit]
    )
    for a in signed_in:
        needs = row(a)['needs']
        if 'manifest' not in needs:
            needs.append('manifest')
    return list(out.values())


def have() -> dict[str, Any]:
    """
    What Dash holds, so Grok sends only what is missing or stale: every B-Stock order that is a
    PO (with manifest yes/no), the orders Grok sent that are not POs yet, the order numbers
    still short of a manifest, and the live lots short of a manifest or freight.
    """
    pos = bstock_pos()
    held = {o.order_number: o for o in IntakeOrder.objects.all()}
    orders = []
    wanted = []
    for po in pos:
        number = po.order_number.strip().upper()
        state = manifest_state(held.get(number), po)
        if state == 'wanted':
            wanted.append(number)
        orders.append({
            'order_number': number,
            'ordered_date': _day_out(po.ordered_date),
            'seller': po.vendor.name if po.vendor_id else '',
            'bid': _money_out(po.purchase_cost),
            'fee': _money_out(po.fees),
            'shipping': _money_out(po.shipping_cost),
            'total': _money_out(po.total_cost),
            'status': po.status,
            'paid_date': _day_out(po.paid_date),
            'shipped_date': _day_out(po.shipped_date),
            'expected_delivery': _day_out(po.expected_delivery),
            'delivered_date': _day_out(po.delivered_date),
            'manifest': state == 'on_po',
            'manifest_held': state == 'held',
        })
    in_dash = {o['order_number'] for o in orders}
    not_pos = []
    for number, o in held.items():
        if number in in_dash:
            continue
        state = manifest_state(o, None)
        if state == 'wanted' and not o.cancelled:
            wanted.append(number)
        not_pos.append({
            'order_number': number,
            'ordered_date': _day_out(o.ordered_date),
            'total': _money_out(o.total),
            'cancelled': o.cancelled,
            'manifest_held': state == 'held',
        })
    from apps.buying.services.intake_feeds import lots_in_dash

    return {
        'as_of': timezone.now().isoformat(),
        'orders_in_dash': orders,
        'orders_sent_not_in_dash': not_pos,
        'manifests_wanted': wanted,
        'lots_in_dash': lots_in_dash(),
        'lots_wanted': lots_wanted(),
    }


# ── The page: preview, older orders, changes for existing POs ────────────────

OPEN_PO_STATUSES = ('ordered', 'paid', 'shipped')
SHIPPED_WORDS = re.compile(r'\b(?:shipped|in transit|picked up|out for delivery|delivered)\b', re.IGNORECASE)
NOT_SHIPPED_WORDS = re.compile(r'\bnot\b|await|pending|schedul|unshipped', re.IGNORECASE)


def po_changes(order: IntakeOrder, po: PurchaseOrder) -> list[dict[str, Any]]:
    """
    What a click on Update would change on the PO: paid and shipped dates, expected delivery and
    a status that only moves forward (ordered, paid, shipped), and a held manifest when the PO
    has none. Money, delivery and cancelling are never changed from a file.
    """
    changes: list[dict[str, Any]] = []

    def add(field: str, label: str, new: Any) -> None:
        old = getattr(po, field)
        if new is not None and old != new:
            changes.append({
                'field': field, 'label': label,
                'from': old.isoformat() if isinstance(old, date) else (old or ''),
                'to': new.isoformat() if isinstance(new, date) else new,
            })

    if po.status in OPEN_PO_STATUSES:
        status = po.status
        add('paid_date', 'Paid', order.payment_date)
        if order.paid and status == 'ordered':
            status = 'paid'
        add('shipped_date', 'Shipped', order.shipped_date)
        said = order.shipment_status or ''
        shipped = bool(order.shipped_date) or bool(SHIPPED_WORDS.search(said) and not NOT_SHIPPED_WORDS.search(said))
        if shipped and status in ('ordered', 'paid'):
            status = 'shipped'
        add('expected_delivery', 'Expected', order.delivery_date)
        if status != po.status:
            add('status', 'Status', status)
    if order.manifest_upload_id and not _po_has_manifest(po):
        changes.append({'field': 'manifest', 'label': 'Manifest', 'from': '', 'to': f'{order.manifest_rows or 0} lines'})
    return changes


def order_fees(order: IntakeOrder) -> Decimal | None:
    """
    Fees the way a PO keeps them (#269): the total is what left the account, so whatever is not
    bid or freight is a fee. A card convenience fee is in B-Stock's total but not in its fee line.
    """
    if order.total is not None and order.bid is not None:
        return max(order.total - order.bid - (order.shipping or Decimal('0')), Decimal('0'))
    return order.fee


def money_differs(order: IntakeOrder, po: PurchaseOrder) -> list[dict[str, str]]:
    """Money that B-Stock and the PO disagree on. Shown, never applied."""
    out = []
    for label, theirs, ours in (
        ('Bid', order.bid, po.purchase_cost),
        ('Fees', order_fees(order), po.fees),
        ('Shipping', order.shipping, po.shipping_cost),
        ('Total', order.total, po.total_cost),
    ):
        if theirs is None or ours is None:
            continue
        if abs(Decimal(theirs) - Decimal(ours)) >= CENT:
            out.append({'label': label, 'bstock': _money_out(theirs), 'dash': _money_out(ours)})
    return out


def _order_row(order: IntakeOrder, po: PurchaseOrder | None) -> dict[str, Any]:
    code, vendor_name = bstock_orders._vendor_for('', order.order_number)
    row = {
        'order_number': order.order_number,
        'seller': vendor_name if code else (order.seller or vendor_name),
        'vendor_code': code,
        'title': order.title,
        'units': order.units,
        'pallets': order.pallets or pallets_from_text(order.title),
        'retail': _money_out(order.retail),
        'bid': _money_out(order.bid),
        'fee': _money_out(order_fees(order)),
        'shipping': _money_out(order.shipping),
        'total': _money_out(order.total),
        'ordered_date': _day_out(order.ordered_date),
        'paid': order.paid,
        'payment_date': _day_out(order.payment_date),
        'payment_due': _day_out(order.payment_due),
        'shipment_status': order.shipment_status,
        'carrier': order.carrier,
        'shipped_date': _day_out(order.shipped_date),
        'delivery_date': _day_out(order.delivery_date),
        'cancelled': order.cancelled,
        'manifest': manifest_state(order, po),
        'manifest_rows': order.manifest_rows,
        'seen_at': order.seen_at.isoformat() if order.seen_at else None,
        'po_id': po.pk if po else None,
        'po_status': po.status if po else '',
        'changes': po_changes(order, po) if po else [],
        'differs': money_differs(order, po) if po else [],
    }
    return row


def orders_payload() -> dict[str, Any]:
    """
    The page's orders: B-Stock's side (as Grok sent it) against Dash's POs.

    - new: not a PO, not cancelled, ordered in the last 60 days (the #269 preview);
    - older: not a PO, not cancelled, older than that (the backfill list);
    - updates: already a PO, with something a click would change or money that differs;
    - matched: already a PO and nothing to do (a count).
    """
    orders = list(IntakeOrder.objects.all())
    pos = _known_po_numbers([o.order_number for o in orders])
    today = timezone.localdate()
    new, older, updates = [], [], []
    matched = cancelled = 0
    for o in orders:
        po = pos.get(o.order_number)
        if po is None:
            if o.cancelled:
                cancelled += 1
                continue
            row = _order_row(o, None)
            if o.ordered_date and (today - o.ordered_date).days > RECENT_DAYS:
                older.append(row)
            else:
                new.append(row)
            continue
        row = _order_row(o, po)
        if row['changes'] or row['differs']:
            updates.append(row)
        else:
            matched += 1
    sent = {o.order_number for o in orders}
    dash_only = [po.order_number.strip().upper() for po in bstock_pos() if po.order_number.strip().upper() not in sent]
    last = IntakeUpload.objects.order_by('-received_at').values_list('received_at', flat=True).first()
    return {
        'counts': {
            'on_bstock': len(orders) - cancelled,
            'in_dash': matched + len(updates),
            'not_in_dash': len(new) + len(older),
            'cancelled': cancelled,
            'dash_only': len(dash_only),
            'last_file_at': last.isoformat() if last else None,
        },
        'new': new,
        'older': older,
        'updates': updates,
        'dash_only': dash_only,
    }


def uploads_payload(limit: int = 200) -> list[dict[str, Any]]:
    rows = IntakeUpload.objects.select_related('sent_by').order_by('-received_at', '-pk')[:limit]
    out = []
    for u in rows:
        who = ''
        if u.sent_by_id:
            who = f'{u.sent_by.first_name} {u.sent_by.last_name}'.strip() or u.sent_by.email
        out.append({
            'id': u.pk,
            'kind': u.kind,
            'received_at': u.received_at.isoformat(),
            'sent_by': who,
            'via': u.via,
            'subject': u.subject,
            'filename': u.filename,
            'size': u.size,
            'status': u.status,
            'counts': u.counts or {},
            'errors': u.errors or [],
        })
    return out


# ── Clicks: make the PO, update a PO ─────────────────────────────────────────

def _order_or_404(order_number: str) -> IntakeOrder:
    try:
        number = clean_order_number(order_number)
    except FieldError as exc:
        raise IntakeError(str(exc), code='bad_order') from exc
    order = IntakeOrder.objects.filter(order_number=number).first()
    if order is None:
        raise IntakeError(f'Grok has not sent order {number}.', code='unknown_order', status=404)
    return order


def _attach_held_manifest(po: PurchaseOrder, order: IntakeOrder, user) -> str:
    """The held file onto the PO, as it was sent. '' when it is on; else why not."""
    from apps.inventory.services.intake_test_reset import upload_manifest_from_bytes

    upload = order.manifest_upload
    if upload is None or not upload.raw:
        return 'No manifest yet'
    try:
        header, rows = parse_manifest(upload.raw)
        name = re.sub(r'[^A-Za-z0-9._-]', '_', upload.filename or '')[:80]
        if not name.lower().endswith('.csv'):
            name = f'bstock-{order.order_number}.csv'
        upload_manifest_from_bytes(po, filename=name, raw=upload.raw.encode('utf-8'), uploaded_by=user)
    except Exception as exc:  # noqa: BLE001 - storage or parse trouble: the PO stays, say why
        logger.exception('Grok intake: manifest for %s did not attach', order.order_number)
        return f'Manifest did not attach: {exc}'
    _set_totals(po, *manifest_totals(header, rows))
    return ''


def _set_totals(po: PurchaseOrder, units: int | None, retail: Decimal | None) -> None:
    fields = []
    if units:
        po.item_count = units
        fields.append('item_count')
    if retail and retail > 0:
        po.retail_value = retail
        fields.append('retail_value')
    if fields:
        po.save(update_fields=fields)


def _set_po_facts(po: PurchaseOrder, changes: list[dict[str, str]]) -> None:
    """Dates and status from ``po_changes`` onto the PO. Never money, never the manifest."""
    fields = []
    for c in changes:
        if c['field'] == 'manifest':
            continue
        setattr(po, c['field'], c['to'] if c['field'] == 'status' else date.fromisoformat(c['to']))
        fields.append(c['field'])
    if fields:
        po.save(update_fields=[*fields, 'updated_at'])


def create_po(order_number: str, *, user) -> dict[str, Any]:
    """
    The owner's click: one order Grok sent becomes a PO (status ordered) with its held manifest.
    Built by the same code as Load B-Stock orders; no B-Stock call. An order that is already a
    PO comes back ``skipped``.
    """
    order = _order_or_404(order_number)
    number = order.order_number
    existing = PurchaseOrder.objects.filter(order_number__iexact=number).first()
    if existing is None and order.cancelled:
        raise IntakeError(f'B-Stock shows {number} as cancelled.', code='cancelled')
    if existing is None and order.bid is None:
        raise IntakeError(f'{number} has no bid amount yet. Grok must send the order again.', code='bad_order')
    code, vendor_name = bstock_orders._vendor_for('', number)
    if existing is None and not code:
        vendor = Vendor.objects.filter(name__iexact=order.seller).first() if order.seller else None
        if vendor is None:
            raise IntakeError(
                f'Dash has no vendor for {order.seller or number}. Add the vendor, then create the PO.', code='no_vendor',
            )
        code, vendor_name = vendor.code, vendor.name
    bid = order.bid or Decimal('0')
    shipping = order.shipping or Decimal('0')
    fee = order_fees(order) or Decimal('0')
    preview = bstock_orders.BStockOrder(
        order_number=number,
        lot_id=order.lot_id,
        lot_label='',
        seller=vendor_name,
        storefront_id='',
        title=order.title,
        ordered_date=_day_out(order.ordered_date),
        paid_date=_day_out(order.payment_date),
        bid=str(bid),
        fees=str(fee),
        shipping=str(shipping),
        total=str(bid + fee + shipping),
        retail=_money_out(order.retail),
        pallets=order.pallets or pallets_from_text(order.title),
        condition=condition_from(f'{order.condition}, {order.title}'),
        vendor_code=code,
        vendor_name=vendor_name,
    )
    # Lot facts Dash already keeps for this listing fill what the order lacks (no B-Stock call).
    preview = bstock_orders.fill_lot_from_listing({'listing': {'_id': order.listing_id}}, preview)
    try:
        po, made = bstock_orders.make_po(
            preview.as_dict(), user=user, note=f'Loaded from B-Stock order {number} (sent by Grok Bot).',
        )
    except bstock_orders.OrdersError as exc:
        raise IntakeError(str(exc), code=exc.code, status=exc.status) from exc
    if po is None:
        raise IntakeError('The PO was not made. Try again.', code='error', status=409)
    note = ''
    if made:
        if order.units and not po.item_count:
            po.item_count = order.units
            po.save(update_fields=['item_count'])
        note = _attach_held_manifest(po, order, user)
        # A new PO starts where B-Stock says the order is (paid, shipped, its dates): same click.
        _set_po_facts(po, po_changes(order, po))
    if order.purchase_order_id != po.pk:
        order.purchase_order = po
        order.save(update_fields=['purchase_order'])
    link_order(po, lot_id=preview.lot_id, listing_id=order.listing_id)
    return {'order_number': number, 'po_id': po.pk, 'skipped': not made, 'manifest_note': note}


def attach_held_manifests(*, user) -> list[tuple[str, str]]:
    """
    Manifests Grok sent after their order became a PO, onto each open PO that has none (the daily round; on the page
    it is his click on Update). (order number, '' or why not) for each. Dates and status still wait for his click, and so
    does a PO with items: a new retail total would rewrite the cost of what was already checked in.
    """
    orders = list(IntakeOrder.objects.filter(manifest_upload__isnull=False).select_related('manifest_upload'))
    pos = _known_po_numbers([o.order_number for o in orders])
    out = []
    for order in orders:
        po = pos.get(order.order_number)
        if po is None or po.finalized_at or po.status not in (*OPEN_PO_STATUSES, 'delivered') or _po_has_manifest(po):
            continue
        if po.items.exists():
            continue
        out.append((order.order_number, _attach_held_manifest(po, order, user)))
    return out


def attach_lot_manifests(*, user) -> list[tuple[str, str]]:
    """
    The manifest Dash has for the lot an order won (dropped or pulled before it closed), onto its open PO that has none.
    Only one whose total is the listing's retail: another lot's file would price the whole truck.
    (order number, '' or why not) for each.
    """
    from apps.buying.services.manifest_drop import SAME_RETAIL
    from apps.buying.services.won_to_po import _manifest_units_and_retail, manifest_csv
    from apps.inventory.services.intake_test_reset import upload_manifest_from_bytes

    pos = _with_rows(PurchaseOrder.objects.filter(
        buying_auctions__isnull=False, finalized_at__isnull=True, manifest__isnull=True, items__isnull=True,
        status__in=(*OPEN_PO_STATUSES, 'delivered'),
    )).select_related('vendor').distinct()
    out = []
    for po in pos:
        lot = po.buying_auctions.order_by('-pk').first()
        listed = float(lot.total_retail_value or 0)
        if _po_has_manifest(po) or listed <= 0:
            continue
        units, retail = _manifest_units_and_retail(lot)
        raw = manifest_csv(lot, po.vendor) if abs(float(retail) - listed) <= listed * SAME_RETAIL else None
        if raw is None:
            continue
        try:
            upload_manifest_from_bytes(po, filename=f'bstock-{lot.external_id or lot.pk}.csv', raw=raw, uploaded_by=user)
            _set_totals(po, units, retail)
            out.append((po.order_number, ''))
        except Exception as exc:  # noqa: BLE001 - storage trouble: the PO stays, and the round says so
            logger.exception('intake: lot manifest for %s', po.order_number)
            out.append((po.order_number, f'Its manifest did not save ({exc}).'))
    return out


def link_lots() -> int:
    """Orders Grok sent that are POs with no lot yet: tie each to the lot it won. Returns how many."""
    orders = IntakeOrder.objects.filter(
        purchase_order__isnull=False, purchase_order__buying_auctions__isnull=True,
    ).select_related('purchase_order')
    return sum(link_order(o.purchase_order, lot_id=o.lot_id, listing_id=o.listing_id) is not None for o in orders)


def apply_to_po(order_number: str, *, user) -> dict[str, Any]:
    """The owner's click on Update: the listed changes go onto the PO. Money is never changed."""
    order = _order_or_404(order_number)
    with transaction.atomic():
        po = PurchaseOrder.objects.select_for_update().filter(order_number__iexact=order.order_number).first()
        if po is None:
            raise IntakeError(f'{order.order_number} is not a PO yet.', code='no_po', status=404)
        changes = po_changes(order, po)
        manifest = any(c['field'] == 'manifest' for c in changes)
        _set_po_facts(po, changes)
    note = _attach_held_manifest(po, order, user) if manifest else ''
    if order.purchase_order_id != po.pk:
        order.purchase_order = po
        order.save(update_fields=['purchase_order'])
    return {'order_number': order.order_number, 'po_id': po.pk, 'applied': changes, 'manifest_note': note}
