"""Move an Added line to another order with its check-ins and items (Dash Update #240)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from threading import Barrier

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.testing import SeedKeepingTransactionTestCase
from apps.inventory.models import (
    Item,
    ItemCheckIn,
    ItemHistory,
    ManifestRow,
    ProcessingRow,
    Product,
    PurchaseOrder,
    RestorationJob,
    TruckPallet,
    Vendor,
)
from apps.inventory.processing_ops import processing_add_item
from apps.inventory.services import move_added_line, truck_plan
from apps.inventory.services.duplicate_tag import move_sale_to_new_item
from apps.inventory.services.processing_workspace import compute_order_processing_rollups
from apps.inventory.services.resale_duplicate import duplicate_item_for_resale
from apps.inventory.services.truck_close import close_payload
from apps.stocktake.models import BadTag

MoveLineError = move_added_line.MoveLineError


class MoveAddedLineMixin:
    """Two open trucks: Wayfair (line 1 on the manifest, the Added line on 2) and Walmart (lines 1 to 3)."""

    def make_world(self):
        self.user = get_user_model().objects.create_user(
            email='processor@example.com', first_name='Pat', last_name='P', password='pw',
        )
        self.user.groups.add(Group.objects.get_or_create(name='Employee')[0])
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.wayfair = self.make_order('WAYFR-OC0-F475', 'Wayfair', 'WAYFR', lines=1, retail='1000.00', cost='200.00')
        self.walmart = self.make_order('WLMRT-O8T-R7L5', 'Walmart', 'WLMRT', lines=3, retail='2000.00', cost='500.00')
        self.product = Product.objects.create(title='Downy Softener', brand='Downy')

    def make_order(self, number, vendor, code, *, lines=1, retail='1000.00', cost='200.00', **fields):
        order = PurchaseOrder.objects.create(
            vendor=Vendor.objects.get_or_create(code=code, defaults={'name': vendor})[0], order_number=number,
            ordered_date=date(2026, 11, 1), delivered_date=date(2026, 11, 20), status='delivered',
            preprocess_status='finalized', finalized_at=timezone.now(),
            purchase_cost=Decimal(cost), retail_value=Decimal(retail), **fields,
        )
        for n in range(1, lines + 1):
            mr = ManifestRow.objects.create(
                purchase_order=order, row_number=n, quantity=2, title=f'Manifest {n}', unit_retail=Decimal('10.00'),
            )
            ProcessingRow.objects.create(
                purchase_order=order, manifest_row=mr, row_number=n, quantity=2, title=f'Manifest {n}',
                unit_retail=Decimal('10.00'), shelf_price=Decimal('5.00'),
            )
        return order

    def add_line(self, order, quantity=2, retail='20.00', price='9.99', title='Downy Softener'):
        data = processing_add_item(self.user, order, {
            'title': title, 'quantity': quantity, 'retail': retail, 'price': price, 'condition': 'new',
            'product_mode': 'existing', 'product_id': self.product.pk,
        })
        return ProcessingRow.objects.get(pk=data['processing_row_id'])

    def check_in(self, row, quantity=2, price='9.99', retail='20.00', **extra):
        resp = self.client.post(
            f'/api/inventory/orders/{row.purchase_order_id}/processing-row-check-in/',
            {'processing_row_id': row.pk, 'quantity': quantity, 'condition': 'new', 'dispatch': 'on_shelf',
             'price': price, 'retail': retail, 'product_mode': 'existing', 'product_id': self.product.pk, **extra},
            format='json',
        )
        self.assertEqual(resp.status_code, 200, resp.data)
        return ItemCheckIn.objects.get(pk=resp.data['item_check_in_id'])

    def move(self, row, to_order, from_order=None, user=None):
        return move_added_line.move(user or self.user, from_order or row.purchase_order, row.pk, to_order.pk)


class MoveServiceTests(MoveAddedLineMixin, TestCase):
    def setUp(self):
        self.make_world()
        self.row = self.add_line(self.wayfair)
        self.ci = self.check_in(self.row)
        self.row.refresh_from_db()

    def row_now(self):
        return ProcessingRow.objects.get(pk=self.row.pk)

    def test_line_check_ins_and_items_move(self):
        self.assertEqual((self.row.row_number, self.ci.items.count()), (2, 2))
        before = {
            i.pk: (i.sku, i.price, i.status, i.location, i.retail, i.condition, i.label_printed_at, i.check_in_id)
            for i in self.ci.items.all()
        }
        self.assertEqual({i.cost for i in self.ci.items.all()}, {self.wayfair.compute_item_cost(Decimal('20.00'))})
        result = self.move(self.row, self.walmart)
        self.row.refresh_from_db()
        self.ci.refresh_from_db()
        self.assertEqual((self.row.purchase_order, self.row.row_number), (self.walmart, 4))
        self.assertEqual(self.ci.purchase_order, self.walmart)
        self.assertEqual(self.ci.processing_row_id, self.row.pk)
        items = list(Item.objects.filter(check_in=self.ci))
        self.assertEqual({i.purchase_order_id for i in items}, {self.walmart.pk})
        self.assertEqual({i.cost for i in items}, {self.walmart.compute_item_cost(Decimal('20.00'))})
        self.assertNotEqual(self.walmart.compute_item_cost(Decimal('20.00')), self.wayfair.compute_item_cost(Decimal('20.00')))
        # Nothing printed on the tag changes, and nothing about where the items are.
        self.assertEqual(before, {
            i.pk: (i.sku, i.price, i.status, i.location, i.retail, i.condition, i.label_printed_at, i.check_in_id)
            for i in items
        })
        self.assertEqual(
            (result['row_number'], result['to_order'], result['moved_processing_row_ids'], result['check_ins'], result['items']),
            (4, {'id': self.walmart.pk, 'order_number': 'WLMRT-O8T-R7L5'}, [self.row.pk], 1, 2),
        )

    def test_counters_and_both_orders_numbers(self):
        manifest_row = ProcessingRow.objects.get(purchase_order=self.wayfair, row_number=1)
        self.move(self.row, self.walmart)
        self.row.refresh_from_db()
        self.assertEqual(
            (self.row.queue_status, self.row.qty_dispositioned, self.row.pending_item_count, self.row.has_on_shelf_unit),
            ('checked_in', 2, 0, True),
        )
        self.assertEqual(sorted(self.row.item_ids), sorted(self.ci.items.values_list('pk', flat=True)))
        self.assertIn('downy', self.row.search_string)
        wayfair, walmart = compute_order_processing_rollups(self.wayfair), compute_order_processing_rollups(self.walmart)
        self.assertEqual((wayfair['total_items'], wayfair['unmanifested_qty'], wayfair['on_shelf_value']), (0, 0, None))
        self.assertEqual((walmart['total_items'], walmart['unmanifested_qty'], walmart['on_shelf_value']), (2, 2, '19.98'))
        # On track: the tag prices leave one truck and land on the other. Close the truck's added units too.
        self.assertEqual(truck_plan.truck_summary(self.wayfair)['on_track']['priced_so_far'], '0.00')
        self.assertEqual(truck_plan.truck_summary(self.walmart)['on_track']['priced_so_far'], '19.98')
        self.assertEqual(close_payload(self.wayfair)['added'], {'units': 0, 'retail': '0.00'})
        self.assertEqual(close_payload(self.walmart)['added'], {'units': 2, 'retail': '40.00'})
        # The queues, as each page reads them.
        for order, row_numbers in ((self.wayfair, [1]), (self.walmart, [1, 2, 3, 4])):
            data = self.client.get(f'/api/inventory/orders/{order.pk}/processing-workspace/?hide_checked_in=false').data
            self.assertEqual([r['rowNum'] for r in data['rows']], row_numbers)
            self.assertEqual(data['row_count_total_po'], len(row_numbers))
        # The truck's own lines are untouched.
        was = manifest_row.updated_at
        manifest_row.refresh_from_db()
        self.assertEqual(manifest_row.updated_at, was)

    def test_the_answer_has_the_old_orders_new_numbers(self):
        patch = self.move(self.row, self.walmart)['workspace_patch']
        self.assertEqual(patch['rows'], [])
        self.assertEqual(patch['rollups']['total_items'], 0)
        self.assertEqual(patch['progress']['total_units'], 0)

    def test_sold_items_keep_their_sale(self):
        item = self.ci.items.order_by('pk').first()
        Item.objects.filter(pk=item.pk).update(status='sold', sold_at=timezone.now(), sold_for=Decimal('9.99'))
        self.move(self.row, self.walmart)
        item.refresh_from_db()
        self.assertEqual((item.status, item.sold_for, item.purchase_order_id), ('sold', Decimal('9.99'), self.walmart.pk))

    def test_cost_follows_each_items_own_retail_and_the_other_orders_totals(self):
        second = self.check_in(self.row, quantity=1, retail='30.00')
        self.move(self.row, self.walmart)
        self.assertEqual(second.items.get().cost, self.walmart.compute_item_cost(Decimal('30.00')))
        # The same numbers as the order's own re-figuring.
        before = dict(Item.objects.filter(purchase_order=self.walmart).values_list('pk', 'cost'))
        self.walmart.recompute_item_costs()
        self.assertEqual(before, dict(Item.objects.filter(purchase_order=self.walmart).values_list('pk', 'cost')))

    def test_an_order_with_no_totals_yet_has_no_cost(self):
        bare = self.make_order('TRGET-BARE', 'Target', 'TRGET', retail='0.00', cost='0.00')
        self.move(self.row, bare)
        self.assertEqual({i.cost for i in self.ci.items.all()}, {None})

    def test_restoration_job_pallet_and_bad_tag_trace(self):
        pallet = TruckPallet.objects.create(purchase_order=self.wayfair, number=1)
        item = self.ci.items.order_by('pk').first()
        ItemCheckIn.objects.filter(pk=self.ci.pk).update(pallet=pallet)
        Item.objects.filter(check_in=self.ci).update(pallet=pallet)
        job = RestorationJob.objects.create(
            item_check_in=self.ci, product=self.product, purchase_order=self.wayfair, quantity=2,
        )
        bad = BadTag.objects.create(item=item, reason='price_high', purchase_order=self.wayfair, pallet=pallet)
        self.move(self.row, self.walmart)
        for obj in (self.ci, item, job, bad):
            obj.refresh_from_db()
            self.assertEqual(obj.purchase_order_id, self.walmart.pk)
        for obj in (self.ci, item, bad):
            self.assertIsNone(obj.pallet_id)
        # Back on the truck it came off: its pallet is there again.
        other = self.check_in(self.row_now(), quantity=1)
        self.move(self.row_now(), self.wayfair)
        for obj in (self.ci, item, bad, other):
            obj.refresh_from_db()
        self.assertEqual({o.pallet_id for o in (self.ci, item, bad)}, {pallet.pk})
        self.assertIsNone(other.pallet_id)

    def test_items_made_from_its_items_go_along(self):
        first, second = list(self.ci.items.order_by('pk'))
        Item.objects.filter(pk=first.pk).update(status='sold', sold_at=timezone.now(), sold_for=Decimal('9.99'))
        first.refresh_from_db()
        twin = move_sale_to_new_item(first, self.user, where='test')
        Item.objects.filter(pk=second.pk).update(status='sold', sold_at=timezone.now(), sold_for=Decimal('9.99'))
        second.refresh_from_db()
        copy = duplicate_item_for_resale(self.user, second)
        other = self.add_line(self.wayfair, title='Stays')
        stays = self.check_in(other, quantity=1).items.get()
        Item.objects.filter(pk=stays.pk).update(status='sold', sold_at=timezone.now(), sold_for=Decimal('9.99'))
        stays.refresh_from_db()
        copy_of_other = duplicate_item_for_resale(self.user, stays)
        result = self.move(self.row, self.walmart)
        self.assertEqual(result['items'], 4)
        for made in (twin, copy):
            made.refresh_from_db()
            self.assertEqual(made.purchase_order_id, self.walmart.pk)
            self.assertEqual(made.cost, self.walmart.compute_item_cost(made.retail))
        for kept in (stays, copy_of_other):
            kept.refresh_from_db()
            self.assertEqual(kept.purchase_order_id, self.wayfair.pk)

    def test_a_line_with_no_check_ins_moves(self):
        row = self.add_line(self.wayfair, quantity=3)
        self.assertEqual(row.row_number, 3)
        result = self.move(row, self.walmart)
        row.refresh_from_db()
        self.assertEqual((row.purchase_order, row.row_number, row.queue_status, row.quantity), (self.walmart, 4, 'pending', 3))
        self.assertEqual((result['items'], result['check_ins']), (0, 0))

    def test_sub_rows_go_along(self):
        sub = ProcessingRow.objects.create(
            purchase_order=self.wayfair, row_number=3, row_kind='added', split_parent=self.row, split_seq=1, quantity=4,
            title='Downy Softener', unit_retail=Decimal('5.00'),
        )
        sub_items = self.check_in(sub, quantity=1, retail='5.00').items.all()
        # From either of them.
        result = self.move(sub, self.walmart)
        self.row.refresh_from_db()
        sub.refresh_from_db()
        self.assertEqual((self.row.purchase_order, self.row.row_number), (self.walmart, 4))
        self.assertEqual((sub.purchase_order, sub.row_number, sub.split_parent), (self.walmart, 5, self.row))
        self.assertEqual(result['row_number'], 5)
        self.assertEqual(sorted(result['moved_processing_row_ids']), sorted([self.row.pk, sub.pk]))
        self.assertEqual({i.purchase_order_id for i in sub_items}, {self.walmart.pk})
        self.assertEqual(
            ItemHistory.objects.get(item=sub_items.get(), note=move_added_line.HISTORY_NOTE).new_value,
            'WLMRT-O8T-R7L5 line 5',
        )

    def test_record_of_the_move_and_moving_back_is_the_undo(self):
        self.move(self.row, self.walmart)
        self.row.refresh_from_db()
        entry = self.row.transforms[-1]
        self.assertEqual(
            {k: entry[k] for k in ('op', 'from_order_id', 'from_order_number', 'from_row_number', 'to_order_id',
                                   'to_order_number', 'to_row_number', 'check_ins', 'by')},
            {'op': 'move_order', 'from_order_id': self.wayfair.pk, 'from_order_number': 'WAYFR-OC0-F475',
             'from_row_number': 2, 'to_order_id': self.walmart.pk, 'to_order_number': 'WLMRT-O8T-R7L5',
             'to_row_number': 4, 'check_ins': 1, 'by': self.user.pk},
        )
        self.assertTrue(entry['at'])
        for item in self.ci.items.all():
            event = ItemHistory.objects.get(item=item, note=move_added_line.HISTORY_NOTE)
            self.assertEqual(
                (event.old_value, event.new_value, event.created_by),
                ('WAYFR-OC0-F475 line 2', 'WLMRT-O8T-R7L5 line 4', self.user),
            )
        self.move(self.row, self.wayfair, from_order=self.walmart)
        self.row.refresh_from_db()
        self.ci.refresh_from_db()
        self.assertEqual((self.row.purchase_order, self.row.row_number), (self.wayfair, 2))
        self.assertEqual(self.ci.purchase_order, self.wayfair)
        self.assertEqual({i.cost for i in self.ci.items.all()}, {self.wayfair.compute_item_cost(Decimal('20.00'))})
        self.assertEqual([e['to_order_id'] for e in self.row.transforms], [self.walmart.pk, self.wayfair.pk])
        self.assertEqual(compute_order_processing_rollups(self.walmart)['total_items'], 0)

    def test_the_item_window_shows_it(self):
        self.move(self.row, self.walmart)
        item = self.ci.items.order_by('pk').first()
        card = self.client.get(f'/api/inventory/items/{item.pk}/card/').data
        self.assertEqual(card['order']['order_number'], 'WLMRT-O8T-R7L5')
        self.assertIn(
            'WAYFR-OC0-F475 line 2 → WLMRT-O8T-R7L5 line 4 · Line moved to another order in Processing',
            [e['detail'] for e in card['journey']],
        )


class MoveGuardRailTests(MoveAddedLineMixin, TestCase):
    def setUp(self):
        self.make_world()
        self.row = self.add_line(self.wayfair)
        self.ci = self.check_in(self.row)

    def assertRefused(self, message, to_order=None, row=None, from_order=None):
        row = row or self.row
        with self.assertRaisesMessage(MoveLineError, message):
            move_added_line.move(self.user, from_order or self.wayfair, row.pk, (to_order or self.walmart).pk)
        self.ci.refresh_from_db()
        self.row.refresh_from_db()
        self.assertEqual((self.row.purchase_order, self.ci.purchase_order), (self.wayfair, self.wayfair))
        self.assertEqual({i.purchase_order_id for i in self.ci.items.all()}, {self.wayfair.pk})
        self.assertFalse(ItemHistory.objects.filter(note=move_added_line.HISTORY_NOTE).exists())

    def test_only_added_lines(self):
        manifest = ProcessingRow.objects.get(purchase_order=self.wayfair, row_number=1)
        self.assertRefused('Line 1 is on the manifest. Only Added lines can be moved.', row=manifest)

    def test_not_the_same_order(self):
        self.assertRefused('This line is already on WAYFR-OC0-F475.', to_order=self.wayfair)

    def test_not_off_or_onto_a_finalized_closed_or_cancelled_order(self):
        for fields, word in (
            ({'truck_finalized_at': timezone.now()}, 'finalized'),
            ({'closeout_status': 'finalized'}, 'finalized'),
            ({'status': 'complete'}, 'closed'),
            ({'closed_at': timezone.now()}, 'closed'),
            ({'status': 'cancelled'}, 'cancelled'),
        ):
            for order, message in (
                (self.wayfair, f'WAYFR-OC0-F475 is {word}, so its lines stay on it.'),
                (self.walmart, f'WLMRT-O8T-R7L5 is {word}. Pick an open order.'),
            ):
                with self.subTest(fields=fields, order=order.order_number):
                    was = {k: getattr(order, k) for k in fields}
                    PurchaseOrder.objects.filter(pk=order.pk).update(**fields)
                    self.assertRefused(message)
                    # The list of orders to pick from follows the same rule.
                    self.assertFalse(move_added_line.open_orders().filter(pk=order.pk).exists())
                    PurchaseOrder.objects.filter(pk=order.pk).update(**was)
                    self.assertTrue(move_added_line.open_orders().filter(pk=order.pk).exists())

    def test_not_onto_a_truck_still_in_prep(self):
        PurchaseOrder.objects.filter(pk=self.walmart.pk).update(finalized_at=None)
        self.assertRefused('WLMRT-O8T-R7L5 has no Processing queue yet (its prep is not finished).')

    def test_not_when_it_holds_a_manifest_lines_items(self):
        mr = ManifestRow.objects.get(purchase_order=self.wayfair, row_number=1)
        Item.objects.filter(pk=self.ci.items.order_by('pk').first().pk).update(manifest_row=mr)
        self.assertRefused('Some of its items belong to a manifest line of this order, so it cannot be moved.')

    def test_an_order_or_a_line_that_is_gone(self):
        for bad in (None, '', 'x'):
            with self.assertRaisesMessage(MoveLineError, 'Pick an order.'):
                move_added_line.move(self.user, self.wayfair, self.row.pk, bad)
        with self.assertRaisesMessage(MoveLineError, 'That order is gone. Pick another one.'):
            move_added_line.move(self.user, self.wayfair, self.row.pk, 999_999)
        with self.assertRaisesMessage(MoveLineError, 'That line is gone.'):
            move_added_line.move(self.user, self.wayfair, 999_999, self.walmart.pk)

    def test_the_second_press_is_told_where_it_went(self):
        third = self.make_order('TRGET-OPK-TCUL', 'Target', 'TRGET')
        self.move(self.row, self.walmart)
        for to_order in (self.walmart, third):
            with self.assertRaisesMessage(MoveLineError, 'This line is already on WLMRT-O8T-R7L5, line 4.'):
                move_added_line.move(self.user, self.wayfair, self.row.pk, to_order.pk)
        self.row.refresh_from_db()
        self.assertEqual((self.row.purchase_order, len(self.row.transforms)), (self.walmart, 1))


class MoveChoicesTests(MoveAddedLineMixin, TestCase):
    def setUp(self):
        self.make_world()
        self.row = self.add_line(self.wayfair)
        self.check_in(self.row)
        # Processed now: Walmart an hour ago, Target two days ago. Costco's last check-in was eight days ago.
        self.target = self.make_order('TRGET-OPK-TCUL', 'Target', 'TRGET')
        self.costco = self.make_order('C5TC0-O58-C408', 'Costco', 'C5TC0')
        self.closed = self.make_order('TRGET-OLD-DONE', 'Target', 'TRGET')
        now = timezone.now()
        for order, ago in ((self.walmart, timedelta(hours=1)), (self.target, timedelta(days=2)),
                           (self.costco, timedelta(days=8)), (self.closed, timedelta(hours=2))):
            ci = ItemCheckIn.objects.create(purchase_order=order, quantity=1)
            ItemCheckIn.objects.filter(pk=ci.pk).update(created_at=now - ago)
        PurchaseOrder.objects.filter(pk=self.closed.pk).update(status='complete')
        self.url = f'/api/inventory/orders/{self.wayfair.pk}/processing-rows/{self.row.pk}/move/'

    def _numbers(self, search=''):
        resp = self.client.get(self.url, {'search': search} if search else {})
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data['blocked'], '')
        return [o['order_number'] for o in resp.data['orders']]

    def test_orders_being_processed_now_newest_first(self):
        self.assertEqual(self._numbers(), ['WLMRT-O8T-R7L5', 'TRGET-OPK-TCUL'])
        first = self.client.get(self.url).data['orders'][0]
        self.assertEqual(first, {'id': self.walmart.pk, 'order_number': 'WLMRT-O8T-R7L5', 'vendor': 'Walmart'})

    def test_search_finds_any_other_open_order_by_number(self):
        self.assertEqual(self._numbers('c408'), ['C5TC0-O58-C408'])
        self.assertEqual(self._numbers('o58 c5'), ['C5TC0-O58-C408'])
        self.assertEqual(self._numbers('trget'), ['TRGET-OPK-TCUL'])     # not the closed one
        self.assertEqual(self._numbers('WAYFR'), [])                     # not the order it is on
        self.assertEqual(self._numbers('nothing'), [])

    def test_a_closed_order_says_so(self):
        PurchaseOrder.objects.filter(pk=self.wayfair.pk).update(status='complete')
        resp = self.client.get(self.url)
        self.assertEqual(resp.data, {'blocked': 'WAYFR-OC0-F475 is closed, so its lines stay on it.', 'orders': []})

    def test_a_manifest_line_is_refused(self):
        manifest = ProcessingRow.objects.get(purchase_order=self.wayfair, row_number=1)
        resp = self.client.get(f'/api/inventory/orders/{self.wayfair.pk}/processing-rows/{manifest.pk}/move/')
        self.assertEqual((resp.status_code, resp.data['detail']),
                         (400, 'Line 1 is on the manifest. Only Added lines can be moved.'))


class MovePermissionTests(MoveAddedLineMixin, TestCase):
    def setUp(self):
        self.make_world()
        self.row = self.add_line(self.wayfair)
        self.url = f'/api/inventory/orders/{self.wayfair.pk}/processing-rows/{self.row.pk}/move/'

    def _as(self, group):
        user = get_user_model().objects.create_user(
            email=f'{group.lower()}@example.com', first_name='A', last_name='B', password='pw',
        )
        user.groups.add(Group.objects.get_or_create(name=group)[0])
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_a_processor_can(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        resp = self.client.post(self.url, {'to_order_id': self.walmart.pk}, format='json')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual((resp.data['to_order']['order_number'], resp.data['row_number']), ('WLMRT-O8T-R7L5', 4))
        again = self.client.post(self.url, {'to_order_id': self.walmart.pk}, format='json')
        self.assertEqual((again.status_code, again.data['detail']),
                         (400, 'This line is already on WLMRT-O8T-R7L5, line 4.'))

    def test_a_login_without_processing_rights_cannot(self):
        clients = [self._as('Consignee'), self._as('Customer'), APIClient()]
        for client in clients:
            for resp in (client.get(self.url), client.post(self.url, {'to_order_id': self.walmart.pk}, format='json')):
                self.assertIn(resp.status_code, (401, 403))
            # The same answer check-in gives them.
            check_in = client.post(f'/api/inventory/orders/{self.wayfair.pk}/processing-row-check-in/',
                                   {'processing_row_id': self.row.pk}, format='json')
            self.assertEqual(check_in.status_code, resp.status_code)
        self.row.refresh_from_db()
        self.assertEqual(self.row.purchase_order, self.wayfair)


class TwoAtOnceTests(MoveAddedLineMixin, SeedKeepingTransactionTestCase):
    """Real threads on real transactions."""

    def setUp(self):
        self.make_world()

    def _together(self, *jobs):
        barrier = Barrier(len(jobs))

        def run(job):
            try:
                barrier.wait(timeout=20)
                return job()
            except MoveLineError as e:
                return str(e)
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            return [f.result(timeout=60) for f in [pool.submit(run, job) for job in jobs]]

    def test_two_people_move_the_same_line(self):
        third = self.make_order('TRGET-OPK-TCUL', 'Target', 'TRGET')
        row = self.add_line(self.wayfair)
        ci = self.check_in(row)
        answers = self._together(
            lambda: move_added_line.move(self.user, self.wayfair, row.pk, self.walmart.pk),
            lambda: move_added_line.move(self.user, self.wayfair, row.pk, third.pk),
        )
        refused = [a for a in answers if isinstance(a, str)]
        moved = [a for a in answers if not isinstance(a, str)]
        self.assertEqual((len(refused), len(moved)), (1, 1))
        row.refresh_from_db()
        ci.refresh_from_db()
        self.assertEqual(row.purchase_order_id, moved[0]['to_order']['id'])
        self.assertEqual(refused[0], f"This line is already on {moved[0]['to_order']['order_number']}, line {row.row_number}.")
        self.assertEqual({ci.purchase_order_id, *ci.items.values_list('purchase_order_id', flat=True)}, {row.purchase_order_id})
        self.assertEqual(len(row.transforms), 1)
        self.assertEqual(ItemHistory.objects.filter(note=move_added_line.HISTORY_NOTE).count(), 2)

    def test_lines_moved_and_added_at_once_get_their_own_numbers(self):
        third = self.make_order('TRGET-OPK-TCUL', 'Target', 'TRGET')
        one, two = self.add_line(self.wayfair), self.add_line(third)
        answers = self._together(
            lambda: move_added_line.move(self.user, self.wayfair, one.pk, self.walmart.pk)['row_number'],
            lambda: move_added_line.move(self.user, third, two.pk, self.walmart.pk)['row_number'],
            lambda: self.add_line(self.walmart).row_number,
            lambda: self.add_line(self.walmart).row_number,
        )
        self.assertEqual(sorted(answers), [4, 5, 6, 7])

    def test_two_lines_swapped_at_once(self):
        one, two = self.add_line(self.wayfair), self.add_line(self.walmart)
        answers = self._together(
            lambda: move_added_line.move(self.user, self.wayfair, one.pk, self.walmart.pk)['to_order']['id'],
            lambda: move_added_line.move(self.user, self.walmart, two.pk, self.wayfair.pk)['to_order']['id'],
        )
        self.assertEqual(answers, [self.walmart.pk, self.wayfair.pk])
        one.refresh_from_db()
        two.refresh_from_db()
        self.assertEqual((one.purchase_order_id, two.purchase_order_id), (self.walmart.pk, self.wayfair.pk))

    def test_a_check_in_at_the_same_moment_ends_on_one_order(self):
        row = self.add_line(self.wayfair, quantity=4)
        self.check_in(row, quantity=2)

        def check_in():
            client = APIClient()
            client.force_authenticate(user=self.user)
            return client.post(
                f'/api/inventory/orders/{self.wayfair.pk}/processing-row-check-in/',
                {'processing_row_id': row.pk, 'quantity': 2, 'condition': 'new', 'dispatch': 'on_shelf',
                 'price': '9.99', 'retail': '20.00', 'product_mode': 'existing', 'product_id': self.product.pk},
                format='json',
            ).status_code

        _moved, status = self._together(
            lambda: move_added_line.move(self.user, self.wayfair, row.pk, self.walmart.pk)['row_number'], check_in,
        )
        # The check-in made it first and moved along, or it was told the line is not on this order any more.
        self.assertIn(status, (200, 404))
        row.refresh_from_db()
        self.assertEqual(row.purchase_order_id, self.walmart.pk)
        check_ins = ItemCheckIn.objects.filter(processing_row=row)
        self.assertEqual({c.purchase_order_id for c in check_ins}, {self.walmart.pk})
        self.assertEqual(set(Item.objects.filter(check_in__in=check_ins).values_list('purchase_order_id', flat=True)), {self.walmart.pk})
        self.assertEqual(row.qty_dispositioned, Item.objects.filter(check_in__in=check_ins).count())
