"""The Prep page's order picker and its Raw view (Dash #242, Bill 2026-12-02).

Raw is the manifest exactly as uploaded: the file's own columns, in the file's order, with the file's header text and
values. Nothing is standardized or changed here; it only reads.
"""
from __future__ import annotations

from django.db.models import Count
from django.utils import timezone

# Prep status of a truck, in the order a truck moves through them. (key, label)
STATUSES = (
    ('no_manifest', 'No manifest'),
    ('ready', 'Ready'),
    ('preprocessed', 'Preprocessed'),
    ('received', 'Received'),
    ('processing', 'Started processing'),
    ('closed', 'Closed'),
)
LABEL = dict(STATUSES)


def prep_status(order, *, pre_rows: int, checked_in: bool) -> str:
    """Where the truck stands, the furthest step first."""
    if order.status in ('complete', 'cancelled') or order.closeout_status == 'finalized':
        return 'closed'
    if checked_in or order.processing_status == 'active' or order.status == 'processing':
        return 'processing'
    # receiving_status turns 'active' before a truck arrives (seen on 461 and 463), so only 'done' counts
    if order.status == 'delivered' or order.delivered_date or order.receiving_status == 'done':
        return 'received'
    if order.finalized_at:
        return 'preprocessed'
    if order.manifest_id or pre_rows or (order.manifest_row_count or 0):
        return 'ready'
    return 'no_manifest'


RECENT = 50  # the picker loads only the newest orders; older ones are found on the Orders page (Bill 12-02)


def order_list(q: str = '', limit: int = RECENT, include: int | None = None) -> list[dict]:
    """The newest orders (by id), with their prep status; `include` adds that order when it is older (the one open)."""
    from django.db.models import Q

    from apps.inventory.models import ItemCheckIn, PreprocessingRow, PurchaseOrder

    qs = PurchaseOrder.objects.select_related('vendor').order_by('-id')
    q = (q or '').strip()
    if q:
        cond = Q(order_number__icontains=q) | Q(vendor__name__icontains=q) | Q(description__icontains=q)
        if q.isdigit():
            cond |= Q(pk=int(q))
        qs = qs.filter(cond)
    orders = list(qs[:limit])
    if include and include not in {o.pk for o in orders}:
        orders += list(PurchaseOrder.objects.select_related('vendor').filter(pk=include))
    ids = [o.pk for o in orders]
    # Counted for these orders only (counting every order made the picker slow).
    pre = dict(PreprocessingRow.objects.filter(purchase_order_id__in=ids).values('purchase_order_id')
               .annotate(n=Count('id')).values_list('purchase_order_id', 'n'))
    checked = set(ItemCheckIn.objects.filter(purchase_order_id__in=ids).values_list('purchase_order_id', flat=True).distinct())
    out = []
    for o in orders:
        status = prep_status(o, pre_rows=pre.get(o.pk, 0), checked_in=o.pk in checked)
        out.append({
            'id': o.pk, 'order_number': o.order_number, 'vendor': getattr(o.vendor, 'name', ''),
            'description': o.description, 'lines': pre.get(o.pk) or o.manifest_row_count or 0,
            'retail': float(o.retail_value or 0), 'cost': float(o.total_cost or 0),
            'created_at': o.created_at.isoformat() if o.created_at else None,
            'status': status, 'status_label': LABEL[status], 'old_way': bool(o.uses_legacy_processing),
            # The three dates a truck moves through: bought (ordered), preprocessed (sent to Processing), received.
            'bought': o.ordered_date.isoformat() if o.ordered_date else None,
            'preprocessed': timezone.localtime(o.finalized_at).date().isoformat() if o.finalized_at else None,
            'received': o.delivered_date.isoformat() if o.delivered_date else None,
        })
    return out


def raw_manifest(order) -> dict:
    """The uploaded manifest as it is: headers in the file's order, one row per file row, values untouched."""
    from apps.inventory.models import PreprocessingRow

    rows = list(PreprocessingRow.objects.filter(purchase_order=order).order_by('row_number')
                .values_list('row_number', 'raw_row'))
    headers = [str(h) for h in (order.manifest_headers or [])]
    if not headers:  # an old upload without saved headers: the keys of the rows, first seen first
        seen: dict[str, None] = {}
        for _n, raw in rows[:200]:
            for h in (raw or {}):
                seen.setdefault(str(h), None)
        headers = list(seen)
    return {
        'order_id': order.pk,
        'filename': order.manifest_filename or '',
        'uploaded_at': order.manifest_uploaded_at.isoformat() if order.manifest_uploaded_at else None,
        'headers': headers,
        'rows': [{'row': n, 'values': [(raw or {}).get(h, '') for h in headers]} for n, raw in rows],
        'has_file': bool(order.manifest_id),
    }


# -- Standard (Bill 2026-12-02): our fixed columns, filled by mapping and rules only. No AI, nothing saved. ----------

STANDARD_COLS = (  # key, label, the mapping field it reads ('' when a rule makes it)
    ('qty', 'Qty', 'qty'), ('pack', 'Pack', ''), ('retail', 'Retail', 'retail'), ('ext', 'Ext. retail', 'ext_retail'),
    ('title', 'Title', 'title'), ('brand', 'Brand', 'brand'), ('model', 'Model', 'model'),
    ('category', 'Category', 'category'), ('subcategory', 'Subcategory', 'subcategory'),
    ('condition', 'Condition', 'condition'), ('upc', 'UPC', 'upc'), ('item_number', 'Item #', 'item_number'),
    ('pallet', 'Pallet', 'pallet'),
)
PALLET_HEADERS = ('pallet id', 'pallet', 'pallet #', 'pallet number', 'pallet no')


