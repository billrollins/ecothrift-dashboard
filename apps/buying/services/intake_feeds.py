"""
Grok intake, feeds (b) live lots and (c) bids, and the clean-up of stored file text (Dash #321).

Same rules as ``intake.py`` (the orders feed): Dash makes no B-Stock call here, every file is
saved and logged before it is read, loading is idempotent and keyed on B-Stock's own ids, and a
file is untrusted input.

- **Live lots** are the lots of the sellers B-Stock shows only to a signed-in buyer (Costco),
  which Dash's own public search cannot see. A lots file writes the market facts of such a lot
  onto ``buying_auction`` the way the signed-in sweep did: title, retail, units, pallets, city,
  end time, current bid, Buy Now. It never writes the owner's side of a lot (max bid, notes,
  overrides, archive, results, the PO link) or its freight fields: the shipping figure B-Stock
  shows on a listing is kept on Grok's side (``IntakeLot``) and only shown. A lot that is closed,
  archived, has a result or is linked to a PO is not touched. An end time Grok marks approximate
  never replaces one Dash read itself. An odd value refuses the whole record. Every change is
  logged (``IntakeLotChange``: which file, when, old and new). A lot's link is built from its
  listing id, never taken from the file. A listing Dash holds under a public seller is refused.
- **A lot's manifest** (B-Stock's Download CSV, unchanged) goes through the existing
  ``process_manifest_upload`` only when the lot has no manifest lines: it never replaces one.
  A file never starts an AI step: a CSV layout Dash does not know is held for the owner's click.
- **Bids** are B-Stock's side of each bid, stored in ``IntakeBid`` and shown beside the Dash lot
  when the listing id matches. Nothing in Dash's own bids, results or max bids changes.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.buying.models import (
    Auction, AuctionSnapshot, IntakeBid, IntakeLot, IntakeLotChange, IntakeOrder, IntakeUpload, ManifestRow,
    Marketplace, Outcome, WatchlistEntry,
)
from apps.buying.services import intake
from apps.buying.services.intake import FieldError, IntakeError

logger = logging.getLogger(__name__)

MAX_LOTS_PER_FILE = 1000
MAX_BIDS_PER_FILE = 2000
STALE_SLACK = timedelta(minutes=1)


# ── Live lots (JSON) ─────────────────────────────────────────────────────────

LOT_ALIASES: dict[str, tuple[str, ...]] = {
    'listing_id': ('listing_id', 'listing', 'id'),
    'seller': ('seller', 'seller_name', 'marketplace'),
    'title': ('title', 'listing_title'),
    'retail': ('retail', 'ext_retail', 'retail_value'),
    'units': ('units', 'unit_count', 'qty'),
    'pallets': ('pallets', 'pallet_count'),
    'city': ('city',),
    'state': ('state',),
    'ends_at': ('close_time_utc', 'close_time', 'end_time', 'ends_at'),
    'ends_approx': ('close_time_approx',),
    'current_bid': ('current_bid', 'current_price'),
    'buy_now_price': ('buy_now_price', 'buy_now'),
    'shown_shipping': ('shipping_quote', 'shipping', 'freight_quote', 'freight'),
    'captured_at': ('captured_at',),
}
_LOT_KEYS = intake.alias_keys(LOT_ALIASES)
# In Grok's file and of no use to Dash: read past without a word (the link is built from the id).
_LOT_KNOWN = {k for keys in _LOT_KEYS.values() for k in keys} | {intake._key(n) for n in ('lot_id', 'listing_url')}
STATE = re.compile(r'^[A-Za-z]{2,3}$')
MONEY_TEXT = re.compile(r'^\$?\s*\d[\d,]*(?:\.\d+)?$')
# A zero is not a reading: B-Stock shows a real figure or none.
NEVER_ZERO = {
    'retail': 'retail: 0 is not a retail value. Leave it out when B-Stock shows none.',
    'current_bid': 'current_bid: 0 is not a bid. Leave it out when B-Stock shows none.',
    'buy_now_price': 'buy_now_price: 0 is not a price. Leave it out when B-Stock shows none.',
    'units': 'units: 0 is not a count. Leave it out when B-Stock shows none.',
    'pallets': 'pallets: 0 is not a count. Leave it out when B-Stock shows none.',
}


def _moment(value: Any, field: str) -> datetime:
    """An ISO date and time; one with no zone is read as UTC (the field is asked for in UTC)."""
    if isinstance(value, (bool, dict, list, int, float)):
        raise FieldError(f'{field}: a date and time expected (2026-12-14T21:19:50Z).')
    s = intake.CONTROL.sub('', str(value)).strip()
    try:
        found = parse_datetime(s)
    except ValueError:
        found = None
    if found is None:
        raise FieldError(f'{field}: a date and time expected (2026-12-14T21:19:50Z).')
    if timezone.is_naive(found):
        found = found.replace(tzinfo=dt_timezone.utc)
    now = timezone.now()
    if found.year < 2015 or found > now + timedelta(days=730):
        raise FieldError(f'{field}: the year is out of range.')
    return found


def shipping_from(value: Any) -> Decimal | None:
    """The shipping figure B-Stock shows: a number, "$35.00", or "Free shipping" (0). Other words: none."""
    if value is None or isinstance(value, (bool, dict, list)):
        return None
    s = intake.CONTROL.sub('', str(value)).strip()
    if MONEY_TEXT.match(s):
        try:
            return intake._money(s, 'shipping_quote')
        except FieldError:
            return None
    if re.search(r'\bfree\b', s, re.IGNORECASE):
        return Decimal('0.00')
    return None


def clean_lot(record: Any, now: datetime | None = None) -> dict[str, Any]:
    """
    One live lot, checked. Returns only the fields the record carries. Raises ``FieldError`` for
    a value of the wrong type or an odd one (a zero, a bid above retail, a lot already ended):
    the whole record is then refused and nothing of it is written.
    """
    now = now or timezone.now()
    if not isinstance(record, dict):
        raise FieldError('A lot must be an object.')
    raw = intake._raw_fields(record, _LOT_KEYS)
    if 'listing_id' not in raw:
        raise FieldError("listing_id: B-Stock's listing id is required.")
    out: dict[str, Any] = {'listing_id': intake._plain_id(raw['listing_id'], 'listing_id')}
    if 'seller' in raw:
        out['seller'] = intake._text(raw['seller'], 'seller', 120)
    if 'title' in raw:
        out['title'] = intake._text(raw['title'], 'title', 500, cut=True)
    for field in ('retail', 'current_bid', 'buy_now_price'):
        if field in raw:
            out[field] = intake._money(raw[field], field)
    for field in ('units', 'pallets'):
        if field in raw:
            out[field] = intake._count(raw[field], field)
    for field, why in NEVER_ZERO.items():
        if field in out and not out[field]:
            raise FieldError(why)
    if 'retail' in out and 'current_bid' in out and out['current_bid'] > out['retail']:
        raise FieldError('current_bid: above the retail value.')
    if 'city' in raw:
        city = intake._text(raw['city'], 'city', 80)
        state = intake._text(raw.get('state', ''), 'state', 3) if 'state' in raw else ''
        if state and not STATE.match(state):
            raise FieldError('state: two letters expected.')
        out['origin_city'] = f'{city}, {state.upper()}' if state else city
    if 'ends_at' in raw:
        out['ends_at'] = _moment(raw['ends_at'], 'close_time_utc')
        if out['ends_at'] <= now:
            raise FieldError('close_time_utc: this lot has already ended.')
    if 'ends_approx' in raw:
        if not isinstance(raw['ends_approx'], bool):
            raise FieldError('close_time_approx: true or false expected.')
        out['ends_approx'] = raw['ends_approx']
    if 'captured_at' in raw:
        out['captured_at'] = _moment(raw['captured_at'], 'captured_at')
    if 'shown_shipping' in raw:
        shown = shipping_from(raw['shown_shipping'])
        if shown is not None:
            out['shown_shipping'] = shown
    return out


def signed_in_sellers() -> list[Marketplace]:
    return list(Marketplace.objects.filter(is_active=True, requires_login=True).order_by('pk'))


def _seller_for(name: str, sellers: list[Marketplace]) -> Marketplace:
    """The signed-in seller a lot belongs to. A lot of any other seller is refused."""
    if not sellers:
        raise FieldError('Dash has no seller that needs a signed-in buyer.')
    if not name:
        if len(sellers) == 1:
            return sellers[0]
        raise FieldError('seller: required (more than one seller needs a signed-in buyer).')
    wanted = intake._key(name)
    for mp in sellers:
        if intake._key(mp.name) in wanted or intake._key(mp.slug) in wanted:
            return mp
    raise FieldError(f"seller: Dash reads {name}'s lots from B-Stock's public list itself. Send only {sellers[0].name} lots.")


def _records(upload: IntakeUpload, text: str, key: str, limit: int, word: str) -> list[Any]:
    try:
        doc = json.loads(text)
    except (ValueError, RecursionError):
        intake._reject(upload, 'The file is not valid JSON.')
    records = doc.get(key) if isinstance(doc, dict) else doc
    if not isinstance(records, list):
        intake._reject(upload, f'Send a list of {word}.')
    if len(records) > limit:
        intake._reject(upload, f'Too many {word} in one file ({len(records)}; the limit is {limit}).', code='too_many')
    return records


def _side(a: Auction) -> IntakeLot | None:
    """Grok's side of a lot, when a file ever carried it."""
    return getattr(a, 'intake_lot', None)


