"""Prep page (Dash #247): the order picker's prep status and the Raw view (the manifest exactly as uploaded)."""
from unittest.mock import patch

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


class FinalTests(TestCase):
    """The Final tab (Dash #242): start a truck's Preprocessing from its manifest, read it, change cells by hand."""

    def setUp(self):
        self.vendor = Vendor.objects.create(name='Target', code='TPF1')
        self.c = APIClient()
        self.c.force_authenticate(_user('clerk-pf@example.com', 'Employee'))
        self.po = PurchaseOrder.objects.create(
            vendor=self.vendor, order_number='PF-1', ordered_date=timezone.localdate(),
            manifest_headers=['Item #', 'Item Description', 'Qty', 'Unit Retail', 'Brand'])
        PreprocessingRow.objects.create(purchase_order=self.po, row_number=1, raw_row={
            'Item #': 'LP1', 'Item Description': 'LEGO Classic Creative Brick Box 790 Pieces', 'Qty': '2',
            'Unit Retail': '59.99', 'Brand': 'LEGO'})
        PreprocessingRow.objects.create(purchase_order=self.po, row_number=2, raw_row={
            'Item #': 'LP2', 'Item Description': 'Threshold Ceramic Table Lamp White', 'Qty': '1',
            'Unit Retail': '39.99', 'Brand': 'Threshold'})
        self.base = f'/api/prep-steps/orders/{self.po.pk}/final/'

    def _start(self):
        r = self.c.post(self.base + 'start/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        return self.c.get(self.base).json()

    def _edit(self, row, key, value):
        return self.c.post(self.base + 'edit/', {'row': row, 'key': key, 'value': value}, format='json')

    def test_not_started_until_start_then_rows_have_a_price(self):
        self.assertFalse(self.c.get(self.base).json()['started'])
        d = self._start()
        self.assertTrue(d['started'])
        self.assertEqual(d['headers'][4], 'Price')
        self.assertEqual([r['row'] for r in d['rows']], [1, 2])
        self.assertEqual(d['totals']['lines'], 2)
        self.assertAlmostEqual(d['totals']['retail'], 2 * 59.99 + 39.99, places=2)
        self.assertEqual(self._edit(9, 'price', '5').status_code, 400)  # no such row

    def test_start_refuses_a_second_time_and_a_truck_in_processing(self):
        self._start()
        r = self.c.post(self.base + 'start/', {}, format='json')
        self.assertEqual(r.status_code, 409)  # Load would wipe the run
        other = PurchaseOrder.objects.create(vendor=self.vendor, order_number='PF-2', ordered_date=timezone.localdate(),
                                             finalized_at=timezone.now())
        PreprocessingRow.objects.create(purchase_order=other, row_number=1, raw_row={'Qty': '1'})
        with self.assertRaises(T.FinalError):
            T.start_final(other)

    def test_two_starts_at_once_are_one(self):
        """The daily buying round and a person, in the same minute."""
        from django.db import connection

        other = connection.copy()
        try:
            with other.cursor() as cur:
                cur.execute('SELECT pg_advisory_lock(%s, %s)', [T._START_LOCK, self.po.pk])
            with self.assertRaisesMessage(T.FinalError, 'starting on this truck now'):
                T.start_final(self.po)
        finally:
            other.close()
        self.assertEqual(T.start_final(self.po).lines.count(), 2)

    def test_a_start_that_fails_halfway_leaves_nothing_and_can_be_done_again(self):
        from apps.prep_steps.models import PrepRun
        from apps.prep_steps.services import steps as S

        real, calls = S.run_rule, []

        def second_fails(run, name, *args, **kw):
            calls.append(name)
            if len(calls) == 2:
                raise RuntimeError('odd line')
            return real(run, name, *args, **kw)

        with patch.object(S, 'run_rule', side_effect=second_fails), self.assertRaises(RuntimeError):
            T.start_final(self.po)
        self.assertFalse(PrepRun.objects.filter(purchase_order=self.po).exists())
        self.assertEqual(T.start_final(self.po).lines.count(), 2)

    def test_a_price_set_by_hand_is_marked_person_and_undoable(self):
        self._start()
        r = self._edit(1, 'price', '19.50')
        self.assertEqual(r.status_code, 200, r.content)
        row = r.json()['row']
        keys = self.c.get(self.base).json()['keys']
        self.assertEqual(row['values'][keys.index('price')], '19.50')
        self.assertEqual(row['marks']['price']['by'], 'person')
        undo = self.c.post(f"/api/prep-steps/actions/{r.json()['action_id']}/undo/", {}, format='json')
        self.assertEqual(undo.status_code, 200, undo.content)
        after = self.c.get(self.base).json()['rows'][0]
        self.assertNotEqual(after['values'][keys.index('price')], '19.50')

    def test_category_must_be_on_the_list_and_drops_a_subcategory_that_no_longer_fits(self):
        from apps.prep_steps.services import steps as S
        cats = {k: v for k, v in S._categories().items() if v}
        first, second = list(cats)[:2]
        self._start()
        self.assertEqual(self._edit(1, 'category', 'Nope').status_code, 400)
        self.assertEqual(self._edit(1, 'category', first).status_code, 200)
        self.assertEqual(self._edit(1, 'subcategory', cats[first][0]).status_code, 200)
        self.assertEqual(self._edit(1, 'subcategory', 'Not a sub').status_code, 400)
        row = self._edit(1, 'category', second).json()['row']
        keys = self.c.get(self.base).json()['keys']
        self.assertEqual((row['values'][keys.index('category')], row['values'][keys.index('subcategory')]), (second, ''))
        self.assertEqual(self._edit(1, 'ext', '1').status_code, 400)  # not an editable column

    def test_read_only_once_in_processing(self):
        self._start()
        PurchaseOrder.objects.filter(pk=self.po.pk).update(finalized_at=timezone.now())
        from apps.prep_steps.services import send as SD
        from unittest import mock
        with mock.patch.object(SD, 'state', return_value={'sent': True, 'sent_at': None}):
            self.assertEqual(self._edit(1, 'price', '5').status_code, 400)
