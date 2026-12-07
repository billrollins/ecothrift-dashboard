"""Prep page (Dash #247): the order picker's prep status and the Raw view (the manifest exactly as uploaded)."""
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.inventory.models import PreprocessingRow, PurchaseOrder, Vendor
from apps.prep_steps.services import truck as T
from apps.prep_steps.tests.test_prep_steps import _user


class TruckPageTests(TestCase):
    def setUp(self):
        self.vendor = Vendor.objects.create(name='Target', code='TPT1')
        self.c = APIClient()
        self.c.force_authenticate(_user('clerk-pt@example.com', 'Employee'))

    def _po(self, number, **kw):
        return PurchaseOrder.objects.create(vendor=self.vendor, order_number=number, ordered_date=timezone.localdate(), **kw)

    def test_each_order_gets_the_furthest_status_newest_first(self):
        none = self._po('PT-1')
        ready = self._po('PT-2')
        PreprocessingRow.objects.create(purchase_order=ready, row_number=1, raw_row={'Qty': '1'})
        early = self._po('PT-3', status='paid', receiving_status='active')  # 'active' before it arrives is not received
        PreprocessingRow.objects.create(purchase_order=early, row_number=1, raw_row={'Qty': '1'})
        got = self._po('PT-4', status='delivered')
        done = self._po('PT-5', status='complete')
        rows = self.c.get('/api/prep-steps/truck-orders/').json()['orders']
        self.assertEqual([r['id'] for r in rows], [done.pk, got.pk, early.pk, ready.pk, none.pk])
        self.assertEqual({r['order_number']: r['status'] for r in rows},
                         {'PT-1': 'no_manifest', 'PT-2': 'ready', 'PT-3': 'ready', 'PT-4': 'received', 'PT-5': 'closed'})
        self.assertEqual(rows[0]['status_label'], 'Closed')

    def test_raw_is_the_file_untouched_in_its_own_column_order(self):
        po = self._po('PT-6', manifest_headers=['Item #', 'Item Description', 'Qty', 'Unit Retail'])
        PreprocessingRow.objects.create(purchase_order=po, row_number=1, raw_row={
            'Qty': '27', 'Item Description': '  Crayola 24 Boxes of 10ct  ', 'Unit Retail': '63.99', 'Item #': 'LPKW380242'})
        PreprocessingRow.objects.create(purchase_order=po, row_number=2, raw_row={'Item #': 'X2', 'Qty': '1'})
        r = self.c.get(f'/api/prep-steps/orders/{po.pk}/raw/').json()
        self.assertEqual(r['headers'], ['Item #', 'Item Description', 'Qty', 'Unit Retail'])
        self.assertEqual(r['rows'][0], {'row': 1, 'values': ['LPKW380242', '  Crayola 24 Boxes of 10ct  ', '27', '63.99']})
        self.assertEqual(r['rows'][1]['values'], ['X2', '', '1', ''])

    def test_prep_status_order(self):
        po = self._po('PT-7', status='delivered')
        self.assertEqual(T.prep_status(po, pre_rows=0, checked_in=True), 'processing')
        self.assertEqual(T.prep_status(po, pre_rows=0, checked_in=False), 'received')


    def test_standard_is_our_columns_from_mapping_and_rules(self):
        po = self._po('PT-8', manifest_headers=['Item #', 'Item Description', 'Qty', 'Unit Retail', 'Brand', 'Pallet ID'])
        PreprocessingRow.objects.create(purchase_order=po, row_number=1, raw_row={
            'Item #': 'LP1', 'Item Description': "4' Potted Pine Pre-Lit Flocked & Glittered Artificial Christmas Tree - Wondershop",
            'Qty': '3', 'Unit Retail': '115.00', 'Brand': 'Wondershop', 'Pallet ID': 'PTBN94633'})
        r = self.c.get(f'/api/prep-steps/orders/{po.pk}/standard/').json()
        self.assertEqual(r['headers'][:4], ['Qty', 'Pack', 'Retail', 'Ext. retail'])
        row = dict(zip(r['keys'], r['rows'][0]['values']))
        self.assertEqual((row['qty'], row['retail'], row['ext'], row['pallet']), ('3', '115.00', '345.00', 'PTBN94633'))
        self.assertNotEqual(row['category'], 'Pet supplies')  # "litter" inside "Glittered" (#236)
        self.assertEqual(r['sources'][r['keys'].index('title')], 'Item Description')
        self.assertIn('ext', r['rows'][0]['marks'])  # no Ext. Retail column: qty x retail, marked
        # another mapping: take the title from the brand column
        r = self.c.get(f'/api/prep-steps/orders/{po.pk}/standard/', {'map': '{"title": "Brand"}'}).json()
        self.assertEqual(dict(zip(r['keys'], r['rows'][0]['values']))['title'], 'Wondershop')