def _has_freight(a: Auction) -> bool:
    """Dash holds freight for the lot in its own fields. What a file showed for shipping never counts."""
    return a.shipping_quote is not None or a.shipping_override is not None


def _has_result(a: Auction) -> bool:
    """Dash holds a result for the lot: an outcome, or the watchlist says won or lost."""
    flag = getattr(a, 'has_result', None)
    if flag is None:  # not read with `_lots_held`: look it up
        flag = Outcome.objects.filter(auction_id=a.pk).exists() or WatchlistEntry.objects.filter(
            auction_id=a.pk, status__in=[WatchlistEntry.STATUS_WON, WatchlistEntry.STATUS_LOST],
        ).exists()
    return bool(flag)


def _locked(a: Auction) -> str:
    """Why no file may touch this lot ('' when it may): Dash's own state of it stands."""
    if a.status in (Auction.STATUS_CLOSED, Auction.STATUS_CANCELLED):
        return 'Dash holds this lot as closed. Nothing changed.'
    if a.archived_at is not None:
        return 'This lot is archived in Dash. Nothing changed.'
    if a.purchase_order_id is not None:
        return 'This lot is linked to a purchase order in Dash. Nothing changed.'
    if _has_result(a):
        return 'Dash holds a result (won or lost) for this lot. Nothing changed.'
    return ''


