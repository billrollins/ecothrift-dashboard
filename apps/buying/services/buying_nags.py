"""
The buyer's nags, in the same drawer as routines. The app never bids, so it says when to.

- ``ending``: his lots (watched or with a max) that end within the hour, until the price is over both the max (his own,
  else the page's) and the stretch: he may go a bit past the max. A lot with no max yet is included, because he should
  look at it. It turns red in the last 15 minutes, and the browser sounds an alarm 5 minutes before the end. Past the
  end it stays until B-Stock says closed: a late bid moves the end.
- ``buy_now``: the best ``BUY_NOW_SHOWN`` new Buy Now lots on the shortlist (at or under the max, a size he buys), until
  he passes on them, watches them, or a day has gone by. There can be 60 new ones a day; the page has them all.
- ``unrecorded``: his lots that ended in the last 7 days with no result, so Won / Lost can be tapped (not a cancelled one).

``rough`` = the number is a guess from the lot's title (no manifest, no max of his): it is said with a "~".

Only the buyer gets them (``buying.purchase``). Everything comes from the Auctions page's own rows (``live_lots``). His
browser asks every minute, so asking also has the prices of his lots in their last 15 minutes read again (``price_now``).
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.buying.models import Auction
from apps.buying.services import live_lots, price_now

ENDING_MINUTES = 60
URGENT_MINUTES = 15
BUY_NOW_NEW = timedelta(hours=24)
BUY_NOW_SHOWN = 5


def _base(row: dict[str, Any]) -> dict[str, Any]:
    return {
        'id': row['id'], 'title': row['short_title'], 'marketplace': row['seller'], 'end_time': row['ends'],
        'current_price': row['price'],
    }


def _rough(row: dict[str, Any]) -> bool:
    return row['rough'] and row['my_max'] is None


def buying_nags(now=None) -> dict[str, Any]:
    now = now or timezone.now()
    data = live_lots.live_lots()
    price_now.watch_last_minutes(data['lots'])

    ending = []
    for row in data['lots']:
        end = parse_datetime(row['ends']) if row['ends'] else None
        if not row['mine'] or row['closed'] or end is None or end > now + timedelta(minutes=ENDING_MINUTES):
            continue
        ceiling = row['my_max'] if row['my_max'] is not None else row['max']
        price = row['price'] or 0
        if ceiling is not None and price > max(ceiling, row['stretch'] or 0):
            continue
        minutes = max(int((end - now).total_seconds() // 60), 0)
        ending.append({
            **_base(row),
            'minutes_left': minutes,
            'max_bid': ceiling,
            'max_is_buyer': row['my_max'] is not None,
            'room': round(ceiling - price, 2) if ceiling is not None else None,
            'rough': _rough(row),
            'tone': 'red' if minutes <= URGENT_MINUTES else 'amber',
        })
    ending.sort(key=lambda r: r['end_time'])

    buy_now = [row for row in data['lots'] if row['buy_now'] and row['short'] and not row['mine']]
    new = set(
        Auction.objects.filter(pk__in=[r['id'] for r in buy_now], first_seen_at__gte=now - BUY_NOW_NEW).values_list('pk', flat=True)
    )
    buy_now = [
        {**_base(row), 'max_bid': row['max'], 'profit': row['profit'], 'rough': _rough(row)}
        for row in buy_now if row['id'] in new
    ][:BUY_NOW_SHOWN]  # the page's order: the most money first
    unrecorded = [_base(row) for row in data['ended'] if row['mine'] and not row['result'] and not row['cancelled']][:20]

    red = any(row['tone'] == 'red' for row in ending)
    count = len(ending) + len(buy_now) + len(unrecorded)
    return {
        'ending': ending,
        'buy_now': buy_now,
        'unrecorded': unrecorded,
        'count': count,
        'tone': 'red' if red else ('amber' if count else 'none'),
    }


def empty() -> dict[str, Any]:
    return {'ending': [], 'buy_now': [], 'unrecorded': [], 'count': 0, 'tone': 'none'}
