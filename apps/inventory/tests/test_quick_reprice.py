"""Quick reprice (Retail > Quick reprice): the "% off retail" choice (#328, owner 2026-12-21), and the two older ones.

The Price is SET to Retail less the percent (up or down); one price_change history row says so, the floor and the
statuses still hold. Whichever choice, the ThriftBucks start over at once (rulebook P3a, owner 2026-12-24)."""
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.inventory.models import Item, ItemHistory, Product
from apps.thriftplus.models import ItemReward, RewardEvent
from apps.thriftplus.services import rewards
from apps.thriftplus.services.register import _rewards

D = Decimal


class RetailPercentRepriceTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.product = Product.objects.create(title='Brass floor lamp', brand='Acme')
        listed = timezone.make_aware(datetime.combine(self.today - timedelta(days=29), time(12)))
        self.item = Item.objects.create(product=self.product, sku='ITMQR0001', price=D('45.00'), retail=D('50.00'),
                                        status='on_shelf', listed_at=listed)
        self.user = User.objects.create_user(email='clerk-qr@example.com', first_name='C', last_name='K', password='x-pass-123')
        self.user.groups.add(Group.objects.get_or_create(name='Employee')[0])
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _state(self, item=None, reward='12.00', status=ItemReward.STATUS_CLIMBING, computed_on=None):
        item = item or self.item
        return ItemReward.objects.create(
            item=item, family_key=f'p{item.product_id}', floor_date=self.today - timedelta(days=29),
            starting_price=item.price, floor_price=(item.price * D('0.10')).quantize(D('0.01')), grow_days=13,
            reward=D(reward), status=status, reason='one_unit', day=29,
            computed_on=computed_on or self.today - timedelta(days=1),
        )

    def _post(self, pct, item=None, **extra):
        item = item or self.item
        return self.client.post(f'/api/inventory/items/{item.pk}/quick-reprice/',
                                {'discount_type': 'retail_percent', 'discount_value': pct, **extra}, format='json')

    def test_the_price_is_set_from_retail_and_the_thriftbucks_go_to_zero_at_once(self):
        self._state()
        self.assertEqual(rewards.member_price(self.item), (D('12.00'), D('33.00')))
        res = self._post(40)
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual((res.data['old_price'], res.data['new_price'], res.data['retail'], res.data['discount_type']),
                         ('45.00', '30.00', '50.00', 'retail_percent'))
        self.assertEqual((res.data['thriftbucks_before'], res.data['thriftbucks'], res.data['discount_amount']),
                         ('12.00', '0.00', '15.00'))
        self.item.refresh_from_db()
        self.assertEqual(self.item.price, D('30.00'))
        state = ItemReward.objects.get(pk=self.item.pk)
        self.assertEqual((state.reward, state.grow_days, state.reset_on, state.starting_price, state.status),
                         (D('0'), 0, self.today, D('30.00'), ItemReward.STATUS_WAITING))
        self.assertEqual(state.events.get(reason='markdown_reset').detail['reward_before'], '12.00')
        # What the register and the scanner read right after the scan: 0, not last night's 12.00.
        self.assertEqual(_rewards([self.item.pk]), {self.item.pk: D('0')})
        self.assertEqual(rewards.member_price(self.item), (D('0'), D('30.00')))

    def test_a_price_that_goes_up_still_sends_the_thriftbucks_to_zero_and_the_wait_restarts(self):
        self._state()
        res = self._post(10)  # 10% off a 50.00 Retail = 45.00: equal to the old Price, still a reset
        self.assertEqual(res.data['new_price'], '45.00')
        self.assertEqual(ItemReward.objects.get(pk=self.item.pk).reward, D('0'))
        res = self._post(2)
        self.assertEqual((res.data['old_price'], res.data['new_price'], res.data['discount_amount']), ('45.00', '49.00', '-4.00'))
        self.item.refresh_from_db()
        self.assertEqual(rewards.member_price(self.item), (D('0'), D('49.00')))
        # The nightly runs hold it at 0 through the new 7-day wait (the reset day is day 1).
        for n in range(7):
            rewards.recompute(self.today + timedelta(days=n))
            self.assertEqual(ItemReward.objects.get(pk=self.item.pk).reward, D('0'), f'night {n + 1}')
        rewards.recompute(self.today + timedelta(days=7))
        self.assertGreater(ItemReward.objects.get(pk=self.item.pk).reward, D('0'))  # day 8 grows on the new Price

    def test_one_history_row_names_the_percent_and_retail(self):
        self._post('33')
        rows = ItemHistory.objects.filter(item=self.item, event_type='price_change')
        self.assertEqual(rows.count(), 1)
        row = rows.get()
        self.assertEqual((row.old_value, row.new_value, row.created_by), ('45.00', '33.50', self.user))
        self.assertEqual(row.note, 'Quick reprice: 33% off retail (Retail $50.00); ThriftBucks start over')

    def test_rounding_is_to_the_cent_and_the_floor_holds(self):
        self.item.retail = D('19.99')
        self.item.save()
        self.assertEqual(self._post(33).data['new_price'], '13.39')  # 13.3933
        self.item.retail = D('1.00')
        self.item.save()
        self.assertEqual(self._post(90).data['new_price'], '0.50')  # 0.10 is under the 0.50 floor
        self.assertEqual(self._post(90, min_price=2).data['new_price'], '2.00')

    def test_no_retail_is_refused_and_nothing_changes(self):
        self._state()
        for retail in (None, D('0')):
            self.item.retail = retail
            self.item.save()
            res = self._post(40)
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.data['detail'], 'ITMQR0001 has no Retail. Nothing changed.')
        self.item.refresh_from_db()
        self.assertEqual(self.item.price, D('45.00'))
        self.assertFalse(ItemHistory.objects.filter(item=self.item, event_type='price_change').exists())
        self.assertEqual(ItemReward.objects.get(pk=self.item.pk).reward, D('12.00'))

    def test_sold_and_other_statuses_are_refused_and_bad_percents_too(self):
        for st in ('sold', 'lost', 'scrapped'):
            Item.objects.filter(pk=self.item.pk).update(status=st)
            self.assertEqual(self._post(40).status_code, 400, st)
        Item.objects.filter(pk=self.item.pk).update(status='on_shelf')
        for bad in (0, 101, 'abc'):
            self.assertEqual(self._post(bad).status_code, 400, bad)
        self.item.refresh_from_db()
        self.assertEqual(self.item.price, D('45.00'))

    def test_an_item_off_the_floor_keeps_its_old_sale_reward_and_resets_when_it_comes_back(self):
        self.item.status = 'returned'
        self.item.save()
        state = self._state(status=ItemReward.STATUS_CLOSED, computed_on=self.today)
        res = self._post(2)  # up to 49.00: not a markdown, but a reset all the same
        self.assertEqual(res.status_code, 200, res.data)
        state.refresh_from_db()
        self.assertEqual((state.reward, state.reset_on, state.status), (D('12.00'), self.today, ItemReward.STATUS_CLOSED))
        Item.objects.filter(pk=self.item.pk).update(status='on_shelf')
        rewards.recompute(self.today)
        state.refresh_from_db()
        self.assertEqual((state.reward, state.status), (D('0'), ItemReward.STATUS_WAITING))

    def test_an_item_with_no_thriftbucks_state_changes_only_the_price(self):
        res = self._post(40)
        self.assertEqual((res.status_code, res.data['thriftbucks_before'], res.data['thriftbucks']), (200, None, '0.00'))
        self.assertFalse(RewardEvent.objects.exists())

    def test_the_other_two_choices_start_the_thriftbucks_over_at_once_too(self):  # owner 2026-12-24
        for kind, value, price, note in (('percent', 10, '40.50', 'Quick reprice: percent 10 off; ThriftBucks start over'),
                                         ('fixed', 5, '35.50', 'Quick reprice: fixed 5 off; ThriftBucks start over')):
            ItemReward.objects.all().delete()
            self._state()
            res = self.client.post(f'/api/inventory/items/{self.item.pk}/quick-reprice/',
                                   {'discount_type': kind, 'discount_value': value}, format='json')
            self.assertEqual((res.data['new_price'], res.data['thriftbucks_before'], res.data['thriftbucks']), (price, '12.00', '0.00'))
            self.assertEqual(ItemHistory.objects.filter(item=self.item).order_by('-pk').first().note, note)
            state = ItemReward.objects.get(pk=self.item.pk)
            self.assertEqual((state.reward, state.reset_on, state.starting_price), (D('0'), self.today, D(price)))
            self.item.refresh_from_db()

    def test_a_price_already_at_the_floor_stays_and_keeps_its_thriftbucks(self):
        self._state()
        for kind, value in (('percent', 10), ('fixed', 5)):
            res = self.client.post(f'/api/inventory/items/{self.item.pk}/quick-reprice/',
                                   {'discount_type': kind, 'discount_value': value, 'min_price': 45}, format='json')
            self.assertEqual((res.data['new_price'], res.data['thriftbucks_before'], res.data['thriftbucks']), ('45.00', '12.00', '12.00'))
        self.assertEqual(ItemReward.objects.get(pk=self.item.pk).reward, D('12.00'))

    def test_on_the_5_to_10_rule_it_starts_over_at_5_percent_at_once(self):  # owner 2026-12-22
        from apps.core.models import AppSetting
        from apps.thriftplus.services.scanner import reward_for

        AppSetting.objects.create(key=rewards.CURVE_KEY, value={'start': '5', 'cap': '10', 'days': 30})
        self._state()
        res = self._post(40)
        self.assertEqual((res.data['new_price'], res.data['thriftbucks_before'], res.data['thriftbucks']), ('30.00', '12.00', '1.50'))
        self.assertEqual(_rewards([self.item.pk]), {self.item.pk: D('1.50')})
        rewards.recompute(self.today)
        self.assertEqual(ItemReward.objects.get(pk=self.item.pk).reward, D('1.50'))
        rewards.recompute(self.today + timedelta(days=30))
        self.assertEqual(ItemReward.objects.get(pk=self.item.pk).reward, D('3.00'))
        # The other two choices: the register and the scanner read 5% of the new Price before the night too.
        self.client.post(f'/api/inventory/items/{self.item.pk}/quick-reprice/', {'discount_type': 'percent', 'discount_value': 50}, format='json')
        self.item.refresh_from_db()
        self.assertEqual((_rewards([self.item.pk])[self.item.pk], reward_for(self.item, self.item.price),
                          rewards.member_price(self.item)[0]), (D('0.75'), D('0.75'), D('0.75')))
