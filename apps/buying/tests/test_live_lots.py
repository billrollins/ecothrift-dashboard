"""The Auctions page's rows: what is live, the money, the shortlist, his marks, the lot window, his drops."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import Group
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.buying.models import Auction, IntakeBid, LotReview, ManifestRow, ManifestTemplate, Marketplace, Outcome, WatchlistEntry
from apps.buying.services import live_lots, lot_review, manifest_drop, manifest_upload
from apps.buying.services.manifest_template import compute_header_signature
from apps.inventory.models import PurchaseOrder, Vendor

TOYS = 'Toys & games'


def rates() -> lot_review.Rates:
    """Toys at Target: 40% of retail, half sells at its price, 10 a week and 100 on the shelf."""
    return lot_review.Rates(
        sold=lot_review.Shares.build([('TRGET', TOYS, 1_000_000, 100, 40)], fallback=0.36, cap=0.9),
        moves=lot_review.Shares.build([('TRGET', TOYS, 1_000_000, 100, 50)], fallback=0.58, cap=0.95),
        units={TOYS: (10.0, 100)},
    )


def seller(slug='target', name='Target', **kw):
    return Marketplace.objects.update_or_create(slug=slug, defaults={'name': name, 'is_active': True, **kw})[0]


def lot(mp, ext, *, retail=20_000, price=500, hours=5.0, listed_ago=timedelta(minutes=10), **kw):
    now = timezone.now()
    return Auction.objects.create(**{
        'marketplace': mp, 'external_id': ext, 'lot_id': f'lot-{ext}', 'title': f'4 Pallets of Toys {ext}, 100 Units',
        'url': f'https://bstock.com/x/{ext}', 'total_retail_value': Decimal(retail), 'current_price': Decimal(price),
        'end_time': now + timedelta(hours=hours), 'status': Auction.STATUS_OPEN, 'last_listed_at': now - listed_ago,
        'last_updated_at': now, 'shipping_quote': Decimal('500'), 'ai_category_estimates': {TOYS: 100}, **kw,
    })


class _Base(TestCase):
    def setUp(self):
        cache.clear()
        self.mp = seller()
        p = mock.patch.object(lot_review, 'load_rates', side_effect=lambda **_: rates())
        p.start()
        self.addCleanup(p.stop)

    def rows(self):
        return {r['short_title'].rsplit(' ', 1)[-1]: r for r in live_lots.build()['lots']}


class LiveTests(_Base):
    def test_a_lot_is_live_while_the_searches_see_it(self):
        lot(self.mp, 'live')
        lot(self.mp, 'stale', listed_ago=timedelta(hours=4))
        lot(self.mp, 'ended', hours=-1)
        lot(self.mp, 'mine', listed_ago=timedelta(hours=9), max_bid=Decimal('100'))
        costco = seller('costco', 'Costco', requires_login=True)
        lot(costco, 'costco', listed_ago=timedelta(hours=9))
        lot(costco, 'costcoold', listed_ago=timedelta(hours=30))
        self.assertEqual(set(self.rows()), {'live', 'mine', 'costco'})

    def test_a_lot_its_sellers_newest_look_no_longer_shows_is_gone(self):
        window = {'price': 0, 'buy_now_price': Decimal('1500'), 'buy_now_ends_at': timezone.now() + timedelta(hours=3)}
        lot(self.mp, 'here', listed_ago=timedelta(0))
        lot(self.mp, 'blink', listed_ago=timedelta(minutes=20))  # a look or two missed it
        lot(self.mp, 'sold', listed_ago=timedelta(minutes=40))
        lot(self.mp, 'offer', listed_ago=timedelta(0), **window)
        lot(self.mp, 'bought', listed_ago=timedelta(minutes=10), **window)  # a Buy Now lot goes in minutes
        costco = seller('costco', 'Costco', requires_login=True)
        lot(costco, 'fresh', listed_ago=timedelta(hours=1))
        lot(costco, 'dropped', listed_ago=timedelta(hours=9))  # in this morning's look, not in the last one
        self.assertEqual(set(self.rows()), {'here', 'blink', 'offer', 'fresh'})
        self.assertEqual(self.gone(), {'sold', 'bought', 'dropped'})

    def gone(self):
        return set(Auction.objects.filter(pk__in=live_lots.build()['gone']).values_list('external_id', flat=True))

    def test_only_a_lot_b_stock_took_down_is_gone_not_one_dash_has_not_read_for_long(self):
        """A page that still shows a lot closes it by this list, so an open lot must never be on it."""
        window = {'price': 0, 'buy_now_ends_at': timezone.now() + timedelta(hours=9)}
        lot(self.mp, 'offer', hours=40, listed_ago=timedelta(hours=5), buy_now_price=Decimal('1500'), **window)
        lot(self.mp, 'ended', hours=-1, listed_ago=timedelta(hours=5))
        lot(self.mp, 'pulled', hours=40, listed_ago=timedelta(hours=5), status=Auction.STATUS_CANCELLED)
        costco = seller('costco', 'Costco', requires_login=True)
        lot(costco, 'yesterday', hours=40, listed_ago=timedelta(hours=24, minutes=1))  # no login since
        lot(costco, 'starred', hours=40, listed_ago=timedelta(hours=50))  # and he took the star off
        self.assertEqual(set(self.rows()), set())
        self.assertEqual(self.gone(), {'pulled'})

    def test_an_old_list_keeps_its_lots_for_a_day_but_not_its_buy_now_ones(self):
        window = {'price': 0, 'buy_now_ends_at': timezone.now() + timedelta(hours=9)}
        ago = timedelta(hours=5)  # calls switched off, or B-Stock refusing them
        lot(self.mp, 'here', hours=40, listed_ago=ago)
        lot(self.mp, 'dropped', hours=40, listed_ago=ago + timedelta(hours=1))
        lot(self.mp, 'offer', hours=40, listed_ago=ago, buy_now_price=Decimal('1500'), **window)
        lot(self.mp, 'unpriced', hours=40, listed_ago=ago, **window)
        lot(seller('amazon', 'Amazon'), 'older', hours=40, listed_ago=timedelta(hours=25))
        rows = self.rows()
        self.assertEqual(set(rows), {'here'})
        self.assertLess(rows['here']['seen'], (timezone.now() - timedelta(hours=4)).isoformat())

    def test_a_lot_of_his_stays_past_its_end_until_b_stock_closes_it(self):
        late = lot(self.mp, 'late', hours=-0.1, max_bid=Decimal('400'), price=500)  # a bid in the last minute moves the end
        LotReview.objects.create(auction=late, closes=[0.05] * 30, closes_at=timezone.now())
        lot(self.mp, 'other', hours=-0.1)
        lot(self.mp, 'gone', hours=-0.2, max_bid=Decimal('400'), price=9_000)
        lot(self.mp, 'near', hours=-0.2, max_bid=Decimal('400'), price=500)  # under the stretch: he may have gone on to it
        lot(self.mp, 'early', hours=2, max_bid=Decimal('400'), price=9_000, status=Auction.STATUS_CANCELLED)
        out = live_lots.build()
        by = {r['short_title'].rsplit(' ', 1)[-1]: r for r in out['lots'] + out['ended']}
        self.assertEqual([r['id'] for r in out['lots']], [by['late']['id']])
        self.assertEqual({k: (r['closed'], r['cancelled'], r['result']) for k, r in by.items()}, {
            'late': (False, False, ''), 'gone': (True, False, 'lost'), 'near': (True, False, ''), 'early': (True, True, ''),
        })
        self.assertIsNotNone(by['late']['likely'])

    def test_a_list_built_while_a_mark_was_saved_is_not_kept(self):
        real = live_lots.build

        def during():
            out = real()
            live_lots.clear_cache()  # his max went in after this list read the lots
            return out

        with mock.patch.object(live_lots, 'build', side_effect=during):
            live_lots.live_lots()
        with mock.patch.object(live_lots, 'build', return_value={'lots': []}) as build:
            live_lots.live_lots()
            live_lots.live_lots()
        build.assert_called_once()

    def test_contract_lots_are_only_counted(self):
        lot(self.mp, 'c', listing_type='CONTRACT')
        out = live_lots.build()
        self.assertEqual((out['lots'], out['contract_count']), ([], 1))

    def test_short_title_drops_what_the_row_shows(self):
        t = '4 Pallets of Personal Care, Skin Care & More, 6,324 Units, Ext. Retail $124,429, Indianapolis, IN'
        self.assertEqual(live_lots.short_title(t), '4 Pallets of Personal Care, Skin Care & More')
        self.assertEqual(live_lots.short_title('6 Pallet Spaces of Apparel, Used - Good Condition, 10 Units'), '6 Pallet Spaces of Apparel')


class MoneyRowTests(_Base):
    def test_a_lot_without_a_manifest_is_rough_and_never_a_bid(self):
        lot(self.mp, 'a')
        r = self.rows()['a']
        self.assertTrue(r['rough'])
        self.assertEqual(r['verdict'], lot_review.CHECK)
        self.assertAlmostEqual(r['sells_for'], 20_000 * 0.4 * rates().keep('TRGET', 200.0), places=0)
        self.assertEqual(r['max'], lot_review.money('target', r['sells_for'], 500, 500)['max'])
        self.assertEqual((r['freight'], r['freight_basis'], r['units']), (500, 'quote', 100))
        self.assertEqual(r['categories'][0]['short'], 'Toys')

    def test_a_priced_manifest_gives_a_bid(self):
        a = lot(self.mp, 'm', retail=1_000, price=10, shipping_quote=Decimal('50'))
        for n in range(1, 21):
            ManifestRow.objects.create(auction=a, row_number=n, title=f'Game {n}', quantity=1, retail_value=Decimal('50'),
                                       raw_data={'Item Description': f'Game {n}', 'Qty': '1', 'Unit Retail': '50'})
        with mock.patch.object(lot_review, 'line_categories', side_effect=lambda rows, *a: {x.row_number: TOYS for x in rows}):
            lot_review.review_if_stale(a)
        r = self.rows()['m']
        self.assertFalse(r['rough'])
        self.assertEqual((r['manifest'], r['verdict'], r['sells_for'], r['retail']), ('yes', lot_review.BID, 400, 1_000))
        # Half of 400 = 200 landed: 200 / 1.03 card - 50 freight, / 1.05 fee.
        self.assertEqual(r['max'], 130)
        # 20 toys are two weeks of sales: half sells at its price, the rest at 30% in THE BINS.
        self.assertAlmostEqual(r['brings'], 400 * 0.65, places=1)

    def test_a_replaced_manifest_has_no_firm_max_until_it_is_priced(self):
        a = lot(self.mp, 'm', retail=1_000, price=10, shipping_quote=Decimal('50'))
        ManifestRow.objects.create(auction=a, row_number=1, title='Game', quantity=20, retail_value=Decimal('50'),
                                   raw_data={'Item Description': 'Game', 'Qty': '20', 'Unit Retail': '50'})
        lot_review.review_if_stale(a)
        self.assertFalse(self.rows()['m']['rough'])
        Auction.objects.filter(pk=a.pk).update(manifest_pulled_at=timezone.now() + timedelta(seconds=1))
        r = self.rows()['m']
        self.assertEqual((r['rough'], r['manifest'], r['verdict']), (True, 'yes', lot_review.CHECK))

    def test_the_least_next_bid_is_the_price_when_that_is_newer_or_missing(self):
        now = timezone.now()
        told = {'next_bid': Decimal('900'), 'next_bid_at': now}
        none = lot(self.mp, 'none', price=0, **told)
        LotReview.objects.create(auction=none, closes=[0.05] * 15 + [0.10] * 15, closes_at=now)  # like it: $500 to $1,000
        Auction.objects.update(current_price=None)
        lot(self.mp, 'old', price=500, listed_ago=timedelta(minutes=28), **told)
        lot(self.mp, 'fresh', price=850, listed_ago=timedelta(minutes=2), **told)  # one bid apart: it may be his own
        lot(self.mp, 'far', price=500, listed_ago=timedelta(minutes=2), **told)  # others have bid since
        lot(self.mp, 'read', price=500, listed_ago=timedelta(minutes=2), next_bid=900, next_bid_at=now - timedelta(minutes=5))
        rows = self.rows()
        self.assertEqual({k: (r['price'], r['next_bid']) for k, r in rows.items()}, {
            'none': (900, 900), 'old': (900, 900), 'fresh': (850, 900), 'far': (900, 900), 'read': (500, 900),
        })
        self.assertEqual(rows['old']['seen'], now.isoformat())
        self.assertGreaterEqual(rows['none']['likely']['low'], 900)

    def test_buy_now_is_the_price_inside_its_window(self):
        lot(self.mp, 'bn', price=0, buy_now_price=Decimal('1500'), buy_now_ends_at=timezone.now() + timedelta(hours=1))
        lot(self.mp, 'late', price=5, buy_now_price=Decimal('1500'), buy_now_ends_at=timezone.now() - timedelta(hours=1))
        rows = self.rows()
        self.assertEqual((rows['bn']['price'], rows['bn']['buy_now'], rows['bn']['likely']), (1500, True, None))
        self.assertAlmostEqual(rows['bn']['landed'], lot_review.landed_cost('target', 1500, 500), places=2)
        self.assertEqual((rows['late']['price'], rows['late']['buy_now']), (5, False))

    def test_a_buy_now_window_whose_price_did_not_come_says_so(self):
        lot(self.mp, 'dark', buy_now_ends_at=timezone.now() + timedelta(hours=1))
        Auction.objects.update(current_price=None)
        r = self.rows()['dark']
        self.assertEqual((r['buy_now'], r['price']), (False, None))
        self.assertIn('Buy now', [f['tag'] for f in r['flags'] if f['tone'] == 'good'])

    def test_a_salvage_lot_is_passed_and_says_so(self):
        """Home Depot sells a third of its lots as salvage, and no title says it."""
        lot(self.mp, 'junk', condition_summary="['Used Fair', 'Salvage']")
        lot(self.mp, 'good', condition_summary="['Used Good']")
        lot(self.mp, 'blank', condition_summary="['Unspecified']")
        rows = self.rows()
        self.assertEqual((rows['junk']['verdict'], rows['junk']['short'], rows['junk']['flags'][0]['tag']), (lot_review.PASS, False, 'Salvage'))
        self.assertEqual([rows[k]['condition'] for k in ('junk', 'good', 'blank')], ['Used Fair', 'Used Good', ''])
        self.assertEqual((rows['good']['verdict'], rows['good']['max']), (lot_review.CHECK, rows['junk']['max']))

    def test_no_freight_no_max(self):
        lot(self.mp, 'nf', shipping_quote=None)
        r = self.rows()['nf']
        self.assertEqual((r['max'], r['freight'], r['verdict'], r['landed']), (None, None, lot_review.NO_MATH, None))

    def test_his_max_wins_over_ours(self):
        lot(self.mp, 'mine', max_bid=Decimal('900'), buyer_notes='for the front table')
        r = self.rows()['mine']
        self.assertEqual((r['my_max'], r['mine'], r['notes']), (900, True, 'for the front table'))
        self.assertAlmostEqual(r['landed'], lot_review.landed_cost('target', 900, 500), places=2)

    def test_the_likely_close_and_profit_use_similar_lots(self):
        a = lot(self.mp, 'a', price=0)
        LotReview.objects.create(auction=a, closes=[0.05] * 15 + [0.10] * 15, closes_at=timezone.now())
        r = self.rows()['a']
        self.assertEqual((r['likely']['low'], r['likely']['high']), (1000, 2000))
        self.assertEqual(r['likely']['win'], 0.97)  # the max beats every similar close: never "100%"
        self.assertAlmostEqual(r['landed'], lot_review.landed_cost('target', r['likely']['mid'], 500), places=2)
        self.assertAlmostEqual(r['profit'], r['brings'] - r['landed'], places=1)
        self.assertAlmostEqual(r['top_landed'], lot_review.landed_cost('target', r['max'], 500), places=2)
        self.assertAlmostEqual(r['top_profit'], r['brings'] - r['top_landed'], places=1)

    def test_a_likely_close_keeps_two_figures_and_stays_over_the_price(self):
        a = lot(self.mp, 'a', retail=23_470, price=0)
        LotReview.objects.create(auction=a, closes=[0.05] * 15 + [0.10] * 15, closes_at=timezone.now())
        likely = self.rows()['a']['likely']
        self.assertEqual((likely['low'], likely['high']), (1200, 2300))
        Auction.objects.filter(pk=a.pk).update(current_price=Decimal('2340'), bid_count=0)
        self.assertEqual(self.rows()['a']['likely']['low'], 2340)

    def test_a_price_over_his_max_costs_the_price(self):
        lot(self.mp, 'past', price=2_000, max_bid=Decimal('900'))
        r = self.rows()['past']
        self.assertAlmostEqual(r['landed'], lot_review.landed_cost('target', 2_000, 500), places=2)
        self.assertAlmostEqual(r['top_landed'], lot_review.landed_cost('target', 900, 500), places=2)

    def test_weeks_of_one_category_are_a_flag_not_a_brake(self):
        lot(self.mp, 'deep', title='4 Pallets of Toys deep, 300 Units')
        r = self.rows()['deep']
        self.assertEqual([f['tone'] for f in r['flags'] if f['tag'] == '30 wk Toys'], ['info'])
        self.assertEqual(r['verdict'], lot_review.CHECK)


class ShortlistTests(_Base):
    def test_the_best_25_that_fit(self):
        for n in range(27):
            lot(self.mp, f'n{n}', retail=10_000 + n * 100)
        lot(self.mp, 'big', retail=150_000, shipping_quote=Decimal('9000'))
        rows = live_lots.build()['lots']
        short = [r for r in rows if r['short']]
        self.assertEqual(len(short), 25)
        self.assertEqual(rows[:25], short)
        self.assertTrue(all(r['size'] == 'fits' for r in short))
        self.assertEqual(max(r['retail'] for r in short), 12_600)

    def test_what_stays_off_it(self):
        lot(self.mp, 'over', price=9_000)
        a = lot(self.mp, 'passed')
        WatchlistEntry.objects.create(auction=a, status=WatchlistEntry.STATUS_PASSED)
        lot(self.mp, 'year', title='4 Pallets of Toys year, 600 Units')  # 60 weeks of toys
        lot(self.mp, 'rugs', title='4 Pallets of Area Rugs rugs, 100 Units')
        rows = self.rows()
        self.assertEqual({k: r['short'] for k, r in rows.items()}, dict.fromkeys(('over', 'passed', 'year', 'rugs'), False))
        self.assertEqual((rows['over']['verdict'], rows['rugs']['verdict']), (lot_review.OVER, lot_review.PASS))
        self.assertTrue(rows['passed']['passed'])
        self.assertFalse(rows['passed']['mine'])

    def test_a_lot_we_would_likely_lose_is_not_on_it(self):
        a = lot(self.mp, 'hot')
        LotReview.objects.create(auction=a, closes=[0.7] * 30, closes_at=timezone.now())
        r = self.rows()['hot']
        self.assertEqual((r['likely']['win'], r['short']), (0, False))


class EndedTests(_Base):
    def _ended(self, ext, **kw):
        a = lot(self.mp, ext, hours=-2, **kw)
        return a, {r['id']: r for r in live_lots.build()['ended']}

    def test_only_his_lots_with_their_result(self):
        lot(self.mp, 'not-his', hours=-2)
        _, rows = self._ended('over', max_bid=Decimal('400'), price=9_000)
        [r] = rows.values()
        self.assertEqual(r['result'], 'lost')  # it closed over his max and the stretch
        a, rows = self._ended('open', max_bid=Decimal('700'), price=500)
        self.assertEqual(rows[a.pk]['result'], '')
        Outcome.objects.create(auction=a, win=True, hammer_price=Decimal('500'))
        a, rows = self._ended('said', max_bid=Decimal('700'), price=500, listing_type='')
        IntakeBid.objects.create(listing_id='said', result=IntakeBid.RESULT_LOST)
        rows = {r['id']: r for r in live_lots.build()['ended']}
        self.assertEqual(rows[a.pk]['result'], 'lost')
        self.assertEqual(sorted(r['result'] for r in rows.values()), ['lost', 'lost', 'won'])

    def test_a_closed_lot_shows_the_newer_figure(self):
        """Costco: the price is this morning's, what B-Stock took next is from its last minute."""
        now = timezone.now()
        _, rows = self._ended('c', price=300, max_bid=Decimal('400'), listed_ago=timedelta(hours=9),
                              next_bid=Decimal('9000'), next_bid_at=now - timedelta(hours=2))
        [r] = rows.values()
        self.assertEqual((r['price'], r['next_bid'], r['result']), (9_000, None, 'lost'))
        Auction.objects.update(max_bid=Decimal('8950'))  # one bid under it: that last bid may be his, so it asks
        [r] = live_lots.build()['ended']
        self.assertEqual((r['price'], r['result']), (9_000, ''))

    def test_a_close_a_little_over_his_max_is_asked(self):
        """He bids at the very end and may go a bit past his max."""
        a, rows = self._ended('near', max_bid=Decimal('6000'), price=7_100)
        self.assertEqual(rows[a.pk]['result'], '')
        a, rows = self._ended('far', max_bid=Decimal('6000'), price=7_300)
        self.assertEqual(rows[a.pk]['result'], 'lost')

    def test_a_lot_he_passed_on_is_not_among_them(self):
        a, _ = self._ended('no', max_bid=Decimal('400'))
        WatchlistEntry.objects.create(auction=a, status=WatchlistEntry.STATUS_PASSED)
        self.assertEqual(live_lots.build()['ended'], [])
        Outcome.objects.create(auction=a, win=False)  # unless he said how it went
        self.assertEqual(len(live_lots.build()['ended']), 1)

    def test_an_order_is_a_win_with_its_number(self):
        vendor = Vendor.objects.update_or_create(code='TRGET', defaults={'name': 'Target', 'vendor_type': 'liquidation'})[0]
        po = PurchaseOrder.objects.create(vendor=vendor, order_number='TRGET-ABC-1234', ordered_date=timezone.localdate())
        a, rows = self._ended('won', purchase_order=po)
        self.assertEqual((rows[a.pk]['result'], rows[a.pk]['po']), ('won', {'id': po.pk, 'number': 'TRGET-ABC-1234'}))


