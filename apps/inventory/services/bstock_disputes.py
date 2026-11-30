"""B-Stock disputes (E2b): the affected lines in B-Stock's own layout, the evidence, and what B-Stock did with it.

B-Stock's dispute form asks the buyer to mark every issue on its on-screen manifest (item, condition, units, MSRP per
unit, total MSRP, UPC) and to attach 1-4 photos per pallet, a truck photo and the BOL (owner's walkthrough,
``.ai/reference/bstock-disputes/``). Dash already holds all of it; this module presents it:

- ``dispute_payload``: order facts, totals and the disputed lines (by the map in ``row_disputes.REASONS``), live
  from truck finalize while the dispute is a draft, frozen in ``BStockDispute.snapshot`` once filed.
- A draft keeps its own list of lines taken off (``set_line_removed``, Dash Update #238). They are left out of everything
  here; only the staff editor (``dispute_out``'s ``lines``) still shows them, marked. Processing is not touched.
- What it is worth: ``dispute_value`` (price paid x (disputed % - 5%)).
- The public page ``/dispute/<token>/`` (``views_public_dispute.py``) shows the summary, one table (the whole manifest, with
  what is disputed in front), and the photos, and offers the packet (zip of Excel + photos) and the Excel. Nothing on it, or in a download, says how
  the dispute was put together (Bill 2026-11-30). Every view and download is logged (``BStockDisputeEvent``) so we learn what B-Stock
  actually opens.
"""

from __future__ import annotations

import csv
import hashlib
import io
import secrets
import zipfile
from decimal import Decimal
from typing import Any, Iterator

from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import (
    BStockDispute,
    BStockDisputeEvent,
    ManifestRow,
    PreprocessingRow,
    PurchaseOrder,
    ReceivingAttachment,
    TruckPallet,
)
from apps.inventory.services.dispute_value import (
    BROKEN,
    ISSUE_KEYS,
    LISTED,
    MISSING,
    PARTIAL,
    Removed,
    damaged_pct,
    dispute_totals,
    line_parts,
    not_as_listed as not_as_described_line,
    removed_keys,
    retail_cut,
)
from apps.inventory.services.row_disputes import DAMAGED, DID_NOT_RECEIVE
from apps.inventory.services.truck_finalize import truck_lines
from apps.inventory.services.truck_pallets import short_label

# B-Stock's own words (the map in row_disputes.REASONS). A partly damaged line is Damaged at its own %.
ISSUE_MISSING = DID_NOT_RECEIVE
ISSUE_LISTED = DID_NOT_RECEIVE
ISSUE_BROKEN = DAMAGED
ISSUE_DISPUTED = DAMAGED
ISSUE_LABELS = {MISSING: ISSUE_MISSING, LISTED: ISSUE_LISTED, BROKEN: ISSUE_BROKEN, PARTIAL: ISSUE_DISPUTED}
_PHOTO_BUCKET = {LISTED: 'listed', BROKEN: 'broken', PARTIAL: 'partial'}     # truck line key -> row dispute bucket with photos
_CENT = Decimal('0.01')
_SIDE_ORDER = {'front': 0, 'right': 1, 'back': 2, 'left': 3}


def _money(v: Decimal | None) -> str | None:
    return None if v is None else str(Decimal(v).quantize(_CENT))


def _whole(v: Decimal) -> float:
    q = float(v)
    return round(q, 1) if abs(q - round(q)) > 0.05 else float(round(q))


def _condition_label(code: str) -> str:
    return dict(ManifestRow.CONDITION_CHOICES).get(code or '', code or '')


