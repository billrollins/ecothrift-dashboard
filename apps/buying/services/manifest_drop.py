"""Manifest files dropped on the Auctions page: find the file's lot, save its lines, price it in the background.

B-Stock's Download CSV names the file after the lot: ``BStock_<title>_Manifest (1).csv``, with the title cut at 128
characters and ``/`` and the like written as ``_``. The file is matched on that name. Walmart repeats titles, so the
file's own total retail picks between lots with the same one: a listing's retail is its manifest's total, within
``SAME_RETAIL`` on 29 of 32 stored lots. A name that fits with a total that does not comes back as a choice, and so do
two lots that fit equally; nothing is guessed. A renamed file is matched on its totals alone.

With a lot open on his screen, a renamed file is that lot's. B-Stock's own name goes to the lot it names (three files
dropped while one lot is open are three lots), and nowhere when Dash does not have that lot: a saved file replaces the
lot's lines. No B-Stock call, so no login is needed.
"""
from __future__ import annotations

import re
from datetime import timedelta
from typing import Any

from django.utils import timezone

from apps.buying.models import Auction
from apps.buying.services.manifest_template import parse_csv_dict_rows

MAX_BYTES = 20 * 1024 * 1024
LOOK_BACK = timedelta(days=3)  # a lot that just ended still takes its file (he may have won it)
SAME_RETAIL = 0.02
SAME_FILE = 0.0005  # a file with no lot's name on it: its total to the dollar, or another lot could be this close
MIN_NAME = 15  # a shorter title could be anything


class DropError(Exception):
    """Shown to the person as is."""


def _plain(text: str) -> str:
    return re.sub(r'[^a-z0-9]+', ' ', (text or '').lower()).strip()


def title_in(filename: str) -> str:
    """The lot title in B-Stock's file name, plain; '' for any other name."""
    stem = re.sub(r'\.csv$', '', (filename or '').replace('\\', '/').rsplit('/', 1)[-1], flags=re.I)
    m = re.match(r'^\s*B-?Stock_(.+?)_Manifest(?:\s*\(\d+\))*\s*$', stem, re.I)
    return _plain(m.group(1)) if m else ''


def totals(raw: bytes) -> dict[str, Any]:
    """{lines, units, retail} of a manifest file, from the columns Preprocessing knows."""
    from apps.prep_steps.services.load import find_columns, money, whole

    try:
        headers, rows = parse_csv_dict_rows(raw)
    except Exception as exc:
        raise DropError('That file is not a CSV Dash can read.') from exc
    cols = find_columns(headers)
    if not rows or not ({'retail', 'ext_retail'} & set(cols)):
        raise DropError('That file is not a B-Stock manifest: no retail column.')
    units, retail = 0, 0.0
    for row in rows:
        qty = whole(row.get(cols['qty'], '')) if 'qty' in cols else None
        qty = qty if qty and qty > 0 else 1
        ext = money(row.get(cols['ext_retail'], '')) if 'ext_retail' in cols else None
        unit = money(row.get(cols['retail'], '')) if 'retail' in cols else None
        units += qty
        retail += float(ext if ext else (unit or 0) * qty)
    return {'lines': len(rows), 'units': units, 'retail': round(retail, 2)}


def _off(auction: Auction, retail: float) -> float:
    """How far the file's total is from the listing's retail, as a share of it."""
    listed = float(auction.total_retail_value or 0)
    return abs(retail - listed) / listed if listed > 0 else 1.0


def _fits(auction: Auction, retail: float) -> bool:
    """The listing's retail is the file's total. A listing without one has only its name to go on."""
    return not auction.total_retail_value or _off(auction, retail) <= SAME_RETAIL


def find_lots(filename: str, file: dict[str, Any]) -> tuple[list[Auction], bool]:
    """(the lots this file can be for, best first; is it sure). Sure and one = it. Several, or only a name = he picks."""
    from apps.buying.services.lot_review import units_from_title

    now = timezone.now()
    lots = list(
        Auction.objects.filter(end_time__gt=now - LOOK_BACK, archived_at__isnull=True, marketplace__is_active=True)
        .exclude(listing_type__iexact=Auction.LISTING_TYPE_CONTRACT)
        .select_related('marketplace')
        .only('id', 'title', 'total_retail_value', 'end_time', 'marketplace__slug', 'marketplace__name')
    )
    name = title_in(filename)
    if len(name) >= MIN_NAME:
        lots = [a for a in lots if _plain(a.title).startswith(name)]
        fits = [a for a in lots if _fits(a, file['retail'])]
        if not fits:
            return sorted(lots, key=lambda a: (_off(a, file['retail']), a.end_time)), False
    else:
        fits = [
            a for a in lots
            if _off(a, file['retail']) <= SAME_FILE and units_from_title(a.title) in (None, file['units'])
        ]
    fits.sort(key=lambda a: (_off(a, file['retail']), a.end_time <= now, a.end_time))
    if len(fits) > 1 and _off(fits[0], file['retail']) < _off(fits[1], file['retail']) / 4 - 1e-9:
        return fits[:1], True
    return fits, True


def drop(raw: bytes, filename: str, auction: Auction | None = None) -> dict[str, Any]:
    """
    One file. ``{status, lot, lines, detail, choices}``: status is 'ok', 'choose' (several lots fit) or 'none'.
    ``auction`` = the lot open when he dropped it, or the one he picked from the choices.
    """
    from apps.buying.services.live_lots import clear_cache, short_title
    from apps.buying.services.lot_review import price_soon
    from apps.buying.services.manifest_upload import process_manifest_upload

    if len(raw) > MAX_BYTES:
        raise DropError('That file is over 20 MB.')
    file = totals(raw)

    def lot(a: Auction) -> dict[str, Any]:
        return {
            'id': a.pk, 'seller': a.marketplace.name, 'short_title': short_title(a.title),
            'retail': float(a.total_retail_value) if a.total_retail_value else None,
            'ends': a.end_time.isoformat() if a.end_time else None,
        }

    fits, sure = find_lots(filename, file)
    name = title_in(filename)
    if auction is not None and len(name) >= MIN_NAME:
        named = _plain(auction.title).startswith(name)
        its_total = _off(auction, file['retail']) <= SAME_RETAIL  # False for a listing without a retail: nothing says it is its file
        if not (named and _fits(auction, file['retail']) or not sure and (named or its_total)):
            auction = None  # another lot's file: its name or its total says so
    if auction is None:
        if len(fits) != 1 or not sure:
            return {
                'status': 'choose' if fits else 'none', 'lot': None, 'lines': file['lines'], 'retail': file['retail'],
                'choices': [lot(a) for a in fits[:8]],
                'detail': 'Which lot is it?' if fits else 'No lot in Dash fits this file.',
            }
        auction = Auction.objects.select_related('marketplace').get(pk=fits[0].pk)
    body, code = process_manifest_upload(auction, raw, filename, value=False)
    if body.get('code') in ('unknown_template', 'template_not_reviewed'):
        raise DropError('Dash could not tell what the columns of this manifest are. Drop it again.')
    if code != 200:
        raise DropError(str(body.get('detail') or 'Dash could not read that manifest.'))
    price_soon([auction.pk])
    clear_cache()
    return {
        'status': 'ok', 'lot': lot(auction), 'lines': body['rows_saved'], 'retail': file['retail'], 'choices': [], 'detail': '',
    }
