"""White Elephant gifts (#285): the register rings a WE tag at its price, a wrapped item sells under the gift's name,
and nothing that a customer sees names the item."""
from decimal import Decimal

from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import WorkLocation
from apps.inventory.models import Item, Product, PurchaseOrder, Vendor
from apps.pos.models import CartLine, Drawer, Register, SpecialItem, WrappedGift


class WhiteElephantTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        group, _ = Group.objects.get_or_create(name='Employee')
        self.user = User.objects.create_user(email='we@example.com', first_name='W', last_name='E', password='pw-12345678')
        self.user.groups.add(group)
        self.client.force_authenticate(user=self.user)
        register = Register.objects.create(location=WorkLocation.objects.create(name='WE'), name='Register WE', code='POS-WE')
        self.drawer = Drawer.objects.create(register=register, date=timezone.now().date(), current_cashier=self.user,
                                            opened_by=self.user, opened_at=timezone.now(), status='open')
        self.po = PurchaseOrder.objects.create(vendor=Vendor.objects.create(name='V', code='VWE'), order_number='WE-PO-1',
                                               ordered_date=timezone.now().date(), total_cost=Decimal('10.00'))
        self.x5 = SpecialItem.objects.get(code='WE-X5')  # seeded by migration 0057
        self.x5.purchase_order = self.po
        self.x5.save()
        self.k10 = SpecialItem.objects.get(code='WE-K10')
        self.item = Item.objects.create(sku='ITM0999285', product=Product.objects.create(title='Secret LEGO Castle'),
                                        price=Decimal('34.99'), status='on_shelf', purchase_order=self.po)

    def _cart(self):
        r = self.client.post('/api/pos/carts/', {'drawer': self.drawer.id}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()['id']

    def _scan(self, cid, code, expect=200):
        r = self.client.post(f'/api/pos/carts/{cid}/add-item/', {'sku': code}, format='json')
        self.assertEqual(r.status_code, expect, r.content)
        return r

    def test_seed_rows_are_tags_not_buttons(self):
        codes = set(SpecialItem.objects.filter(deal='2026 White Elephant').values_list('code', flat=True))
        self.assertEqual(codes, {'WE-X5', 'WE-K5', 'WE-K10', 'WE-K20', 'WE-G5', 'WE-G10', 'WE-G20'})
        names = [s['name'] for s in self.client.get('/api/pos/special-items/').json()]
        self.assertFalse([n for n in names if 'White Elephant' in n])

    def test_generic_tag_rings_at_its_price_toward_its_order(self):
        cid = self._cart()
        self._scan(cid, 'https://ecothrift.us/i/we-x5')
        line = CartLine.objects.get(cart_id=cid)
        self.assertIsNone(line.item_id)
        self.assertEqual((line.description, line.line_total), ('X-White Elephant $5', Decimal('5.00')))
        self.assertEqual(line.meta['special_item'], self.x5.pk)
        self.assertEqual(line.meta['order_id'], self.po.pk)

    def test_convert_scan_sells_the_item_under_the_gift_name(self):
        self.client.post('/api/pos/specials/convert/', {'sku': self.item.sku, 'special_id': self.k10.pk}, format='json')
        self.item.refresh_from_db()
        self.assertEqual(self.item.price, Decimal('10.00'))
        self.assertEqual(self.item.status, 'on_shelf')  # unsold until the register sells it
        cid = self._cart()
        self._scan(cid, 'HTTPS://ECOTHRIFT.US/I/WE-ITM0999285')
        line = CartLine.objects.get(cart_id=cid)
        self.assertEqual(line.item_id, self.item.pk)
        self.assertEqual((line.description, line.unit_price), ('Kids White Elephant $10', Decimal('10.00')))
        self.assertTrue(line.is_special)
        self.assertFalse(line.is_sale_eligible())
        self.assertNotIn('LEGO', str(self.client.get(f'/api/pos/carts/{cid}/').json()['lines']))
        self._scan(cid, 'WE-ITM0999285', expect=400)  # the same gift twice

    def test_unknown_we_tag_is_not_found(self):
        self._scan(self._cart(), 'WE-NOPE', expect=404)

    def test_unwrap_puts_the_old_price_back(self):
        self.client.post('/api/pos/specials/convert/', {'sku': self.item.sku, 'special_id': self.k10.pk}, format='json')
        r = self.client.post('/api/pos/specials/unwrap/', {'sku': self.item.sku}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.item.refresh_from_db()
        self.assertEqual(self.item.price, Decimal('34.99'))
        self.assertFalse(WrappedGift.objects.exists())

    def test_phone_page_names_type_and_price_only(self):
        self.client.post('/api/pos/specials/convert/', {'sku': self.item.sku, 'special_id': self.k10.pk}, format='json')
        for code in ('WE-K10', 'we-itm0999285'):
            html = self.client.get(f'/i/{code}').content.decode()
            self.assertIn('Kids', html)
            self.assertIn('10', html)
            self.assertNotIn('LEGO', html)
        self.assertEqual(self.client.get('/i/WE-NOPE').status_code, 200)

    def test_website_skips_wrapped_items(self):
        from django.db import connection

        from apps.storefront.services.snapshot import _not_wrapped

        self.client.post('/api/pos/specials/convert/', {'sku': self.item.sku, 'special_id': self.k10.pk}, format='json')
        with connection.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM {Item._meta.db_table} i WHERE i.id = %s AND {_not_wrapped('i.id')}",
                        [self.item.pk])
            self.assertEqual(cur.fetchone()[0], 0)
