"""The buyer's nags: his lots about to end, new Buy Now lots, ended lots with no result."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.buying.models import Auction, Marketplace, Outcome, WatchlistEntry
from apps.buying.services import live_lots, lot_review, price_now
from apps.buying.services.buying_nags import buying_nags, empty

TOYS = 'Toys & games'


def rates() -> lot_review.Rates:
    return lot_review.Rates(
        sold=lot_review.Shares.build([('TRGET', TOYS, 1_000_000, 100, 40)], fallback=0.36, cap=0.9),
        moves=lot_review.Shares.build([('TRGET', TOYS, 1_000_000, 100, 50)], fallback=0.58, cap=0.95),
        units={TOYS: (100.0, 100)},
    )


def lot(ext, *, minutes, price='100', max_bid=None, watch=True, **kw):
    now = timezone.now()
    mp = Marketplace.objects.update_or_create(slug='target', defaults={'name': 'Target', 'is_active': True})[0]
    auction = Auction.objects.create(**{
        'marketplace': mp, 'external_id': ext, 'title': f'Lot {ext}, 100 Units', 'status': Auction.STATUS_OPEN,
        'end_time': now + timedelta(minutes=minutes), 'current_price': Decimal(price), 'last_listed_at': now, 'first_seen_at': now,
        'max_bid': Decimal(max_bid) if max_bid else None, 'total_retail_value': Decimal('10000'),
        'shipping_quote': Decimal('200'), 'ai_category_estimates': {TOYS: 100}, **kw,
    })
    if watch:
        WatchlistEntry.objects.create(auction=auction, status=WatchlistEntry.STATUS_WATCHING if watch is True else watch)
    return auction


class _Base:
    def setUp(self):
        cache.clear()
        for p in (
            mock.patch.object(lot_review, 'load_rates', side_effect=lambda **_: rates()),
            mock.patch.object(price_now, 'watch_last_minutes', return_value=0),
        ):
            p.start()
            self.addCleanup(p.stop)


class BuyingNagTests(_Base, TestCase):
    def test_his_lots_ending_within_the_hour_until_the_price_is_past_his_max_and_the_stretch(self):
        lot('soon', minutes=40)
        lot('urgent', minutes=10, max_bid='150', watch=False)
        lot('over', minutes=20, price='600', max_bid='500')  # past his max, under the stretch: he may still want it
        lot('gone', minutes=20, price='2500', max_bid='500')
        lot('later', minutes=180)
        lot('no-max', minutes=50, shipping_quote=None)
        lot('unwatched', minutes=5, watch=False)
        lot('passed', minutes=5, watch=WatchlistEntry.STATUS_PASSED)
        nags = buying_nags()
        self.assertEqual([row['title'] for row in nags['ending']], ['Lot urgent', 'Lot over', 'Lot soon', 'Lot no-max'])
        urgent, over, soon, no_max = nags['ending']
        self.assertEqual((over['tone'], over['room']), ('amber', -100))
        self.assertEqual((urgent['tone'], urgent['max_bid'], urgent['max_is_buyer'], urgent['room']), ('red', 150, True, 50))
        self.assertEqual((soon['tone'], soon['max_is_buyer']), ('amber', False))
        self.assertEqual(soon['room'], soon['max_bid'] - 100)
        self.assertIsNone(no_max['room'])
        self.assertEqual((nags['tone'], nags['count']), ('red', 4))
        # No manifest: our max is a guess from the title, and it says so. His own max is his word.
        self.assertEqual([row['rough'] for row in nags['ending']], [False, False, True, True])

    def test_a_lot_past_its_end_stays_until_b_stock_closes_it(self):
        lot('late', minutes=-2, max_bid='150', watch=False)
        lot('closed', minutes=-2, max_bid='150', watch=False, status=Auction.STATUS_CLOSED)
        [row] = buying_nags()['ending']
        self.assertEqual((row['title'], row['minutes_left'], row['tone']), ('Lot late', 0, 'red'))

    def test_a_new_buy_now_lot_on_the_shortlist_until_he_decides(self):
        window = {'buy_now_price': Decimal('700'), 'buy_now_ends_at': timezone.now() + timedelta(hours=1)}
        good = lot('good', minutes=600, watch=False, **window)
        lot('dear', minutes=600, watch=False, **{**window, 'buy_now_price': Decimal('9000')})
        old = lot('old', minutes=600, watch=False, **window)
        Auction.objects.filter(pk=old.pk).update(first_seen_at=timezone.now() - timedelta(days=2))
        [row] = buying_nags()['buy_now']
        self.assertEqual((row['id'], row['current_price']), (good.pk, 700))
        self.assertGreater(row['profit'], 0)
        self.assertTrue(row['rough'])
        WatchlistEntry.objects.create(auction=good, status=WatchlistEntry.STATUS_PASSED)
        live_lots.clear_cache()
        self.assertEqual(buying_nags()['buy_now'], [])

    def test_only_the_best_five_new_buy_now_lots(self):
        window = {'buy_now_price': Decimal('700'), 'buy_now_ends_at': timezone.now() + timedelta(hours=1)}
        for n in range(7):
            lot(f'bn{n}', minutes=600, watch=False, total_retail_value=Decimal(10_000 + n * 1_000), **window)
        self.assertEqual([r['title'] for r in buying_nags()['buy_now']], [f'Lot bn{n}' for n in (6, 5, 4, 3, 2)])

    def test_ended_without_a_result(self):
        lot('ended', minutes=-120)
        Outcome.objects.create(auction=lot('recorded', minutes=-60), hammer_price=Decimal('100'), win=False)
        lot('outbid', minutes=-30, max_bid='50', price='9000')  # far over his max: lost, nothing to ask
        lot('pulled', minutes=300, max_bid='50', status=Auction.STATUS_CANCELLED)  # nobody won it
        lot('old', minutes=-60 * 24 * 8)
        nags = buying_nags()
        self.assertEqual([row['title'] for row in nags['unrecorded']], ['Lot ended'])
        self.assertEqual((nags['count'], nags['tone']), (1, 'amber'))

    def test_nothing_to_nag(self):
        self.assertEqual(buying_nags(), empty())


class BuyingNagApiTests(_Base, APITestCase):
    def test_only_the_buyer_is_nagged(self):
        lot('soon', minutes=30)
        boss = User.objects.create_superuser(email='boss@example.com', first_name='B', last_name='T', password='x-pass-123')
        self.client.force_authenticate(boss)
        self.assertEqual(self.client.get('/api/buying/nags/').data['count'], 1)
        staff = User.objects.create_user('staff@example.com', 'S', 'T', password='x-pass-123')
        self.client.force_authenticate(staff)
        self.assertEqual(self.client.get('/api/buying/nags/').data['count'], 0)
