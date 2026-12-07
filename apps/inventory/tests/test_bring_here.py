"""Bring here: scan an item on the wrong order and bring its Added line over, as an Added line or onto a manifest line
(Dash Update #252)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from apps.inventory.models import Item, ItemCheckIn, ItemHistory, ProcessingRow
from apps.inventory.services import bring_here, move_added_line
from apps.inventory.tests.test_move_added_line import MoveAddedLineMixin


class BringHereTests(MoveAddedLineMixin, TestCase):
    def setUp(self):
        self.make_world()
        # Checked in on the wrong truck (Wayfair); it belongs on Walmart.
        self.row = self.add_line(self.wayfair)
        self.ci = self.check_in(self.row)
        self.item = self.ci.items.order_by('pk').first()
        self.target = ProcessingRow.objects.get(purchase_order=self.walmart, row_number=2)
        self.target.product_links = {str(self.product.pk): {}}
        self.target.save(update_fields=['product_links'])
        self.url = f'/api/inventory/orders/{self.walmart.pk}/bring-here/'

    def test_locate_says_where_and_offers_likely_lines(self):
        resp = self.client.get(self.url, {'sku': self.item.sku.lower()})
        self.assertEqual(resp.status_code, 200, resp.data)
        d = resp.data
        self.assertTrue(d['found'])
        self.assertFalse(d['same_order'])
        self.assertEqual(d['order']['order_number'], 'WAYFR-OC0-F475')
        self.assertEqual((d['line']['processing_row_id'], d['line']['row_kind']), (self.row.pk, 'added'))
        self.assertEqual(d['bring_blocked'], '')
        self.assertEqual([l['processing_row_id'] for l in d['lines']], [self.target.pk])

    def test_locate_search_finds_any_manifest_line_here(self):
        d = self.client.get(self.url, {'sku': self.item.sku, 'search': 'Manifest 3'}).data
        self.assertEqual([l['row_number'] for l in d['lines']], [3])

    def test_locate_is_a_few_queries(self):
        with CaptureQueriesContext(connection) as ctx:
            bring_here.locate(self.walmart, self.item.sku)
        self.assertLessEqual(len(ctx.captured_queries), 4)

    def test_unknown_sku(self):
        d = self.client.get(self.url, {'sku': 'ITM9999999'}).data
        self.assertEqual(d, {'found': False, 'sku': 'ITM9999999'})

    def test_same_order(self):
        d = self.client.get(f'/api/inventory/orders/{self.wayfair.pk}/bring-here/', {'sku': self.item.sku}).data
        self.assertTrue(d['same_order'])
        self.assertEqual(d['line']['processing_row_id'], self.row.pk)

    def test_manifest_line_cannot_come(self):
        mrow = ProcessingRow.objects.get(purchase_order=self.wayfair, row_number=1)
        ci = self.check_in(mrow)
        sku = ci.items.first().sku
        d = self.client.get(self.url, {'sku': sku}).data
        self.assertIn('manifest line 1', d['bring_blocked'])
        resp = self.client.post(self.url, {'sku': sku}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_bring_as_added_line(self):
        resp = self.client.post(self.url, {'sku': self.item.sku}, format='json')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertFalse(resp.data['joined'])
        self.row.refresh_from_db()
        self.assertEqual((self.row.purchase_order_id, self.row.row_kind), (self.walmart.pk, 'added'))
        self.assertEqual(set(Item.objects.filter(check_in=self.ci).values_list('purchase_order_id', flat=True)), {self.walmart.pk})

    def test_bring_onto_manifest_line(self):
        skus = sorted(self.ci.items.values_list('sku', flat=True))
        resp = self.client.post(
            self.url, {'sku': self.item.sku, 'join_processing_row_id': self.target.pk}, format='json',
        )
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertTrue(resp.data['joined'])
        self.assertEqual((resp.data['processing_row_id'], resp.data['row_number']), (self.target.pk, 2))
        self.assertFalse(ProcessingRow.objects.filter(pk=self.row.pk).exists())
        self.ci.refresh_from_db()
        self.assertEqual(
            (self.ci.purchase_order_id, self.ci.processing_row_id, self.ci.manifest_row_id),
            (self.walmart.pk, self.target.pk, self.target.manifest_row_id),
        )
        items = list(Item.objects.filter(check_in=self.ci))
        self.assertEqual(sorted(i.sku for i in items), skus)  # nothing reprinted
        self.assertEqual({i.manifest_row_id for i in items}, {self.target.manifest_row_id})
        self.target.refresh_from_db()
        self.assertEqual(self.target.qty_dispositioned, 2)
        self.assertEqual(self.target.transforms[-1]['op'], move_added_line.OP_JOIN_ADDED_LINE)
        self.assertEqual(self.target.transforms[-1]['added_rows'][0]['from_row_number'], 2)
        note = ItemHistory.objects.filter(item=self.item, note=move_added_line.HISTORY_NOTE).get()
        self.assertEqual(note.new_value, 'WLMRT-O8T-R7L5 line 2')

    def test_join_refuses_a_line_of_another_order_or_an_added_line(self):
        other = ProcessingRow.objects.get(purchase_order=self.wayfair, row_number=1)
        resp = self.client.post(self.url, {'sku': self.item.sku, 'join_processing_row_id': other.pk}, format='json')
        self.assertEqual(resp.status_code, 400)
        added_here = self.add_line(self.walmart)
        resp = self.client.post(self.url, {'sku': self.item.sku, 'join_processing_row_id': added_here.pk}, format='json')
        self.assertEqual(resp.status_code, 400)
        # Nothing moved.
        self.row.refresh_from_db()
        self.assertEqual(self.row.purchase_order_id, self.wayfair.pk)
        self.assertEqual(ItemCheckIn.objects.get(pk=self.ci.pk).purchase_order_id, self.wayfair.pk)


class BringFromMisfitTests(MoveAddedLineMixin, TestCase):
    def test_misfit_item_becomes_purchased(self):
        self.make_world()
        misfit = self.make_order('MISFIT-2026', 'Misfit', 'MISFIT', lines=0)
        row = self.add_line(misfit)
        # The Misfit order is made "complete" with no queue (services/misfit.py); its lines still move off.
        type(misfit).objects.filter(pk=misfit.pk).update(status='complete', finalized_at=None)
        ci = self.check_in(row)
        self.assertEqual(set(ci.items.values_list('source', flat=True)), {'misfit'})
        sku = ci.items.first().sku
        resp = self.client.post(f'/api/inventory/orders/{self.walmart.pk}/bring-here/', {'sku': sku}, format='json')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(set(Item.objects.filter(check_in=ci).values_list('source', flat=True)), {'purchased'})
