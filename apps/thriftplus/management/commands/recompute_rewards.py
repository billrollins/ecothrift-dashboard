"""
Thrift+ nightly reward recompute (thrift_plus_rewards Phase 2).

    python manage.py recompute_rewards              # tonight: step every floor item once for today
    python manage.py recompute_rewards --dry-run    # print what members would pay tomorrow; writes nothing
    python manage.py recompute_rewards --day 2026-10-21
    python manage.py recompute_rewards --again      # step today's items once more (after a change of the rule)

Schedule it just after midnight Chicago time (Heroku Scheduler, 07:00 UTC). It runs while the
Thrift+ switch is off too: the rewards are computed dark and nothing reads them until launch.
Re-running for a day changes nothing, because items already computed for that day are skipped.

It ends with Retail's picks for the items that need attention (``apps/retail``: THE BINS or a new Price). A problem there
is logged and never fails the ThriftBucks.
"""
from __future__ import annotations

import json
import logging
from datetime import date

from django.core.management.base import BaseCommand, CommandError

from apps.thriftplus.services import rewards

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Step every floor item's Thrift+ reward once for the day (the nightly job)."

    def add_arguments(self, parser):
        parser.add_argument('--day', help='YYYY-MM-DD (default: today; with --dry-run, tomorrow).')
        parser.add_argument('--dry-run', action='store_true', help='Print the plan; write nothing.')
        parser.add_argument('--again', action='store_true', help='Also step items already computed for the day.')
        parser.add_argument('--no-picks', action='store_true', help="Leave out Retail's picks at the end.")

    def handle(self, *args, **opts):
        day = None
        if opts['day']:
            try:
                day = date.fromisoformat(opts['day'])
            except ValueError as exc:
                raise CommandError('--day must be YYYY-MM-DD') from exc
        if opts['dry_run']:
            report = rewards.summarize(rewards.plan(day, again=opts['again']), top=10)
            self.stdout.write(json.dumps({k: report[k] for k in ('day', 'rules', 'totals', 'by_status', 'bands', 'supply')}, indent=1))
            self.stdout.write(f"exit list: {report['exit_list']['count']} items; to close: {report['to_close']}")
            return
        run = rewards.recompute(day, again=opts['again'])
        if run.error:
            raise CommandError(f'Reward run {run.pk} for {run.day} failed: {run.error.splitlines()[0]}')
        self.stdout.write(self.style.SUCCESS(f'Reward run {run.pk} for {run.day}: {json.dumps(run.counts)}'))
        if opts['no_picks']:
            return
        try:
            from apps.retail.services import choose

            self.stdout.write(f'Retail picks: {json.dumps(choose.nightly())}')
        except Exception:  # noqa: BLE001 - the ThriftBucks are done; the picks are made again tomorrow
            logger.exception('retail picks failed')
            self.stdout.write('Retail picks failed; see the log.')
