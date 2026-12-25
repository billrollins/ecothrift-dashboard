"""
Retail's picks for what needs attention: THE BINS or a new Price (apps/retail/services/choose.py).

    python manage.py retail_picks --limit 10000 --seconds 1200   # the first run: every row
    python manage.py retail_picks --dry-run                      # 40 of them, spread over the list; saves nothing
    python manage.py retail_picks --rule-only                    # no AI: the plain rule for every row with no pick

Every night ``recompute_rewards`` does the same at its end, so this is for the first run and by hand. Safe to run again.
"""
from __future__ import annotations

import json

from django.core.management.base import BaseCommand

from apps.retail.services import choose


class Command(BaseCommand):
    help = 'Pick THE BINS or a new Price for every product that needs attention.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=4000, help='Rows the AI is asked about at most (default 4000).')
        parser.add_argument('--seconds', type=int, default=600, help='After this many the rule decides the rest (default 600).')
        parser.add_argument('--rule-only', action='store_true', help='Never ask the AI.')
        parser.add_argument('--dry-run', action='store_true', help='Print 40 picks; save nothing.')

    def handle(self, *args, **opts):
        if not opts['dry_run']:
            out = choose.nightly(opts['limit'], opts['seconds'], rule_only=opts['rule_only'], say=self.stdout.write)
            self.stdout.write(self.style.SUCCESS(json.dumps(out)))
            return
        use: dict = {}
        for f, p in choose.sample(rule_only=opts['rule_only'], use=use):
            to = 'THE BINS' if p['action'] == 'bins' else 'New Price'
            self.stdout.write(
                f"{to:9} ${f['price']} -> ${p['new_price'] or '-'}  {f['title'][:60]} [{f['brand']}] | {p['why']} | {p['source']}, "
                f"retail {f['retail'] or '-'}, {f['on_shelf']} here, {f['unsold']} unsold, {f['sold_90_days']} sold in 90 days, "
                f"{f['days_at_price']} days, {f['lowest'] or '-'} to {f['highest'] or '-'}"
                f"{'' if f['bins_allowed'] else ', no bins'}")
        self.stdout.write(json.dumps({**use, 'cost': f"{use.get('cost', 0):.4f}"}))
