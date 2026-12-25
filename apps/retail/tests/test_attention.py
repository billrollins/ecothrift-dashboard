"""Retail > Needs attention: what is on the list, its numbers, search and pages (owner 2026-12-24, rulebook P12)."""
from datetime import timedelta
from decimal import Decimal as D
from unittest import mock

from django.contrib.auth.models import Group
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.inventory.models import Item, Product
from apps.inventory.services.item_card import item_card
from apps.pos.models import BinItem
from apps.pos.services import bins
from apps.retail.models import Pick
from apps.retail.services import attention
from apps.retail.tests.helpers import Shop
from apps.thriftplus.models import ItemReward, RestrictedProduct, RewardEvent, RewardRun
from apps.thriftplus.services import rewards


class AttentionTests(Shop, TestCase):
    def setUp(self):
        self.open_shop()

    def pick(self, product, price='20.00', action='price', new='12.00', why='1 here, none sold in 90 days', source='ai'):
        return Pick.objects.create(product=product, price=D(price), action=action, new_price=D(new) if new else None, why=why,
                                   source=source, picked_on=self.today)

    # ── the flag ──

    def test_what_needs_attention(self):
        lamp = self.product()
        on = self.item(lamp)
        self.item(lamp, reward_status=ItemReward.STATUS_CLIMBING)
        self.item(lamp, reward_status=None)
        self.item(lamp, price='0.00')
        self.item(lamp, source='consignment')
        self.item(lamp, status='processing')
        self.sell(self.item(lamp))
        self.bin(self.item(lamp))
        self.wrap(self.item(lamp))
        self.assertEqual(list(attention.flagged()), [on])
        # A new Price takes it off at once, before the night run knows of it.
        Item.objects.filter(pk=on.pk).update(price=D('15.00'))
        self.assertFalse(attention.flagged().exists())

    def test_the_item_card_says_so(self):
        lamp = self.product()
        on, off = self.item(lamp, days=41), self.item(lamp, reward_status=ItemReward.STATUS_CLIMBING)
        self.assertEqual(item_card(on.pk)['attention'], {'days': 41, 'thriftbucks': '2.00'})
        self.assertIsNone(item_card(off.pk)['attention'])
        self.assertNotIn('attention', item_card(on.pk, lite=True))
        self.bin(on)
        self.assertIsNone(item_card(on.pk)['attention'])

    def test_days_count_from_the_last_new_price(self):
        item = self.item(self.product(), days=200)
        self.assertEqual((attention.days_at_price(item), attention.mark(item)['days']), (200, 200))
        ItemReward.objects.filter(pk=item.pk).update(reset_on=self.today - timedelta(days=35))
        self.assertEqual((attention.days_at_price(item), attention.mark(item)['days']), (35, 35))
        item.price = D('15.00')  # changed since last night
        self.assertEqual(attention.days_at_price(item), 0)
        self.assertIsNone(attention.days_at_price(self.item(self.product('New'), reward_status=None)))

    # ── the list ──

    def test_one_row_per_product_and_price(self):
        lamp, cards = self.product(category='Home décor & lighting'), self.product('Playing cards', 'Generic', 'Toys & games')
        self.items(lamp, 2, days=40)
        self.item(lamp, days=95)
        self.item(lamp, reward_status=ItemReward.STATUS_CLIMBING)  # same Price, new on the floor: changes with the row
        self.item(lamp, price='30.00', days=33)
        self.items(cards, 5, price='2.00', retail=None)
        self.sell(self.item(cards, price='2.00'), 89)
        self.sell(self.item(cards, price='3.00'), 95)
        self.pick(lamp)
        self.pick(cards, '2.00', 'bins', '1.00', '5 here, 1 sold in 90 days', 'rule')
        self.pick(cards, '9.00', 'bins')  # another Price: not on the list

        got = attention.listing()
        self.assertEqual(got['totals'], {'units': 9, 'products': 2, 'money': '100.00', 'done_today': 0})
        self.assertEqual(got['categories'], [{'name': 'Toys & games', 'units': 5, 'rows': 1},
                                             {'name': 'Home décor & lighting', 'units': 4, 'rows': 2}])
        self.assertEqual((got['picks'], got['count'], got['start']), ({'bins': 1, 'price': 1}, 3, 0))
        self.assertEqual([r['key'] for r in got['rows']], [f'{lamp.pk}:20.00', f'{lamp.pk}:30.00', f'{cards.pk}:2.00'])  # $60, $30, $10
        self.assertEqual(got['rows'][0], {
            'key': f'{lamp.pk}:20.00', 'product_id': lamp.pk, 'title': 'Brass floor lamp', 'brand': 'Acme',
            'category': 'Home décor & lighting', 'photo': None, 'price': '20.00', 'retail': '50.00', 'units': 3, 'units_all': 4,
            'days': 95, 'sold_90': 0, 'in_bins': 0, 'bins_room': 10, 'age_18': False,
            'pick': {'action': 'price', 'new_price': '12.00', 'why': '1 here, none sold in 90 days', 'source': 'ai'}})
        self.assertIsNone(got['rows'][1]['pick'])
        self.assertEqual({k: got['rows'][2][k] for k in ('brand', 'retail', 'units', 'units_all', 'sold_90')},
                         {'brand': '', 'retail': None, 'units': 5, 'units_all': 5, 'sold_90': 1})

    def test_filters_sorts_and_pages(self):
        lamp, saw = self.product(category='Home décor & lighting'), self.product('Table saw 10 inch', 'DeWalt', 'Tools & hardware')
        cups = self.product('Paper cups', 'Dixie', 'Kitchen & dining')
        self.items(lamp, 3, days=31)
        self.item(saw, '90.00', days=60)
        self.items(cups, 12, '1.00', days=99)
        self.pick(cups, '1.00', 'bins', '0.50')
        self.pick(saw, '90.00', new='54.00')

        def keys(**kw):
            return [r['title'].split()[0] for r in attention.listing(**kw)['rows']]

        self.assertEqual(keys(), ['Table', 'Brass', 'Paper'])
        self.assertEqual((keys(sort='units'), keys(sort='price'), keys(sort='days'), keys(sort='?')),
                         (['Paper', 'Brass', 'Table'], ['Table', 'Brass', 'Paper'], ['Paper', 'Table', 'Brass'], ['Table', 'Brass', 'Paper']))
        self.assertEqual((keys(category='Tools & hardware'), keys(pick='bins'), keys(pick='price')), (['Table'], ['Paper'], ['Table']))
        # Counts by pick: after the search and the category, before the pick itself.
        got = attention.listing(pick='bins')
        self.assertEqual((got['picks'], got['count'], got['totals']['products']), ({'bins': 1, 'price': 1}, 1, 3))
        self.assertEqual(attention.listing(category='Kitchen & dining')['picks'], {'bins': 1, 'price': 0})
        with mock.patch.object(attention, 'PAGE', 2):
            got = attention.listing(start=2)
            self.assertEqual((got['count'], got['start'], len(got['rows'])), (3, 2, 1))
            self.assertEqual((attention.listing(start=1)['start'], len(attention.listing(start=1)['rows'])), (1, 2))
            self.assertEqual([attention.listing(start=n)['start'] for n in (3, 99)], [2, 2])  # past the end: the last page

    def test_search_by_words_product_number_or_a_scan(self):
        saw, lamp = self.product('Table saw 10 inch', 'DeWalt'), self.product()
        item = self.item(saw)
        self.items(lamp, 2)

        def found(q):
            return [r['product_id'] for r in attention.listing(q=q)['rows']]

        for q in ('dewalt saw', 'SAW table', saw.product_number, item.sku, item.sku.lower(), f'BN-{item.sku}',
                  f'HTTPS://ECOTHRIFT.US/I/{item.sku}'):
            self.assertEqual(found(q), [saw.pk], q)
        self.assertEqual((found('saw lamp'), found('ITM9999999')), ([], []))
        Item.objects.filter(pk=item.pk).update(sku='ITM49TU3DL')  # some SKUs have letters
        self.assertEqual((found('itm49tu3dl'), found('BN-ITM49TU3DL')), ([saw.pk], [saw.pk]))
        self.assertEqual(len(found('  ')), 2)

    def test_the_numbers_are_the_ones_the_bins_use(self):
        """Units, the room in THE BINS and what is in them agree with ``bins.units_of`` and ``bins.cap_for``."""
        few, many = self.product('Few'), self.product('Many')
        shown = {few.pk: self.items(few, 3)[0], many.pk: self.items(many, 119)[0]}
        for status in ('scrapped', 'lost', 'processing', 'returned'):
            self.item(many, status=status)
        for p, n in ((few, 2), (many, 5)):
            for i in self.items(p, n):
                self.bin(i)
            gone = self.item(p)
            self.bin(gone)
            self.sell(gone, 5)
        for r in attention.listing()['rows']:
            now, most = bins.cap_for(shown[r['product_id']])
            self.assertEqual((r['in_bins'], r['bins_room']), (now, most - now))
            self.assertEqual(attention.stock([r['product_id']])[r['product_id']]['units'], bins.units_of(shown[r['product_id']]))
        self.assertEqual({r['title']: (r['in_bins'], r['bins_room']) for r in attention.listing()['rows']}, {'Few': (2, 8), 'Many': (5, 8)})

    def test_the_photo_is_the_products_own_thumbnail(self):
        lamp = self.product()
        self.item(lamp)
        Product.objects.filter(pk=lamp.pk).update(photo_thumb='inventory/products/lamp.jpg')
        self.assertIn('inventory/products/lamp.jpg', attention.listing()['rows'][0]['photo'])

    def test_an_18_product_has_no_room_in_the_bins(self):
        knife = self.product('Hunting knife')
        self.item(knife)
        RestrictedProduct.objects.create(product=knife)
        row = attention.listing()['rows'][0]
        self.assertEqual((row['age_18'], row['bins_room']), (True, 0))

    def test_done_today_counts_each_unit_once(self):
        a, b, c, d, e = self.items(self.product(), 5)
        for item in (a, b, c):
            item.price = D('12.00')
            item.save()
            rewards.reset_now(item, why='test')
        self.bin(a)  # a new Price, then THE BINS: one unit
        self.bin(d)
        b.price = D('20.00')
        b.save()
        self.assertTrue(rewards.undo_reset(b, why='test'))
        old = self.bin(e)
        BinItem.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=1, hours=1))
        # Found by the night run: not done today.
        run = RewardRun.objects.create(day=self.today)
        RewardEvent.objects.create(item_reward_id=e.pk, run=run, on=self.today, day=1, reward=1, status='climbing', reason='markdown_reset')
        self.assertEqual(attention.done_today(), 3)  # a, c, d

    def test_more_rows_take_no_more_queries(self):
        def queries():
            with CaptureQueriesContext(connection) as seen:
                attention.listing()
            return len(seen)

        self.item(self.product('One'))
        one = queries()
        for n in range(30):
            self.pick(p := self.product(f'Thing {n}'))
            self.items(p, 2)
        self.assertEqual(queries(), one)

    # ── the endpoints ──

    def test_the_endpoints_are_for_staff(self):
        paths = ('attention/', 'attention/count/')
        for client in (APIClient(), self.client):
            if client is self.client:
                user = User.objects.create_user(email='shopper@example.com', first_name='S', last_name='H', password='x-pass-123')
                user.groups.add(Group.objects.get_or_create(name='Customer')[0])
                client.force_authenticate(user)
            for path in paths:
                self.assertIn(client.get(f'/api/retail/{path}').status_code, (401, 403), path)
            for path in ('attention/act/', 'attention/undo/', 'choose/', 'choose/switch/'):
                self.assertIn(client.post(f'/api/retail/{path}', {}, format='json').status_code, (401, 403), path)

    def test_list_and_count_endpoints(self):
        self.items(self.product(), 3)
        res = self.client.get('/api/retail/attention/', {'q': 'lamp', 'pick': 'nonsense', 'start': 'x', 'sort': 'days'})
        self.assertEqual((res.status_code, res.data['count'], res.data['start']), (200, 1, 0))
        self.assertEqual(self.client.get('/api/retail/attention/count/').data, {'units': 3, 'products': 1})
        self.item(self.product('Another'))
        self.assertEqual(self.client.get('/api/retail/attention/count/').data, {'units': 3, 'products': 1})  # kept a few minutes

    def test_an_empty_list(self):
        got = attention.listing(q='x', category='y', pick='bins')
        self.assertEqual((got['rows'], got['categories'], got['count'], got['start']), ([], [], 0, 0))
        self.assertEqual(got['totals'], {'units': 0, 'products': 0, 'money': '0.00', 'done_today': 0})
