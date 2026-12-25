"""The price now: B-Stock's public search for the lot's seller, then the public auction state of the lot.

- **Search** (one call) carries the bid and the bid count of every lot of that seller.
- **Auction state** (one call for up to 25 lots) has no current bid, but it has the least B-Stock takes next
  (``next_bid``), the end time (a late bid moves it) and closed / cancelled.

Who asks (``look_at``, ``watch_last_minutes``):
- the lot window while it is open;
- the buyer's nags, once a minute in every open browser of his: his lots in their last ``LAST_MINUTES``;
- the Auctions page on screen: the same, and the shortlist's lots.
All of them go on past the end Dash knew until B-Stock says closed (at most ``live_lots.PAST_END``), because a late bid
moves the end. The last two run in a thread, so no answer waits for B-Stock. However many ask, B-Stock gets one look a
seller and one a lot per ``EVERY`` seconds (and one right after an end), and every call passes ``bstock_calls`` (kill
switch, hourly cap, back-off) and is logged.
Public calls only: a signed-in-only seller (Costco) gets the auction state and nothing else; his login is never used here.

``read_buy_now`` is the ten-minute check's: since 2026-11-24 search sends a lot's Buy Now window without its price, and
auction state still has it.
"""

from __future__ import annotations

import logging
import threading
from datetime import timedelta

from django.core.cache import cache
from django.db import close_old_connections, connections, transaction
from django.utils import timezone

from apps.buying.models import Auction, Marketplace
from apps.buying.services import bstock_calls, live_lots, pipeline, scraper, sweep_upsert

logger = logging.getLogger(__name__)

EVERY = 45
WATCH_EVERY = 10  # threads, not calls: ``EVERY`` holds those
LAST_MINUTES = timedelta(minutes=15)
TIMEOUT = 10  # seconds a call: a web request here dies at 30
PAGE_LIMIT, MAX_PAGES = 200, 2
BUY_NOW_LOTS = 50  # a check: two calls
BUY_NOW_AGAIN, BUY_NOW_RETRY = 60 * 60, 5 * 60  # after an answer, after none


def _claim(what: str, pk: int, ending: str = '') -> bool:
    return cache.add(f'buying:price-now:{what}:{pk}{ending}', 1, EVERY)


def _ending(a: Auction, now) -> str:
    """'' until the end Dash knows, then that end: the first look past it never waits for the last one before it."""
    return f':{int(a.end_time.timestamp())}' if a.end_time and a.end_time <= now else ''


def read_seller(mp: Marketplace, ending: str = '') -> bool:
    """Every lot of a public seller as it stands now. False: just read, not allowed, or B-Stock did not answer."""
    storefront = (mp.external_id or '').strip()
    if mp.requires_login or not mp.is_active or not storefront or not _claim('seller', mp.pk, ending):
        return False
    now = timezone.now()
    rows, error, _ = scraper._search_post_paginate(
        [storefront], page_limit=PAGE_LIMIT, max_pages=MAX_PAGES, log_full_first_response=False, slug_for_log=mp.slug,
        call_kind=bstock_calls.KIND_PRICE, sort_newest=True, wait_turn=False, timeout=TIMEOUT,
    )
    if error:
        logger.info('price now, %s: %s', mp.slug, error)
    if not rows:
        return False
    with transaction.atomic():
        sweep_upsert.run_sweep_upsert_for_batches([(mp, storefront, mp.slug, rows)], now)
    live_lots.clear_cache()
    return True


def read_states(lots: list[Auction]) -> int:
    """The least next bid, the end time and closed / cancelled of these lots."""
    now = timezone.now()
    lots = [a for a in lots if (a.external_id or '').strip() and _claim('lot', a.pk, _ending(a, now))]
    if not lots:
        return 0
    n = pipeline.refresh_states(lots, timeout=TIMEOUT)
    if n:
        live_lots.clear_cache()
    return n


def read_buy_now() -> int:
    """The Buy Now price of the lots that have a window and no price, newest first; one that has none is asked again an
    hour later. Returns how many got one."""
    now = timezone.now()
    lots = Auction.objects.filter(
        buy_now_ends_at__gt=now, buy_now_price__isnull=True, status__in=live_lots.OPEN, archived_at__isnull=True,
        last_listed_at__gte=now - live_lots.MISSED, marketplace__is_active=True,
    ).exclude(listing_type__iexact=Auction.LISTING_TYPE_CONTRACT).order_by('-first_seen_at', '-pk')
    todo = [a for a in lots if not cache.get(_buy_now_key(a.pk))][:BUY_NOW_LOTS]
    if not todo:
        return 0
    told = pipeline.refresh_states(todo, background=True)
    cache.set_many({_buy_now_key(a.pk): 1 for a in todo}, BUY_NOW_AGAIN if told else BUY_NOW_RETRY)
    if told:
        live_lots.clear_cache()
    return Auction.objects.filter(pk__in=[a.pk for a in todo], buy_now_price__isnull=False).count()


def _buy_now_key(pk: int) -> str:
    return f'buying:buy-now:{pk}'


def look_at(auction: Auction) -> None:
    """The lot on screen, now. Never raises: the stored price still shows, with its age."""
    now = timezone.now()
    if auction.end_time is None or live_lots.is_closed(auction, now):
        return
    try:
        read_seller(auction.marketplace, _ending(auction, now))
        read_states([auction])
    except Exception:  # noqa: BLE001 - see above
        logger.exception('price now failed for auction %s', auction.pk)


def watch_last_minutes(lots: list[dict], *, shortlist: bool = False) -> int:
    """Of these rows, his lots (and the shortlist's) at their end: read their prices in a thread. Returns how many."""
    now = timezone.now()
    first, last = (now - live_lots.PAST_END).isoformat(), (now + LAST_MINUTES).isoformat()
    ids = [
        r['id'] for r in lots
        if (r['mine'] or shortlist and r['short']) and not r['closed'] and first < (r['ends'] or '') <= last
    ]
    if not ids or not cache.add('buying:price-now:watch', 1, WATCH_EVERY):
        return 0
    threading.Thread(target=_watch, args=(ids,), name='price-now', daemon=True).start()
    return len(ids)


def _watch(ids: list[int]) -> None:
    close_old_connections()
    try:
        now = timezone.now()
        lots = [
            a for a in Auction.objects.filter(pk__in=ids).select_related('marketplace').order_by('end_time')
            if a.end_time and not live_lots.is_closed(a, now)
        ]
        endings = {a.marketplace_id: _ending(a, now) for a in lots if a.end_time <= now}
        for mp in {a.marketplace_id: a.marketplace for a in lots}.values():
            read_seller(mp, endings.get(mp.pk, ''))
        read_states(lots)
    except Exception:  # noqa: BLE001 - the next minute tries again
        logger.exception('price watch failed')
    finally:
        connections.close_all()
