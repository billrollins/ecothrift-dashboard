"""First Price by Type x Few/Deep at Preprocessing (Dash Update #257; Bill 2026-12-07 "Yes, next truck").

Covered: the shares and set Prices, Christmas season, depth across lines and the floor, the switch (off = the old
classes, untouched), Send carrying Type and Few/Deep onto Processing rows, and check-in putting them on the items.
"""
from datetime import date
from decimal import Decimal as D

from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import AppSetting
from apps.inventory.models import Item, PreprocessingRow, ProcessingRow, Product, PurchaseOrder, Vendor
from apps.prep_steps.models import PrepLine
from apps.prep_steps.services import load as L, rules as R, send as SEND, steps as S
from apps.prep_steps.services.flags import line_flags
from apps.prep_steps.tests.test_send import RAW, _user

USUAL = D('0.55')


class ShareTests(SimpleTestCase):
    def test_the_plan_table_at_the_usual_target(self):
        def share(code):
            return R.type_depth_share(code, USUAL, today=date(2026, 12, 7))

        self.assertEqual((share('EVRY-F'), share('EVRY-D')), (D('0.600'), D('0.450')))
        self.assertEqual((share('TOYS-F'), share('TOYS-D')), (D('0.620'), D('0.500')))
        self.assertEqual((share('HOME-F'), share('HOME-D')), (D('0.550'), D('0.400')))
        # Deep Tech / Seasonal start at 40% (Mainline 12-07): a low first Price did not move slow stock.
        self.assertEqual((share('TECH-F'), share('TECH-D')), (D('0.500'), D('0.400')))
        self.assertEqual((share('SEAS-F'), share('SEAS-D')), (D('0.450'), D('0.400')))
        self.assertEqual((share('UNSR-F'), share('UNSR-D')), (D('0.450'), D('0.300')))
        self.assertIsNone(share('APRL-D'))  # a set Price
        self.assertIsNone(share('GEN'))  # an old class is not a Type x Depth class

    def test_shares_move_with_the_truck_target(self):
        self.assertEqual(R.type_depth_share('HOME-F', D('0.44')), D('0.440'))
        self.assertEqual(R.type_depth_share('TOYS-F', D('1.00')), D('1'))  # never over retail

    def test_christmas_is_65_until_dec_20_then_seasonal(self):
        self.assertEqual(R.type_depth_share('XMS-F', USUAL, today=date(2026, 12, 7)), D('0.650'))
        self.assertEqual(R.type_depth_share('XMS-F', USUAL, today=date(2026, 12, 21)), D('0.450'))
        self.assertEqual(R.type_depth_share('XMS-F', USUAL, today=date(2026, 10, 31)), D('0.450'))
        self.assertEqual(R.type_depth_share('XMS-D', USUAL, today=date(2026, 12, 7)), D('0.400'))

    def test_apparel_deep_set_prices_by_retail(self):
        self.assertEqual([R.apparel_deep_price(D(r)) for r in ('0', '14.99', '15', '29.99', '30', '200')],
                         [D('2.00'), D('2.00'), D('3.00'), D('3.00'), D('5.00'), D('5.00')])
        self.assertTrue(R.is_fixed_price('APRL-D'))
        self.assertFalse(R.is_fixed_price('APRL-F'))

    def test_codes(self):
        self.assertEqual(R.split_code('HOME-D'), ('HOME', 'D'))
        self.assertEqual(R.split_code('GEN'), ('', ''))
        self.assertEqual(R.split_code('HOME-X'), ('', ''))
        self.assertTrue(all(len(f'{c}-D') <= 8 for c in R.TYPES))  # fits PrepLine.price_class

    def test_type_by_category_christmas_and_no_title(self):
        def t(title, category=''):
            return R.type_code_for(PrepLine(title=title, src_title=title, category=category))[0]

        self.assertEqual(t('Bath Towel', 'Bedding & bath'), 'HOME')
        self.assertEqual(t('Cordless Drill', 'Tools & hardware'), 'TECH')
        self.assertEqual(t('Spider Archway Halloween', 'Party, seasonal & novelty'), 'SEAS')
        self.assertEqual(t('Glass Ornament Set', 'Home décor & lighting'), 'XMS')
        self.assertEqual(t('Flannel Shacket', 'Apparel & accessories'), 'APRL')
        self.assertEqual(t('Something', R.MIXED), 'UNSR')
        self.assertEqual(t('Something'), 'UNSR')
        self.assertEqual(t('Unknown Item', 'Kitchen & dining'), 'UNSR')
        self.assertEqual(t('Glue Sticks', 'Arts & crafts'), 'EVRY')


