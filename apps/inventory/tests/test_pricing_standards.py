"""Pricing standards (#180): the suggestion, the commodity price, the Sat list, the truck; the deep-stock step is gone (#257)."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import AppSetting
from apps.inventory.models import (
    BulkPriceChange, Category, Item, ManifestRow, ProcessingRow, Product, PurchaseOrder, Vendor,
)
from apps.inventory.services import pricing_standards as ps

D = Decimal


class SuggestAndPriceTests(TestCase):
    def test_the_po428_words(self):
        self.assertEqual(ps.suggest('Energizer 2032 Batteries 2-Pack'), ps.NAME_BRAND)
        self.assertEqual(ps.suggest('Tide Pods Original 42ct', 'Tide'), ps.NAME_BRAND)
        self.assertEqual(ps.suggest('Great Value 13 Gallon Trash Bags'), ps.STORE_BRAND)
        self.assertEqual(ps.suggest('Ibuprofen 200mg 100ct', 'Equate'), ps.STORE_BRAND)     # a store brand alone
        self.assertEqual(ps.suggest('Lego Star Wars Set'), '')
        self.assertEqual(ps.suggest('Kidde Carbon Monoxide Alarm'), '')                     # not "carb"
        self.assertEqual(ps.suggest('Christmas Glade Candle'), '')                          # seasonal first
        self.assertEqual(ps.suggest('Mainstays Bath Towel'), '')                            # not a consumable
        # Durable goods and toys carrying a consumable's word (seen on other trucks), and Target's store brand.
        self.assertEqual(ps.suggest('Skibidi Toilet TV Woman 6" Action Figure'), '')
        self.assertEqual(ps.suggest('Tonamo 80V Battery for Greenworks'), '')
        self.assertEqual(ps.suggest('Clorox One Sweep Broom and Dustpan Set'), '')
        self.assertEqual(ps.suggest('Room Essentials Twist and Shout Curtain Rod'), '')
        self.assertEqual(ps.suggest('Max 9V Battery 1-Pack'), ps.NAME_BRAND)
        self.assertEqual(ps.suggest('up&up Soft & Strong Toilet Paper 18 Rolls'), ps.STORE_BRAND)

    def test_the_price_is_the_share_of_retail_rounded_the_house_way(self):
        s = ps.standards()
        self.assertEqual(ps.commodity_price(ps.NAME_BRAND, '6.47', s), D('4.00'))     # 4.21 -> to 50 cents (PO 428 row 1)
        self.assertEqual(ps.commodity_price(ps.NAME_BRAND, '36.98', s), D('24.00'))   # 24.04 -> to the dollar
        self.assertEqual(ps.commodity_price(ps.STORE_BRAND, '8.87', s), D('5.00'))    # 4.88 at 55%
        self.assertEqual(ps.commodity_price(ps.NAME_BRAND, '0.88', s), D('0.50'))     # under $1 retail: 25 cents
        self.assertIsNone(ps.commodity_price(ps.NOT_ONE, '10', s))
        self.assertIsNone(ps.commodity_price(ps.NAME_BRAND, '', s))

    def test_owner_settings_change_the_share_and_bad_values_fall_back(self):
        AppSetting.objects.create(key='pricing_commodity_name_share', value=0.7)
        AppSetting.objects.create(key='pricing_commodity_sit_days', value='lots')
        s = ps.standards()
        self.assertEqual((s.name_share, s.sit_days), (D('0.7'), 60))
        self.assertEqual(ps.commodity_price(ps.NAME_BRAND, '10', s), D('7.00'))


class Base(TestCase):
    def setUp(self):
        self.cat = Category.objects.get_or_create(name='Household & cleaning', defaults={'slug': 'hc-ps'})[0]
        self.manager = self._user('boss-ps@example.com', 'Manager')
        self.clerk = self._user('clerk-ps@example.com', 'Employee')
        self.today = timezone.localdate()

    def _user(self, email, group):
        u = User.objects.create_user(email=email, first_name=group, last_name='X', password='x-pass-123')
        u.groups.add(Group.objects.get_or_create(name=group)[0])
        return u

    def _product(self, title, standard=''):
        return Product.objects.create(title=title, brand='Brand', category=self.cat, price_standard=standard)

    def _units(self, product, n, *, price='6.50', retail='10.00', days_ago=20, status='on_shelf', sold_days_ago=None):
        at = timezone.now() - timedelta(days=days_ago)
        out = []
        for _ in range(n):
            sku = f'PS{Item.objects.count() + 1:06d}'
            sold_at = timezone.now() - timedelta(days=sold_days_ago) if sold_days_ago is not None else None
            out.append(Item.objects.create(product=product, sku=sku, price=D(price), retail=D(retail), status=status,
                                           listed_at=at, sold_at=sold_at))
        return out

    def _client(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c


class CheckInLineTests(Base):
    def test_undecided_shows_the_suggestion_and_a_person_confirms_or_says_no(self):
        p = self._product('Duracell AA Batteries 20 pack')
        c = self._client(self.clerk)
        line = c.get(f'/api/inventory/pricing-standards/product/{p.pk}/', {'retail': '17.47'}).json()
        self.assertEqual((line['standard'], line['suggested'], line['price']), ('', ps.NAME_BRAND, '11.00'))
        res = c.post(f'/api/inventory/pricing-standards/product/{p.pk}/mark/', {'standard': 'no'}, format='json')
        self.assertEqual((res.status_code, res.json()['suggested'], res.json()['price']), (200, '', None))
        p.refresh_from_db()
        self.assertEqual(p.price_standard, 'no')
        res = c.post(f'/api/inventory/pricing-standards/product/{p.pk}/mark/', {'standard': 'store_brand', 'retail': '10'}, format='json')
        self.assertEqual((res.json()['standard'], res.json()['price']), ('store_brand', '5.50'))
        self.assertEqual(c.post(f'/api/inventory/pricing-standards/product/{p.pk}/mark/', {'standard': 'x'}, format='json').status_code, 400)


class DeepStockRetiredTests(Base):
    def test_the_markdown_step_is_gone_and_nothing_marks_a_price_down(self):
        """#257 (Bill 12-07): nothing is ever marked down; a Price only drops through ThriftBucks."""
        p = self._product('Serta King Pillow')
        self._units(p, 30)
        manager = self._client(self.manager)
        for url in ('deep-stock/', 'deep-stock/step/', 'stepped/'):
            res = manager.post(f'/api/inventory/pricing-standards/{url}', {'product_ids': [p.pk]}, format='json')
            self.assertEqual(res.status_code, 404, url)
        self.assertFalse(hasattr(ps, 'step'))
        self.assertEqual(Item.objects.filter(product=p, price=D('6.50')).count(), 30)
        self.assertEqual(BulkPriceChange.objects.count(), 0)


