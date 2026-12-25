"""A small store for the Retail tests: the 5 to 10% rule on, one clerk, and items that sat ``days`` at one Price."""
from datetime import timedelta
from decimal import Decimal as D

from django.contrib.auth.models import Group
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import AppSetting
from apps.inventory.models import Category, Item, Product
from apps.pos.models import BinItem, SpecialItem, WrappedGift
from apps.thriftplus.models import ItemReward
from apps.thriftplus.services import rewards


class Shop:
    def open_shop(self):
        cache.clear()
        self.today = timezone.localdate()
        AppSetting.objects.create(key=rewards.CURVE_KEY, value={'start': '5', 'cap': '10', 'days': 30})
        self.user = User.objects.create_user(email='clerk-retail@example.com', first_name='C', last_name='K', password='x-pass-123')
        self.user.groups.add(Group.objects.get_or_create(name='Employee')[0])
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.tags = 0

    def product(self, title='Brass floor lamp', brand='Acme', category=None):
        category = Category.objects.get_or_create(name=category)[0] if category else None
        return Product.objects.create(title=title, brand=brand, category=category) if category else Product.objects.create(
            title=title, brand=brand)

    def item(self, product, price='20.00', *, days=40, peak=None, status='on_shelf', reward_status=ItemReward.STATUS_CAPPED, **fields):
        """An item with its ThriftBucks at 10% after ``days`` at its Price (``reward_status=None``: no state)."""
        self.tags += 1
        item = Item.objects.create(product=product, sku=f'ITM{7000000 + self.tags}', price=D(price), status=status,
                                   **{'retail': D('50.00'), **fields})
        if reward_status:
            tenth = (item.price * D('0.10')).quantize(D('0.01'))
            ItemReward.objects.create(
                item=item, family_key=f'p{product.pk}', floor_date=self.today - timedelta(days=days), starting_price=item.price,
                floor_price=tenth, grow_days=min(days, 30), reward=tenth, peak=D(peak) if peak else tenth,
                status=reward_status, reason='cap', day=days + 1, computed_on=self.today)
        return item

    def items(self, product, count, price='20.00', **fields):
        return [self.item(product, price, **fields) for _ in range(count)]

    def sell(self, item, days_ago=10):
        Item.objects.filter(pk=item.pk).update(status='sold', sold_at=timezone.now() - timedelta(days=days_ago), sold_for=item.price)

    def bin(self, item):
        return BinItem.objects.create(item=item, created_by=self.user)

    def wrap(self, item):
        special = SpecialItem.objects.create(name='White Elephant', price=D('10.00'))
        return WrappedGift.objects.create(item=item, special=special, old_price=item.price)

    def post(self, path, **body):
        return self.client.post(f'/api/retail/{path}/', body, format='json')
