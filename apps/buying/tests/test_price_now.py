"""The price now: one public search a seller, one auction state a lot, at most once every 45 seconds."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from apps.buying.models import Auction, AuctionSnapshot, BStockCall, Marketplace
from apps.buying.services import bstock_calls, live_lots, price_now, scraper
from apps.buying.tests.test_dash75_bstock import _iso, _mp, _Resp, _row
from apps.core.models import AppSetting


class PriceNowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        Marketplace.objects.update(is_active=False)
        self.mp = _mp('target', 'sf-t')
        self.read = timezone.now() - timedelta(minutes=9)
        self.a, self.b = (self._lot(x, self.mp) for x in ('A', 'B'))

    def _lot(self, ext, mp, minutes=600):
        return Auction.objects.create(
            marketplace=mp, external_id=ext, title=f'Lot {ext}', current_price=Decimal('100'), bid_count=1,
            total_retail_value=Decimal('10000'), end_time=timezone.now() + timedelta(minutes=minutes),
            status=Auction.STATUS_OPEN, last_listed_at=self.read, last_updated_at=self.read,
        )

    def _http(self, *, found=(), state=None, status=200):
        def answer(method, url, **kw):
            if url.startswith(scraper.SEARCH_LISTINGS_URL):
                return _Resp(status, {'listings': list(found)})
            return _Resp(status, {'auctions': [state] if state else []})

        return patch.object(scraper.requests, 'request', side_effect=answer)

    def test_one_search_prices_the_seller_and_the_state_adds_the_next_bid_and_the_end(self):
        end = (timezone.now() + timedelta(minutes=603)).replace(microsecond=0)
        with self._http(
            found=[_row('A', win=450, bids=7), _row('B', win=300, bids=2)],
            state={'listingId': 'A', 'closed': False, 'nextMinBidAmount': 475, 'endTime': _iso(end)},
        ) as http:
            price_now.look_at(self.a)
            price_now.look_at(self.a)  # the second window within 45 seconds costs nothing
        self.assertEqual(http.call_count, 2)
        self.a.refresh_from_db()
        self.b.refresh_from_db()
        self.assertEqual((self.a.current_price, self.a.bid_count, self.a.next_bid), (Decimal('450'), 7, Decimal('475')))
        self.assertEqual(self.a.end_time, end)
        self.assertEqual(self.b.current_price, Decimal('300'))
        self.assertGreater(self.a.last_listed_at, self.read)
        self.assertEqual(sorted(BStockCall.objects.values_list('kind', flat=True)), ['price', 'state'])
        self.assertEqual(AuctionSnapshot.objects.filter(auction=self.a).count(), 1)

    def test_a_signed_in_only_seller_gets_the_state_alone_and_the_price_keeps_its_age(self):
        costco = _mp('costco', 'sf-c', requires_login=True)
        c = self._lot('C', costco)
        with self._http(state={'listingId': 'C', 'closed': False, 'nextMinBidAmount': 125}) as http:
            price_now.look_at(c)
        self.assertEqual(http.call_count, 1)
        self.assertNotIn('Authorization', http.call_args.kwargs['headers'])
        [row] = [r for r in live_lots.live_lots()['lots'] if r['id'] == c.pk]
        self.assertEqual((row['price'], row['next_bid'], row['seen']), (100.0, 125.0, self.read.isoformat()))
        c.refresh_from_db()
        self.assertEqual((c.last_updated_at, c.current_price), (self.read, Decimal('100')))  # it said nothing about the price

    def test_past_the_end_it_asks_until_b_stock_says_closed(self):
        Auction.objects.filter(pk=self.a.pk).update(end_time=timezone.now() + timedelta(seconds=20))
        self.a.refresh_from_db()
        with self._http(found=[_row('A', win=450, bids=7, end=self.a.end_time)]) as http:
            price_now.look_at(self.a)
        self.assertEqual(http.call_count, 2)
        Auction.objects.filter(pk=self.a.pk).update(end_time=timezone.now() - timedelta(seconds=2), status=Auction.STATUS_OPEN)
        self.a.refresh_from_db()
        moved = (timezone.now() + timedelta(minutes=3)).replace(microsecond=0)
        with self._http(
            found=[_row('A', win=500, bids=8, end=moved)],
            state={'listingId': 'A', 'closed': False, 'nextMinBidAmount': 525, 'endTime': _iso(moved)},
        ) as http:
            price_now.look_at(self.a)  # right after the end, not 45 seconds after the last look
            price_now.look_at(self.a)
        self.assertEqual(http.call_count, 2)
        self.a.refresh_from_db()
        self.assertEqual((self.a.end_time, self.a.current_price, self.a.status), (moved, Decimal('500'), Auction.STATUS_OPEN))
        with self._http(state={'listingId': 'A', 'closed': True, 'endTime': _iso(moved)}) as http:
            Auction.objects.filter(pk=self.a.pk).update(end_time=timezone.now() - timedelta(seconds=7))  # another end: another look
            self.a.refresh_from_db()
            price_now.look_at(self.a)
            self.a.refresh_from_db()
            self.assertEqual(self.a.status, Auction.STATUS_CLOSED)
            http.reset_mock()
            cache.clear()
            price_now.look_at(self.a)
        http.assert_not_called()

    def test_nothing_goes_out_when_calls_are_off_or_the_lot_has_ended(self):
        AppSetting.objects.update_or_create(key=bstock_calls.KEY_OFF, defaults={'value': True})
        with self._http() as http:
            price_now.look_at(self.a)
            AppSetting.objects.filter(key=bstock_calls.KEY_OFF).delete()
            cache.clear()
            self.a.end_time = timezone.now() - timedelta(minutes=11)
            price_now.look_at(self.a)
        http.assert_not_called()
        self.a.refresh_from_db()
        self.assertEqual(self.a.current_price, Decimal('100'))

    def test_a_refusal_changes_nothing_and_pauses_the_next_look(self):
        with self._http(status=429) as http:
            price_now.look_at(self.a)
        self.assertEqual(http.call_count, 1)  # the search; the pause stops the state call
        self.assertIsNotNone(bstock_calls.backoff_until())
        self.a.refresh_from_db()
        self.assertEqual((self.a.current_price, self.a.last_listed_at), (Decimal('100'), self.read))

    def test_the_last_minutes_watch_reads_his_lots_and_on_the_page_the_shortlist(self):
        soon = (timezone.now() + timedelta(minutes=9)).isoformat()
        later = (timezone.now() + timedelta(minutes=40)).isoformat()
        past = (timezone.now() - timedelta(minutes=1)).isoformat()
        rows = [
            {'id': 1, 'mine': True, 'short': False, 'ends': soon}, {'id': 2, 'mine': True, 'short': False, 'ends': later},
            {'id': 3, 'mine': False, 'short': True, 'ends': soon}, {'id': 4, 'mine': False, 'short': False, 'ends': soon},
            {'id': 5, 'mine': True, 'short': False, 'ends': past}, {'id': 6, 'mine': True, 'short': False, 'ends': past, 'closed': True},
        ]
        rows = [{'closed': False, **r} for r in rows]
        with patch.object(price_now.threading, 'Thread') as thread:
            self.assertEqual(price_now.watch_last_minutes(rows), 2)
            self.assertEqual(thread.call_args.kwargs['args'], ([1, 5],))
            self.assertEqual(price_now.watch_last_minutes(rows, shortlist=True), 0)  # asked seconds ago
            cache.clear()
            self.assertEqual(price_now.watch_last_minutes(rows, shortlist=True), 3)
            self.assertEqual(price_now.watch_last_minutes([]), 0)

    def test_the_watch_reads_each_seller_once_and_all_the_lots_in_one_call(self):
        with self._http(found=[_row('A', win=450, bids=7), _row('B', win=300, bids=2)]) as http, \
                patch.object(price_now.connections, 'close_all'), patch.object(price_now, 'close_old_connections'):
            price_now._watch([self.a.pk, self.b.pk])
        self.assertEqual(http.call_count, 2)
        self.assertEqual(http.call_args.kwargs['params']['listingId'], 'A,B')