class ReportsAndTruckTests(Base):
    def test_a_commodity_that_sat_past_the_sit_days_is_asked_about(self):
        p = self._product('Clorox Wipes', standard=ps.NAME_BRAND)
        self._units(p, 2, days_ago=70)
        self._units(self._product('Plain Lamp'), 2, days_ago=70)
        rows = ps.sat_too_long()
        self.assertEqual([(r['title'], r['units'], r['oldest_days']) for r in rows], [('Clorox Wipes', 2, 70)])

    def test_the_truck_preview_prices_commodity_lines_and_apply_confirms_the_products(self):
        vendor = Vendor.objects.create(name='Walmart', code='WMPS')
        po = PurchaseOrder.objects.create(vendor=vendor, order_number='PS-428', ordered_date=self.today)
        open_product = self._product('Tide Pods Original 42ct')
        said_no = self._product('Tide Pods Travel', standard=ps.NOT_ONE)
        mr = ManifestRow.objects.create(purchase_order=po, row_number=1, title='TIDE PODS 42CT', unit_retail=D('13.97'))
        tide = ProcessingRow.objects.create(purchase_order=po, row_number=1, manifest_row=mr, title='Tide Pods Original 42ct',
                                            brand='Tide', quantity=4, unit_retail=D('13.97'), matched_product=open_product)
        ProcessingRow.objects.create(purchase_order=po, row_number=2, title='Tide Pods Travel', unit_retail=D('5'),
                                     matched_product=said_no)
        ProcessingRow.objects.create(purchase_order=po, row_number=3, title='Lego Set', unit_retail=D('20'))
        gv = ProcessingRow.objects.create(purchase_order=po, row_number=4, title='Great Value Paper Towels', unit_retail=D('8.87'))
        ProcessingRow.objects.create(purchase_order=po, row_number=5, title='Bounty Paper Towels', unit_retail=D('10'),
                                     qty_dispositioned=1)                   # already checked in: left alone

        c = self._client(self.manager)
        self.assertIn(po.pk, [t['id'] for t in c.get('/api/inventory/pricing-standards/trucks/').json()['results']])
        rows = c.get(f'/api/inventory/pricing-standards/truck/{po.pk}/').json()['rows']
        self.assertEqual([(r['row_number'], r['price'], r['standard']) for r in rows],
                         [(1, '9.00', 'name_brand'), (4, '5.00', 'store_brand')])
        res = c.post(f'/api/inventory/pricing-standards/truck/{po.pk}/apply/', {'row_ids': [tide.pk, gv.pk]}, format='json')
        self.assertEqual(res.json(), {'priced': 2, 'confirmed': 1})
        tide.refresh_from_db()
        mr.refresh_from_db()
        open_product.refresh_from_db()
        self.assertEqual((tide.final_price, tide.shelf_price, mr.proposed_price), (D('9.00'), D('9.00'), D('9.00')))
        self.assertTrue(tide.pricing_notes.startswith('Commodity, name brand: 65% of retail'))
        self.assertEqual(open_product.price_standard, ps.NAME_BRAND)
        self.assertEqual(self._client(self.clerk).get(f'/api/inventory/pricing-standards/truck/{po.pk}/').status_code, 403)
