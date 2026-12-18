"""18+ items at the register (#327, owner 2026-12-18): the line is flagged, payment waits for one "ID checked" tap, once
per sale, on every register, member or not; who tapped and when is kept on the sale."""
from decimal import Decimal

from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import AppSetting, WorkLocation
from apps.inventory.models import Item, Product
from apps.pos.models import Cart, Drawer, Register, SpecialItem
from apps.pos.services import id_check
from apps.thriftplus.models import RestrictedProduct


class IdCheckTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        group, _ = Group.objects.get_or_create(name='Employee')
        self.user = User.objects.create_user(email='id@example.com', first_name='Jess', last_name='K', password='pw-12345678')
        self.user.groups.add(group)
        self.client.force_authenticate(user=self.user)
        # A plain register: Thrift+ is not on here.
        register = Register.objects.create(location=WorkLocation.objects.create(name='ID'), name='Register ID', code='POS-ID')
        self.drawer = Drawer.objects.create(register=register, date=timezone.now().date(), current_cashier=self.user,
                                            opened_by=self.user, opened_at=timezone.now(), status='open')
        self.knife = Item.objects.create(sku='ITM0327001', product=Product.objects.create(title='Throwing knives'),
                                         price=Decimal('20.00'), status='on_shelf')
        self.second = Item.objects.create(sku='ITM0327002', product=self.knife.product, price=Decimal('20.00'),
                                          status='on_shelf')
        self.mug = Item.objects.create(sku='ITM0327003', product=Product.objects.create(title='Stoneware mug'),
                                       price=Decimal('5.00'), status='on_shelf')
        RestrictedProduct.objects.create(product=self.knife.product)

    def _cart(self):
        return self.client.post('/api/pos/carts/', {'drawer': self.drawer.id}, format='json').json()['id']

    def _scan(self, cid, sku):
        r = self.client.post(f'/api/pos/carts/{cid}/add-item/', {'sku': sku}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def _pay(self, cid):
        return self.client.post(f'/api/pos/carts/{cid}/complete/', {'payment_method': 'cash', 'cash_tendered': '100.00'},
                                format='json')

    def _tap(self, cid):
        return self.client.post(f'/api/pos/carts/{cid}/id-checked/', {}, format='json')

    def test_an_18_plus_line_is_flagged_and_payment_waits_for_the_tap(self):
        cid = self._cart()
        self._scan(cid, self.mug.sku)
        cart = self._scan(cid, self.knife.sku)
        knife_line = next(l['id'] for l in cart['lines'] if l['item'] == self.knife.pk)
        self.assertEqual(cart['id_check'], {'line_ids': [knife_line], 'needed': True, 'checked_at': None, 'checked_by': ''})

        refused = self._pay(cid)
        self.assertEqual((refused.status_code, refused.json()['code']), (400, 'ID_CHECK_NEEDED'))
        self.assertIn('refresh this page', refused.json()['detail'])  # an old register screen shows these words
        self.assertEqual(Cart.objects.get(pk=cid).status, 'open')

        tapped = self._tap(cid)
        self.assertEqual(tapped.status_code, 200, tapped.content)
        block = tapped.json()['id_check']
        self.assertEqual((block['needed'], block['checked_by'], block['line_ids']), (False, 'Jess', [knife_line]))

        done = self._pay(cid)
        self.assertEqual(done.status_code, 200, done.content)
        sale = Cart.objects.get(pk=cid)
        self.assertEqual((sale.status, sale.id_checked_by), ('completed', self.user))
        self.assertIsNotNone(sale.id_checked_at)

    def test_a_sale_with_no_18_plus_item_asks_nothing(self):
        cid = self._cart()
        cart = self._scan(cid, self.mug.sku)
        self.assertEqual((cart['id_check']['needed'], cart['id_check']['line_ids']), (False, []))
        self.assertEqual(self._pay(cid).status_code, 200)
        self.assertIsNone(Cart.objects.get(pk=cid).id_checked_at)

    def test_x_rated_white_elephant_is_off_until_its_switch_is_on(self):
        # Mainline 12-18: built, off, waiting for the owner. With no setting a NAUGHTY tag rings like any pink tag.
        naughty = SpecialItem.objects.create(name='X-White Elephant 327', price=Decimal('10.00'), code='T327-X', tag_cheeky=True)
        cid = self._cart()
        r = self.client.post(f'/api/pos/carts/{cid}/add-manual-line/', {'description': 'x', 'special_item': naughty.pk},
                             format='json')
        self.assertEqual((r.status_code, r.json()['id_check']['line_ids'], r.json()['id_check']['needed']), (200, [], False))
        AppSetting.objects.create(key=id_check.X_WHITE_ELEPHANT_KEY, value=False)
        self.assertEqual(self._pay(cid).status_code, 200)
        self.assertIsNone(Cart.objects.get(pk=cid).id_checked_at)

    def test_an_x_rated_white_elephant_line_is_18_plus_and_other_pink_tags_are_not(self):
        AppSetting.objects.create(key=id_check.X_WHITE_ELEPHANT_KEY, value=True)
        naughty = SpecialItem.objects.create(name='X-White Elephant 327', price=Decimal('10.00'), code='T327-X', tag_cheeky=True)
        kids = SpecialItem.objects.create(name='Kids White Elephant 327', price=Decimal('10.00'), code='T327-K')
        add = lambda cid, row: self.client.post(  # noqa: E731
            f'/api/pos/carts/{cid}/add-manual-line/', {'description': 'x', 'special_item': row.pk}, format='json')
        cid = self._cart()
        plain = add(cid, kids)
        self.assertEqual(plain.status_code, 200, plain.content)
        self.assertEqual(plain.json()['id_check']['line_ids'], [])
        cart = add(cid, naughty).json()
        line = next(l['id'] for l in cart['lines'] if l['description'] == 'X-White Elephant 327')
        self.assertEqual((cart['id_check']['line_ids'], cart['id_check']['needed']), ([line], True))
        self.assertEqual(self._pay(cid).json()['code'], 'ID_CHECK_NEEDED')
        self._tap(cid)
        self.assertEqual(self._pay(cid).status_code, 200)

    def test_once_per_sale(self):
        cid = self._cart()
        self._scan(cid, self.knife.sku)
        self._tap(cid)
        first = Cart.objects.get(pk=cid).id_checked_at
        cart = self._scan(cid, self.second.sku)  # a second 18+ item: no new check
        self.assertEqual((cart['id_check']['needed'], len(cart['id_check']['line_ids'])), (False, 2))
        self._tap(cid)
        self.assertEqual(Cart.objects.get(pk=cid).id_checked_at, first)
        self.assertEqual(self._pay(cid).status_code, 200)

    def test_the_registers_own_sale_list_carries_it_and_a_finished_sale_takes_no_tap(self):
        cid = self._cart()
        self._scan(cid, self.knife.sku)
        found = self.client.get('/api/pos/carts/', {'drawer': self.drawer.id, 'status': 'open'}).json()['results']
        self.assertEqual([(c['id'], c['id_check']['needed']) for c in found], [(cid, True)])
        self._tap(cid)
        self._pay(cid)
        again = self._tap(cid)
        self.assertEqual((again.status_code, again.json()['code']), (400, 'SALE_FINISHED'))
        listed = self.client.get('/api/pos/carts/', {'drawer': self.drawer.id, 'status': 'completed'}).json()['results']
        self.assertEqual([c['id_check'] for c in listed], [None])
