"""What a lot is worth and the most to bid: rates, manifest lines, depth, money, verdicts, storing."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.buying.models import Auction, LotReview, ManifestRow, Marketplace
from apps.buying.services import lot_review as lr
from apps.inventory.models import Category, Item, Product, PurchaseOrder, Vendor
from apps.pos.models import BinItem

TOYS, KITCHEN, APPAREL = 'Toys & games', 'Kitchen & dining', 'Apparel & accessories'


def rates(**kw) -> lr.Rates:
    """Toys bring 40% and Kitchen 30% at Target; half of either sells at its price; 10 toys and 5 kitchen sell a week."""
    base = {
        'sold': lr.Shares.build([('TRGET', TOYS, 1_000_000, 100, 40), ('TRGET', KITCHEN, 1_000_000, 100, 30)], fallback=0.36, cap=0.9),
        'moves': lr.Shares.build([('TRGET', TOYS, 1_000_000, 100, 50), ('TRGET', KITCHEN, 1_000_000, 100, 50)], fallback=0.58, cap=0.95),
        'units': {TOYS: (10.0, 40), KITCHEN: (5.0, 100)},
    }
    return lr.Rates(**{**base, **kw})


def row(n, title, qty, unit, product=None, upc=''):
    return ManifestRow(
        row_number=n, title=title, quantity=qty, retail_value=Decimal(str(unit)), matched_product_id=product, upc=upc,
        raw_data={'Item Description': title, 'Qty': str(qty), 'Unit Retail': str(unit)},
    )


def price(rows, sales=None, categories=None, use=None):
    with mock.patch.object(lr, 'line_categories', return_value=categories or {r.row_number: TOYS for r in rows}):
        return lr.price_lines(rows, 'TRGET', use or rates(), sales or {})


class SharesTests(SimpleTestCase):
    def test_a_thin_cell_leans_on_its_category_scaled_to_the_seller(self):
        s = lr.Shares.build([
            ('TRGET', TOYS, 10, 100, 90), ('WAL', TOYS, 10_000, 100_000, 40_000), ('TRGET', KITCHEN, 5_000, 50_000, 20_000),
        ], fallback=0.36, cap=0.9)
        value, basis = s.get('TRGET', TOYS)
        self.assertEqual(basis, 'category')
        self.assertLess(value, 0.5)  # 10 sales at 90% barely move it off the 40% everyone else shows

    def test_no_sales_at_all_uses_the_fallback(self):
        self.assertEqual(lr.Shares(0.36, 0.9).get('TRGET', TOYS), (0.36, 'seller'))
        self.assertEqual(lr.Shares.build([('TRGET', TOYS, 3, 100, 90)], fallback=0.36, cap=0.9).overall, 0.36)

    def test_the_cap_holds(self):
        s = lr.Shares.build([('TRGET', TOYS, 100_000, 100, 120)], fallback=0.36, cap=0.9)
        self.assertEqual(s.get('TRGET', TOYS)[0], 0.9)


class LineTests(SimpleTestCase):
    def test_a_line_is_worth_its_category_rate(self):
        [x] = price([row(1, 'Doll', 2, 50)])
        self.assertAlmostEqual(x['sells'], 20, places=2)
        self.assertAlmostEqual(x['total'], 40, places=2)
        self.assertEqual((x['basis'], x['to_bins']), ('seller category', 0))

    def test_our_own_sales_of_the_product_beat_the_category(self):
        [x] = price([row(1, 'Doll', 1, 50, product=7)], {7: {'sold': 3, 'avg': 12.0, 'shelf': 4, 'ratio': 0.6}})
        self.assertAlmostEqual(x['sells'], 30, places=2)
        self.assertEqual((x['basis'], x['sold'], x['shelf']), ('ours', 3, 4))
        [x] = price([row(1, 'Doll', 1, 50, product=7)], {7: {'sold': 1, 'avg': 45.0, 'shelf': 0, 'ratio': None}})
        self.assertAlmostEqual(x['sells'], 20, places=2)  # one sale is not enough

    def test_units_past_ten_of_one_product_go_to_the_bins_even_across_lines(self):
        a, b = price([row(1, 'Doll', 8, 100, upc='012345678905'), row(2, 'Doll again', 6, 100, upc='012345678905')])
        self.assertEqual((a['to_bins'], b['to_bins']), (0, 4))
        self.assertAlmostEqual(b['total'], 2 * 40 + 4 * 40 * 0.3, places=2)

    def test_a_walmart_case_counts_its_pieces(self):
        rows = [row(1, '20 PC 3149 - NB BOOT', 2, 100), row(2, '6 PC Comb Hair Clip', 1, 10.59), row(3, '4 PC Patio Set', 1, 300)]
        with mock.patch.object(lr, 'line_categories', return_value={r.row_number: TOYS for r in rows}):
            case, clip, patio = lr.price_lines(rows, 'WAL', rates(), {})
        self.assertEqual((case['to_bins'], clip['to_bins'], patio['to_bins']), (1.5, 0, 0))  # 40 pieces: 10 are half a case
        self.assertAlmostEqual(case['total'], case['sells'] * (0.5 + 1.5 * 0.3), places=2)
        self.assertEqual(lr.summarize([case], 200.0)['deep_share'], 1)
        self.assertEqual(price(rows[:1])[0]['to_bins'], 0)  # only Walmart writes it so

    def test_no_retail_and_no_sales_is_worth_nothing_and_is_counted(self):
        lines = price([row(1, 'Mystery', 3, 0), row(2, 'Doll', 1, 50)])
        self.assertEqual(lines[0]['total'], 0)
        self.assertEqual(lr.summarize(lines, 50.0)['zero_lines'], 1)

    def test_the_summary(self):
        lines = price([row(1, 'Doll', 20, 10), row(2, 'Pan', 1, 100), row(3, 'Christmas tree topper', 1, 100)],
                      categories={1: TOYS, 2: KITCHEN, 3: KITCHEN})
        s = lr.summarize(lines, 400.0)
        self.assertEqual((s['retail'], s['units'], s['lines'], s['products']), (400, 22, 3, 3))
        self.assertEqual([c['name'] for c in s['categories']], [TOYS, KITCHEN])
        self.assertEqual(s['deep_share'], 0.5)
        self.assertEqual(s['seasons'], {'Christmas': 0.25})
        self.assertEqual(s['averaged_share'], 0)
        self.assertFalse(s['wrong_manifest'])
        self.assertTrue(lr.summarize(lines, 900.0)['wrong_manifest'])


class MoneyTests(SimpleTestCase):
    def test_the_max_lands_the_lot_at_half_of_what_it_sells_for(self):
        m = lr.money('walmart', 10_000, 1_000, 2_000)
        self.assertEqual(m['max'], 3840)  # (5000 - 1000) / 1.04, down to $10
        self.assertEqual(m['stretch'], 4800)
        self.assertAlmostEqual(m['landed'], 2_000 * 1.04 + 1_000)
        self.assertLessEqual(lr.landed_cost('walmart', m['max'], 1_000), 5_000)

    def test_target_pays_a_card_fee_on_everything(self):
        self.assertAlmostEqual(lr.landed_cost('target', 1_000, 500), (1_050 + 500) * 1.03)
        self.assertLessEqual(lr.landed_cost('target', lr.money('target', 10_000, 500, None)['max'], 500), 5_000)

    def test_no_freight_no_max_and_a_max_is_never_negative(self):
        self.assertIsNone(lr.money('target', 10_000, None, 5)['max'])
        self.assertEqual(lr.money('target', 1_000, 900, 5)['max'], 0)


class VerdictTests(SimpleTestCase):
    def _auction(self, title='4 Pallets of Toys', retail=20_000):
        return Auction(marketplace=Marketplace(slug='target', name='Target'), title=title, total_retail_value=retail)

    def _summary(self, **kw):
        return {
            'skip_share': 0, 'top_share': 0.1, 'top_title': 'Doll', 'deep_share': 0, 'averaged_share': 0, 'retail': 20_000,
            'seasons': {}, **kw,
        }

    def _v(self, price, summary='yes', title='4 Pallets of Toys', sells=10_000, freight=500):
        summary = self._summary() if summary == 'yes' else summary
        a = self._auction(title)
        verdict, flags = lr.verdict(a, summary, lr.money('target', sells, freight, price), price)
        return verdict, [f['tag'] for f in flags]

    def test_bid_stretch_over(self):
        self.assertEqual(self._v(1_000)[0], lr.BID)
        self.assertEqual(self._v(4_500)[0], lr.STRETCH)
        self.assertEqual(self._v(6_000)[0], lr.OVER)

    def test_no_manifest_is_never_a_bid(self):
        self.assertEqual(self._v(1_000, summary=None)[0], lr.CHECK)

    def test_what_he_never_buys_is_a_pass(self):
        self.assertEqual(self._v(10, summary=None, title='4 Pallets of Rugs & Tabletop Items')[0], lr.PASS)
        self.assertEqual(self._v(10, summary=self._summary(skip_share=0.5))[0], lr.PASS)
        self.assertEqual(self._v(10, summary=self._summary(top_share=0.5)), (lr.PASS, ['One product']))
        self.assertEqual(self._v(10, summary=None, title='2 Pallets of Bed Frames & Mattresses')[0], lr.CHECK)

    def test_it_says_when_much_of_the_price_is_only_an_average(self):
        self.assertEqual(self._v(10, summary=self._summary(averaged_share=0.61)), (lr.BID, ['Averaged 61%']))
        self.assertEqual(self._v(10, summary=self._summary(averaged_share=0.2)), (lr.BID, []))

    def test_a_season_that_is_over(self):
        with mock.patch.object(lr.timezone, 'localdate', return_value=timezone.datetime(2026, 12, 27).date()):
            self.assertEqual(self._v(10, summary=self._summary(seasons={'Christmas': 0.6})), (lr.PASS, ['Christmas over']))
            self.assertEqual(self._v(10, summary=self._summary(seasons={'Christmas': 0.3})), (lr.BID, ['Christmas over']))
        with mock.patch.object(lr.timezone, 'localdate', return_value=timezone.datetime(2026, 9, 1).date()):
            self.assertEqual(self._v(10, summary=self._summary(seasons={'Christmas': 0.6})), (lr.BID, []))

    def test_no_number(self):
        self.assertEqual(self._v(10, freight=None), (lr.NO_MATH, ['No freight']))
        self.assertEqual(self._v(10, sells=1_000, freight=5_000), (lr.PASS, ['Freight']))
        self.assertEqual(self._v(10, summary=self._summary(wrong_manifest=True)), (lr.NO_MATH, ['Wrong manifest?']))


class BringsInTests(SimpleTestCase):
    def test_what_does_not_sell_goes_to_the_bins(self):
        out = lr.brings_in('target', [{'name': TOYS, 'share': 1, 'sells': 1_000, 'units': 20}], rates())
        self.assertAlmostEqual(out['total'], 1_000 * (0.5 + 0.5 * 0.3), places=2)
        self.assertEqual((out['weeks'], out['weeks_in']), (2.0, TOYS))

    def test_more_than_we_can_sell_in_time_brings_less(self):
        # 240 toys at 10 a week = 24 weeks, twice the room: half of the usual share sells at its price.
        out = lr.brings_in('target', [{'name': TOYS, 'share': 1, 'sells': 1_000, 'units': 240}], rates())
        self.assertAlmostEqual(out['total'], 1_000 * (0.25 + 0.75 * 0.3), places=2)

    def test_units_past_ten_are_cut_once(self):
        # 20 dolls at $40: ten at their price (half of them sell, half end in THE BINS), ten in THE BINS from the start.
        lines = price([row(1, 'Doll', 20, 100)])
        summary = lr.summarize(lines, 2_000.0)
        self.assertEqual((summary['categories'][0]['deep'], summary['categories'][0]['to_bins']), (120, 10))
        out = lr.brings_in('target', summary['categories'], rates())
        self.assertAlmostEqual(out['total'], 400 * 0.65 + 120, places=2)
        self.assertEqual((out['at_price'], out['moves'], out['weeks']), (200, 0.25, 2.0))

    def test_the_two_shares_add_up_to_what_it_brings(self):
        lines = price([row(1, 'Doll', 35, 100), row(2, 'Game', 90, 20)])
        out = lr.brings_in('target', lr.summarize(lines, 5_300.0)['categories'], rates())
        full = sum(x['sells'] * x['qty'] for x in lines)
        self.assertAlmostEqual(out['at_price'], full * out['moves'], delta=full * 0.001)
        self.assertAlmostEqual(out['total'], out['at_price'] + (full - out['at_price']) * lr.BIN_SHARE, places=1)

    def test_nothing_to_sell(self):
        self.assertIsNone(lr.brings_in('target', [], rates()))


class RoughTests(SimpleTestCase):
    def test_retail_times_the_title_mix_and_what_depth_leaves(self):
        a = Auction(
            marketplace=Marketplace(slug='target'), title='4 Pallets of Toys & Kitchen, 500 Units, Ext. Retail $10,000',
            total_retail_value=10_000, ai_category_estimates={TOYS: 60, KITCHEN: 40},
        )
        use = rates(depth=[('TRGET', 20.0, 0.8)] * 6)
        out = lr.rough(a, use)
        self.assertAlmostEqual(out['sells_for'], (6_000 * 0.4 + 4_000 * 0.3) * 0.8, places=0)
        self.assertEqual([(c['name'], c['units']) for c in out['categories']], [(TOYS, 300), (KITCHEN, 200)])
        # Lots like it keep 80%: two sevenths of the units are past ten of one product, at 30%.
        self.assertEqual([c['to_bins'] for c in out['categories']], [86, 57])
        self.assertAlmostEqual(out['categories'][0]['deep'], 2_400 * (0.2 / 0.7) * 0.3, places=1)

    def test_units_are_a_number_in_the_title(self):
        self.assertEqual(lr.units_from_title('2 Pallets of Toys, 1,204 Units, Dallas, TX'), 1204)
        self.assertIsNone(lr.units_from_title('2 Pallets of Toys, Games, Items, Dallas, TX'))

    def test_no_retail_no_number(self):
        a = Auction(marketplace=Marketplace(slug='target'), title='A lot', total_retail_value=None)
        self.assertIsNone(lr.rough(a, rates())['sells_for'])


class StoreTests(TestCase):
    def setUp(self):
        cache.clear()
        self.mp = Marketplace.objects.update_or_create(slug='target', defaults={'name': 'Target', 'is_active': True})[0]
        self.lot = Auction.objects.create(
            marketplace=self.mp, external_id='a', title='1 Pallet of Toys', total_retail_value=Decimal('200'),
            end_time=timezone.now() + timedelta(hours=5), status=Auction.STATUS_OPEN, last_listed_at=timezone.now(),
        )
        for n in (1, 2):
            ManifestRow.objects.create(
                auction=self.lot, row_number=n, title=f'Doll number {n}', quantity=1, retail_value=Decimal('100'),
                raw_data={'Item Description': f'Doll number {n}', 'Qty': '1', 'Unit Retail': '100'},
            )

    def test_a_manifest_is_priced_once_until_it_changes(self):
        self.assertTrue(lr.review_if_stale(self.lot))
        r = LotReview.objects.get(auction=self.lot)
        self.assertEqual(float(r.sells_for), round(200 * lr.FALLBACK_RATE, 2))
        self.assertEqual(len(r.lines), 2)
        self.assertEqual(len(r.lines[0]), len(lr.LINE_COLS))
        self.assertTrue(lr.is_priced(self.lot))
        self.assertFalse(lr.review_if_stale(self.lot))

    def test_a_manifest_that_came_while_the_last_one_was_priced_is_not_priced_yet(self):
        self.lot.manifest_pulled_at = timezone.now()
        real = lr.lot_lines

        def replaced(auction, *args, **kw):
            out = real(auction, *args, **kw)
            auction.manifest_pulled_at = timezone.now()  # a new file, between reading the lines and storing their price
            return out

        with mock.patch.object(lr, 'lot_lines', side_effect=replaced):
            lr.review_if_stale(self.lot)
        r = LotReview.objects.get(auction=self.lot)
        self.assertFalse(lr.is_current(self.lot, r))
        self.lot.manifest_pulled_at = r.reviewed_at
        self.assertTrue(lr.is_current(self.lot, r))
        self.assertFalse(lr.is_current(self.lot, None))

    def test_the_manifest_goes_away_and_so_does_its_number(self):
        lr.review_if_stale(self.lot)
        self.lot.manifest_rows.all().delete()
        self.assertTrue(lr.review_if_stale(self.lot))
        r = LotReview.objects.get(auction=self.lot)
        self.assertEqual((r.key, r.sells_for, r.lines), ('', None, []))

    def test_prune_drops_old_closes_and_old_lines(self):
        lr.review_if_stale(self.lot)
        bare = Auction.objects.create(marketplace=self.mp, external_id='b', title='x', end_time=timezone.now() - timedelta(days=8))
        LotReview.objects.create(auction=bare, closes=[0.1] * 30)
        self.assertEqual(lr.prune(), 1)
        self.assertTrue(LotReview.objects.get(auction=self.lot).lines)
        vendor = Vendor.objects.update_or_create(code='TRGET', defaults={'name': 'Target', 'vendor_type': 'liquidation'})[0]
        po = PurchaseOrder.objects.create(vendor=vendor, order_number='T-9', ordered_date=timezone.localdate())
        Auction.objects.filter(pk=self.lot.pk).update(end_time=timezone.now() - timedelta(days=15), purchase_order=po)
        lr.prune()
        self.assertTrue(LotReview.objects.get(auction=self.lot).lines)  # one he bought keeps them
        Auction.objects.filter(pk=self.lot.pk).update(purchase_order=None)
        lr.prune()
        r = LotReview.objects.get(auction=self.lot)
        self.assertEqual(r.lines, [])
        self.assertIsNotNone(r.sells_for)  # the totals stay for the report cards

    def test_rates_come_from_our_sales_net_of_thriftbucks(self):
        vendor = Vendor.objects.update_or_create(code='TRGET', defaults={'name': 'Target', 'vendor_type': 'liquidation'})[0]
        po = PurchaseOrder.objects.create(vendor=vendor, order_number='T-1', ordered_date=timezone.localdate())
        category = Category.objects.get_or_create(name=TOYS)[0]
        product = Product.objects.create(title='Doll', category=category)
        now = timezone.now()
        for i in range(120):
            Item.objects.create(
                sku=f'ITMT{i:04d}', product=product, purchase_order=po, price=Decimal('50'), retail=Decimal('100'),
                status='sold', sold_at=now - timedelta(days=3), sold_for=Decimal('50'), sold_net=Decimal('40'),
                checked_in_at=now - timedelta(days=90),
            )
        got = lr.load_rates(use_cache=False)
        self.assertAlmostEqual(got.rate('TRGET', TOYS)[0], 0.40, places=2)
        self.assertEqual(got.units[TOYS][0], 120 / 8)
        self.assertAlmostEqual(lr.product_prices({product.pk})[product.pk]['ratio'], 0.40, places=2)
        # Half of them went through THE BINS at a tenth of retail: no price, and not sold at one.
        ids = list(Item.objects.order_by('sku').values_list('pk', flat=True)[:60])
        Item.objects.filter(pk__in=ids).update(sold_for=Decimal('10'), sold_net=Decimal('10'))
        BinItem.objects.bulk_create([BinItem(item_id=pk) for pk in ids])
        got = lr.load_rates(use_cache=False)
        self.assertAlmostEqual(got.rate('TRGET', TOYS)[0], 0.40, places=2)
        self.assertEqual(got.units[TOYS], (60 / 8, 0))
        self.assertLess(got.moves.get('TRGET', TOYS)[0], 0.6)
        mine = lr.product_prices({product.pk})[product.pk]
        self.assertEqual((mine['sold'], round(mine['ratio'], 2)), (60, 0.4))


class BackgroundTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_one_thread_per_lot_until_it_is_done(self):
        with mock.patch.object(lr.threading, 'Thread') as thread, self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(lr.price_soon([5, 5, 6]), [5, 6])
            self.assertEqual(lr.price_soon([5]), [])
        thread.assert_called_once()
        self.assertTrue(lr.is_pricing(5))
