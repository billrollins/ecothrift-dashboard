"""E2b B-Stock disputes: affected lines in B-Stock's layout, the public page, downloads, filing freezes, view log."""

import io
import json
import re
import zipfile
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIClient

from apps.inventory.models import (
    BStockDispute,
    BStockDisputeEvent,
    Item,
    ManifestRow,
    ManifestRowDispute,
    PreprocessingRow,
    ProcessingRow,
    PurchaseOrder,
    Vendor,
)
from apps.inventory.services import bstock_disputes
from apps.inventory.services.bstock_disputes import affected_lines, dispute_payload, set_line_removed
from apps.inventory.services.truck_close import close_payload
from apps.inventory.services.truck_plan import dispute_numbers


class DisputeBase(TestCase):
    def setUp(self):
        self.vendor = Vendor.objects.create(name='Test Seller', code='TSTSL')
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email='mgr@example.com', first_name='Mo', last_name='Mgr', password='pw',
        )
        self.user.groups.add(Group.objects.get_or_create(name='Manager')[0])
        self.client.force_authenticate(user=self.user)
        self.order = PurchaseOrder.objects.create(
            vendor=self.vendor, order_number='TRGET-OXX-1', ordered_date='2026-10-01',
            purchase_cost=Decimal('200.00'), retail_value=Decimal('1000.00'), status='processing',
            description='2 Pallets of Skin Care',
        )
        self.prs = []
        for n, (qty, retail, upc) in enumerate(((10, '50.00', '012345678905'), (5, '100.00', '')), start=1):
            mr = ManifestRow.objects.create(
                purchase_order=self.order, row_number=n, quantity=qty, title=f'Lotion {n}',
                unit_retail=Decimal(retail), condition='good',
                identifiers={'upc': upc} if upc else {}, tracking={'pallet_id': f'PAL-{n}', 'lpn': f'LPN{n}'},
            )
            self.prs.append(ProcessingRow.objects.create(
                purchase_order=self.order, manifest_row=mr, row_number=n, quantity=qty, title=f'Lotion {n}',
                unit_retail=Decimal(retail), shelf_price=Decimal('5.00'),
            ))

    def _check_in(self, idx, qty, condition='good'):
        pr = self.prs[idx]
        r = self.client.post(
            f'/api/inventory/orders/{self.order.id}/processing-row-check-in/',
            {
                'processing_row_id': pr.id, 'quantity': qty, 'condition': condition, 'dispatch': 'on_shelf',
                'price': '5.00', 'product_mode': 'new', 'title': pr.title, 'retail_check': 'confirm',
            },
            format='json',
        )
        self.assertEqual(r.status_code, 200, r.data)

    def _start(self):
        r = self.client.post(f'/api/inventory/orders/{self.order.id}/bstock-disputes/', {}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        return r.data['disputes'][0]


class AffectedLinesTests(DisputeBase):
    def test_missing_and_damaged_rows_in_bstock_columns(self):
        self._check_in(0, 7)              # 3 not received
        self._check_in(1, 4)
        self._check_in(1, 1)              # 1 damaged
        from apps.inventory.models import Item
        Item.objects.filter(pk=Item.objects.filter(manifest_row=self.prs[1].manifest_row).latest('pk').pk).update(status='scrapped')
        lines = affected_lines(self.order)
        self.assertEqual(
            [(line['row_number'], line['issue'], line['units']) for line in lines],
            [(1, 'Did not receive', 3), (2, 'Damaged', 1)],
        )
        first = lines[0]
        self.assertEqual(first['unit_retail'], '50.00')
        self.assertEqual(first['total_retail'], '150.00')
        self.assertEqual(first['upc'], '012345678905')
        self.assertEqual(first['pallet_id'], 'PAL-1')
        self.assertEqual(first['lpn'], 'LPN1')
        self.assertEqual(first['condition'], 'Good')


class StaffApiTests(DisputeBase):
    def test_start_file_and_freeze(self):
        self._check_in(0, 7)
        self._check_in(1, 5)
        d = self._start()
        self.assertEqual(d['status'], 'draft')
        self.assertIn('/dispute/', d['url'])
        self.assertEqual(d['totals']['claimed_retail'], '150.00')
        self.assertIn('3 units ($150.00 disputed retail, 15.0% of the load)', d['suggested_note'])

        url = f'/api/inventory/orders/{self.order.id}/bstock-disputes/{d["id"]}/'
        r = self.client.patch(url, {'status': 'filed', 'bstock_dispute_id': '6392C-D84-418L'}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(r.data['frozen'])
        self.assertIsNotNone(r.data['filed_at'])

        # More units turn up after filing: the filed claim does not move.
        self._check_in(0, 3)
        r = self.client.get(f'/api/inventory/orders/{self.order.id}/bstock-disputes/')
        self.assertEqual(r.data['disputes'][0]['totals']['claimed_retail'], '150.00')

        r = self.client.patch(url, {'status': 'refunded', 'refund_received': '25.50'}, format='json')
        self.assertEqual(r.data['refund_received'], '25.50')
        self.assertIsNotNone(r.data['closed_at'])

        # Back to draft: lines go live again.
        r = self.client.patch(url, {'status': 'draft'}, format='json')
        self.assertEqual(r.data['totals']['claimed_retail'], '0.00')

    def test_bad_status(self):
        d = self._start()
        r = self.client.patch(
            f'/api/inventory/orders/{self.order.id}/bstock-disputes/{d["id"]}/', {'status': 'nope'}, format='json',
        )
        self.assertEqual(r.status_code, 400)


class PublicPageTests(DisputeBase):
    def setUp(self):
        super().setUp()
        self._check_in(0, 7)
        self._check_in(1, 5)
        self.d = self._start()
        self.token = BStockDispute.objects.get(pk=self.d['id']).token
        self.anon = APIClient()

    def test_page_shows_lines_without_sign_in_and_logs_view(self):
        r = self.anon.get(f'/dispute/{self.token}/')
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn('TRGET-OXX-1', html)
        self.assertIn('Lotion 1', html)
        self.assertIn('Did not receive', html)
        self.assertIn('012345678905', html)
        self.assertEqual(r['X-Robots-Tag'], 'noindex, nofollow')
        ev = BStockDisputeEvent.objects.get()
        self.assertEqual(ev.kind, 'view')
        self.assertFalse(ev.signed_in)

    def test_staff_preview_is_marked(self):
        self.anon.get(f'/dispute/{self.token}/?from=dash')
        self.assertTrue(BStockDisputeEvent.objects.get().signed_in)
        r = self.client.get(f'/api/inventory/orders/{self.order.id}/bstock-disputes/')
        self.assertEqual(r.data['disputes'][0]['activity']['outside_views'], 0)

    def test_unknown_token_404(self):
        self.assertEqual(self.anon.get('/dispute/not-a-real-token-123456/').status_code, 404)

    def test_downloads(self):
        r = self.anon.get(f'/dispute/{self.token}/items.csv')
        self.assertEqual(r.status_code, 200)
        self.assertIn('Did not receive', r.content.decode())

        r = self.anon.get(f'/dispute/{self.token}/dispute.xlsx')
        self.assertEqual(r.status_code, 200)
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(r.content))
        self.assertEqual(wb.sheetnames, ['Summary', 'Manifest'])
        self.assertEqual(wb['Manifest']['D2'].value, 'Did not receive')

        r = self.anon.get(f'/dispute/{self.token}/dispute.zip')
        self.assertEqual(r.status_code, 200)
        zf = zipfile.ZipFile(io.BytesIO(b''.join(r.streaming_content)))
        self.assertEqual(zf.namelist(), ['TRGET-OXX-1 dispute.xlsx'])
        kinds = sorted(BStockDisputeEvent.objects.values_list('kind', flat=True))
        self.assertEqual(kinds, ['csv', 'xlsx', 'zip'])


class RemoveAndPutBackTests(DisputeBase):
    """Dash Update #238: a draft keeps its own list of lines taken off. Manifest $1,000, price $200."""

    def setUp(self):
        super().setUp()
        self._check_in(0, 7)              # line 1: 3 of 10 not received, $150
        self._check_in(1, 4)              # line 2: 1 of 5 not received, $100...
        self.d = self._start()
        self.dispute = BStockDispute.objects.get(pk=self.d['id'])
        self.base = f'/api/inventory/orders/{self.order.id}/bstock-disputes/{self.dispute.pk}/'

    def _line(self, idx, removed, issue='missing'):
        return self.client.post(
            self.base + 'lines/',
            {'manifest_row_id': self.prs[idx].manifest_row_id, 'issue': issue, 'removed': removed}, format='json',
        )

    def test_take_off_and_put_back(self):
        self.assertEqual(self.d['totals']['dispute_value'], '40.00')      # $200 x (25% - 5%)
        self.assertEqual(self.d['totals']['dispute_sum'], '$200.00 x (25.0% - 5%) = $40.00')
        before = list(Item.objects.order_by('pk').values_list('pk', 'status', 'dispute_type'))
        r = self._line(1, True)
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual([(line['row_number'], line['removed']) for line in r.data['lines']], [(1, False), (2, True)])
        t = r.data['totals']
        self.assertEqual((t['claimed_units'], t['claimed_retail'], t['claimed_pct']), (3, '150.00', 15.0))
        self.assertEqual((t['dispute_value'], r.data['refund_expected'], r.data['line_count']), ('20.00', '20.00', 1))
        self.assertIn('3 units', r.data['suggested_note'])
        # Nothing in Processing changed.
        self.assertEqual(before, list(Item.objects.order_by('pk').values_list('pk', 'status', 'dispute_type')))
        # Twice is the same as once.
        self._line(1, True)
        self.dispute.refresh_from_db()
        self.assertEqual(len(self.dispute.removed_lines), 1)
        r = self._line(1, False)
        self.assertEqual((r.data['totals']['dispute_value'], [line['removed'] for line in r.data['lines']]), ('40.00', [False, False]))

    def test_every_place_uses_the_kept_lines_but_the_header(self):
        self._line(1, True)
        close = close_payload(self.order)
        self.assertEqual((close['numbers']['worth'], [line['row_number'] for line in close['lines']]), ('20.00', [1]))
        rep = self.client.get(f'/api/inventory/orders/{self.order.id}/truck-finalize/').data
        self.assertEqual(rep['refund']['amount'], '20.00')
        card = self.client.get(f'/api/inventory/orders/{self.order.id}/card/').data
        self.assertEqual(card['claim']['refund_expected'], '20.00')
        # The header counts everything on the truck.
        self.assertEqual(dispute_numbers(self.order, as_closed=True)['worth'], '40.00')

    def test_filed_is_frozen(self):
        self._line(1, True)
        r = self.client.patch(self.base, {'status': 'filed'}, format='json')
        self.assertEqual(r.data['refund_expected'], '20.00')
        self.assertEqual([line['row_number'] for line in r.data['lines']], [1])
        self.assertEqual(self._line(0, True).status_code, 400)
        self._check_in(0, 3)
        r = self.client.get(f'/api/inventory/orders/{self.order.id}/bstock-disputes/')
        self.assertEqual(r.data['disputes'][0]['totals']['dispute_value'], '20.00')
        # Back to a draft: what was taken off is still off.
        r = self.client.patch(self.base, {'status': 'draft'}, format='json')
        self.assertEqual([(line['row_number'], line['removed']) for line in r.data['lines']], [(2, True)])

    def test_bad_requests(self):
        self.assertEqual(self._line(0, True, issue='nope').status_code, 400)
        r = self.client.post(self.base + 'lines/', {'manifest_row_id': 999999, 'issue': 'missing', 'removed': True}, format='json')
        self.assertEqual(r.status_code, 400)
        r = self.client.post(self.base + 'lines/', {'manifest_row_id': self.prs[0].manifest_row_id, 'issue': 'missing'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_damaged_and_partial_percents(self):
        items = list(Item.objects.filter(manifest_row=self.prs[1].manifest_row).order_by('pk'))
        Item.objects.filter(pk=items[0].pk).update(status='scrapped')                                          # damaged
        Item.objects.filter(pk=items[1].pk).update(dispute_type='cosmetic_damage', dispute_pct_loss=40)
        Item.objects.filter(pk=items[2].pk).update(dispute_type='cosmetic_damage', dispute_pct_loss=100)       # capped
        lines = {line['issue_key']: line for line in affected_lines(self.order) if line['row_number'] == 2}
        self.assertEqual((lines['broken']['disputed_pct'], lines['broken']['disputed_value']), (85.0, '85.00'))
        partial = lines['disputed']
        self.assertEqual({lines[k]['issue'] for k in ('broken', 'disputed')}, {'Damaged'})
        self.assertEqual((partial['units'], partial['total_retail']), (2, '200.00'))
        self.assertEqual((partial['disputed_pct'], partial['disputed_value']), (62.5, '125.00'))      # (40 + 85) / 2
        self.assertEqual((lines['missing']['disputed_pct'], lines['missing']['disputed_value']), (100.0, '100.00'))

    def test_a_row_dispute_made_on_a_waiting_line_shows_on_the_draft(self):
        # Line 2's missing unit did come, but with parts missing: the row dispute replaces it on the draft by itself.
        ManifestRowDispute.objects.create(
            purchase_order=self.order, manifest_row=self.prs[1].manifest_row, processing_row=self.prs[1],
            reason=ManifestRowDispute.REASON_MISSING_PARTS, units=1, pct_lost=70, note='',
        )
        self._line(1, True)               # the "Not received" of line 2 was taken off before
        rows = [line for line in self.client.get(f'/api/inventory/orders/{self.order.id}/bstock-disputes/').data['disputes'][0]['lines']
                if line['row_number'] == 2]
        self.assertEqual([(r['issue'], r['disputed_pct'], r['removed']) for r in rows], [('Damaged', 70.0, False)])


class WhatHappenedMapTests(DisputeBase):
    """Bill's map, 11-30: what really happened -> what B-Stock sees. They have did not receive and damaged."""

    def test_the_map(self):
        from apps.inventory.services.row_disputes import REASONS

        self.assertEqual({k: v['bstock'] for k, v in REASONS.items()}, {
            'did_not_come': 'Did not receive',
            'not_as_described': 'Did not receive',
            'minor_difference': '',
            'broken': 'Damaged',
            'bad_unsellable': 'Damaged',
            'bad_sellable': '',
            'wrong_item': 'Did not receive',
            'missing_parts': 'Damaged',
            'other': 'Damaged',
        })

    def _mark(self, reason, item=None, units=1):
        return ManifestRowDispute.objects.create(
            purchase_order=self.order, manifest_row=self.prs[1].manifest_row, processing_row=self.prs[1], item=item,
            reason=reason, units=units, pct_lost=100, note='',
        )

    def test_what_each_reason_does_to_the_dispute(self):
        self._check_in(0, 10)
        self._check_in(1, 5)
        items = list(Item.objects.filter(manifest_row=self.prs[1].manifest_row).order_by('pk'))
        for reason, issue, pct in (
            ('not_as_described', 'Did not receive', 100.0), ('wrong_item', 'Did not receive', 100.0),
            ('broken', 'Damaged', 85.0), ('bad_unsellable', 'Damaged', 85.0), ('minor_difference', None, None), ('bad_sellable', None, None),
        ):
            mark = self._mark(reason, items[0])
            got = [(ln['row_number'], ln['issue'], ln['units'], ln['disputed_pct']) for ln in affected_lines(self.order)]
            self.assertEqual(got, [(2, issue, 1, pct)] if issue else [], reason)
            mark.delete()

    def test_a_line_marked_minor_is_not_disputed_for_its_retail(self):
        PreprocessingRow.objects.create(
            purchase_order=self.order, manifest_row=self.prs[1].manifest_row, row_number=2, raw_row={'Qty': '5', 'Unit Retail': '999'},
        )
        self._check_in(0, 10)
        self._check_in(1, 5)
        self.assertEqual([ln['issue_key'] for ln in affected_lines(self.order)], ['listed'])
        self._mark('minor_difference', Item.objects.filter(manifest_row=self.prs[1].manifest_row).first())
        self.assertEqual(affected_lines(self.order), [])

    def test_staff_see_what_really_happened(self):
        self._check_in(1, 4)
        self._mark('bad_sellable', Item.objects.filter(manifest_row=self.prs[1].manifest_row).first())
        d = self._start()
        data = self.client.get(f'/api/inventory/orders/{self.order.id}/bstock-disputes/{d["id"]}/').data
        self.assertEqual([h['words'] for h in data['happened']], ['Not checked in', 'Bad condition, sells as is, Not checked in'])
        self.assertEqual((data['happened'][1]['left'], len(data['happened'][1]['items'])), (True, 4))
        # B-Stock never sees our words.
        html = APIClient().get(f'/dispute/{BStockDispute.objects.get(pk=d["id"]).token}/').content.decode()
        self.assertNotIn('sells as is', html)


# Nothing on the page or in a download may say or hint how the dispute was put together (Bill 2026-11-30).
BANNED = re.compile(
    r'\b(remov\w*|exclu\w*|trim\w*|adjust\w*|random\w*|taken off|took off|put back|left out|dropped|withdr\w*|'
    r'unfulfilled|over|received units|units received|draft|checked in|notes?)\b', re.IGNORECASE,
)


class PublicPacketTests(DisputeBase):
    def setUp(self):
        super().setUp()
        self.order.manifest_headers = ['Lot ID', 'Category', 'Item Description', 'Qty', 'Unit Retail', 'Web', 'Empty']
        self.order.save(update_fields=['manifest_headers'])
        for pr in self.prs:
            PreprocessingRow.objects.create(
                purchase_order=self.order, manifest_row=pr.manifest_row, row_number=pr.row_number,
                raw_row={'Qty': str(pr.quantity), 'Lot ID': f'LOT-{pr.row_number}', 'Item Description': pr.title, 'Empty': '',
                         'Category': f'CAT {pr.row_number}', 'Unit Retail': str(pr.unit_retail), 'Web': 'https://example.com/x'},
            )
        self._check_in(0, 7)
        self._check_in(1, 3)
        d = self._start()
        self.dispute = BStockDispute.objects.get(pk=d['id'])
        self.dispute.note = 'Our own words.'
        self.dispute.save(update_fields=['note'])
        set_line_removed(self.dispute, self.prs[1].manifest_row_id, 'all', True)
        self.token = self.dispute.token
        self.anon = APIClient()

    def _html(self):
        return self.anon.get(f'/dispute/{self.token}/').content.decode()

    def _table(self, html=None):
        return json.loads(re.search(r'<script id="manifest"[^>]*>(.*?)</script>', html or self._html(), re.S).group(1))

    def _book(self):
        from openpyxl import load_workbook

        return load_workbook(io.BytesIO(self.anon.get(f'/dispute/{self.token}/dispute.xlsx').content))

    def test_page_is_summary_one_table_photos(self):
        html = self._html()
        self.assertIn('$200.00 x (15.0% - 5%) = $20.00', html)
        order = [html.index(h) for h in ('<h2>Summary', 'Download packet', '<h2>Manifest', '<h2>Photos')]
        self.assertEqual(order, sorted(order))
        self.assertEqual(html.count('<table'), 1)

    def test_the_table(self):
        table = self._table()
        self.assertEqual(
            [c['label'] for c in table['columns']],
            ['Disputed', 'Disputed %', 'Disputed value', 'Dispute type', 'Line', 'Item Description', 'Qty', 'Unit Retail', 'Lot ID', 'Category'],
        )
        self.assertEqual([c['label'] for c in table['columns'] if c.get('filter')], ['Dispute type', 'Category'])
        self.assertEqual(table['rows'][0][:8], ['Yes', 30.0, 150.0, 'Did not receive', 1, 'Lotion 1', 10, 50])
        # A line taken off reads like one that was never disputed.
        self.assertEqual(table['rows'][1][:6], ['No', None, None, '', 2, 'Lotion 2'])

    def test_search_filters_and_sort_are_on_the_page(self):
        html = self._html()
        self.assertIn('type="search"', html)
        for show in ('', 'Yes', 'No'):
            self.assertIn(f'data-show="{show}"', html)

    def test_a_seller_item_name_cannot_break_out_of_the_page(self):
        row = PreprocessingRow.objects.get(row_number=2)
        row.raw_row['Item Description'] = '</script><script>alert(1)</script>'
        row.save(update_fields=['raw_row'])
        html = self._html()
        self.assertNotIn('<script>alert(1)', html)
        self.assertEqual(self._table(html)['rows'][1][5], '</script><script>alert(1)</script>')

    def test_manifest_in_the_excel(self):
        book = self._book()
        self.assertEqual(book.sheetnames, ['Summary', 'Manifest'])
        rows = [list(r) for r in book['Manifest'].iter_rows(values_only=True)]
        self.assertEqual(rows[0][:7], ['Disputed', 'Disputed %', 'Disputed value', 'Dispute type', 'Line', 'Lot ID', 'Category'])
        self.assertEqual(rows[1][:9], ['Yes', 0.3, 150, 'Did not receive', 1, 'LOT-1', 'CAT 1', 'Lotion 1', 10])
        self.assertEqual(rows[2][:8], ['No', None, None, None, 2, 'LOT-2', 'CAT 2', 'Lotion 2'])

    def test_items_csv(self):
        csv_text = self.anon.get(f'/dispute/{self.token}/items.csv').content.decode()
        self.assertIn('Lotion 1', csv_text)
        self.assertNotIn('Lotion 2', csv_text)

    def test_order_with_no_original_file_still_lists_every_line(self):
        PreprocessingRow.objects.all().delete()
        table = bstock_disputes.manifest_table(self.order, dispute_payload(self.dispute))
        self.assertEqual([r['disputed'] for r in table['rows']], [True, False])
        self.assertEqual(table['rows'][1]['cells'][0], 'Lotion 2')

    def test_the_msrp_is_the_sellers_never_ours(self):
        # Prep gave line 1 another retail ($45): the dispute still counts the $50 on the seller's manifest.
        self.prs[0].manifest_row.unit_retail = Decimal('45.00')
        self.prs[0].manifest_row.save(update_fields=['unit_retail'])
        line = next(ln for ln in affected_lines(self.order) if ln['row_number'] == 1)
        self.assertEqual((line['unit_retail'], line['disputed_value']), ('50.00', '150.00'))
        # A line they gave no MSRP has none here, whatever we filled in.
        row = PreprocessingRow.objects.get(row_number=1)
        row.raw_row['Unit Retail'] = '0'
        row.save(update_fields=['raw_row'])
        line = next(ln for ln in affected_lines(self.order) if ln['row_number'] == 1)
        self.assertEqual((line['unit_retail'], line['disputed_value']), (None, None))
        self.assertEqual(dispute_payload(self.dispute)['totals']['manifest_retail'], '500.00')

    def test_a_line_we_cut_by_more_than_thirty_percent_counts_like_missing(self):
        # All 10 of line 1 came, listed at $50, worth $9.99 to us.
        self._check_in(0, 3)
        self.prs[0].unit_retail = Decimal('9.99')
        self.prs[0].save(update_fields=['unit_retail'])
        table = self._table()
        self.assertEqual(table['rows'][0][:4], ['Yes', 100.0, 500.0, 'Did not receive'])
        totals = dispute_payload(self.dispute)['totals']
        self.assertEqual((totals['claimed_retail'], totals['dispute_value']), ('500.00', '90.00'))     # $200 x (50% - 5%)
        header = dispute_numbers(self.order)['parts']['not_received']
        self.assertEqual(header, {'units': 10, 'retail': '500.00'})

    def test_the_editor_gets_the_same_table_with_the_lines_taken_off(self):
        r = self.client.get(f'/api/inventory/orders/{self.order.id}/bstock-disputes/{self.dispute.pk}/')
        self.assertEqual([c['label'] for c in r.data['manifest']['columns']], [c['label'] for c in self._table()['columns']])
        self.assertEqual([row[0] for row in r.data['manifest']['rows']], ['Yes', 'Yes'])
        self.assertEqual([(ln['row_number'], ln['removed']) for ln in r.data['lines']], [(1, False), (2, True)])
        self.assertEqual(r.data['totals']['dispute_value'], '20.00')
        # All of a line's problems go and come back together; a new one found later still shows.
        url = f'/api/inventory/orders/{self.order.id}/bstock-disputes/{self.dispute.pk}/lines/'
        r = self.client.post(url, {'manifest_row_id': self.prs[1].manifest_row_id, 'issue': 'all', 'removed': False}, format='json')
        self.assertEqual([ln['removed'] for ln in r.data['lines']], [False, False])

    def test_the_page_opens_inside_dash_only(self):
        self.assertEqual(self.anon.get(f'/dispute/{self.token}/')['X-Frame-Options'], 'SAMEORIGIN')

    def test_packet_photo_names(self):
        from unittest import mock

        shots = [
            {'kind': 'bol', 'pallet_number': None, 'side': '', 'caption': 'Bill of lading (proof of delivery)', 'key': 'a'},
            {'kind': 'truck', 'pallet_number': None, 'side': '', 'caption': 'Truck', 'key': 'b'},
            {'kind': 'truck', 'pallet_number': None, 'side': '', 'caption': 'Truck', 'key': 'c'},
            {'kind': 'pallet_side', 'pallet_number': 1, 'side': 'front', 'caption': 'Pallet 1 (BO00000240) - front', 'key': 'd'},
            {'kind': 'pallet_side', 'pallet_number': 12, 'side': 'left', 'caption': 'Pallet 12 - left', 'key': 'e'},
            {'kind': 'pallet_side', 'pallet_number': 12, 'side': 'back', 'caption': 'Pallet 12 - back', 'key': ''},
        ]
        lines = [{'row_number': 16, 'title': 'Mirror 24" x 36"/Gold: "A"', 'photos': [{'key': 'f'}, {'key': 'g'}]}]
        with mock.patch.object(bstock_disputes, 'dispute_photos', return_value=shots),                 mock.patch.object(bstock_disputes, 'line_photos', return_value=lines):
            got = bstock_disputes.packet_photos(self.order, {'lines': []})
        self.assertEqual(got, [
            ('BOL.jpg', 'a'), ('Truck.jpg', 'b'), ('Truck 2.jpg', 'c'),
            ('Pallet photos/Pallet 01 BO00000240 front.jpg', 'd'), ('Pallet photos/Pallet 12 left.jpg', 'e'),
            ('Damaged item photos/Line 16 Mirror 24 x 36 Gold A photo 1.jpg', 'f'),
            ('Damaged item photos/Line 16 Mirror 24 x 36 Gold A photo 2.jpg', 'g'),
        ])

    def test_nothing_says_how_it_was_put_together(self):
        html = re.sub(r'<style>.*?</style>', '', self._html(), flags=re.S)
        self.assertNotIn('Our own words.', html)
        texts = {'page': html, 'csv': self.anon.get(f'/dispute/{self.token}/items.csv').content.decode()}
        book = self._book()
        texts['excel'] = '\n'.join(
            [*book.sheetnames, *(str(v) for ws in book for row in ws.iter_rows(values_only=True) for v in row if v is not None)]
        )
        r = self.anon.get(f'/dispute/{self.token}/dispute.zip')
        zf = zipfile.ZipFile(io.BytesIO(b''.join(r.streaming_content)))
        texts['zip'] = '\n'.join([*zf.namelist(), r['Content-Disposition']])
        for where, text in texts.items():
            self.assertEqual(BANNED.findall(text), [], where)

    def test_the_banned_word_check_catches_them(self):
        for text in ('Removed lines', 'Already adjusted', 'Received units', 'Unfulfilled', 'Over', 'picked at random', 'Notes'):
            self.assertTrue(BANNED.search(text), text)
        for text in ('Did not receive', 'Damaged', 'Pallets as received', 'Manifest', 'Disputed %'):
            self.assertIsNone(BANNED.search(text), text)