class EngineTests(TestCase):
    def setUp(self):
        self.vendor = Vendor.objects.create(name='Walmart', code='WTDP')
        self.manager = _user('boss-td@example.com', 'Manager')

    def _order(self, number, raws):
        po = PurchaseOrder.objects.create(
            vendor=self.vendor, order_number=number, ordered_date=timezone.localdate(), total_cost=D('100'),
            purchase_cost=D('100'), retail_value=D('500'), manifest_headers=list(raws[0]),
        )
        for i, raw in enumerate(raws, start=1):
            PreprocessingRow.objects.create(purchase_order=po, row_number=i, raw_row=raw)
        return po

    def _on(self, value=True):
        AppSetting.objects.update_or_create(key=R.TYPE_DEPTH_SETTING, defaults={'value': value})

    def _prepped(self, po):
        run = L.load(po)
        for _ in range(7):
            S.next_step(run)
            run.refresh_from_db()
        return run

    def _lines(self, run):
        return list(run.lines.order_by('row_number'))

    def test_off_keeps_the_old_classes(self):
        self.assertFalse(R.type_depth_on())
        run = self._prepped(self._order('TD-OFF', RAW))
        classes = [x.price_class for x in self._lines(run)]
        self.assertFalse(any(R.is_type_depth(c) for c in classes), classes)
        self._on(False)
        self.assertFalse(R.type_depth_on())

    def test_on_prices_by_type_and_depth_and_depth_counts_every_line(self):
        self._on()
        chair = dict(RAW[1])
        twins = [dict(chair, **{'Qty': '6'}), dict(chair, **{'Qty': '5'})]  # 11 of the same UPC on two lines
        run = self._prepped(self._order('TD-ON', RAW + twins))
        x1, x2, x3, x4, x5 = self._lines(run)
        self.assertEqual(x3.price_class, 'UNSR-F')  # no real title, 3 units
        for x in (x2, x4, x5):  # 1 + 6 + 5 = 12 of one chair set on this truck: Deep, on every line
            self.assertEqual(x.price_class, 'BIG-D', x.reasons.get('price_class'))
            self.assertEqual(x.price, R.house_round(x.retail * D('0.45'), x.retail))
            self.assertIn('Big Deep 45%', x.reasons['price'])
        # A line priced to its own class's share is not flagged off target.
        share, band = S.target_of(run)
        self.assertEqual(line_flags(x2, share, band, {}).get('price', []), [])

    def test_a_product_already_on_the_floor_counts_toward_depth(self):
        self._on()
        product = Product.objects.create(title='Spruce Dining Chairs')
        po = self._order('TD-FLOOR', [RAW[1]])
        run = L.load(po)
        line = run.lines.get()
        line.match_product_id, line.match_kind = product.pk, 'is'
        line.save()
        other = self._order('TD-OLD', [RAW[1]])
        for i in range(9):
            Item.objects.create(sku=f'TDF{i:04d}', product=product, purchase_order=other, price=D('50'),
                                status='on_shelf')
        self.assertEqual(R.run_depths([line])[line.pk], 10)  # 1 on this truck + 9 on the floor

    def test_a_person_keeps_their_price_and_scale_leaves_set_prices(self):
        self._on()
        run = self._prepped(self._order('TD-STAFF', RAW))
        x2 = run.lines.get(row_number=2)
        S.edit(run, 'price', [{'line': x2.pk, 'field': 'price', 'new': '99.00'}])
        S.run_rule(run, 'price_rule')
        x2.refresh_from_db()
        self.assertEqual(x2.price, D('99.00'))

    def test_send_carries_type_and_depth_to_rows_and_check_in_to_items(self):
        self._on()
        po = self._order('TD-SEND', RAW)
        run = self._prepped(po)
        expected = R.carry_type_depth(self._lines(run))
        SEND.send(run, user=self.manager)
        rows = {b.row_number: b for b in ProcessingRow.objects.filter(purchase_order=po)}
        for x in self._lines(run):
            b = rows[x.row_number]
            self.assertEqual((b.price_type, b.price_depth), expected[x.pk])
        self.assertEqual((rows[3].price_type, rows[3].price_depth), ('unsure', 'few'))

        b2 = rows[2]
        product = Product.objects.create(title='Spruce Dining Chairs')
        c = APIClient()
        c.force_authenticate(self.manager)
        body = {'processing_row_id': b2.pk, 'quantity': 1, 'condition': 'good', 'dispatch': 'on_shelf',
                'product_mode': 'existing', 'product_id': product.pk, 'retail_check': 'ok'}
        r = c.post(f'/api/inventory/orders/{po.pk}/processing-row-check-in/', body, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        item = Item.objects.get(pk=r.data['items'][0]['id'])
        self.assertEqual((item.price_type, item.price_depth), (b2.price_type, b2.price_depth))
        self.assertEqual(item.price_type, 'big')

    def test_send_with_the_switch_off_still_carries_type_and_depth(self):
        po = self._order('TD-SEND-OFF', RAW)
        run = self._prepped(po)
        SEND.send(run, user=self.manager)
        b2 = ProcessingRow.objects.get(purchase_order=po, row_number=2)
        self.assertEqual((b2.price_type, b2.price_depth), ('big', 'few'))