class WantedTests(_Base):
    def test_his_lots_first_then_the_shortlist_never_what_cannot_come(self):
        short = lot(self.mp, 'short')
        mine = lot(self.mp, 'mine', max_bid=Decimal('5'))
        lot(self.mp, 'blocked', manifest_pull_blocked=True)
        lot(self.mp, 'soon', hours=0.1)
        lot(self.mp, 'over', price=9_000)
        have = lot(self.mp, 'have')
        ManifestRow.objects.create(auction=have, row_number=1, title='x', raw_data={})
        self.assertEqual(live_lots.lots_to_pull(10), [mine.pk, short.pk])
        self.assertEqual(live_lots.lots_to_pull(1), [mine.pk])


def staff(email='lots@example.com', group='Manager'):
    user = User.objects.create_user(email, 'T', 'U', password='x-pass-123')
    user.groups.add(Group.objects.get_or_create(name=group)[0])
    return user


class ApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.mp = seller()
        p = mock.patch.object(lot_review, 'load_rates', side_effect=lambda **_: rates())
        p.start()
        self.addCleanup(p.stop)
        self.client.force_authenticate(staff())

    def row(self, a):
        return next(r for r in self.client.get('/api/buying/live-lots/').data['lots'] if r['id'] == a.pk)

    def test_the_list(self):
        a = lot(self.mp, 'a')
        self.assertEqual(self.row(a)['short_title'], '4 Pallets of Toys a')
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/buying/live-lots/').status_code, 401)

    def _mark(self, a, **data):
        r = self.client.patch(f'/api/buying/auctions/{a.pk}/buyer/', data, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        return self.row(a)

    def test_any_lot_by_its_b_stock_id(self):
        a = lot(self.mp, '6b1845d544c3cd8b0fa69dfe', hours=-24 * 30)
        r = self.client.get('/api/buying/live-lots/?listing=6B1845D544C3CD8B0FA69DFE')
        self.assertEqual(r.data, {'id': a.pk})
        self.assertEqual(self.client.get('/api/buying/live-lots/?listing=nope').data, {'id': None})

    def test_his_marks_show_at_once(self):
        a = lot(self.mp, 'a')
        self.assertEqual(self._mark(a, max_bid='750', buyer_notes='good mix')['my_max'], 750)
        self.assertTrue(WatchlistEntry.objects.filter(auction=a).exists())  # a max gets its price checked often
        self.assertTrue(self._mark(a, passed=True)['passed'])
        self.assertFalse(self._mark(a, passed=False)['passed'])
        self.assertTrue(self.row(a)['mine'])
        self._mark(a, passed=True)
        self.assertTrue(self._mark(a, buyer_notes='still no')['passed'])
        row = self._mark(a, max_bid='800')  # a bid he means to make, so it is his again: the alarm, the fresh price
        self.assertEqual((row['passed'], row['mine']), (False, True))
        self.assertIsNone(self._mark(a, max_bid=None)['my_max'])
        self.assertFalse(self._mark(a, watch=False)['mine'])
        self.assertTrue(self._mark(a, watch=True)['mine'])

    def test_the_freight_b_stock_shows_him_beats_the_quote(self):
        a = lot(self.mp, 'a')
        before = self.row(a)
        after = self._mark(a, freight='900')
        self.assertEqual((after['freight'], after['freight_basis']), (900, 'yours'))
        self.assertLess(after['max'], before['max'])
        self.assertFalse(after['mine'])
        self.assertEqual(self._mark(a, freight='')['freight_basis'], 'quote')
        for body in ({'freight': 'x'}, {'freight': -5}, {'max_bid': 0}, {'max_bid': 'NaN'}):
            self.assertEqual(self.client.patch(f'/api/buying/auctions/{a.pk}/buyer/', body, format='json').status_code, 400)

    def test_won_lost_and_undo(self):
        a = lot(self.mp, 'a', hours=-1, max_bid=Decimal('700'))
        WatchlistEntry.objects.create(auction=a)

        def result(value):
            self.client.patch(f'/api/buying/auctions/{a.pk}/buyer/', {'result': value}, format='json')
            return self.client.get('/api/buying/live-lots/').data['ended'][0]['result']

        self.assertEqual(result('won'), 'won')
        self.assertFalse(PurchaseOrder.objects.exists())  # the B-Stock order brings the PO
        self.assertEqual(result('lost'), 'lost')
        self.assertEqual(result(''), '')

    def test_a_win_is_a_managers_to_record_and_to_undo(self):
        a = lot(self.mp, 'a', hours=-1, max_bid=Decimal('700'))
        people = {name: staff(f'{name}@example.com', group=name) for name in ('Employee', 'Manager')}

        def say(who, value):
            self.client.force_authenticate(people[who])
            return self.client.patch(f'/api/buying/auctions/{a.pk}/buyer/', {'result': value}, format='json').status_code

        self.assertEqual([say('Employee', 'won'), say('Employee', 'lost'), say('Manager', 'won')], [403, 200, 200])
        self.assertEqual([say('Employee', ''), say('Employee', 'lost')], [403, 403])
        self.assertTrue(Outcome.objects.get(auction=a).win)

    def test_the_lot_window(self):
        a = lot(self.mp, 'a')
        ManifestRow.objects.create(auction=a, row_number=1, title='Game', quantity=2, retail_value=Decimal('50'),
                                   raw_data={'Item Description': 'Game', 'Qty': '2', 'Unit Retail': '50'})
        with mock.patch.object(lot_review.threading, 'Thread') as thread, self.captureOnCommitCallbacks(execute=True):
            data = self.client.get(f'/api/buying/live-lots/{a.pk}/').data
        thread.assert_called_once()
        self.assertTrue(data['pricing'])
        self.assertIsNone(data['summary'])
        lot_review.review_if_stale(a)
        data = self.client.get(f'/api/buying/live-lots/{a.pk}/').data
        self.assertFalse(data['pricing'])
        self.assertEqual(data['lines']['cols'], lot_review.LINE_COLS)
        self.assertEqual(len(data['lines']['rows']), 1)
        self.assertEqual(data['summary']['units'], 2)
        self.assertEqual(self.client.get('/api/buying/live-lots/999999/').status_code, 404)

    def test_the_window_names_the_similar_lots(self):
        a = lot(self.mp, 'a')
        old = [lot(self.mp, f'old{n}', hours=-24 * (n + 1), retail=10_000) for n in range(30)]
        LotReview.objects.create(auction=a, closes=[0.05] * 30, close_ids=[x.pk for x in old], closes_at=timezone.now())
        data = self.client.get(f'/api/buying/live-lots/{a.pk}/').data
        self.assertEqual([x['id'] for x in data['similar']], [x.pk for x in old])  # newest first
        self.assertEqual((data['similar'][0]['title'], data['similar'][0]['retail'], data['similar'][0]['share']), ('4 Pallets of Toys old0', 10_000, 0.05))
        self.assertEqual(data['closes'], [1000] * 30)

    def test_the_window_asks_for_the_price_and_a_failure_still_shows_the_lot(self):
        a = lot(self.mp, 'a')
        with mock.patch('apps.buying.services.price_now.read_seller', side_effect=RuntimeError('down')) as ask:
            now = self.client.post(f'/api/buying/live-lots/{a.pk}/').data
        ask.assert_called_once()
        self.assertEqual(now['lot']['id'], a.pk)
        self.assertEqual(set(now), {'lot', 'money', 'pricing', 'odds', 'live'})

    def test_the_least_next_bid_counts_until_the_price_passes_it(self):
        a = lot(self.mp, 'a')
        top = self.row(a)['max']
        Auction.objects.filter(pk=a.pk).update(current_price=top - 50, next_bid=top + 5000)
        live_lots.clear_cache()
        row = self.row(a)
        self.assertEqual((row['next_bid'], row['verdict']), (top + 5000, 'over'))
        Auction.objects.filter(pk=a.pk).update(next_bid=top - 60)
        live_lots.clear_cache()
        row = self.row(a)
        self.assertIsNone(row['next_bid'])
        self.assertNotEqual(row['verdict'], 'over')


CSV = 'Item Description,Qty,Unit Retail,Ext. Retail,UPC\nDoll,2,50,100,000123456784\nGame,1,100,100,000123456791\n'


class ManifestDropTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.mp = seller()
        self.client.force_authenticate(staff())
        p = mock.patch.object(lot_review, 'price_soon')
        self.soon = p.start()
        self.addCleanup(p.stop)
        for cols in (['Item Description', 'Qty', 'Unit Retail', 'Ext. Retail', 'UPC'], ['Item Description', 'Qty', 'Unit Retail']):
            ManifestTemplate.objects.create(
                marketplace=self.mp, header_signature=compute_header_signature(cols), display_name='Known', is_reviewed=True,
                column_map={'title': 'Item Description', 'quantity': ['Qty'], 'retail_value': ['Unit Retail']}, category_fields=[],
            )

    def drop(self, name, body=CSV, **extra):
        return self.client.post(
            '/api/buying/manifest-drop/', {'file': SimpleUploadedFile(name, body.encode(), 'text/csv'), **extra}, format='multipart',
        )

    def test_the_file_name_finds_the_lot(self):
        a = lot(self.mp, 'a', title='2 Pallets of Toys/Games & More, 3 Units, Ext. Retail $200', retail=200)
        lot(self.mp, 'b', title='2 Pallets of Tools, 3 Units, Ext. Retail $200', retail=200)
        r = self.drop('BStock_2 Pallets of Toys_Games & More, 3 Units, Ext. Retail $200_Manifest (1).csv')
        self.assertEqual((r.status_code, r.data['status'], r.data['lot']['id'], r.data['lines']), (200, 'ok', a.pk, 2))
        self.assertEqual(a.manifest_rows.count(), 2)
        self.soon.assert_called_once_with([a.pk])

    def test_a_long_title_is_cut_in_the_file_name(self):
        title = 'Truckload (24 Pallet Spaces) of Toys, Kitchen, Small Appliances, Home Decor, Lamps, Bedding, Towels, Storage, Pets, Books & More, 3 Units'
        a = lot(self.mp, 'a', title=title, retail=200)
        self.assertEqual(self.drop(f'BStock_{title[:128]}_Manifest.csv').data['lot']['id'], a.pk)

    def test_the_total_tells_repeated_titles_apart(self):
        title = '2 Pallets of Toys and Games, 3 Units'
        lot(self.mp, 'a', title=title, retail=900)
        b = lot(self.mp, 'b', title=title, retail=200)
        self.assertEqual(self.drop(f'BStock_{title}_Manifest.csv').data['lot']['id'], b.pk)
        c = lot(self.mp, 'c', title=title, retail=200)
        r = self.drop(f'BStock_{title}_Manifest.csv').data
        self.assertEqual((r['status'], {x['id'] for x in r['choices']}), ('choose', {b.pk, c.pk}))
        r = self.drop(f'BStock_{title}_Manifest.csv', auction=c.pk).data
        self.assertEqual((r['status'], r['lot']['id']), ('ok', c.pk))

    def test_a_name_that_fits_with_a_total_that_does_not_is_asked(self):
        title = '2 Pallets of Toys and Games, 3 Units'
        name = f'BStock_{title}_Manifest.csv'
        a = lot(self.mp, 'a', title=title, retail=900)
        r = self.drop(name).data
        self.assertEqual((r['status'], r['detail'], [x['id'] for x in r['choices']]), ('choose', 'Which lot is it?', [a.pk]))
        self.assertEqual(self.drop(name, auction=a.pk).data['lot']['id'], a.pk)  # he picked it, or has it open
        b = lot(self.mp, 'b', title=title, retail=200)
        self.assertEqual(self.drop(name, auction=a.pk).data['lot']['id'], b.pk)  # its twin has that total

    def test_new_columns_the_ai_cannot_read_are_asked_again(self):
        a = lot(self.mp, 'a', title='2 Pallets of Toys, 3 Units', retail=200)
        body = CSV.replace('Item Description', 'Thing')

        def learn(stub, *args, **kw):
            stub.column_map, stub.is_reviewed = {'title': 'Thing', 'quantity': ['Qty'], 'retail_value': ['Unit Retail']}, True
            stub.save()
            return True

        with mock.patch('apps.core.services.llm_router.is_provider_configured', return_value=True), \
                mock.patch.object(manifest_upload, 'propose_manifest_template_with_ai', side_effect=[False]) as ai:
            r = self.drop('x.csv', body=body, auction=a.pk)
            self.assertEqual((r.status_code, r.data['detail']), (400, 'Dash could not tell what the columns of this manifest are. Drop it again.'))
            ai.side_effect = learn
            self.assertEqual(self.drop('x.csv', body=body, auction=a.pk).data['lines'], 2)
        self.assertEqual(ai.call_count, 2)

    def test_a_file_dropped_on_another_open_lot_goes_to_the_lot_it_names(self):
        a = lot(self.mp, 'a', title='2 Pallets of Toys and Games, 3 Units', retail=200)
        open_lot = lot(self.mp, 'b', title='5 Pallets of Garden Tools, 90 Units', retail=9_000)
        name = 'BStock_2 Pallets of Toys and Games, 3 Units_Manifest.csv'
        self.assertEqual(self.drop(name, auction=open_lot.pk).data['lot']['id'], a.pk)
        lot(self.mp, 'c', title='1 Pallet of Dolls, 1 Units', retail=7)
        r = self.drop('my file.csv', body='Item Description,Qty,Unit Retail\nDoll,1,7\n', auction=open_lot.pk).data
        self.assertEqual((r['status'], r['lot']['id']), ('ok', open_lot.pk))  # it names no lot: his word

    def test_a_file_for_a_lot_dash_does_not_have_never_replaces_the_open_lots_manifest(self):
        open_lot = lot(self.mp, 'b', title='5 Pallets of Garden Tools, 90 Units', retail=9_000)
        ManifestRow.objects.create(auction=open_lot, row_number=1, title='Shovel', quantity=90, retail_value=Decimal('100'))
        r = self.drop('BStock_3 Pallets of Bedding, 40 Units_Manifest.csv', auction=open_lot.pk).data
        self.assertEqual((r['status'], r['detail']), ('none', 'No lot in Dash fits this file.'))
        twins = [lot(self.mp, x, title='2 Pallets of Toys and Games, 3 Units', retail=200) for x in ('c', 'd')]
        r = self.drop('BStock_2 Pallets of Toys and Games, 3 Units_Manifest.csv', auction=open_lot.pk).data
        self.assertEqual((r['status'], {x['id'] for x in r['choices']}), ('choose', {x.pk for x in twins}))
        self.assertEqual([x.title for x in open_lot.manifest_rows.all()], ['Shovel'])
        # B-Stock renamed the lot since: the total is this lot's.
        Auction.objects.filter(pk=open_lot.pk).update(total_retail_value=Decimal('201'))
        r = self.drop('BStock_3 Pallets of Bedding, 40 Units_Manifest.csv', auction=open_lot.pk).data
        self.assertEqual((r['status'], r['lot']['id']), ('ok', open_lot.pk))

    def test_an_open_lot_without_a_retail_takes_no_other_lots_file(self):
        open_lot = lot(self.mp, 'b', title='5 Pallets of Garden Tools, 90 Units', retail=0)
        Auction.objects.filter(pk=open_lot.pk).update(total_retail_value=None)
        ManifestRow.objects.create(auction=open_lot, row_number=1, title='Shovel', quantity=90, retail_value=Decimal('100'))
        r = self.drop('BStock_3 Pallets of Bedding, 40 Units_Manifest.csv', auction=open_lot.pk).data
        self.assertEqual(r['status'], 'none')
        named = lot(self.mp, 'c', title='3 Pallets of Bedding, 40 Units', retail=230)  # 13% off the file's total
        r = self.drop('BStock_3 Pallets of Bedding, 40 Units_Manifest.csv', auction=open_lot.pk).data
        self.assertEqual((r['status'], [x['id'] for x in r['choices']]), ('choose', [named.pk]))
        self.assertEqual([x.title for x in open_lot.manifest_rows.all()], ['Shovel'])
        # Its own name, or a file with no name, is still this lot's.
        self.assertEqual(self.drop('BStock_5 Pallets of Garden Tools, 90 Units_Manifest.csv', auction=open_lot.pk).data['lot']['id'], open_lot.pk)

    def test_a_renamed_file_goes_by_its_totals(self):
        a = lot(self.mp, 'a', title='2 Pallets of Toys, 3 Units', retail=200)
        lot(self.mp, 'b', title='2 Pallets of Tools, 9 Units', retail=200)
        self.assertEqual(self.drop('toys.csv').data['lot']['id'], a.pk)
        Auction.objects.filter(pk=a.pk).update(total_retail_value=Decimal('200.60'))  # 0.3% off: another lot may be that close
        self.assertEqual(self.drop('toys.csv').data['status'], 'none')
        self.assertEqual(self.drop('toys.csv', body='Item Description,Qty,Unit Retail\nDoll,1,7\n').data['status'], 'none')

    def test_what_is_not_a_manifest_is_refused_in_plain_words(self):
        r = self.drop('x.csv', body='a,b\n1,2\n')
        self.assertEqual((r.status_code, r.data['code']), (400, 'bad_file'))
        self.assertIn('retail', r.data['detail'])
        self.assertEqual(self.client.post('/api/buying/manifest-drop/', {}, format='multipart').data['code'], 'missing_file')
        self.assertEqual(self.drop('x.csv', auction='999999').status_code, 404)


class TitleInTests(SimpleTestCase):
    def test_only_b_stocks_own_names(self):
        self.assertEqual(manifest_drop.title_in(r'C:\Downloads\BStock_2 Pallets of Toys_Manifest (2).csv'), '2 pallets of toys')
        self.assertEqual(manifest_drop.title_in('B-Stock_2 Pallets of Toys_Manifest.CSV'), '2 pallets of toys')
        self.assertEqual(manifest_drop.title_in('manifest.csv'), '')
