"""THE BINS (#322, rulebook P10): the Weekend hold ladder on the lower of Retail and 2 x the Price, the register charges the day's bin price with the
tag unchanged, no ThriftBucks, final sale, off the website, and the cap per product."""
from datetime import date
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import Group
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import WorkLocation
from apps.inventory.models import Item, Product
from apps.pos.models import BinItem, CartLine, Drawer, Register
from apps.pos.services import bins

FRI, SAT, SUN, MON, TUE, WED, THU = (date(2026, 12, 18 + i) for i in range(7))


class LadderTests(SimpleTestCase):
    def _item(self, retail, price):
        return Item(sku='ITM1', retail=Decimal(retail) if retail is not None else None, price=Decimal(price))

    def test_weekend_hold_on_retail(self):
        item = self._item('40', '20')
        got = [(bins.day_price(item, d, member=False), bins.day_price(item, d, member=True))
               for d in (FRI, SAT, SUN, MON, TUE, WED, THU)]
        self.assertEqual(got, [(Decimal(a), Decimal(b)) for a, b in (
            ('20', '18'), ('18', '16'), ('16', '14'), ('8', '6'), ('6', '4'), ('4', '2'), ('2', '0'))])

    def test_whole_dollars_until_under_a_dollar_then_cents(self):
        item = self._item('6', '3')
        self.assertEqual(bins.day_price(item, WED, member=True), Decimal('0.30'))  # 5% of $6
        self.assertEqual(bins.day_price(item, THU, member=False), Decimal('0.30'))
        self.assertEqual(bins.day_price(item, THU, member=True), Decimal('0.00'))
        self.assertEqual(bins.day_price(item, TUE, member=False), Decimal('0.90'))  # 15% of $6
        self.assertEqual(bins.day_price(self._item('25', '12.50'), TUE, member=True), Decimal('3.00'))  # 2.50 half up

    def test_the_lower_of_retail_and_two_prices(self):  # owner 2026-12-22
        boots = self._item('44.98', '13.99')
        got = [(bins.day_price(boots, d, member=False), bins.day_price(boots, d, member=True))
               for d in (FRI, SAT, SUN, MON, TUE, WED, THU)]
        self.assertEqual(got, [(Decimal(a), Decimal(b)) for a, b in (  # it drops every day, and starts at the Price
            ('14', '13'), ('13', '11'), ('11', '10'), ('6', '4'), ('4', '3'), ('3', '1'), ('1', '0'))])
        self.assertEqual(bins.day_price(self._item('100', '60'), FRI, member=False), Decimal('50.00'))  # Retail is lower
        self.assertEqual(bins.day_price(self._item('100', '0'), FRI, member=False), Decimal('50.00'))  # no Price
        self.assertEqual(bins.day_price(self._item(None, '10'), FRI, member=False), Decimal('10.00'))
        self.assertEqual(bins.day_price(self._item(None, '10'), MON, member=True), Decimal('3.00'))

    def test_money_reads_dollars_then_cents(self):
        self.assertEqual([bins.money(v) for v in ('14.00', '1.00', '0.30', '0.05', '0.00')],
                         ['$14', '$1', '30¢', '5¢', 'FREE'])

    def test_week_starts_friday(self):
        self.assertEqual([bins.week_start(d) for d in (FRI, MON, THU)], [FRI, FRI, FRI])


class BinsRegisterTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        group, _ = Group.objects.get_or_create(name='Employee')
        self.user = User.objects.create_user(email='bins@example.com', first_name='B', last_name='N', password='pw-12345678')
        self.user.groups.add(group)
        self.client.force_authenticate(user=self.user)
        register = Register.objects.create(location=WorkLocation.objects.create(name='BN'), name='Register BN', code='POS-BN')
        self.drawer = Drawer.objects.create(register=register, date=timezone.now().date(), current_cashier=self.user,
                                            opened_by=self.user, opened_at=timezone.now(), status='open')
        self.product = Product.objects.create(title='Stoneware Mug')
        self.item = Item.objects.create(sku='ITM0999322', product=self.product, price=Decimal('12.00'),
                                        retail=Decimal('40.00'), status='on_shelf')

    def _cart(self):
        r = self.client.post('/api/pos/carts/', {'drawer': self.drawer.id}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()['id']

    def _scan(self, cid, code, expect=200):
        r = self.client.post(f'/api/pos/carts/{cid}/add-item/', {'sku': code}, format='json')
        self.assertEqual(r.status_code, expect, r.content)
        return r

    def _add(self):
        r = self.client.post('/api/pos/bins/add/', {'sku': self.item.sku}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def test_add_keeps_the_price_and_answers_the_label(self):
        with mock.patch.object(bins, 'today', return_value=FRI):
            data = self._add()
        self.item.refresh_from_db()
        self.assertEqual(self.item.price, Decimal('12.00'))
        self.assertTrue(data['in_bins'])
        self.assertEqual(data['tag']['qr'], 'HTTPS://ECOTHRIFT.US/I/BN-ITM0999322')
        self.assertEqual(data['tag']['days'][0], ['Fri', '$12', '$11'])  # 50% / 45% of $24 (2 x the $12 Price)
        self.assertEqual(data['tag']['retail'], '$40')
        self.assertEqual(data['tag']['days'][3], ['Mon', '$5', '$4'])
        self.assertEqual(data['tag']['days'][6], ['Thu', '$1', 'FREE'])

    def test_register_rings_the_day_price_off_the_tag(self):
        self._add()
        with mock.patch.object(bins, 'today', return_value=MON):
            cid = self._cart()
            self._scan(cid, 'https://ecothrift.us/i/bn-itm0999322')
        line = CartLine.objects.get(cart_id=cid)
        self.assertEqual((line.unit_price, line.line_total, line.sale_label), (Decimal('12.00'), Decimal('5.00'), 'bins'))
        self.assertTrue(line.is_special)
        with mock.patch.object(bins, 'today', return_value=MON), mock.patch.object(bins, 'is_member', return_value=True):
            line.cart.recalculate()
        line.refresh_from_db()
        self.assertEqual(line.line_total, Decimal('4.00'))

    def test_register_rings_the_price_on_friday_and_no_minus_saving_from_rounding(self):
        from apps.pos.serializers import CartSerializer
        from apps.pos.services.sale_mode import cart_savings

        Item.objects.filter(pk=self.item.pk).update(price=Decimal('11.60'))  # Friday rounds up to $12
        self._add()
        with mock.patch.object(bins, 'today', return_value=FRI):
            cid = self._cart()
            self._scan(cid, 'BN-ITM0999322')
            line = CartLine.objects.get(cart_id=cid)
            self.assertEqual((line.unit_price, line.sale_off, line.line_total),
                             (Decimal('11.60'), Decimal('-0.40'), Decimal('12.00')))
            line.cart.recalculate()  # a second pass changes nothing
            line.refresh_from_db()
            self.assertEqual(line.line_total, Decimal('12.00'))
            cart = line.cart
            cart.refresh_from_db()
            self.assertEqual(cart.subtotal, Decimal('12.00'))
            self.assertEqual(cart_savings(cart), {'total': '0.00', 'lines': []})  # never a minus "you saved" row
            row = CartSerializer(cart).data['lines'][0]
            self.assertEqual((row['line_total'], row['sale_display']), ('12.00', 'THE BINS'))
        with mock.patch.object(bins, 'today', return_value=FRI), mock.patch.object(bins, 'is_member', return_value=True):
            line.cart.recalculate()
        line.refresh_from_db()
        self.assertEqual(line.line_total, Decimal('10.00'))  # member, 45% of $23.20

    def test_old_tag_rings_the_bin_price_too_and_taking_out_restores_it(self):
        self._add()
        with mock.patch.object(bins, 'today', return_value=WED):
            cid = self._cart()
            self._scan(cid, self.item.sku)
            self.assertEqual(CartLine.objects.get(cart_id=cid).line_total, Decimal('2.00'))
            self.client.post('/api/pos/bins/remove/', {'sku': self.item.sku}, format='json')
            CartLine.objects.get(cart_id=cid).cart.recalculate()
        line = CartLine.objects.get(cart_id=cid)
        self.assertEqual((line.line_total, line.sale_label), (Decimal('12.00'), ''))
        self.assertNotIn('bins', line.meta)

    def test_unknown_bin_tag_is_not_found(self):
        self._scan(self._cart(), 'BN-ITM0000000', expect=404)

    def test_final_sale_and_no_thriftbucks(self):
        from apps.thriftplus.services.returns import why_as_is

        self.assertEqual(why_as_is(self.item, price=Decimal('40')), '')
        self._add()
        self.assertEqual(why_as_is(self.item, price=Decimal('40')), 'THE BINS: final sale.')

    def test_guidelines_are_facts_and_never_block(self):  # owner 12-18: "these should not BLOCK just be guidelines"
        get = lambda: self.client.get('/api/pos/bins/item/', {'code': self.item.sku}).json()['guide']  # noqa: E731
        self.assertEqual(get(), {'condition': 'unknown', 'units': 1, 'high': ''})
        Item.objects.create(sku='ITM0999323', product=self.product, price=Decimal('12'), status='on_shelf')
        Item.objects.create(sku='ITM0999324', product=self.product, price=Decimal('12'), status='sold')
        self.item.condition, self.item.price = 'new', Decimal('50.00')
        self.item.save()
        self.assertEqual(get(), {'condition': 'new', 'units': 2, 'high': 'price'})
        self.item.price, self.item.retail = Decimal('49.99'), Decimal('150.00')
        self.item.save()
        self.assertEqual(get()['high'], 'retail')
        data = self._add()  # new, a high Retail: it still goes in, and the answer carries the same facts
        self.assertTrue(data['in_bins'])
        self.assertEqual(data['guide'], {'condition': 'new', 'units': 2, 'high': 'retail'})

    def test_cap_per_product(self):
        for n in range(10):
            BinItem.objects.create(item=Item.objects.create(sku=f'ITM08{n:05d}', product=self.product,
                                                            price=Decimal('5'), status='on_shelf'))
        r = self.client.post('/api/pos/bins/add/', {'sku': self.item.sku}, format='json')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'BINS_FULL'))

    def _again(self, on_problem, code=None):
        return self.client.post('/api/pos/bins/add/', {'sku': code or self.item.sku, 'on_problem': on_problem},
                                format='json')

    def test_a_second_scan_warns_prints_anyway_or_makes_a_new_item(self):
        self._add()
        r = self._again('warn')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'ALREADY_IN'))
        r = self._again('anyway', 'BN-ITM0999322')
        self.assertEqual((r.status_code, r.json()['how'], r.json()['sku']), (200, 'anyway', self.item.sku))
        r = self._again('new')
        self.assertEqual((r.status_code, r.json()['how'], r.json()['scanned']), (200, 'new', self.item.sku))
        copy = Item.objects.get(sku=r.json()['sku'])
        self.assertNotEqual(copy.sku, self.item.sku)
        self.assertEqual((copy.product_id, copy.price, copy.retail, copy.status),
                         (self.product.pk, Decimal('12.00'), Decimal('40.00'), 'on_shelf'))
        self.assertTrue(BinItem.objects.filter(item=copy).exists())
        self.assertTrue(r.json()['tag']['qr'].endswith(f'BN-{copy.sku}'))

    def test_a_sold_item_warns_or_goes_in(self):
        self.item.status = 'sold'
        self.item.save()
        self.assertEqual(self._again('warn').json()['code'], 'ITEM_SOLD')
        r = self._again('new')
        self.assertEqual(r.json()['how'], 'new')
        self.assertEqual(Item.objects.get(sku=r.json()['sku']).status, 'on_shelf')
        self.assertEqual(self._again('anyway').json()['how'], 'anyway')
        self.assertTrue(BinItem.objects.filter(item=self.item).exists())

    def test_a_full_product_goes_in_anyway(self):
        for n in range(10):
            BinItem.objects.create(item=Item.objects.create(sku=f'ITM07{n:05d}', product=self.product,
                                                            price=Decimal('5'), status='on_shelf'))
        self.assertEqual(self._again('new').json()['how'], 'anyway')  # no copy for a full product: it just goes in
        self.assertTrue(BinItem.objects.filter(item=self.item).exists())

    def test_consignment_never_goes_in(self):
        self.item.source = 'consignment'
        self.item.save()
        for how in ('warn', 'new', 'anyway'):
            self.assertEqual(self._again(how).json()['code'], 'ITEM_CONSIGNMENT')

    def test_phone_page_and_website(self):
        from django.db import connection

        from apps.storefront.services.snapshot import _not_wrapped

        self._add()
        html = self.client.get('/i/BN-ITM0999322').content.decode()
        self.assertIn('THE BINS', html)
        self.assertIn('Stoneware Mug', html)
        with connection.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM {Item._meta.db_table} i WHERE i.id = %s AND {_not_wrapped('i.id')}",
                        [self.item.pk])
            self.assertEqual(cur.fetchone()[0], 0)

    # ── 18+ (#327, owner 12-18): stops before the label, one tap overrides, who is recorded ─────────────────────────

    def test_an_18_plus_item_stops_until_one_tap_overrides_it(self):
        from apps.inventory.models import ItemHistory
        from apps.thriftplus.models import RestrictedProduct

        RestrictedProduct.objects.create(product=self.product)
        self.assertTrue(self.client.get('/api/pos/bins/item/', {'code': self.item.sku}).json()['age_18'])
        for how in ('warn', 'new', 'anyway'):  # whatever this computer does with a problem scan
            r = self._again(how)
            self.assertEqual((r.status_code, r.json()['code']), (400, 'AGE_18'), how)
        self.assertFalse(BinItem.objects.exists())
        self.assertFalse(ItemHistory.objects.filter(item=self.item).exists())

        r = self.client.post('/api/pos/bins/add/', {'sku': self.item.sku, 'allow_18': True}, format='json')
        self.assertEqual((r.status_code, r.json()['how'], r.json()['age_18']), (200, 'added', True))
        note = ItemHistory.objects.get(item=self.item, new_value='THE BINS')
        self.assertEqual((note.note, note.created_by), ('Put in THE BINS (weekly): 18+ item, overridden', self.user))
        # Its label again needs no second override; a new copy of it is a new item going in, so it stops.
        self.assertEqual(self._again('anyway').json()['how'], 'anyway')
        self.assertEqual(self._again('new').json()['code'], 'AGE_18')

    def test_the_stop_leaves_other_items_alone(self):
        from apps.inventory.models import ItemHistory

        data = self._add()
        self.assertFalse(data['age_18'])
        self.assertEqual(ItemHistory.objects.get(item=self.item, new_value='THE BINS').note, 'Put in THE BINS (weekly)')
