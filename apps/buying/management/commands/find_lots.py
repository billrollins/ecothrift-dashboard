"""Find live lots for a need, from the same list as Buying > Auctions (read only).

Uses ``live_lots.build()``: only lots that are live now, with the Buy Now price inside a Buy Now window and the
current bid otherwise, and the page's own max. Adds what that page does not show at a glance: retail per unit (gear vs
consumables). "Lands" is at the likely close, as on the page.

    python manage.py find_lots --q "baby|stroller|car seat" --min-per-unit 50
    python manage.py find_lots --q lego --max-landed 0.30

Nothing is written. Register: buying_auction, buying_manifestrow (through live_lots).
"""
from __future__ import annotations

import re
from datetime import datetime

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.buying.services import live_lots


class Command(BaseCommand):
    help = 'List live lots matching a keyword, with retail per unit, Buy Now or auction, price, landed % and the max.'

    def add_arguments(self, parser) -> None:
        parser.add_argument('--q', default='', help='Regular expression matched against the title (case-insensitive).')
        parser.add_argument('--min-per-unit', type=float, default=0, help='Only lots with at least this retail per unit.')
        parser.add_argument('--max-landed', type=float, default=None, help='Only lots landing at or under this share of retail now (0.25 = 25%%).')
        parser.add_argument('--limit', type=int, default=25)

    def handle(self, *args, **opts) -> None:
        data = live_lots.build()
        pat = re.compile(opts['q'], re.I) if opts['q'] else None
        rows = []
        for r in data['lots']:
            if pat and not pat.search(r['title'] or ''):
                continue
            units = r.get('units')
            retail = r.get('retail')
            per_unit = (retail / units) if retail and units else None
            if opts['min_per_unit'] and (per_unit is None or per_unit < opts['min_per_unit']):
                continue
            if opts['max_landed'] is not None and (not retail or r['landed'] is None or r['landed'] / retail > opts['max_landed']):
                continue
            rows.append((r, per_unit))
        rows.sort(key=lambda x: -(x[1] or 0))
        tz = timezone.get_current_timezone()

        def when(iso):
            return datetime.fromisoformat(iso).astimezone(tz).strftime('%a %m-%d %H:%M') if iso else '?'

        self.stdout.write(f"Live list from {data.get('last_listed_at') or '?'}; {len(rows)} match.")
        for r, per_unit in rows[: opts['limit']]:
            ends = when(r['buy_now_ends'] if r['buy_now'] else r['ends'])
            pct = f"{r['landed'] / r['retail']:.0%}" if r['landed'] is not None and r['retail'] else '?'
            self.stdout.write(
                f"{r['id']} | {'BUY NOW' if r['buy_now'] else 'auction'} | {r['seller']} | {(r['short_title'] or '')[:60]} | "
                f"{r.get('units') or '?'} units, ${r['retail'] or 0:,.0f} retail, ${per_unit or 0:,.0f}/unit | "
                f"now ${r['price'] or 0:,.0f} ({r['bids']} bids) | lands {pct} | "
                f"max {'~' if r['rough'] else ''}${r['max'] or 0:,.0f} | {r['verdict']} | ends {ends} | manifest {r['manifest']} | {r['url']}"
            )