def affected_lines(order: PurchaseOrder, lines: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """One row per (manifest line, issue), in B-Stock's words: did not receive (never checked in, or not as
    described: marked so, or a retail we cut by more than 30%), damaged (broken, or partly at its own %).
    ``disputed_pct`` and ``disputed_value`` follow ``dispute_value``.
    ``photo_ids``: the row disputes' photos of that line's problem (Dash Update #101), shown with the line on the page
    and put in the zip."""
    from apps.inventory.services.row_disputes import photos_by_line

    damaged, cut = damaged_pct(), retail_cut()
    found = [(line, parts) for line in (truck_lines(order) if lines is None else lines)
             if (parts := line_parts(line, damaged=damaged, cut=cut))]
    photos = photos_by_line(order) if found else {}
    meta = {
        mr['id']: mr
        for mr in ManifestRow.objects.filter(pk__in=[line['manifest_row_id'] for line, _parts in found]).values(
            'id', 'condition', 'identifiers', 'tracking', 'brand', 'model',
        )
    }
    out = []
    for line, parts in found:
        m = meta.get(line['manifest_row_id'], {})
        ids = m.get('identifiers') or {}
        tracking = m.get('tracking') or {}
        ur = line['unit_retail']
        for part in parts:
            key, units = part['key'], part['units']
            out.append({
                'manifest_row_id': line['manifest_row_id'],
                'issue_key': key,
                'row_number': line['row_number'],
                'title': line['title'],
                'condition': _condition_label(m.get('condition') or ''),
                'issue': ISSUE_LABELS[key],
                'units': _whole(units),
                'unit_retail': _money(ur),
                'total_retail': _money(units * ur) if ur is not None else None,
                'disputed_pct': round(float(part['pct']) * 100, 1),
                'disputed_value': _money(part['value']),
                'upc': str(ids.get('upc') or ids.get('UPC') or ''),
                'pallet_id': str(tracking.get('pallet_id') or ''),
                'lpn': str(tracking.get('lpn') or ''),
                'photo_ids': [p.pk for p in photos.get((line['manifest_row_id'], _PHOTO_BUCKET.get(key, '')), [])],
            })
    return out


def _key(line: dict[str, Any]) -> tuple[int, str]:
    return line['manifest_row_id'], line['issue_key']


def kept_lines(order: PurchaseOrder, removed: Removed) -> list[dict[str, Any]]:
    return [line for line in affected_lines(order) if _key(line) not in removed]


def _payload_live(order: PurchaseOrder, removed: Removed = frozenset(),
                  all_lines: list[dict[str, Any]] | None = None,
                  truck: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    truck = truck_lines(order) if truck is None else truck
    if all_lines is None:
        all_lines = affected_lines(order, truck)
    lines = [line for line in all_lines if _key(line) not in removed]
    t = dispute_totals(order, truck, removed=removed)
    return {
        'order': {
            'order_number': order.order_number,
            'vendor': order.vendor.name if order.vendor_id else '',
            'description': order.description,
            'delivered_date': order.delivered_date.isoformat() if order.delivered_date else None,
        },
        'totals': {
            'manifest_units': _whole(sum((line['units']['manifest'] for line in truck), Decimal('0'))),
            'manifest_retail': _money(t['manifest_retail']),
            'price_paid': _money(t['price']),
            'first_pct': round(float(t['first_pct']) * 100, 1),
            'claimed_units': _whole(t['units']),
            'claimed_retail': _money(t['disputed_retail']),
            'claimed_pct': t['disputed_pct'],
            'dispute_value': _money(t['value']),
            'dispute_sum': t['sum'],
        },
        'lines': lines,
        'built_at': timezone.now().isoformat(),
    }


def dispute_payload(dispute: BStockDispute) -> dict[str, Any]:
    """Frozen once filed; live while a draft."""
    if dispute.status != BStockDispute.STATUS_DRAFT and dispute.snapshot.get('lines') is not None:
        return dispute.snapshot
    return _payload_live(dispute.purchase_order, removed_keys(dispute))


def expected_back(dispute: BStockDispute) -> Decimal | None:
    """What the dispute is worth: as filed, or live while a draft."""
    if dispute.status != BStockDispute.STATUS_DRAFT:
        return dispute.refund_expected
    order = dispute.purchase_order
    return dispute_totals(order, truck_lines(order), removed=removed_keys(dispute))['value']


def set_line_removed(dispute: BStockDispute, manifest_row_id: Any, issue: str, removed: bool) -> BStockDispute:
    """Take a line off a draft dispute, or put it back. Safe to repeat. Nothing in Processing changes.

    ``issue`` is one of the line's problems, or ``all`` = every problem the line has now (a new one found later shows).
    """
    try:
        row_id = int(manifest_row_id)
    except (TypeError, ValueError):
        raise ValueError('Pick a line.') from None
    if issue != 'all' and issue not in ISSUE_KEYS:
        raise ValueError('Unknown issue.')
    with transaction.atomic():
        fresh = BStockDispute.objects.select_for_update().get(pk=dispute.pk)
        if fresh.status != BStockDispute.STATUS_DRAFT:
            raise ValueError('This dispute is filed, so its lines are frozen.')
        if not ManifestRow.objects.filter(pk=row_id, purchase_order_id=fresh.purchase_order_id).exists():
            raise ValueError('That line is not on this truck.')
        keys = removed_keys(fresh)
        if issue != 'all':
            change = {(row_id, issue)}
        elif removed:
            truck = [line for line in truck_lines(fresh.purchase_order) if line['manifest_row_id'] == row_id]
            change = {_key(line) for line in affected_lines(fresh.purchase_order, truck)}
        else:
            change = {(row_id, key) for key in ISSUE_KEYS}
        keys = keys | change if removed else keys - change
        fresh.removed_lines = [{'manifest_row_id': r, 'issue': k} for r, k in sorted(keys)]
        fresh.save(update_fields=['removed_lines', 'updated_at'])
    dispute.removed_lines = fresh.removed_lines
    return fresh


def manifest_table(order: PurchaseOrder, payload: dict[str, Any]) -> dict[str, Any]:
    """Every line of the original manifest: Disputed, Disputed % and Disputed value, then the manifest's own columns.

    ``reason`` = why, in B-Stock's words. A line's Disputed % here is its share of the whole line (3 of 10 units not received = 30%), so line MSRP x % is its
    Disputed value.
    """
    rows = list(ManifestRow.objects.filter(purchase_order=order).order_by('row_number'))
    by_row: dict[int, list[dict[str, Any]]] = {}
    for line in payload.get('lines') or []:
        by_row.setdefault(line['row_number'], []).append(line)
    raw_rows = {
        n: raw for n, raw in PreprocessingRow.objects.filter(purchase_order=order).values_list('row_number', 'raw_row')
        if isinstance(raw, dict) and raw
    }
    headers = [str(h) for h in (order.manifest_headers or []) if str(h).strip()]
    if raw_rows and not headers:
        headers = list(next(iter(raw_rows.values())))
    own = bool(headers and raw_rows)
    if not own:
        headers = ['Item Description', 'Condition', 'UPC', 'Pallet ID', 'LPN', 'Qty', 'Unit Retail', 'Ext. Retail']
    out = []
    for mr in rows:
        lines = by_row.get(mr.row_number, [])
        qty = max(0, int(mr.quantity or 0))
        share = sum(line['units'] * line['disputed_pct'] for line in lines)
        values = [Decimal(line['disputed_value']) for line in lines if line['disputed_value'] is not None]
        if own:
            raw = raw_rows.get(mr.row_number, {})
            cells = [raw.get(h, '') for h in headers]
        else:
            ids, tracking = mr.identifiers or {}, mr.tracking or {}
            cells = [
                mr.title, _condition_label(mr.condition), ids.get('upc') or ids.get('UPC') or '',
                tracking.get('pallet_id') or '', tracking.get('lpn') or '', qty, _money(mr.unit_retail),
                _money(mr.unit_retail * qty) if mr.unit_retail is not None else '',
            ]
        out.append({
            'row_number': mr.row_number,
            'disputed': bool(lines),
            'reason': ', '.join(dict.fromkeys(line['issue'] for line in lines)),
            'disputed_pct': (round(share / qty, 1) if qty else None) if lines else None,
            'disputed_value': _money(sum(values, Decimal('0'))) if values else None,
            'cells': ['' if v is None else v for v in cells],
        })
    return {'headers': headers, 'rows': out}


_FIRST = ('item description', 'qty', 'unit retail', 'ext. retail', 'pallet id', 'lpn', 'upc')
_FILTERS = ('pallet id', 'category')


def _is_web(values: list[Any]) -> bool:
    texts = [str(v) for v in values if str(v).strip()]
    return bool(texts) and all(t.startswith(('http://', 'https://')) for t in texts)


def manifest_view(order: PurchaseOrder, payload: dict[str, Any]) -> dict[str, Any]:
    """The one table on the page and in the editor: columns (label, kind, width, filter) and rows of plain values.

    The first columns are Disputed, Disputed %, Disputed value, Dispute type; then the line and the seller's columns, what a
    person reads first in front. Columns that are empty or only web addresses are in the Excel, not here.
    """
    table = manifest_table(order, payload)
    cols = list(zip(table['headers'], zip(*[r['cells'] for r in table['rows']]) if table['rows'] else []))
    shown = []
    for i, (label, values) in enumerate(cols):
        if any(str(v).strip() for v in values) and not _is_web(list(values)):
            low = label.strip().lower()
            shown.append((_FIRST.index(low) if low in _FIRST else len(_FIRST), i, label, values))
    shown.sort(key=lambda c: (c[0], c[1]))
    columns: list[dict[str, Any]] = [
        {'label': 'Disputed', 'kind': 'yn', 'width': 84},
        {'label': 'Disputed %', 'kind': 'pct', 'width': 108},
        {'label': 'Disputed value', 'kind': 'money', 'width': 128},
        {'label': 'Dispute type', 'kind': 'text', 'width': 156, 'filter': True},
        {'label': 'Line', 'kind': 'num', 'width': 64},
    ]
    for _rank, _i, label, values in shown:
        low = label.strip().lower()
        kind = 'money' if low in ('unit retail', 'ext. retail') else 'num' if low in _NUMBER_COLUMNS else 'text'
        longest = max([len(str(v)) for v in values] + [len(label)])
        width = 320 if low == 'item description' else 108 if kind == 'money' else min(230, max(70, longest * 7 + 24))
        distinct = {str(v).strip() for v in values if str(v).strip()}
        columns.append({
            'label': label, 'kind': kind, 'width': width,
            **({'filter': True} if low in _FILTERS and 1 < len(distinct) <= 80 else {}),
        })
    rows = []
    for r in table['rows']:
        cells = []
        for _rank, i, label, _values in shown:
            v = r['cells'][i]
            kind = columns[5 + len(cells)]['kind']
            cells.append(_sheet_value(label, v) if kind in ('num', 'money') else str(v).strip())
        rows.append([
            'Yes' if r['disputed'] else 'No', r['disputed_pct'], _num(r['disputed_value']), r['reason'], r['row_number'],
            *cells,
        ])
    return {'columns': columns, 'rows': rows}




def default_note(payload: dict[str, Any], link: str) -> str:
    t = payload['totals']
    parts = [
        f"{t['claimed_units']:g} units (${Decimal(t['claimed_retail'] or 0):,.2f} disputed retail"
        + (f", {t['claimed_pct']}% of the load" if t['claimed_pct'] is not None else '')
        + ') were not received, not as described, or damaged.',
        'Every disputed line, the pallet photos, truck photo and BOL are here, with the packet to download: ' + link,
    ]
    return ' '.join(parts)


def create_dispute(user, order: PurchaseOrder) -> BStockDispute:
    with transaction.atomic():
        dispute = BStockDispute.objects.create(
            purchase_order=order,
            token=secrets.token_urlsafe(24),
            created_by=user,
        )
        dispute.refund_expected = expected_back(dispute)
        dispute.save(update_fields=['refund_expected', 'updated_at'])
    return dispute


def update_dispute(dispute: BStockDispute, data: dict) -> BStockDispute:
    fields = ['updated_at']
    if 'bstock_dispute_id' in data:
        dispute.bstock_dispute_id = str(data.get('bstock_dispute_id') or '').strip()[:60]
        fields.append('bstock_dispute_id')
    if 'note' in data:
        dispute.note = str(data.get('note') or '')
        fields.append('note')
    if 'refund_received' in data:
        raw = data.get('refund_received')
        if raw in (None, ''):
            dispute.refund_received = None
        else:
            try:
                dispute.refund_received = Decimal(str(raw)).quantize(_CENT)
            except ArithmeticError:
                raise ValueError('Refund received must be a number.') from None
        fields.append('refund_received')
    if 'status' in data:
        new = str(data.get('status') or '')
        if new not in dict(BStockDispute.STATUS_CHOICES):
            raise ValueError('Unknown status.')
        old = dispute.status
        now = timezone.now()
        if new == BStockDispute.STATUS_DRAFT:
            # Back to draft: the lines go live again (a new manifest from B-Stock, a fix on our side).
            dispute.snapshot = {}
            dispute.filed_at = None
            dispute.closed_at = None
        else:
            if old == BStockDispute.STATUS_DRAFT:
                payload = _payload_live(dispute.purchase_order, removed_keys(dispute))
                worth = payload['totals']['dispute_value']
                dispute.snapshot = payload
                dispute.refund_expected = Decimal(worth) if worth is not None else None
                dispute.filed_at = now
            dispute.closed_at = now if new in BStockDispute.CLOSED_STATUSES else None
        dispute.status = new
        fields += ['status', 'snapshot', 'filed_at', 'closed_at', 'refund_expected']
    dispute.save(update_fields=list(dict.fromkeys(fields)))
    return dispute


# --- evidence ---------------------------------------------------------------------------------------------------


def dispute_photos(order: PurchaseOrder) -> list[dict[str, Any]]:
    """Receiving photos for the page: BOL, truck, then each pallet's sides with its label number."""
    labels = {
        p.number: short_label(p.code)
        for p in TruckPallet.objects.filter(purchase_order=order).only('number', 'code')
    }
    atts = list(
        ReceivingAttachment.objects.filter(receiving__purchase_order=order)
        .select_related('s3_file', 'thumbnail_file')
    )
    kind_order = {'bol': 0, 'truck': 1, 'pallet_side': 2}
    atts.sort(key=lambda a: (kind_order.get(a.kind, 9), a.pallet_number or 0, _SIDE_ORDER.get(a.side, 9), a.pk))
    out = []
    for a in atts:
        if a.kind == 'bol':
            caption = 'Bill of lading (proof of delivery)'
        elif a.kind == 'truck':
            caption = 'Truck'
        else:
            label = labels.get(a.pallet_number or 0) or ''
            caption = f'Pallet {a.pallet_number}' + (f' ({label})' if label else '') + f' - {a.side or "side"}'
        out.append({
            'id': a.pk,
            'kind': a.kind,
            'pallet_number': a.pallet_number,
            'side': a.side,
            'caption': caption,
            'key': a.s3_file.key if a.s3_file_id else '',
            'url': a.s3_file.url if a.s3_file_id else None,
            'thumb_url': (a.thumbnail_file.url if a.thumbnail_file_id else None) or (a.s3_file.url if a.s3_file_id else None),
        })
    return out


def line_photos(order: PurchaseOrder, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """The photos of each affected line's problem, in line order (Dash Update #101). Reads ``photo_ids`` from the
    lines, so a filed (frozen) list keeps the photos it was filed with."""
    from apps.inventory.models import ManifestRowDisputePhoto

    wanted = [pid for line in payload.get('lines') or [] for pid in line.get('photo_ids') or []]
    if not wanted:
        return []
    found = {
        p.pk: p
        for p in ManifestRowDisputePhoto.objects.filter(pk__in=wanted, dispute__purchase_order=order)
        .select_related('s3_file', 'thumbnail_file')
    }
    out = []
    for line in payload['lines']:
        photos = [found[pid] for pid in line.get('photo_ids') or [] if pid in found]
        if not photos:
            continue
        caption = f"Line {line['row_number']} - {line['issue']}"
        out.append({
            'row_number': line['row_number'],
            'title': line['title'],
            'issue': line['issue'],
            'caption': caption,
            'photos': [
                {
                    'id': p.pk,
                    'caption': f'{caption} - photo {n}',
                    'key': p.s3_file.key if p.s3_file_id else '',
                    'url': p.s3_file.url if p.s3_file_id else None,
                    'thumb_url': (p.thumbnail_file.url if p.thumbnail_file_id else None)
                    or (p.s3_file.url if p.s3_file_id else None),
                }
                for n, p in enumerate(photos, start=1)
            ],
        })
    return out


def log_event(dispute: BStockDispute, request, kind: str, detail: str = '') -> None:
    ip = (request.META.get('HTTP_X_FORWARDED_FOR', '') or request.META.get('REMOTE_ADDR', '')).split(',')[0].strip()
    ua = request.META.get('HTTP_USER_AGENT', '') or ''
    visitor = hashlib.sha256(f'{ip}|{ua}'.encode()).hexdigest()[:16]
    BStockDisputeEvent.objects.create(
        dispute=dispute,
        kind=kind,
        detail=detail[:120],
        signed_in=request.GET.get('from') == 'dash',
        visitor=visitor,
        user_agent=ua[:200],
    )


def events_summary(dispute: BStockDispute) -> dict[str, Any]:
    events = list(dispute.events.all()[:200])
    outside = [e for e in events if not e.signed_in]
    by_kind: dict[str, int] = {}
    for e in outside:
        by_kind[e.kind] = by_kind.get(e.kind, 0) + 1
    return {
        'outside_views': by_kind.get(BStockDisputeEvent.KIND_VIEW, 0),
        'outside_by_kind': by_kind,
        'outside_visitors': len({e.visitor for e in outside}),
        'last_outside_at': outside[0].at.isoformat() if outside else None,
        'recent': [
            {
                'kind': e.kind,
                'label': dict(BStockDisputeEvent.KIND_CHOICES).get(e.kind, e.kind),
                'detail': e.detail,
                'staff': e.signed_in,
                'at': e.at.isoformat(),
            }
            for e in events[:25]
        ],
    }


# --- downloads --------------------------------------------------------------------------------------------------

_ITEM_HEADERS = [
    'Line', 'Item', 'Condition', 'Dispute type', 'Units', 'MSRP per unit', 'Total MSRP', 'Disputed %', 'Disputed value',
    'UPC', 'Pallet ID', 'LPN',
]
_MANIFEST_HEADERS = ['Disputed', 'Disputed %', 'Disputed value', 'Dispute type', 'Line']
_NUMBER_COLUMNS = ('qty', 'quantity', 'units', 'unit retail', 'ext. retail', 'unit weight')


def _num(v: Any) -> float | None:
    return float(v) if v not in (None, '') else None


def _share(pct: float | None) -> float | None:
    return None if pct is None else round(pct / 100, 4)


def _item_row(line: dict[str, Any]) -> list[Any]:
    return [
        line['row_number'], line['title'], line['condition'], line['issue'], line['units'],
        _num(line['unit_retail']), _num(line['total_retail']),
        line.get('disputed_pct'), _num(line.get('disputed_value')),
        line['upc'], line['pallet_id'], line['lpn'],
    ]


def items_csv(payload: dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(_ITEM_HEADERS)
    for line in payload['lines']:
        w.writerow(_item_row(line))
    return buf.getvalue()


def _sheet_value(header: str, value: Any) -> Any:
    """A manifest cell for Excel: its own text, or a number in the number columns."""
    if header.strip().lower() in _NUMBER_COLUMNS:
        try:
            return float(str(value).replace('$', '').replace(',', '').strip())
        except ValueError:
            return value
    return value if isinstance(value, (int, float)) else str(value)


def workbook_bytes(dispute: BStockDispute, payload: dict[str, Any], link: str) -> bytes:
    """Excel: Summary, and the whole manifest with what is disputed on it (filter and sort in Excel)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    from openpyxl.utils import get_column_letter

    bold = Font(bold=True)
    wb = Workbook()
    s = wb.active
    s.title = 'Summary'
    t = payload['totals']
    rows = [
        ('Order', payload['order']['order_number'], None),
        ('Seller', payload['order']['vendor'], None),
        ('Load', payload['order']['description'], None),
        ('Delivered', payload['order']['delivered_date'] or '', None),
        ('B-Stock dispute ID', dispute.bstock_dispute_id, None),
        ('Price paid', _num(t.get('price_paid')), '$#,##0.00'),
        ('Manifest units', t['manifest_units'], None),
        ('Manifest retail', _num(t['manifest_retail']), '$#,##0.00'),
        ('Disputed units', t['claimed_units'], None),
        ('Disputed retail', _num(t['claimed_retail']), '$#,##0.00'),
        ('Disputed %', _share(t['claimed_pct']), '0.0%'),
        ('Dispute value', _num(t.get('dispute_value')), '$#,##0.00'),
        ('', t.get('dispute_sum') or '', None),
        ('Photos and BOL', link, None),
    ]
    for label, value, fmt in rows:
        s.append([label, value])
        if fmt:
            s.cell(row=s.max_row, column=2).number_format = fmt
        s.cell(row=s.max_row, column=2).alignment = Alignment(horizontal='left')
    s.column_dimensions['A'].width = 24
    s.column_dimensions['B'].width = 70

    table = manifest_table(dispute.purchase_order, payload)
    m = wb.create_sheet('Manifest')
    m.append(_MANIFEST_HEADERS + table['headers'])
    for row in table['rows']:
        m.append([
            'Yes' if row['disputed'] else 'No', _share(row['disputed_pct']), _num(row['disputed_value']), row['reason'],
            row['row_number'],
            *(_sheet_value(h, v) for h, v in zip(table['headers'], row['cells'])),
        ])
    for cell in m[1]:
        cell.font = bold
    for row in m.iter_rows(min_row=2, min_col=2, max_col=3):
        row[0].number_format = '0.0%'
        row[1].number_format = '$#,##0.00'
    for i, header in enumerate(_MANIFEST_HEADERS + table['headers'], start=1):
        m.column_dimensions[get_column_letter(i)].width = 60 if 'description' in header.lower() else max(12, len(header) + 4)
    m.freeze_panes = 'E2'
    m.auto_filter.ref = m.dimensions

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


class _Pipe(io.RawIOBase):
    """Write-only stream that hands out what was written, so a zip can be streamed as it is built."""

    def __init__(self):
        self.chunks: list[bytes] = []

    def writable(self) -> bool:
        return True

    def write(self, b) -> int:
        self.chunks.append(bytes(b))
        return len(b)

    def take(self) -> bytes:
        data = b''.join(self.chunks)
        self.chunks = []
        return data


def _file_name(text: str, limit: int = 70) -> str:
    """Safe in a zip on any computer: no path or reserved characters, single spaces."""
    text = ''.join(' ' if ch in '<>:"/\\|?*' or ord(ch) < 32 else ch for ch in text)
    return ' '.join(text.split())[:limit].strip(' .')


def packet_photos(order: PurchaseOrder, payload: dict[str, Any]) -> list[tuple[str, str]]:
    """(path in the packet, stored file) of every photo: BOL.jpg and Truck.jpg at the top, then two folders, Pallet photos
    and Damaged item photos. Two of the same name are numbered."""
    named: list[tuple[str, str]] = []
    photos = dispute_photos(order)
    wide = len(str(max([p['pallet_number'] or 0 for p in photos], default=0)))
    for p in photos:
        if p['kind'] == 'bol':
            name = 'BOL'
        elif p['kind'] == 'truck':
            name = 'Truck'
        else:
            label = p['caption'].partition('(')[2].partition(')')[0]
            number = str(p['pallet_number'] or 0).zfill(max(2, wide))
            name = 'Pallet photos/' + _file_name(f"Pallet {number} {label} {p['side'] or 'side'}")
        named.append((name, p['key']))
    for g in line_photos(order, payload):
        name = _file_name(f"Line {g['row_number']} {g['title']}")
        named += [(f'Damaged item photos/{name}', ph['key']) for ph in g['photos']]
    out, used = [], {}
    for name, key in named:
        if not key:
            continue
        used[name.lower()] = n = used.get(name.lower(), 0) + 1
        if name.startswith('Damaged item photos/'):
            numbered = f'{name} photo {n}'
        else:
            numbered = name if n == 1 else f'{name} {n}'
        out.append((f'{numbered}.jpg', key))
    return out


def photos_zip_stream(dispute: BStockDispute, payload: dict[str, Any], link: str) -> Iterator[bytes]:
    """Streams the packet: the Excel and every photo at full size (``packet_photos`` names them)."""
    pipe = _Pipe()
    with zipfile.ZipFile(pipe, mode='w', compression=zipfile.ZIP_DEFLATED) as zf:
        prefix = payload['order']['order_number'] or f'order-{dispute.purchase_order_id}'
        zf.writestr(f'{prefix} dispute.xlsx', workbook_bytes(dispute, payload, link))
        yield pipe.take()
        for name, key in packet_photos(dispute.purchase_order, payload):
            try:
                with default_storage.open(key, 'rb') as fh:
                    data = fh.read()
            except Exception:  # noqa: BLE001 - a missing file must not stop the rest
                continue
            zf.writestr(name, data, compress_type=zipfile.ZIP_STORED)
            yield pipe.take()
    yield pipe.take()


def dispute_out(dispute: BStockDispute, link: str) -> dict[str, Any]:
    """Staff view of one dispute: its fields, the link to send, the numbers, every line (the ones taken off a draft are
    marked), and who opened what."""
    draft = dispute.status == BStockDispute.STATUS_DRAFT
    if draft:
        removed = removed_keys(dispute)
        order = dispute.purchase_order
        truck = truck_lines(order)
        all_lines = affected_lines(order, truck)
        payload = _payload_live(order, removed, all_lines, truck)
        worth = payload['totals']['dispute_value']
    else:
        removed = set()
        payload = dispute_payload(dispute)
        all_lines = payload['lines']
        worth = _money(dispute.refund_expected)
    return {
        'id': dispute.pk,
        'status': dispute.status,
        'status_label': dict(BStockDispute.STATUS_CHOICES).get(dispute.status, dispute.status),
        'bstock_dispute_id': dispute.bstock_dispute_id,
        'note': dispute.note,
        'url': link,
        'suggested_note': default_note(payload, link),
        'refund_expected': worth,
        'refund_received': _money(dispute.refund_received),
        'filed_at': dispute.filed_at.isoformat() if dispute.filed_at else None,
        'closed_at': dispute.closed_at.isoformat() if dispute.closed_at else None,
        'created_at': dispute.created_at.isoformat(),
        'frozen': not draft,
        'totals': payload['totals'],
        'line_count': len(payload['lines']),
        'lines': [
            {
                **{k: line.get(k) for k in (
                    'manifest_row_id', 'issue_key', 'row_number', 'title', 'condition', 'issue', 'units', 'unit_retail',
                    'total_retail', 'disputed_pct', 'disputed_value', 'pallet_id', 'lpn',
                )},
                'photos': len(line.get('photo_ids') or []),
                'removed': (line.get('manifest_row_id'), line.get('issue_key')) in removed,
            }
            for line in all_lines
        ],
        'activity': events_summary(dispute),
    }


def dispute_detail(dispute: BStockDispute, link: str) -> dict[str, Any]:
    """The dispute page in Dash: ``dispute_out`` plus the one table and the photos, as B-Stock gets them."""
    order = dispute.purchase_order
    payload = dispute_payload(dispute)
    truck = truck_lines(order)
    if dispute.status == BStockDispute.STATUS_DRAFT:
        # The lines taken off stay in the editor's table, greyed there.
        payload = {**payload, 'lines': affected_lines(order, truck)}
    return {
        **dispute_out(dispute, link),
        'order': payload['order'],
        'manifest': manifest_view(order, payload),
        'photo_groups': photo_groups(order, payload),
        'happened': what_happened(order, truck),
    }


def what_happened(order: PurchaseOrder, truck: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per manifest line, for staff: what really happened in our words, and what the mark window needs."""
    from apps.inventory.models import Item, ProcessingRow
    from apps.inventory.services.row_disputes import happened_by_line

    marked = happened_by_line(order)
    cut = retail_cut()
    rows = dict(ProcessingRow.objects.filter(purchase_order=order, manifest_row_id__isnull=False).values_list('manifest_row_id', 'pk'))
    items: dict[int, list[dict[str, Any]]] = {}
    for pk, sku, mr_id in Item.objects.filter(
        purchase_order=order, manifest_row_id__isnull=False, status='on_shelf',
    ).order_by('pk').values_list('pk', 'sku', 'manifest_row_id'):
        items.setdefault(mr_id, []).append({'id': pk, 'sku': sku or ''})
    out = []
    for line in truck:
        mr_id = line['manifest_row_id']
        words = list(marked.get(mr_id, []))
        if not_as_described_line(line, cut):
            words.append(f"Not as described: our retail ${line['our_retail']:,.2f}")
        if line['units'][BROKEN] > 0 and not words:
            words.append('Broken')
        if line['units'][MISSING] > 0 and 'Did not come' not in words:
            words.append('Not checked in')
        out.append({
            'row_number': line['row_number'], 'words': ', '.join(words), 'processing_row_id': rows.get(mr_id),
            'left': line['units'][MISSING] > 0, 'items': items.get(mr_id, []),
        })
    return out


def photo_groups(order: PurchaseOrder, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """The photos in page order: BOL, truck, each pallet, then each damaged line's own."""
    by: dict[tuple, dict[str, Any]] = {}
    for p in dispute_photos(order):
        if p['kind'] == 'pallet_side':
            key = ('pallet', p['pallet_number'] or 0)
            title = p['caption'].rsplit(' - ', 1)[0]
            label = (p['side'] or 'side').capitalize()
        else:
            key = (p['kind'], 0)
            title = 'Bill of lading' if p['kind'] == 'bol' else 'Truck'
            label = p['caption']
        group = by.setdefault(key, {'title': title, 'anchor': '', 'photos': []})
        group['photos'].append({
            'kind': 'photo', 'id': p['id'], 'label': label, 'caption': p['caption'], 'thumb_url': p['thumb_url'], 'url': p['url'],
        })
    rank = {'bol': 0, 'truck': 1, 'pallet': 2}
    out = [by[k] for k in sorted(by, key=lambda k: (rank.get(k[0], 9), k[1]))]
    for g in line_photos(order, payload):
        out.append({
            'title': f"Line {g['row_number']}: {g['issue']}, {g['title']}",
            'anchor': f"line-{g['row_number']}",
            'photos': [
                {'kind': 'line-photo', 'id': ph['id'], 'label': f'Photo {n}', 'caption': ph['caption'],
                 'thumb_url': ph['thumb_url'], 'url': ph['url']}
                for n, ph in enumerate(g['photos'], start=1)
            ],
        })
    return out
