"""Daily SQL aggregates → ``CategoryStats``; optional full valuation for open auctions."""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from django.utils import timezone

from apps.buying.models import Auction
from apps.buying.services.buying_settings import get_pricing_need_window_days
from apps.buying.services.category_stats_sql import upsert_category_stats_from_sql
from apps.buying.services.valuation import load_category_stats_dict, recompute_auction_full


def _invalidate_category_need_panel_cache(using: str) -> None:
    """Bust API cache for ``GET /api/buying/category-need/`` (django_cache_table on same DB as the app)."""
    if using == 'default':
        cache.delete('category_need_panel')
        return
    loc = settings.CACHES['default']['LOCATION']
    if not isinstance(loc, str):
        cache.delete('category_need_panel')
        return
    key = cache.make_key('category_need_panel')
    conn = connections[using]
    qn = conn.ops.quote_name
    with conn.cursor() as cursor:
        cursor.execute(
            f'DELETE FROM {qn(loc)} WHERE {qn("cache_key")} = %s',
            [key],
        )


class Command(BaseCommand):
    help = 'Recompute CategoryStats from inventory SQL; invalidate category-need cache; optional full recompute.'

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Log counts only; do not write CategoryStats or cache.',
        )
        parser.add_argument(
            '--skip-recompute-open',
            action='store_true',
            help='Skip full recompute for non-archived open/closing auctions with future end_time.',
        )
        parser.add_argument(
            '--skip-inventory-weeks',
            action='store_true',
            help='Skip the weekly inventory rollup (rebuild_inventory_weeks) that runs at the end.',
        )
        parser.add_argument(
            '--database',
            default='default',
            help='Django DB alias (default: default). Optional second alias "production" when PROD_DATABASE_* is set.',
        )

    def handle(self, *args, **options):
        dry = bool(options.get('dry_run'))
        skip_re = bool(options.get('skip_recompute_open'))
        db = options['database']
        if db not in settings.DATABASES:
            raise CommandError(
                f'Unknown database alias {db!r}. Configure it in settings or use "default".'
            )
        window = get_pricing_need_window_days(using=db)
        since = timezone.now() - timedelta(days=window)
        if dry:
            from apps.buying.services.category_stats_sql import compute_category_stats_payloads

            payloads = compute_category_stats_payloads(since=since, using=db)
            self.stdout.write(self.style.NOTICE(f'dry-run: {len(payloads)} categories (window_days={window})'))
            return

        upsert_category_stats_from_sql(since=since, using=db)
        _invalidate_category_need_panel_cache(db)
        self.stdout.write(self.style.SUCCESS(f'CategoryStats updated (need window {window} days). Cache invalidated.'))

        # Phase 6: report cards (won trucks, actual vs predicted) set the revenue calibration.
        if db == 'default':
            try:
                from apps.buying.services.won_to_po import refresh_calibration

                card = refresh_calibration()
                self.stdout.write(
                    f"Report cards: {card['trucks']} finished trucks, median actual/predicted "
                    f"{card['median_ratio']}, applied {card['applied']}."
                )
            except Exception as exc:  # never block the daily stats
                self.stderr.write(f'Report card calibration skipped: {exc}')

        if skip_re:
            self.stdout.write('Skipped full recompute (--skip-recompute-open).')
            self._inventory_weeks(options, db)
            self._recovery_fit(db)
            self._prune_intake(db)
            return

        stats = load_category_stats_dict(using=db)
        now = timezone.now()
        qs = (
            Auction.objects.using(db)
            .filter(
                archived_at__isnull=True,
                status__in=[Auction.STATUS_OPEN, Auction.STATUS_CLOSING],
                end_time__gte=now,
            )
            .select_related('marketplace')
        )
        n = 0
        for a in qs.iterator(chunk_size=200):
            recompute_auction_full(a, stats=stats)
            n += 1
        self.stdout.write(self.style.SUCCESS(f'Full recompute for {n} open/closing auction(s).'))
        self._inventory_weeks(options, db)
        self._recovery_fit(db)
        self._prune_intake(db)

    def _prune_intake(self, db: str) -> None:
        """Dash #321: blank the stored text of Grok's files that are no longer needed; never breaks the stats."""
        if db != 'default':
            return
        try:
            from apps.buying.services.intake_feeds import prune_raw

            self.stdout.write(f'Grok intake file text cleared: {prune_raw()}')
        except Exception as exc:  # never block the daily stats
            self.stderr.write(f'Grok intake clean-up skipped: {exc}')

    def _recovery_fit(self, db: str) -> None:
        """Dash #77: the nightly 90-day recovery fit Estimate Profit reads; a failure never breaks the stats."""
        if db != 'default':
            return
        try:
            from django.core.management import call_command

            call_command('fit_recovery_rates', stdout=self.stdout, stderr=self.stderr)
        except Exception as exc:  # never block the daily stats
            self.stderr.write(f'Recovery fit skipped: {exc}')
            return
        # Dash #78: the monthly miss review (Opus 5.5 medium), only when due and something is new.
        try:
            from apps.buying.services import miss_review

            review = miss_review.run()
            if review is not None:
                self.stdout.write(f'Miss review {review.pk}: {"failed, " + review.error[:120] if review.error else "stored"}.')
        except Exception as exc:  # never block the daily stats
            self.stderr.write(f'Miss review skipped: {exc}')

    def _inventory_weeks(self, options, db: str) -> None:
        """The weekly inventory rollup rides on this daily job (inventory review); a failure never breaks the stats."""
        if options.get('skip_inventory_weeks') or db != 'default':
            return
        try:
            from django.core.management import call_command

            call_command('rebuild_inventory_weeks', stdout=self.stdout, stderr=self.stderr)
        except Exception as exc:  # never block the daily stats
            self.stderr.write(f'Inventory weeks skipped: {exc}')