def _money_text(d) -> str:
    return f'{d:.2f}' if d is not None else ''


def standard_manifest(order, columns: dict[str, str] | None = None) -> dict:
    """Every manifest row in our columns. `columns` (field -> seller header) overrides the columns found by name,
    for a person trying another mapping. Each changed cell says which rule changed it, why, and what it was."""
    from apps.inventory.cleanup_condition import normalize_cleanup_condition
    from apps.prep_steps.models import PrepLine
    from apps.prep_steps.services import load as L
    from apps.prep_steps.services import rules as R

    raw = raw_manifest(order)
    headers = raw['headers']
    cols = L.find_columns(headers)
    by_key = {L._key(h): h for h in headers}
    pallet = next((by_key[k] for k in PALLET_HEADERS if k in by_key), '')
    if pallet:
        cols['pallet'] = pallet
    for field, header in (columns or {}).items():
        if field in L.COLUMNS or field == 'pallet':
            if header in headers:
                cols[field] = header
            elif not header:
                cols.pop(field, None)

    lines: list = []
    raws: dict[int, dict] = {}
    for r in raw['rows']:
        n = r['row']
        values = dict(zip(headers, r['values']))
        raws[n] = values
        x = PrepLine(row_number=n, **L._line_from_raw(values, cols))
        x.pk = n  # the rules key their changes by pk; nothing here is saved
        x.title, x.brand, x.model, x.qty, x.sources = x.src_title[:300], x.src_brand, x.src_model, x.src_qty, {}
        lines.append(x)
    by_n = {x.pk: x for x in lines}
    marks: dict[int, dict[str, dict]] = {x.pk: {} for x in lines}

    def apply(rule: str, changes: list[dict]):
        for c in changes:
            x = by_n.get(c['line'])
            if x is None:
                continue
            old = getattr(x, c['field'], None)
            setattr(x, c['field'], c['new'])
            if c.get('reason') and str(old or '') != str(c['new'] or ''):
                marks[x.pk][c['field']] = {'rule': rule, 'why': c['reason'], 'was': str(old or '')}

    apply('Clean titles', R.rule_clean_titles(lines))
    apply('Brand from title', R.rule_brands(lines))
    apply('Category by rule', R.rule_category(lines))
    apply('Read packs', R.rule_packs(lines))

    rows = []
    for x in lines:
        v = raws[x.pk]
        m = marks[x.pk]
        # Text the file had with broken characters that Load put right.
        for field in ('title', 'brand', 'model'):
            src = ' '.join(str(v.get(cols.get(field, ''), '') or '').split())
            if field not in m and src and getattr(x, f'src_{field}') != src:
                m[field] = {'rule': 'Fix characters', 'why': 'Broken characters from the file put right', 'was': src}
        cond = normalize_cleanup_condition(x.src_condition) or x.src_condition
        if x.src_condition and cond != x.src_condition:
            m['condition'] = {'rule': 'Condition words', 'why': 'Seller condition in our words', 'was': x.src_condition}
        ext = x.src_ext_retail
        if ext is None and x.src_retail is not None:
            ext = x.src_retail * x.src_qty
            m['ext'] = {'rule': 'Qty x retail', 'why': 'The file has no ext. retail', 'was': ''}
        upc_raw = str(v.get(cols.get('upc', ''), '') or '').strip() if cols.get('upc') else ''
        if upc_raw and not x.upc:
            m['upc'] = {'rule': 'Drop bad UPC', 'why': 'Not 8 to 14 digits', 'was': upc_raw}
        elif x.upc and L.upc_rounded(x.upc):
            m['upc'] = {'rule': 'Rounded UPC', 'why': 'The spreadsheet rounded it: not used to match', 'was': upc_raw}
        pack = R.pack_words(x.unit_count, x.unit_name, x.pack_units)
        if pack and 'unit_count' in m:
            m['pack'] = {'rule': 'Read packs', 'why': m['unit_count']['why'], 'was': ''}
        vals = {
            'qty': str(x.qty), 'pack': pack, 'retail': _money_text(x.src_retail), 'ext': _money_text(ext),
            'title': x.title, 'brand': x.brand, 'model': x.model, 'category': x.category, 'subcategory': x.subcategory,
            'condition': cond or '', 'upc': x.upc, 'item_number': x.item_number,
            'pallet': str(v.get(cols['pallet'], '') or '') if cols.get('pallet') else '',
        }
        rows.append({'row': x.pk, 'values': [vals[k] for k, _l, _f in STANDARD_COLS],
                     'marks': {k: m[k] for k, _l, _f in STANDARD_COLS if k in m}})
    return {
        'order_id': order.pk,
        'headers': [label for _k, label, _f in STANDARD_COLS],
        'keys': [k for k, _l, _f in STANDARD_COLS],
        # Where each column comes from: the seller header it reads, or the rule that makes it.
        'sources': [cols.get(f, '') if f else '' for _k, _l, f in STANDARD_COLS],
        'fields': [f for _k, _l, f in STANDARD_COLS],
        'seller_headers': headers,
        'rows': rows,
        'has_file': raw['has_file'],
    }
