"""What a lot will likely close at and the chance a max wins it."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.buying.models import Auction, LotReview, Marketplace
from apps.buying.services import likely_close as lc

CLOSES = [0.05] * 10 + [0.10] * 10 + [0.20] * 10


def outlook(*, max_bid=1_000, closes=CLOSES, **kw):
    args = {'retail': 10_000, 'price': None, 'bids': 0, 'hours_left': 48, **kw}
    odds = lc.points(closes, **args)
    if odds:
        assert abs(sum(w for _, w in odds) - 1) < 1e-9
    return lc.outlook(odds, price=args['price'], max_bid=max_bid)


class OutlookTests(SimpleTestCase):
    def test_similar_lots_give_the_range_and_the_chance(self):
        out = outlook()
        self.assertEqual((out['low'], out['mid'], out['high']), (500, 1000, 2000))
        self.assertAlmostEqual(out['win'], 2 / 3, places=2)
        self.assertIsNone(outlook(max_bid=None)['win'])

    def test_too_little_to_say(self):
        self.assertIsNone(outlook(closes=CLOSES[:20]))
        self.assertIsNone(outlook(retail=None))

    def test_never_certain_and_zero_once_the_price_passed_the_max(self):
        self.assertEqual(outlook(max_bid=50_000)['win'], lc.WIN_CAP)
        self.assertEqual(outlook(price=1_200, bids=4)['win'], 0)

    def test_closes_under_the_price_now_are_cut(self):
        out = outlook(price=800, bids=3)
        self.assertEqual((out['low'], out['high']), (1000, 2000))

    def test_near_the_end_its_own_price_takes_over(self):
        early = outlook(price=600, bids=5, hours_left=24, max_bid=950)
        late = outlook(price=600, bids=5, hours_left=0.5, max_bid=950)
        self.assertLess(late['low'], early['low'])
        self.assertEqual(early['win'], 0)  # nothing like it closed under 950
        self.assertGreater(late['win'], 0.3)  # at this price, half an hour out, it well may

    def test_the_chance_does_not_jump_at_any_hour(self):
        for hours in (1.0, 2.5, 6.0):
            before, after = (outlook(price=600, bids=5, hours_left=h, max_bid=950) for h in (hours + 0.01, hours - 0.01))
            self.assertAlmostEqual(before['win'], after['win'], delta=0.03)

    def test_a_known_least_bid_cuts_what_closed_under_it_even_with_no_bids(self):
        out = outlook(price=800, bids=0)
        self.assertEqual((out['low'], out['high']), (1000, 2000))

    def test_past_what_lots_like_it_close_at_only_its_own_price_is_left(self):
        out = outlook(price=2_500, bids=9, hours_left=10, max_bid=3_000)
        self.assertGreater(out['mid'], 2_500)
        self.assertGreater(out['win'], 0)

    def test_weight_of_the_price_now(self):
        self.assertEqual((lc.growth_weight(0.2), lc.growth_weight(30)), (0.55, 0.0))
        self.assertTrue(0.35 < lc.growth_weight(3) < 0.55)


class RefreshTests(TestCase):
    def setUp(self):
        self.mp = Marketplace.objects.update_or_create(slug='target', defaults={'name': 'Target', 'is_active': True})[0]
        self.now = timezone.now()

    def _closed(self, n, share, **kw):
        end = self.now - timedelta(days=3)
        return Auction.objects.create(**{
            'marketplace': self.mp, 'external_id': f'c{n}', 'title': 'x', 'end_time': end, 'last_updated_at': end - timedelta(minutes=10),
            'total_retail_value': Decimal('10000'), 'current_price': Decimal(str(10_000 * share)), 'bid_count': 0,
            'ai_category_estimates': {'Toys & games': 100}, 'pallet_count': 4, **kw,
        })

    def test_similar_closes_are_kept_a_day(self):
        for n in range(30):
            self._closed(n, 0.05)
        for n in range(30, 60):
            self._closed(n, 0.3, ai_category_estimates={'Furniture': 100})
        self._closed(98, 0.9)  # over 80% of retail: not a real close
        self._closed(99, 0.06, last_updated_at=self.now - timedelta(days=4))  # last seen a day before its end
        self._closed(97, 0.06, last_listed_at=self.now - timedelta(days=3, hours=3))  # Costco: the price is hours older than that
        self._closed(96, 0.06, buy_now_price=Decimal('600'))  # bought at its Buy Now price: nobody bid
        lot = Auction.objects.create(
            marketplace=self.mp, external_id='live', title='x', end_time=self.now + timedelta(hours=5),
            total_retail_value=Decimal('12000'), ai_category_estimates={'Toys & games': 90, 'Furniture': 10}, pallet_count=4,
        )
        self.assertEqual(lc.refresh([lot]), 1)
        review = LotReview.objects.get(auction=lot)
        self.assertEqual(review.closes, [0.05] * 30)
        self.assertEqual(set(review.close_ids), set(Auction.objects.filter(external_id__in=[f'c{n}' for n in range(30)]).values_list('pk', flat=True)))
        self.assertEqual(lc.refresh([lot]), 0)
        LotReview.objects.update(closes_at=self.now - timedelta(hours=25))
        self.assertEqual(lc.refresh([lot]), 1)

    def test_a_close_with_bids_counts_the_last_minutes(self):
        for n in range(25):
            self._closed(n, 0.10, bid_count=5)
        lot = Auction(marketplace=self.mp, total_retail_value=Decimal('10000'), ai_category_estimates={}, title='x')
        self.assertEqual({share for share, _ in lc.similar_lots(lot, lc._closed(self.mp.pk, self.now))}, {0.106})

    def test_a_lot_nobody_took_at_its_buy_now_price_counts_once_it_had_bids(self):
        self._closed(1, 0.10, bid_count=5, buy_now_price=Decimal('4000'))
        self.assertEqual(len(lc._closed(self.mp.pk, self.now)), 1)
