"""What Retail does to items: a new Price or THE BINS, for a row of Needs attention or one scanned item, Undo and Switch.
The AI is never asked: ``choose._call`` is patched, or refuses by itself."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal as D
from threading import Barrier
from unittest import mock

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.core.testing import SeedKeepingTransactionTestCase
from apps.inventory.models import Item, ItemHistory
from apps.pos.models import BinItem
from apps.pos.services import bins
from apps.retail.models import Pick
from apps.retail.services import attention, choose, moves
from apps.retail.tests.helpers import Shop
from apps.thriftplus.models import ItemReward, RestrictedProduct, RewardEvent
from apps.thriftplus.services import rewards

STATE = ('grow_days', 'status', 'reason', 'reset_on', 'reward', 'starting_price', 'floor_price', 'peak')


class MovesCase(Shop, TestCase):
    def setUp(self):
        self.open_shop()

    def pick(self, product, action='price', new='12.00', price='20.00', **kw):
        return Pick.objects.create(product=product, price=D(price), action=action, new_price=D(new) if new else None, **{
            'why': 'A good brand', 'source': 'ai', 'picked_on': self.today, 'facts': {'unsold': 24, 'sold_90_days': 1}, **kw})

    def prices(self, *items):
        return [str(Item.objects.get(pk=i.pk).price) for i in items]

    def state(self, item):
        return ItemReward.objects.values(*STATE).get(pk=item.pk)

    def notes(self, item):
        return list(ItemHistory.objects.filter(item=item).order_by('pk').values_list('event_type', 'old_value', 'new_value', 'note'))

    def refused(self, res, code, status=400):
        self.assertEqual((res.status_code, res.data.get('code')), (status, code), res.data)
        self.assertTrue(res.data['detail'])
        return res.data


class RowTests(MovesCase):
    def act(self, product, action='price', price='20.00', **kw):
        return self.post('attention/act', product_id=product.pk, price=price, action=action, **kw)

    def test_a_new_price_changes_every_unit_at_that_price(self):
        lamp = self.product()
        a, b = self.items(lamp, 2)
        young = self.item(lamp, days=3, reward_status=ItemReward.STATUS_CLIMBING)  # identical units cannot be told apart
        other, ours_not = self.item(lamp, price='30.00'), self.item(lamp, source='consignment')
        binned, gift, back = self.item(lamp), self.item(lamp), self.item(lamp, status='processing')
        self.bin(binned)
        self.wrap(gift)
        res = self.act(lamp, new_price='12')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual({k: res.data[k] for k in ('action', 'done', 'old_price', 'new_price', 'item_ids', 'bin_tags')}, {
            'action': 'price', 'done': 3, 'old_price': '20.00', 'new_price': '12.00', 'item_ids': [a.pk, b.pk, young.pk], 'bin_tags': []})
        self.assertEqual([(x['qr_data'], x['text'], x['product_title'], x['product_brand']) for x in res.data['labels']],
                         [(i.sku, '$12.00', 'Brass floor lamp', 'Acme') for i in (a, b, young)])
        self.assertEqual(self.prices(a, b, young, other, ours_not, binned, gift, back), ['12.00'] * 3 + ['30.00'] + ['20.00'] * 4)
        # The ThriftBucks start over at 5% at once, and the row is off the list.
        self.assertEqual([rewards.member_price(Item.objects.get(pk=i.pk))[0] for i in (a, young)], [D('0.60'), D('0.60')])
        self.assertEqual([r['price'] for r in attention.listing()['rows']], ['30.00'])
        self.assertEqual(attention.done_today(), 4)  # and the one in THE BINS
        self.assertEqual(self.notes(a), [('price_change', '20.00', '12.00', 'Needs attention: New Price')])
        self.assertEqual(ItemHistory.objects.get(item=a).created_by, self.user)
        self.refused(self.act(lamp, new_price='9'), 'GONE', 409)  # a double click, or someone was first
        self.assertEqual(self.prices(a), ['12.00'])

    def test_with_no_price_sent_it_is_the_picks_or_the_rules(self):
        lamp, vase = self.product(), self.product('Vase')
        a, b = self.item(lamp), self.item(vase)
        self.pick(lamp, new='11.00')
        self.assertEqual((self.act(lamp).data['new_price'], self.act(vase).data['new_price']), ('11.00', '14.00'))  # 70%
        self.assertEqual(self.prices(a, b), ['11.00', '14.00'])
        cheap = self.product('Marble')
        item = self.item(cheap, price='0.50')
        self.refused(self.act(cheap, price='0.50'), 'NO_LOWER')
        self.assertEqual(self.prices(item), ['0.50'])

    def test_a_person_may_send_any_price_from_50_cents_to_100000(self):
        lamp = self.product()
        item = self.item(lamp)
        for bad in ('0.49', '0', 0, '-5', '100000.01', 'abc', 'NaN', '1e40', '20.00', '20'):  # and not the Price it has
            self.refused(self.act(lamp, new_price=bad), 'BAD_PRICE')
        self.assertEqual((self.prices(item), self.notes(item)), (['20.00'], []))
        self.assertEqual(self.act(lamp, new_price='45.5').data['new_price'], '45.50')  # higher is a new Price too
        self.assertEqual(self.state(item)['reward'], D('2.27'))
        ItemReward.objects.filter(pk=item.pk).update(status='capped')
        self.assertEqual(self.act(lamp, price='45.50', new_price=0.5).data['new_price'], '0.50')

    def test_the_bins_take_a_row_when_all_of_it_fits(self):
        lamp = self.product()
        units = self.items(lamp, 9)
        young = self.item(lamp, reward_status=ItemReward.STATUS_CLIMBING)
        before = self.state(units[0])
        res = self.act(lamp, 'bins')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual((res.data['done'], res.data['new_price'], res.data['labels']), (10, None, []))
        self.assertEqual(res.data['bin_tags'][-1], bins.tag_data(young))
        self.assertEqual(set(BinItem.objects.values_list('item_id', 'created_by_id')), {(i.pk, self.user.pk) for i in (*units, young)})
        self.assertEqual((self.prices(units[0]), self.state(units[0])), (['20.00'], before))  # the Price never changes
        self.assertEqual(self.notes(units[0]), [('note', '', 'THE BINS', 'Put in THE BINS (weekly)')])
        self.assertEqual((attention.listing()['count'], attention.done_today()), (0, 10))
        self.refused(self.act(lamp, 'bins'), 'GONE', 409)

    def test_a_row_that_does_not_all_fit_is_refused_and_says_how_many_do(self):
        lamp = self.product()
        self.items(lamp, 11)
        self.assertEqual(self.refused(self.act(lamp, 'bins'), 'BINS_ROOM')['room'], 10)
        for i in self.items(lamp, 4, price='30.00'):
            self.bin(i)
        data = self.refused(self.act(lamp, 'bins'), 'BINS_ROOM')
        self.assertEqual((data['room'], data['detail']), (6, 'Only 6 more of these fit in THE BINS.'))
        for i in self.items(lamp, 6, price='30.00'):
            self.bin(i)
        self.assertEqual(self.refused(self.act(lamp, 'bins'), 'BINS_ROOM')['detail'], 'THE BINS are full for this product.')
        self.assertEqual(BinItem.objects.count(), 10)
        knife = self.product('Hunting knife')
        self.item(knife)
        RestrictedProduct.objects.create(product=knife)
        self.refused(self.act(knife, 'bins'), 'AGE_18')
        self.assertEqual(self.act(knife, new_price='15').data['done'], 1)

    def test_a_row_of_hundreds_is_one_call_with_a_few_queries_and_so_is_its_undo(self):
        lamp = self.product()
        first = self.item(lamp)
        Item.objects.bulk_create([Item(product=lamp, sku=f'ITM8{n:06}', price=D('20.00'), status='on_shelf') for n in range(299)])
        ItemReward.objects.bulk_create([
            ItemReward(item=i, family_key='p', floor_date=self.today - timedelta(days=40), starting_price=i.price, floor_price=D('2.00'),
                       grow_days=30, reward=D('2.00'), peak=D('6.00'), status='capped', reason='cap', day=41, computed_on=self.today)
            for i in Item.objects.filter(product=lamp).exclude(pk=first.pk)])
        with mock.patch('apps.retail.services.moves.MAX_UNITS', 299):
            self.assertIn('300 units', self.refused(self.act(lamp, new_price='9'), 'TOO_MANY')['detail'])
        self.assertEqual(self.prices(first), ['20.00'])
        with CaptureQueriesContext(connection) as asked:
            done = self.act(lamp, new_price='9').data
        self.assertEqual((done['done'], len(done['labels'])), (300, 300))
        self.assertLess(len(asked), 40)
        states = ItemReward.objects.filter(item__product=lamp)
        self.assertEqual(set(states.values_list('reward', 'peak', 'status', 'starting_price', 'reset_on')),
                         {(D('0.45'), D('0.45'), 'climbing', D('9.00'), self.today)})
        with CaptureQueriesContext(connection) as asked:
            back = self.post('attention/undo', action='price', item_ids=done['item_ids'], old_price='20.00').data
        self.assertEqual(back, {'undone': 300, 'skipped': 0})
        self.assertLess(len(asked), 40)
        self.assertEqual(set(Item.objects.filter(product=lamp).values_list('price', flat=True)), {D('20.00')})
        self.assertEqual(set(states.exclude(pk=first.pk).values_list('reward', 'peak', 'status', 'starting_price', 'grow_days', 'reset_on')),
                         {(D('2.00'), D('6.00'), 'capped', D('20.00'), 30, None)})

    def test_a_bad_request_is_refused(self):
        lamp = self.product()
        self.item(lamp)
        self.refused(self.act(lamp, 'donate'), 'BAD_ACTION')
        self.refused(self.act(lamp, price='twenty'), 'BAD_REQUEST')
        self.refused(self.post('attention/act', price='20.00', action='price'), 'BAD_REQUEST')
        self.refused(self.act(lamp, price='21.00'), 'GONE', 409)
        for ids in ('12', None, ['x'], [None]):
            self.refused(self.post('attention/undo', action='price', item_ids=ids, old_price='20.00'), 'BAD_REQUEST')
        self.refused(self.post('choose'), 'NOT_FOUND', 404)
        self.refused(self.post('choose/switch', sku='ITM1'), 'BAD_ACTION')

    # ── undo ──

    def undo(self, action, items, old='20.00'):
        return self.post('attention/undo', action=action, item_ids=[getattr(i, 'pk', i) for i in items], old_price=old).data

    def test_undo_a_new_price(self):
        lamp = self.product()
        a, b, sold, again = self.items(lamp, 4, days=75, peak='6.25')
        no_state = self.item(lamp, reward_status=None)
        before = self.state(a)
        self.act(lamp, new_price='12')
        self.sell(sold)
        self.client.post(f'/api/inventory/items/{again.pk}/quick-reprice/', {'discount_type': 'percent', 'discount_value': 50}, format='json')
        self.assertEqual(self.undo('price', [a, b, sold, again, no_state, 999999999]), {'undone': 3, 'skipped': 3})
        self.assertEqual(self.prices(a, b, sold, again, no_state), ['20.00', '20.00', '12.00', '6.00', '20.00'])
        self.assertEqual(self.state(a), before)
        self.assertEqual(self.notes(a)[-1], ('price_change', '12.00', '20.00', 'Needs attention: undone'))
        self.assertEqual((attention.listing()['rows'][0]['units'], attention.done_today()), (2, 2))
        self.assertEqual(self.undo('price', [a, b]), {'undone': 0, 'skipped': 2})  # once
        self.assertEqual(self.prices(a), ['20.00'])

    def test_undo_leaves_alone_what_is_not_as_it_was_left(self):
        lamp = self.product()
        a, binned = self.items(lamp, 2)
        self.act(lamp, new_price='12')
        self.bin(binned)  # put in THE BINS since
        self.assertEqual(self.undo('price', [a], '25.00'), {'undone': 0, 'skipped': 1})  # another old Price
        self.assertEqual(self.undo('price', [a, binned]), {'undone': 1, 'skipped': 1})
        never = self.item(lamp)  # never changed here
        self.assertEqual((self.undo('price', [never]), self.undo('bins', [never])), ({'undone': 0, 'skipped': 1},) * 2)

    def test_undo_the_bins(self):
        lamp = self.product()
        a, sold, taken_out = self.items(lamp, 3)
        self.act(lamp, 'bins')
        self.sell(sold)
        bins.remove(BinItem.objects.get(item=taken_out), self.user)
        self.assertEqual(self.undo('bins', [a, sold, taken_out]), {'undone': 1, 'skipped': 2})
        self.assertEqual(list(BinItem.objects.values_list('item_id', flat=True)), [sold.pk])
        self.assertEqual(self.notes(a)[-1][-1], 'Taken out of THE BINS')
        self.assertEqual(attention.listing()['rows'][0]['units'], 2)


class ScanTests(MovesCase):
    """Quick reprice > AI choose."""

    def choose(self, item, **kw):
        res = self.post('choose', sku=item.sku, **kw)
        self.assertEqual(res.status_code, 200, res.data)
        return res.data

    def switch(self, item, to, **kw):
        res = self.post('choose/switch', sku=item.sku, to=to, **kw)
        self.assertEqual(res.status_code, 200, res.data)
        return res.data

    def test_the_pick_gives_a_new_price(self):
        lamp = self.product()
        item, *_more = self.items(lamp, 3)
        self.item(lamp, price='30.00')
        self.pick(lamp)
        got = self.choose(item)
        self.assertEqual({k: v for k, v in got.items() if k != 'label'}, {
            'item_id': item.pk, 'sku': item.sku, 'title': 'Brass floor lamp', 'brand': 'Acme', 'retail': '50.00', 'action': 'price',
            'repeat': False, 'why': 'A good brand', 'source': 'ai', 'old_price': '20.00', 'new_price': '12.00', 'flagged': True, 'days': 40, 'more': 2,
            'bin': None, 'other': {'action': 'bins', 'new_price': None}, 'other_blocked': ''})
        self.assertEqual((got['label']['qr_data'], got['label']['text']), (item.sku, '$12.00'))
        self.assertEqual((self.prices(item), self.state(item)['reward']), (['12.00'], D('0.60')))
        self.assertEqual(self.notes(item), [('price_change', '20.00', '12.00', 'AI choose: New Price')])

    def test_the_pick_sends_it_to_the_bins(self):
        lamp = self.product()
        item = self.item(lamp, days=3, reward_status=ItemReward.STATUS_CLIMBING)  # any item with a Price, flagged or not
        self.items(lamp, choose.MANY - 1)
        self.pick(lamp, 'bins', why='24 here, 1 sold in 90 days', source='rule')
        got = self.post('choose', sku=f'HTTPS://ECOTHRIFT.US/I/{item.sku}').data  # as the scanner reads the tag
        self.assertEqual({k: got[k] for k in ('action', 'why', 'source', 'old_price', 'new_price', 'flagged', 'days', 'label', 'other', 'other_blocked')},
                         {'action': 'bins', 'why': '24 here, 1 sold in 90 days', 'source': 'rule', 'old_price': '20.00', 'new_price': '20.00',
                          'flagged': False, 'days': 3, 'label': None, 'other': {'action': 'price', 'new_price': '12.00'}, 'other_blocked': ''})
        self.assertEqual((got['bin']['in_bins'], got['bin']['tag']['sku']), (True, item.sku))
        self.assertTrue(BinItem.objects.filter(item=item, created_by=self.user).exists())

    def test_an_item_with_no_pick_is_asked_about_right_then(self):
        item = self.item(self.product(), status='processing', reward_status=None)
        answer = [{'id': 1, 'action': 'price', 'new_price': 11, 'why': 'Looks good'}], {'calls': 1, 'tokens_in': 1, 'tokens_out': 1, 'cost': D('0'), 'model': 'm'}
        with mock.patch.object(choose, '_call', return_value=answer) as call:
            got = self.choose(item)
            self.assertEqual((got['new_price'], got['source'], got['why'], got['days'], got['flagged']), ('11.00', 'ai', 'Looks good', None, False))
            # Scanned again: the same answer to print once more. Never lowered twice, never asked twice.
            for body in ({}, {'to': 'price'}):
                again = self.choose(item, **body)
                self.assertEqual(again, {**got, 'repeat': True, 'why': 'Looks good'})
        call.assert_called_once()
        self.assertEqual((self.prices(item), len(self.notes(item))), (['11.00'], 1))

    def test_a_second_scan_says_how_it_stood_before(self):
        item = self.item(self.product(), days=52)
        self.pick(item.product)
        first = self.choose(item)
        self.assertEqual((first['flagged'], first['days']), (True, 52))
        self.assertEqual(self.choose(item), {**first, 'repeat': True})
        # A Price the person sends is a new decision.
        self.assertEqual(self.choose(item, new_price='10')['old_price'], '12.00')
        self.assertEqual(self.prices(item), ['10.00'])

    def test_a_new_price_from_here_stands_30_days(self):
        lamp = self.product()
        item, by_row, by_hand = self.items(lamp, 3, days=52)
        self.pick(lamp)
        first = self.choose(item)
        self.post('attention/act', product_id=lamp.pk, price='20.00', action='price', new_price='12')
        by_hand.refresh_from_db()
        by_hand.price = D('13.00')
        by_hand.save()
        ItemHistory.objects.create(item=by_hand, event_type='price_change', old_value='20.00', new_value='13.00', note='Quick reprice: fixed 7 off')

        def later(days):
            on = self.today - timedelta(days=days)
            ItemHistory.objects.update(created_at=timezone.now() - timedelta(days=days))
            RewardEvent.objects.update(on=on)
            ItemReward.objects.update(floor_date=on - timedelta(days=52))
            ItemReward.objects.filter(reset_on__isnull=False).update(reset_on=on)

        for days, why in ((1, 'New Price 1 day ago'), (29, 'New Price 29 days ago')):
            later(days)
            self.assertEqual(self.choose(item), {**first, 'repeat': True, 'why': why, 'more': 0})  # its label again, nothing else
            self.assertEqual(self.choose(by_row)['why'], why)
        self.assertEqual(self.prices(item, by_row), ['12.00', '12.00'])
        # THE BINS instead: at the Price it has by now. Its old one does not come back.
        got = self.switch(by_row, 'bins')
        self.assertEqual((got['old_price'], got['new_price'], got['days']), ('12.00', '12.00', 29))
        self.assertEqual(self.post('attention/undo', action='bins', item_ids=[by_row.pk], old_price='12.00').data, {'undone': 1, 'skipped': 0})
        # Undo still knows the old one, and its days went on.
        self.assertEqual(self.post('attention/undo', action='price', item_ids=[by_row.pk], old_price='20.00').data, {'undone': 1, 'skipped': 0})
        self.assertEqual((self.prices(by_row), attention.mark(Item.objects.get(pk=by_row.pk))['days']), (['20.00'], 81))
        # 30 days on it needs attention again. What Quick reprice did is not from here.
        later(30)
        got = self.choose(item)
        self.assertEqual((got['old_price'], got['new_price'], got['why'], got['days']), ('12.00', '8.50', '3 here, none sold in 90 days', 30))
        self.assertEqual(self.choose(by_hand)['new_price'], '9.00')

    def test_the_person_decides(self):
        lamp = self.product()
        a, b, c, *_ = self.items(lamp, 6)
        self.pick(lamp, 'bins')
        with mock.patch.object(choose, '_call', side_effect=AssertionError('asked')):
            got = self.choose(a, to='price')
            self.assertEqual((got['action'], got['new_price'], got['source'], got['why']), ('price', '12.00', 'person', '24 here, 1 sold in 90 days'))
            self.assertEqual(self.choose(b, to='price', new_price='16.49')['new_price'], '16.49')
            Pick.objects.all().delete()
            got = self.choose(c, to='bins')
            self.assertEqual((got['action'], got['source'], got['why'], got['other']['new_price']), ('bins', 'person', '6 here, none sold in 90 days', '14.00'))
            self.assertFalse(Pick.objects.exists())
        self.refused(self.post('choose', sku=self.item(lamp).sku, to='price', new_price='0.25'), 'BAD_PRICE')

    def test_a_bins_pick_with_no_room_becomes_the_new_price(self):
        lamp = self.product()
        for i in self.items(lamp, 10):
            self.bin(i)
        item = self.item(lamp)
        self.pick(lamp, 'bins')
        self.refused(self.post('choose', sku=item.sku, to='bins'), 'BINS_FULL')
        got = self.choose(item)
        self.assertEqual((got['action'], got['new_price'], got['why'], got['source'], got['other'], got['other_blocked']),
                         ('price', '12.00', 'THE BINS are full', 'ai', None, 'THE BINS are full'))
        self.assertEqual(BinItem.objects.count(), 10)

    def test_some_never_go_in_the_bins(self):
        knife = self.product('Hunting knife')
        RestrictedProduct.objects.create(product=knife)
        for (item, *_), why in ((self.items(knife, choose.MANY), '18+ never goes in THE BINS'),
                                (self.items(self.product('Oak chair'), choose.MANY, source='consignment'), 'Consignment never goes in THE BINS')):
            self.pick(item.product, 'bins')
            got = self.choose(item)
            self.assertEqual((got['action'], got['why'], got['other'], got['other_blocked']), ('price', why, None, why))
        self.assertFalse(BinItem.objects.exists())

    def test_what_cannot_be_chosen_for(self):
        lamp = self.product()
        sold, lost, free, gift, binned = self.item(lamp), self.item(lamp, status='lost'), self.item(lamp, price='0.00'), self.item(lamp), self.item(lamp)
        self.sell(sold)
        self.wrap(gift)
        self.bin(binned)
        self.refused(self.post('choose', sku='ITM0000000'), 'NOT_FOUND', 404)
        for item, code in ((sold, 'ITEM_SOLD'), (lost, 'NOT_ACTIVE'), (free, 'NO_PRICE'), (gift, 'ITEM_WRAPPED')):
            self.refused(self.post('choose', sku=item.sku), code)
            self.assertEqual(self.notes(item), [])
        for sku in (binned.sku, f'BN-{binned.sku}'):  # also its own pink label
            data = self.refused(self.post('choose', sku=sku), 'ALREADY_IN')
            self.assertEqual(data['bin']['tag'], bins.tag_data(binned))
        # The lowest Price there is, and THE BINS are full.
        marble = self.product('Marble')
        for i in self.items(marble, 10, '5.00'):
            self.bin(i)
        last = self.item(marble, '0.50')
        self.refused(self.post('choose', sku=last.sku), 'NO_LOWER')
        BinItem.objects.filter(item__product=marble).first().delete()
        got = self.choose(last, to='bins')
        self.assertEqual((got['other'], got['other_blocked']), (None, 'No lower Price'))

    def test_switch_there_and_back(self):
        lamp = self.product()
        item = self.item(lamp, days=75, peak='6.25')
        before = self.state(item)
        self.pick(lamp)
        self.choose(item)
        got = self.switch(item, 'bins')
        self.assertEqual((got['action'], got['source'], got['old_price'], got['new_price'], got['flagged'], got['days'], got['other']),
                         ('bins', 'person', '20.00', '20.00', True, 75, {'action': 'price', 'new_price': '12.00'}))
        self.assertEqual((self.prices(item), self.state(item)), (['20.00'], before))  # put back first, ThriftBucks too
        got = self.switch(item, 'price', new_price='12.00')
        self.assertEqual((got['action'], got['source'], got['old_price'], got['new_price'], got['flagged'], got['days'], got['bin']),
                         ('price', 'person', '20.00', '12.00', True, 75, None))
        self.assertEqual((self.prices(item), self.state(item)['reward'], BinItem.objects.count()), (['12.00'], D('0.60'), 0))
        self.assertEqual(self.switch(item, 'price')['new_price'], '12.00')           # it has it already
        self.assertEqual(self.switch(item, 'price', new_price='15')['old_price'], '20.00')  # another one, from the old Price
        self.assertEqual([n[-1] for n in self.notes(item)], [
            'AI choose: New Price', 'AI choose: undone', 'Put in THE BINS (weekly)', 'Taken out of THE BINS', 'AI choose: New Price',
            'AI choose: undone', 'AI choose: New Price'])
        self.assertEqual(self.post('attention/undo', action='price', item_ids=[item.pk], old_price='20.00').data, {'undone': 1, 'skipped': 0})
        self.assertEqual((self.prices(item), self.state(item)), (['20.00'], before))

    def test_a_switch_that_cannot_be_done_changes_nothing(self):
        lamp = self.product()
        item = self.item(lamp)
        self.pick(lamp)
        self.choose(item)
        for i in self.items(lamp, 10, '30.00'):
            self.bin(i)
        done = self.state(item)
        self.refused(self.post('choose/switch', sku=item.sku, to='bins'), 'BINS_FULL')
        self.assertEqual((self.prices(item), self.state(item)), (['12.00'], done))
        self.refused(self.post('choose/switch', sku=item.sku, to='price', new_price='0.10'), 'BAD_PRICE')
        self.refused(self.post('choose/switch', sku=BinItem.objects.first().item.sku, to='bins'), 'ALREADY_IN')
        self.sell(item)
        self.refused(self.post('choose/switch', sku=item.sku, to='bins'), 'ITEM_SOLD')

    def test_the_price_changed_while_the_ai_was_thinking(self):
        item = self.item(self.product())

        def slow(items, *, timeout):
            Item.objects.filter(pk=item.pk).update(price=D('18.00'))
            return [{'id': 1, 'action': 'price', 'new_price': 9, 'why': 'Fine'}], {'calls': 1, 'tokens_in': 1, 'tokens_out': 1, 'cost': D('0'), 'model': 'm'}

        with mock.patch.object(choose, '_call', side_effect=slow):
            self.refused(self.post('choose', sku=item.sku), 'GONE', 409)
        self.assertEqual((self.prices(item), self.notes(item)), (['18.00'], []))


class TwoAtOnceTests(Shop, SeedKeepingTransactionTestCase):
    """Real threads on real transactions: two people, or a double click."""

    def setUp(self):
        self.open_shop()

    def together(self, *jobs):
        barrier = Barrier(len(jobs))

        def run(job):
            try:
                barrier.wait(timeout=20)
                return job()
            except moves.RetailError as exc:
                return exc.code
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            return [f.result(timeout=60) for f in [pool.submit(run, job) for job in jobs]]

    def test_one_row_is_done_once(self):
        for action, other in (('price', 'price'), ('bins', 'bins'), ('price', 'bins')):
            lamp = self.product(f'Lamp {action} {other}')
            units = self.items(lamp, 5)
            got = self.together(*(lambda a=a: moves.act(lamp.pk, D('20.00'), a, self.user, '12.00' if a == 'price' else None)
                                  for a in (action, other, action, other)))
            self.assertEqual(sorted(g if isinstance(g, str) else str(g['done']) for g in got), ['5', 'GONE', 'GONE', 'GONE'])
            self.assertEqual(ItemHistory.objects.filter(item__in=units).count(), 5)
            self.assertEqual(RewardEvent.objects.filter(item_reward__item__in=units).count() + BinItem.objects.filter(item__in=units).count(), 5)

    def test_one_item_scanned_twice_gets_one_new_price(self):
        item = self.item(self.product())
        ready = Barrier(3)

        def call(items, *, timeout):
            ready.wait(timeout=20)  # all three have asked before any of them changes the item
            return [{'id': 1, 'action': 'price', 'new_price': 10, 'why': 'Fine'}], {'calls': 1, 'tokens_in': 1, 'tokens_out': 1, 'cost': D('0'), 'model': 'm'}

        with mock.patch.object(choose, '_call', side_effect=call):
            got = self.together(*[lambda: moves.choose_item(item.sku, self.user)] * 3)
        self.assertEqual([(g['old_price'], g['new_price']) for g in got], [('20.00', '10.00')] * 3, got)
        item.refresh_from_db()
        self.assertEqual((item.price, ItemHistory.objects.filter(item=item).count(), RewardEvent.objects.count()), (D('10.00'), 1, 1))

    def test_two_rows_of_one_product_share_the_room_in_the_bins(self):
        lamp = self.product()
        self.items(lamp, 6)
        self.items(lamp, 6, price='30.00')
        got = self.together(*(lambda p=p: moves.act(lamp.pk, D(p), 'bins', self.user) for p in ('20.00', '30.00')))
        self.assertEqual(sorted(g if isinstance(g, str) else g['done'] for g in got if isinstance(g, str)), ['BINS_ROOM'])
        self.assertEqual(BinItem.objects.count(), 6)