def _show(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


LOT_FIELDS = (
    ('title', 'title'), ('retail', 'total_retail_value'), ('units', 'lot_size'), ('pallets', 'pallet_count'),
    ('origin_city', 'origin_city'), ('current_bid', 'current_price'), ('buy_now_price', 'buy_now_price'),
)


def _apply_lot(
    a: Auction | None, mp: Marketplace, row: dict[str, Any], upload: IntakeUpload, now: datetime,
) -> tuple[Auction, str]:
    """
    Market facts of one lot onto its ``Auction`` row (made when Dash does not hold it), never the
    owner's side. Every change is written to ``IntakeLotChange`` (which file, when, old and new).
    Raises ``FieldError`` before anything is saved when the result would be odd.
    """
    made = a is None
    side = None if made else _side(a)
    if made:
        if 'ends_at' not in row:
            raise FieldError('close_time_utc: required for a lot Dash does not hold yet.')
        lid = row['listing_id']
        a = Auction(
            marketplace=mp, external_id=lid, url=f'https://bstock.com/buy/listings/details/{lid}',
            seller_id=mp.external_id or None, first_seen_at=now, status=Auction.STATUS_OPEN,
        )
    old_price = a.current_price
    changes: dict[str, list[str | None]] = {}

    def put(field: str, value: Any) -> None:
        old = getattr(a, field)
        if old != value:
            changes[field] = [_show(old), _show(value)]
            setattr(a, field, value)

    for src, dest in LOT_FIELDS:
        if src in row:
            put(dest, row[src])
    # The end time. Grok marks its own approximate: such a time never replaces one Dash read itself
    # (an end time on the lot that no file wrote).
    approx = row.get('ends_approx', True)
    wrote_end = False
    if 'ends_at' in row and a.end_time != row['ends_at']:
        dash_read_it = not made and a.end_time is not None and (side is None or side.end_time_written != a.end_time)
        if not (dash_read_it and approx):
            put('end_time', row['ends_at'])
            wrote_end = True
    if a.end_time is None or a.end_time <= now:
        raise FieldError('This lot has ended in Dash. Nothing changed.')
    if a.current_price is not None and a.total_retail_value and a.current_price > a.total_retail_value:
        raise FieldError('current_bid: above the retail value Dash holds for this lot.')

    if side is None:
        side = IntakeLot(listing_id=a.external_id, made_by_file=made, first_upload=upload)
    if wrote_end:
        side.end_time_written = a.end_time
        side.end_approx = approx
    elif 'ends_approx' in row and side.end_time_written == a.end_time and side.end_approx != approx:
        changes['end_approx'] = [_show(side.end_approx), _show(approx)]
        side.end_approx = approx
    # What B-Stock shows for shipping is kept on Grok's side only: it is not pallet freight, and the
    # lot's own freight fields feed the max-bid math.
    if 'shown_shipping' in row and side.shown_shipping != row['shown_shipping']:
        changes['shown_shipping'] = [_show(side.shown_shipping), _show(row['shown_shipping'])]
        side.shown_shipping = row['shown_shipping']

    wrote = [f for f in changes if f not in ('end_approx', 'shown_shipping')]
    # When B-Stock was read, not when the file reached Dash: a reading hours old is not a fresh one.
    read_at = min(row.get('captured_at') or now, now)
    if a.last_updated_at is None or read_at > a.last_updated_at:
        a.last_updated_at = read_at
        wrote.append('last_updated_at')
    if a.last_listed_at is None or read_at > a.last_listed_at:
        a.last_listed_at = read_at  # the live list shows lots listed in the last few hours
        wrote.append('last_listed_at')
    a.time_remaining_seconds = int((a.end_time - now).total_seconds())
    wrote.append('time_remaining_seconds')
    if made:
        a.save()
    else:
        a.save(update_fields=wrote)  # only these columns: the owner's side of the row is never written
    side.auction = a
    side.captured_at = read_at
    side.seen_at = now
    if made or changes:
        side.changed_at = now
        side.last_upload = upload
    side.save()
    if made or changes:
        IntakeLotChange.objects.create(lot=side, upload=upload, at=now, made=made, fields=changes)
    if a.current_price is not None and (made or old_price != a.current_price):
        AuctionSnapshot.objects.create(
            auction=a, price=a.current_price, bid_count=a.bid_count, time_remaining_seconds=a.time_remaining_seconds,
        )
    return a, ('new' if made else 'changed' if changes else 'same')


def _lots_held(listing_ids: list[str]):
    return (
        Auction.objects.filter(external_id__in=listing_ids)
        .select_related('intake_lot')
        .annotate(
            has_rows=Exists(ManifestRow.objects.filter(auction_id=OuterRef('pk'))),
            has_result=Exists(Outcome.objects.filter(auction_id=OuterRef('pk'))) | Exists(
                WatchlistEntry.objects.filter(
                    auction_id=OuterRef('pk'), status__in=[WatchlistEntry.STATUS_WON, WatchlistEntry.STATUS_LOST],
                )
            ),
        )
    )


def load_lots(*, raw: bytes, user, via: str, filename: str = '') -> dict[str, Any]:
    """One live-lots file: logged, checked, then each lot's market facts are stored or refreshed."""
    upload, text = intake.receive(
        kind=IntakeUpload.KIND_LOTS, raw=raw, user=user, via=via, filename=filename, max_bytes=intake.MAX_JSON_BYTES,
    )
    if text is None:
        return intake._upload_out(upload, detail='This exact file was loaded before. Nothing changed.')
    records = _records(upload, text, 'lots', MAX_LOTS_PER_FILE, 'lots')
    sellers = signed_in_sellers()
    now = timezone.now()
    errors: list[dict[str, str]] = []
    ignored: set[str] = set()
    cleaned: dict[str, tuple[dict[str, Any], Marketplace]] = {}
    for i, record in enumerate(records, start=1):
        label = f'#{i}'
        try:
            if isinstance(record, dict):
                ignored |= intake.unknown_fields(record, _LOT_KNOWN)
                guess = intake._raw_fields(record, _LOT_KEYS).get('listing_id')
                if guess is not None:
                    label = intake._text(guess, 'listing_id', 40, cut=True) or label
            row = clean_lot(record, now)
            cleaned[row['listing_id']] = (row, _seller_for(row.get('seller', ''), sellers))
        except FieldError as exc:
            errors.append({'record': label, 'reason': str(exc)})

    counts = {'records': len(records), 'new': 0, 'changed': 0, 'same': 0, 'older': 0, 'rejected': 0}
    results: list[dict[str, Any]] = []
    held = {(a.marketplace_id, a.external_id): a for a in _lots_held(list(cleaned))}
    elsewhere = {ext for (_mp, ext) in held}
    for lid, (row, mp) in cleaned.items():
        a = held.get((mp.pk, lid))
        if a is None and lid in elsewhere:
            errors.append({'record': lid, 'reason': 'Dash holds this listing under another seller and reads it itself.'})
            continue
        locked = _locked(a) if a is not None else ''
        if locked:
            errors.append({'record': lid, 'reason': locked})
            continue
        captured = row.get('captured_at')
        if a is not None and captured and a.last_updated_at and captured < a.last_updated_at - STALE_SLACK:
            result = 'older'  # Dash has a later reading of this lot: an earlier one never goes on top
        else:
            try:
                with transaction.atomic():
                    a, result = _apply_lot(a, mp, row, upload, now)
            except FieldError as exc:
                errors.append({'record': lid, 'reason': str(exc)})
                continue
        counts[result] += 1
        results.append({
            'listing_id': lid, 'result': result,
            'manifest': bool(a.has_manifest or getattr(a, 'has_rows', False)), 'freight': _has_freight(a),
        })
    counts['rejected'] = len(errors)
    status = IntakeUpload.STATUS_LOADED
    if errors:
        status = IntakeUpload.STATUS_PARTLY if results else IntakeUpload.STATUS_REJECTED
    if ignored:
        counts['ignored_fields'] = len(ignored)
        errors = [*errors, intake.ignored_note(ignored)]
    intake._finish(upload, status, counts, errors)
    out = intake._upload_out(upload)
    out['results'] = results
    return out


def _lot_for(listing_id: str) -> Auction | None:
    """The Dash lot with this listing id; a signed-in seller's lot first."""
    return (
        Auction.objects.filter(external_id=listing_id)
        .select_related('marketplace')
        .order_by('-marketplace__requires_login', '-pk')
        .first()
    )


LAYOUT_NOT_KNOWN = 'Dash does not know this manifest layout yet. It holds the file; do not send it again.'


def _run_manifest(upload: IntakeUpload, auction: Auction, text: str, counts: dict[str, Any]) -> tuple[bool, str, str]:
    """The existing loader on one logged file. Returns (loaded, code, detail)."""
    from apps.buying.services.manifest_upload import process_manifest_upload

    lid = upload.subject
    try:
        body, code = process_manifest_upload(auction, text, upload.filename or f'bstock-{lid}.csv')
    except Exception as exc:  # noqa: BLE001 - the existing loader failed: log the file, say so plainly
        logger.exception('Grok intake: manifest for listing %s did not load', lid)
        return False, 'error', f'The manifest did not load: {type(exc).__name__}.'
    if code != 200:
        why = str(body.get('code') or 'bad_file')
        if why in ('unknown_template', 'template_not_reviewed'):
            return False, why, 'Dash could not work out this manifest layout.'
        return False, why, intake._text(body.get('detail', 'The manifest did not load.'), 'detail', 300, cut=True)
    counts['lines'] = int(body.get('rows_saved') or 0)
    intake._finish(upload, IntakeUpload.STATUS_LOADED, counts, [])
    return True, '', f"Manifest loaded for {lid}: {counts['lines']:,} lines."


def load_lot_manifest(*, listing_id: str, raw: bytes, user, via: str, filename: str = '') -> dict[str, Any]:
    """
    One lot's manifest file (B-Stock's Download CSV, unchanged): logged, checked, then loaded by
    the same code as a staff upload on the lot's page. Never replaces manifest lines a lot has,
    and never touches a lot Dash holds as finished (the same lock as a lots file).

    A file never starts the AI layout step: when Dash does not know the CSV's layout the file is
    logged and held ("Layout not known") until the owner clicks Learn layout on the Files view.
    """
    from apps.buying.services.manifest_template import detect_template, parse_csv_dict_rows

    try:
        lid = intake._plain_id(listing_id, 'listing_id')
    except FieldError as exc:
        raise IntakeError(str(exc), code='bad_lot') from exc
    upload, text = intake.receive(
        kind=IntakeUpload.KIND_LOT_MANIFEST, raw=raw, user=user, via=via, filename=filename, subject=lid,
        max_bytes=intake.MAX_MANIFEST_BYTES,
    )
    if text is None:
        return intake._upload_out(upload, detail='This exact file was loaded before. Nothing changed.')
    auction = _lot_for(lid)
    if auction is None:
        intake._reject(upload, f'Dash does not know listing {lid}. Send the lot first.', code='unknown_lot', status=404)
    finished = _locked(auction)
    if finished:
        upload.raw = ''
        upload.save(update_fields=['raw'])
        intake._reject(upload, finished, code='lot_finished')
    try:
        header, rows = intake.parse_manifest(text)
    except IntakeError as exc:
        intake._reject(upload, str(exc), code=exc.code)
    counts = {'records': 1, 'lines': len(rows), 'columns': len([h for h in header if h])}
    if auction.manifest_rows.exists():
        upload.raw = ''
        upload.save(update_fields=['raw'])
        intake._finish(upload, IntakeUpload.STATUS_SKIPPED, counts, [])
        return intake._upload_out(upload, detail=f'Dash already has the manifest for {lid}. Nothing changed.')
    waiting = (
        IntakeUpload.objects.filter(
            kind=IntakeUpload.KIND_LOT_MANIFEST, sha256=upload.sha256, subject=lid, status=IntakeUpload.STATUS_HELD,
        ).exclude(raw='').exclude(pk=upload.pk).order_by('pk').first()
    )
    if waiting is not None:
        upload.raw = ''
        upload.duplicate_of = waiting
        upload.save(update_fields=['raw', 'duplicate_of'])
        intake._finish(upload, IntakeUpload.STATUS_DUPLICATE, {'records': 0, 'same_file_as': waiting.pk}, [])
        return intake._upload_out(upload, detail='Dash already holds this exact file. Nothing changed.')
    try:
        columns, _rows = parse_csv_dict_rows(text)
    except Exception:  # noqa: BLE001 - the same reader the loader uses; a file it cannot read has no known layout
        columns = []
    layout = detect_template(auction.marketplace, list(columns)) if columns else None
    if layout is None or not layout.is_reviewed:
        intake._finish(upload, IntakeUpload.STATUS_HELD, counts, [{'record': lid, 'reason': LAYOUT_NOT_KNOWN}])
        return intake._upload_out(upload, detail=LAYOUT_NOT_KNOWN)
    loaded, code, detail = _run_manifest(upload, auction, text, counts)
    if not loaded:
        intake._reject(upload, detail, code=code)
    return intake._upload_out(upload, detail=detail)


def learn_layout(upload_id: int) -> dict[str, Any]:
    """
    The owner's click on a held manifest: the existing loader runs on the kept file, and that
    loader works out a layout it does not know (Settings > AI, Manifest template) the way a staff
    upload on the lot's page does. Never by token.
    """
    upload = IntakeUpload.objects.filter(pk=upload_id, kind=IntakeUpload.KIND_LOT_MANIFEST).first()
    if upload is None:
        raise IntakeError('No such file.', code='not_found', status=404)
    if upload.status != IntakeUpload.STATUS_HELD:
        raise IntakeError('This file is not waiting for a layout.', code='not_held')
    if not upload.raw:
        raise IntakeError("The file's text is no longer kept. It has to be sent again.", code='gone')
    auction = _lot_for(upload.subject)
    if auction is None:
        raise IntakeError(f'Dash does not know listing {upload.subject}.', code='unknown_lot', status=404)
    finished = _locked(auction)
    if finished:  # the lot closed, was won or went onto a PO while the file waited: the file is let go
        upload.raw = ''
        upload.save(update_fields=['raw'])
        intake._reject(upload, finished, code='lot_finished')
    counts = dict(upload.counts or {})
    if auction.manifest_rows.exists():
        upload.raw = ''
        upload.save(update_fields=['raw'])
        intake._finish(upload, IntakeUpload.STATUS_SKIPPED, counts, [])
        return intake._upload_out(upload, detail=f'Dash already has the manifest for {upload.subject}. Nothing changed.')
    loaded, code, detail = _run_manifest(upload, auction, upload.raw, counts)
    if not loaded:
        upload.errors = [{'record': upload.subject, 'reason': detail}]
        upload.save(update_fields=['errors'])
        raise IntakeError(detail, code=code)
    return intake._upload_out(upload, detail=detail)


def _live_signed_in_lots(limit: int):
    now = timezone.now()
    return (
        Auction.objects.filter(
            marketplace__requires_login=True, marketplace__is_active=True,
            status__in=[Auction.STATUS_OPEN, Auction.STATUS_CLOSING], end_time__gt=now, archived_at__isnull=True,
        )
        .annotate(has_rows=Exists(ManifestRow.objects.filter(auction_id=OuterRef('pk'))))
        .select_related('marketplace', 'intake_lot')
        .order_by('end_time', 'pk')[:limit]
    )


def lots_in_dash(limit: int = 600) -> list[dict[str, Any]]:
    """For Grok's read: the live lots of signed-in sellers Dash holds. Ids and yes/no only."""
    return [
        {'listing_id': a.external_id, 'manifest': bool(a.has_manifest or a.has_rows), 'freight': _has_freight(a)}
        for a in _live_signed_in_lots(limit)
    ]


def lots_payload(limit: int = 600) -> dict[str, Any]:
    """The page's Lots view: the live lots of signed-in sellers, as last read."""
    rows = []
    with_manifest = shipping_shown = ending = 0
    day = timezone.now() + timedelta(hours=24)
    for a in _live_signed_in_lots(limit):
        side = _side(a)
        manifest = bool(a.has_manifest or a.has_rows)
        shown = side.shown_shipping if side is not None else None
        with_manifest += manifest
        shipping_shown += shown is not None
        ending += a.end_time <= day
        rows.append({
            'auction_id': a.pk,
            'listing_id': a.external_id,
            'seller': a.marketplace.name,
            'title': a.title,
            'units': a.lot_size,
            'pallets': a.pallet_count,
            'retail': intake._money_out(a.total_retail_value),
            'current_bid': intake._money_out(a.current_price),
            'buy_now_price': intake._money_out(a.buy_now_price),
            'shown_shipping': intake._money_out(shown),
            'ends_at': a.end_time.isoformat() if a.end_time else None,
            # Grok's own end time, marked approximate, still stands (Dash has read none itself).
            'ends_approx': bool(side is not None and side.end_approx and side.end_time_written == a.end_time),
            'manifest': manifest,
        })
    last = (
        IntakeUpload.objects.filter(kind__in=[IntakeUpload.KIND_LOTS, IntakeUpload.KIND_LOT_MANIFEST])
        .order_by('-received_at').values_list('received_at', flat=True).first()
    )
    return {
        'counts': {
            'live': len(rows), 'with_manifest': with_manifest, 'shipping_shown': shipping_shown,
            'ending_24h': ending, 'last_file_at': last.isoformat() if last else None,
        },
        'lots': rows,
    }


# ── Bids (JSON) ──────────────────────────────────────────────────────────────

BID_ALIASES: dict[str, tuple[str, ...]] = {
    'listing_id': ('listing_id', 'listing'),
    'seller': ('seller', 'seller_name', 'marketplace'),
    'title': ('title', 'listing_title'),
    'max_bid': ('my_max_bid', 'max_bid', 'my_bid'),
    'winning_bid': ('winning_bid', 'won_at_amount', 'sold_for'),
    'result': ('result', 'outcome', 'status'),
    'close_date': ('close_date', 'closed_date', 'end_date'),
}
_BID_KEYS = intake.alias_keys(BID_ALIASES)
_BID_KNOWN = {k for keys in _BID_KEYS.values() for k in keys} | {intake._key(n) for n in ('close_time', 'listing_url')}
RESULT_WORDS = {
    'won': IntakeBid.RESULT_WON, 'win': IntakeBid.RESULT_WON,
    'lost': IntakeBid.RESULT_LOST, 'loss': IntakeBid.RESULT_LOST, 'outbid': IntakeBid.RESULT_LOST,
    'open': IntakeBid.RESULT_OPEN, 'winning': IntakeBid.RESULT_OPEN, 'active': IntakeBid.RESULT_OPEN,
    'live': IntakeBid.RESULT_OPEN,
}
BID_FIELDS = ('listing_id', 'seller', 'title', 'max_bid', 'winning_bid', 'result', 'close_date')


def clean_bid(record: Any) -> dict[str, Any]:
    """One bid, checked, with the key it is stored under. Raises ``FieldError``."""
    if not isinstance(record, dict):
        raise FieldError('A bid must be an object.')
    raw = intake._raw_fields(record, _BID_KEYS)
    out: dict[str, Any] = {}
    if 'listing_id' in raw:
        out['listing_id'] = intake._plain_id(raw['listing_id'], 'listing_id')
    if 'seller' in raw:
        out['seller'] = intake._text(raw['seller'], 'seller', 120)
    if 'title' in raw:
        out['title'] = intake._text(raw['title'], 'title', 500, cut=True)
    for field in ('max_bid', 'winning_bid'):
        if field in raw:
            out[field] = intake._money(raw[field], field)
    if 'result' in raw:
        word = intake._text(raw['result'], 'result', 20).lower()
        if word not in RESULT_WORDS:
            raise FieldError('result: won, lost or open expected.')
        out['result'] = RESULT_WORDS[word]
    if 'close_date' in raw:
        out['close_date'] = intake._date(raw['close_date'], 'close_date')
    if out.get('listing_id'):
        out['key'] = out['listing_id']
    elif out.get('title') and out.get('close_date'):
        # B-Stock's bids page shows no listing id on a lost bid: seller, title and close date name it.
        name = f"{out.get('seller', '').lower()}|{out['title'].lower()}|{out['close_date'].isoformat()}"
        out['key'] = 'h:' + hashlib.sha256(name.encode('utf-8')).hexdigest()[:40]
    else:
        raise FieldError('listing_id: required; without it send title and close_date.')
    return out


def load_bids(*, raw: bytes, user, via: str, filename: str = '') -> dict[str, Any]:
    """One bids file: logged, checked, then B-Stock's side of each bid is stored or refreshed."""
    upload, text = intake.receive(
        kind=IntakeUpload.KIND_BIDS, raw=raw, user=user, via=via, filename=filename, max_bytes=intake.MAX_JSON_BYTES,
    )
    if text is None:
        return intake._upload_out(upload, detail='This exact file was loaded before. Nothing changed.')
    records = _records(upload, text, 'bids', MAX_BIDS_PER_FILE, 'bids')
    errors: list[dict[str, str]] = []
    ignored: set[str] = set()
    cleaned: dict[str, dict[str, Any]] = {}
    for i, record in enumerate(records, start=1):
        try:
            if isinstance(record, dict):
                ignored |= intake.unknown_fields(record, _BID_KNOWN)
            row = clean_bid(record)
            cleaned[row['key']] = row
        except FieldError as exc:
            errors.append({'record': f'#{i}', 'reason': str(exc)})

    counts = {'records': len(records), 'new': 0, 'changed': 0, 'same': 0, 'rejected': len(errors)}
    now = timezone.now()
    with transaction.atomic():
        existing = {b.key: b for b in IntakeBid.objects.select_for_update().filter(key__in=list(cleaned))}
        for key, row in cleaned.items():
            bid = existing.get(key)
            if bid is None:
                bid = IntakeBid(key=key, first_upload=upload)
                result = 'new'
            else:
                result = 'same'
            changed = [f for f in BID_FIELDS if f in row and getattr(bid, f) != row[f]]
            for f in changed:
                setattr(bid, f, row[f])
            if result == 'same' and changed:
                result = 'changed'
            if result != 'same':
                bid.changed_at = now
                bid.last_upload = upload
            bid.seen_at = now
            bid.save()
            counts[result] += 1
    status = IntakeUpload.STATUS_LOADED
    if errors:
        status = IntakeUpload.STATUS_PARTLY if cleaned else IntakeUpload.STATUS_REJECTED
    if ignored:
        counts['ignored_fields'] = len(ignored)
        errors = [*errors, intake.ignored_note(ignored)]
    intake._finish(upload, status, counts, errors)
    return intake._upload_out(upload)


def bids_payload(limit: int = 600) -> dict[str, Any]:
    """The page's Bids view: B-Stock's bids, newest close first, with the Dash lot or PO when the id matches."""
    total = IntakeBid.objects.count()
    won = IntakeBid.objects.filter(result=IntakeBid.RESULT_WON).count()
    lost = IntakeBid.objects.filter(result=IntakeBid.RESULT_LOST).count()
    bids = list(IntakeBid.objects.order_by('-close_date', '-pk')[:limit])
    lots: dict[str, Auction] = {}
    ids = [b.listing_id for b in bids if b.listing_id]
    if ids:
        for a in Auction.objects.filter(external_id__in=ids).select_related('purchase_order'):
            lots.setdefault(a.external_id, a)
    # A win's order (from the orders feed) carries the same listing id: it names the PO the win became.
    orders = dict(IntakeOrder.objects.filter(listing_id__in=ids).values_list('listing_id', 'order_number')) if ids else {}
    order_pos = intake._known_po_numbers(list(orders.values()))
    rows = []
    for b in bids:
        a = lots.get(b.listing_id) if b.listing_id else None
        order_number = orders.get(b.listing_id, '') if b.listing_id else ''
        po = order_pos.get(order_number) or (a.purchase_order if a is not None else None)
        rows.append({
            'id': b.pk,
            'listing_id': b.listing_id,
            'seller': b.seller,
            'title': b.title,
            'max_bid': intake._money_out(b.max_bid),
            'winning_bid': intake._money_out(b.winning_bid),
            'result': b.result,
            'close_date': intake._day_out(b.close_date),
            'auction_id': a.pk if a is not None else None,
            'dash_max': intake._money_out(a.max_bid) if a is not None else None,
            'po_id': po.pk if po is not None else None,
            'po_number': po.order_number if po is not None else order_number,
        })
    last = (
        IntakeUpload.objects.filter(kind=IntakeUpload.KIND_BIDS)
        .order_by('-received_at').values_list('received_at', flat=True).first()
    )
    decided = won + lost
    return {
        'counts': {
            'bids': total, 'won': won, 'lost': lost,
            'win_rate': round(100 * won / decided) if decided else None,
            'last_file_at': last.isoformat() if last else None,
        },
        'bids': rows,
    }


# ── Clean-up of stored file text ─────────────────────────────────────────────

KEEP_REFUSED_DAYS = 7     # refused, repeated and not-needed files
KEEP_LOADED_DAYS = 30     # loaded JSON files (orders, lots, bids)
KEEP_LOT_MANIFEST_DAYS = 7    # a lot's manifest, loaded or still held for its layout
KEEP_LOT_CHANGE_DAYS = 90     # the trail of what each file changed on a lot (the row that made a lot stays)
KEEP_HELD_MANIFEST_DAYS = 180  # an order's manifest still waiting for its PO


def prune_raw(now: datetime | None = None) -> dict[str, int]:
    """
    Blank the stored text of files that are no longer needed. The log row stays (who, when, kind,
    size, sha256, counts, reasons), so the Files view and the same-file check keep working.
    An order's manifest is kept until its PO holds a manifest; one still unclaimed after 180 days
    is let go and the order asks for its manifest again.
    """
    now = now or timezone.now()
    has_text = IntakeUpload.objects.exclude(raw='')

    def older(days: int) -> Q:
        return Q(received_at__lt=now - timedelta(days=days))

    refused = has_text.filter(
        older(KEEP_REFUSED_DAYS),
        status__in=[IntakeUpload.STATUS_REJECTED, IntakeUpload.STATUS_DUPLICATE, IntakeUpload.STATUS_SKIPPED,
                    IntakeUpload.STATUS_RECEIVED],
    ).update(raw='')
    loaded = has_text.filter(
        older(KEEP_LOADED_DAYS), kind__in=[IntakeUpload.KIND_ORDERS, IntakeUpload.KIND_LOTS, IntakeUpload.KIND_BIDS],
    ).update(raw='')
    lot_manifests = has_text.filter(older(KEEP_LOT_MANIFEST_DAYS), kind=IntakeUpload.KIND_LOT_MANIFEST).update(raw='')

    order_manifests = 0
    held_ids = set(IntakeOrder.objects.exclude(manifest_upload=None).values_list('manifest_upload_id', flat=True))
    for upload in has_text.filter(kind=IntakeUpload.KIND_ORDER_MANIFEST).only('pk', 'received_at', 'subject'):
        if upload.pk not in held_ids:
            keep = False  # a later file took its place, or it was never held
        else:
            order = IntakeOrder.objects.filter(manifest_upload_id=upload.pk).first()
            po = intake._known_po_numbers([order.order_number]).get(order.order_number) if order else None
            on_po = po is not None and intake._po_has_manifest(po)
            expired = upload.received_at < now - timedelta(days=KEEP_HELD_MANIFEST_DAYS)
            keep = not on_po and not expired
            if not keep and order is not None:
                order.manifest_upload = None
                order.save(update_fields=['manifest_upload'])
            if expired and not on_po:
                # Let go unclaimed: "not needed" also lets the same file be taken again later.
                IntakeUpload.objects.filter(pk=upload.pk).update(status=IntakeUpload.STATUS_SKIPPED)
        if not keep and upload.received_at < now - timedelta(days=KEEP_REFUSED_DAYS):
            IntakeUpload.objects.filter(pk=upload.pk).update(raw='')
            order_manifests += 1
    lot_changes = IntakeLotChange.objects.filter(at__lt=now - timedelta(days=KEEP_LOT_CHANGE_DAYS), made=False).delete()[0]
    return {
        'refused': refused, 'loaded': loaded, 'lot_manifests': lot_manifests, 'order_manifests': order_manifests,
        'lot_changes': lot_changes,
    }
