"""Dash Updates #100 and #101: dispute a manifest row from the Processing queue with no product, item or check-in;
photos for every reason but "did not come", carried to the B-Stock dispute page."""
import io
import zipfile
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APIClient

from apps.core.models import S3File
from apps.inventory.models import BStockDispute, Item, ManifestRowDispute, ManifestRowDisputePhoto, Product
from apps.inventory.services.bstock_disputes import affected_lines, create_dispute
from apps.inventory.services.truck_finalize import truck_lines
from apps.inventory.services.truck_plan import truck_summary
from apps.inventory.tests.test_truck_finalize import TruckFinalizeBase

_STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
_NEEDS_PHOTOS = {'broken', 'wrong_item', 'missing_parts', 'other'}


def _jpeg(name='cracked.jpg'):
    buf = io.BytesIO()
    Image.new('RGB', (64, 48), (200, 40, 40)).save(buf, format='JPEG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/jpeg')


@override_settings(STORAGES=_STORAGES)
class RowDisputeTests(TruckFinalizeBase):
    """Line 1 = 10 x $50 (row 1), line 2 = 5 x $100 (row 2)."""

    def _url(self, tail=''):
        return f'/api/inventory/orders/{self.order.id}/row-disputes/{tail}'

    def _dispute(self, idx=0, photos=None, **body):
        """Every reason that needs a photo gets one unless ``photos`` says otherwise (0 = none)."""
        _, pr = self.rows[idx]
        if photos is None:
            photos = 1 if body.get('reason') in _NEEDS_PHOTOS else 0
        data = {'processing_row_id': pr.id, **body}
        if not photos:
            return self.client.post(self._url(), data, format='json')
        files = [_jpeg(f'photo{n}.jpg') for n in range(photos)]
        return self.client.post(self._url(), {**data, 'photos': files}, format='multipart')

    def _line(self, idx=0):
        mr, _ = self.rows[idx]
        return next(line for line in truck_lines(self.order) if line['manifest_row_id'] == mr.id)

    def test_did_not_come_needs_no_product_item_or_check_in(self):
        products, items = Product.objects.count(), Item.objects.count()
        r = self._dispute(reason='did_not_come', units=3, note='never on the pallet')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((Product.objects.count(), Item.objects.count()), (products, items))
        self.assertEqual((r.data['row']['remaining'], r.data['row']['disputed']), (7, 3))
        _, pr = self.rows[0]
        pr.refresh_from_db()
        self.assertEqual((pr.qty_dispositioned, pr.queue_status), (3, 'disputed'))
        d = ManifestRowDispute.objects.get()
        self.assertEqual((d.units, d.reason, d.note, d.created_by_id), (3, 'did_not_come', 'never on the pallet', self.user.pk))

    def test_did_not_come_feeds_the_header_and_the_b_stock_list(self):
        self._dispute(reason='did_not_come', units=3)
        self.assertEqual(self._line()['marked_missing'], Decimal('3'))
        parts = truck_summary(self.order)['disputes']['parts']
        self.assertEqual(parts['not_received']['units'], 3)                # the header's Disputed figure
        lines = affected_lines(self.order)
        mine = [ln for ln in lines if ln['row_number'] == 1 and ln['issue'] == 'Did not receive']
        self.assertEqual(len(mine), 1)
        self.assertGreaterEqual(mine[0]['units'], 3)          # unprocessed units count as missing too, as before

    def test_broken_and_partial_count_once_never_also_as_missing(self):
        self._dispute(reason='broken', units=2)
        self._dispute(reason='missing_parts', units=2, pct_lost=25)
        self._check_in(0, 6)                                  # the other 6 units are checked in
        u = self._line()['units']
        self.assertEqual((u['missing'], u['broken'], u['disputed']), (Decimal('0'), Decimal('2'), Decimal('0.5')))
        issues = {ln['issue'] for ln in affected_lines(self.order) if ln['row_number'] == 1}
        self.assertEqual(issues, {'Damaged', 'Damaged'})

    def test_left_to_process_drops_by_exactly_the_disputed_units(self):
        before = truck_summary(self.order)['on_track']['units_left']
        self._dispute(reason='did_not_come', units=3)
        self.assertEqual(truck_summary(self.order)['on_track']['units_left'], before - 3)   # the row's other 7 still count

    def test_wrong_item_counts_as_not_as_described(self):
        self._dispute(idx=1, reason='wrong_item', units=5)
        line = self._line(1)
        self.assertEqual((line['units']['broken'], line['units']['missing'], line['listed_units']), (0, 0, 5))

    def test_a_reason_that_is_not_disputed_needs_a_checked_in_item_and_no_photo(self):
        r = self._dispute(reason='bad_sellable', units=1)
        self.assertIn('check the item in first', r.data['detail'])
        self._check_in(0, 10)
        r = self._dispute(reason='bad_sellable', units=1, item_id=self._items()[0].pk, photos=0)
        self.assertEqual(r.data['dispute']['bstock'], '')
        self.assertEqual(affected_lines(self.order), [ln for ln in affected_lines(self.order) if ln['row_number'] != 1])

    def test_the_disputed_units_leave_the_row_and_a_check_in_finishes_it(self):
        self._dispute(reason='did_not_come', units=8)
        _, pr = self.rows[0]
        # The check-in window starts at what is left (qtyRemaining); extras stay allowed, as before.
        self._check_in(0, 2)
        pr.refresh_from_db()
        self.assertEqual((pr.qty_dispositioned, pr.quantity), (10, 10))
        u = self._line()['units']
        self.assertEqual((u['received'], u['missing'], u['over']), (Decimal('2'), Decimal('8'), Decimal('0')))
        # One more found after all: the header's "not received so far" never counts more than is really missing.
        self._check_in(0, 1)
        self.assertEqual(self._line()['marked_missing'], Decimal('7'))

    def test_undo_restores_the_units_to_process(self):
        r = self._dispute(reason='did_not_come', units=4)
        undo = self.client.post(self._url(f'{r.data["dispute"]["id"]}/undo/'), {}, format='json')
        self.assertEqual(undo.status_code, 200, undo.data)
        self.assertEqual((undo.data['row']['remaining'], undo.data['row']['disputed']), (10, 0))
        self.assertIsNotNone(undo.data['disputes'][0]['undone_at'])     # kept, marked undone
        _, pr = self.rows[0]
        pr.refresh_from_db()
        self.assertEqual((pr.qty_dispositioned, pr.queue_status), (0, 'pending'))
        self.assertEqual(self._line()['marked_missing'], Decimal('0'))
        again = self.client.post(self._url(f'{r.data["dispute"]["id"]}/undo/'), {}, format='json')
        self.assertEqual(again.status_code, 400)

    def test_plain_refusals(self):
        self.assertIn('Pick what happened', self._dispute(reason='lost', units=1).data['detail'])
        self.assertIn('how many', self._dispute(reason='broken', units=0).data['detail'])
        self.assertIn('10 units left', self._dispute(reason='broken', units=11).data['detail'])
        self.assertIn('between 1% and 100%', self._dispute(reason='other', units=1, pct_lost=0).data['detail'])
        self._dispute(reason='did_not_come', units=10)
        self.assertIn('nothing left', self._dispute(reason='broken', units=1).data['detail'])
        self.assertFalse(BStockDispute.objects.exists())                 # nothing is filed with B-Stock by itself

    def test_the_window_shows_the_row_and_its_disputes(self):
        self._dispute(reason='other', units=1, pct_lost=40, note='scuffed')
        _, pr = self.rows[0]
        r = self.client.get(self._url(), {'processing_row': pr.id})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['row']['remaining'], 9)
        self.assertEqual(r.data['disputes'][0]['reason_label'], 'Other problem')
        self.assertEqual(r.data['disputes'][0]['pct_lost'], 40)
        self.assertIn('did_not_come', [x['value'] for x in r.data['reasons']])

    def test_row_detail_counts_row_disputes(self):
        self._dispute(reason='did_not_come', units=3)
        _, pr = self.rows[0]
        r = self.client.get(f'/api/inventory/orders/{self.order.id}/processing-row-detail/', {'processing_row_id': pr.id})
        self.assertEqual(r.status_code, 200, r.data)
        row = r.data['row']
        self.assertEqual((row['qtyRemaining'], row['rowDisputedUnits'], row['status']), (7, 3, 'disputed'))

    # --- photos (Dash Update #101) -------------------------------------------------------------------------------

    def test_every_reason_but_did_not_come_needs_a_photo(self):
        for reason in sorted(_NEEDS_PHOTOS):
            r = self._dispute(reason=reason, units=1, pct_lost=30, photos=0)
            self.assertEqual(r.status_code, 400, reason)
            self.assertIn('Add a photo of the problem', r.data['detail'])
        self.assertFalse(ManifestRowDispute.objects.exists())
        _, pr = self.rows[0]
        pr.refresh_from_db()
        self.assertEqual(pr.qty_dispositioned, 0)
        self.assertEqual(self._dispute(reason='did_not_come', units=1).status_code, 201)     # no photo needed

    def test_photos_are_kept_with_the_dispute(self):
        r = self._dispute(reason='broken', units=2, photos=2, note='crushed corner')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(len(r.data['dispute']['photos']), 2)
        self.assertEqual(len(r.data['disputes'][0]['photos']), 2)
        photos = list(ManifestRowDisputePhoto.objects.select_related('s3_file', 'thumbnail_file'))
        self.assertEqual([p.position for p in photos], [0, 1])
        for p in photos:
            self.assertTrue(p.s3_file.key.startswith(f'disputes/orders/{self.order.id}/rows/'))
            self.assertTrue(default_storage.exists(p.s3_file.key))
            self.assertTrue(default_storage.exists(p.thumbnail_file.key))
        # The window shows them later too.
        _, pr = self.rows[0]
        got = self.client.get(self._url(), {'processing_row': pr.id}).data
        self.assertEqual(len(got['disputes'][0]['photos']), 2)
        self.assertEqual(got['photos_max'], 6)
        self.assertEqual({x['value']: x['photos'] for x in got['reasons']}['did_not_come'], False)

    def test_did_not_come_keeps_no_photos(self):
        r = self._dispute(reason='did_not_come', units=1, photos=1)
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data['dispute']['photos'], S3File.objects.count()), ([], 0))

    def test_a_bad_photo_stops_the_dispute_and_leaves_nothing(self):
        _, pr = self.rows[0]
        bad = SimpleUploadedFile('note.jpg', b'not a picture', content_type='image/jpeg')
        r = self.client.post(self._url(), {'processing_row_id': pr.id, 'reason': 'broken', 'units': 1, 'photos': [bad]},
                             format='multipart')
        self.assertEqual(r.status_code, 400)
        self.assertIn('could not be read as a picture', r.data['detail'])
        self.assertEqual((ManifestRowDispute.objects.count(), S3File.objects.count()), (0, 0))

    def test_too_many_photos(self):
        r = self._dispute(reason='broken', units=1, photos=7)
        self.assertEqual(r.status_code, 400)
        self.assertIn('Up to 6 photos', r.data['detail'])

    def test_a_refused_dispute_leaves_no_photo_files(self):
        r = self._dispute(reason='broken', units=11, photos=1)          # only 10 left: refused after the photos are read
        self.assertEqual(r.status_code, 400)
        self.assertEqual((ManifestRowDisputePhoto.objects.count(), S3File.objects.count()), (0, 0))

    def test_photos_go_to_the_b_stock_list_beside_their_line(self):
        self._dispute(reason='broken', units=2, photos=2)
        self._dispute(reason='missing_parts', units=1, pct_lost=40, photos=1)
        self._dispute(reason='did_not_come', units=3)
        by_issue = {ln['issue_key']: ln for ln in affected_lines(self.order) if ln['row_number'] == 1}
        self.assertEqual(len(by_issue['broken']['photo_ids']), 2)
        self.assertEqual(len(by_issue['disputed']['photo_ids']), 1)
        self.assertEqual(by_issue['missing']['photo_ids'], [])

        dispute = create_dispute(self.user, self.order)
        anon = APIClient()
        page = anon.get(f'/dispute/{dispute.token}/')
        self.assertEqual(page.status_code, 200)
        html = page.content.decode()
        self.assertIn('Line 1 - Damaged - photo 2', html)
        self.assertIn('Line 1 - Damaged - photo 1', html)
        first = by_issue['broken']['photo_ids'][0]
        self.assertIn(f'/dispute/{dispute.token}/line-photo/{first}/', html)
        self.assertEqual(anon.get(f'/dispute/{dispute.token}/line-photo/{first}/').status_code, 302)
        zf = zipfile.ZipFile(io.BytesIO(b''.join(anon.get(f'/dispute/{dispute.token}/dispute.zip').streaming_content)))
        shots = [n for n in zf.namelist() if n.startswith('Damaged item photos/')]
        self.assertEqual(len(shots), 3)
        self.assertTrue(any(n.endswith(' photo 3.jpg') for n in shots), shots)

    def test_undone_and_other_trucks_photos_stay_off_the_list(self):
        r = self._dispute(reason='broken', units=1)
        photo_id = r.data['dispute']['photos'][0]['id']
        dispute = create_dispute(self.user, self.order)
        self.client.post(self._url(f'{r.data["dispute"]["id"]}/undo/'), {}, format='json')
        self.assertFalse(any(ln.get('photo_ids') for ln in affected_lines(self.order)))
        self.assertEqual(APIClient().get(f'/dispute/{dispute.token}/line-photo/{photo_id}/').status_code, 404)

    # --- one dispute record (Dash Update #102) -------------------------------------------------------------------

    def _items(self, idx=0):
        mr, _ = self.rows[idx]
        return list(Item.objects.filter(manifest_row=mr).order_by('id'))

    def _numbers(self):
        from apps.inventory.management.commands.fold_item_disputes import fingerprint

        return fingerprint(self.order)

    def test_a_checked_in_item_is_disputed_once_and_not_counted_again_as_received(self):
        self._check_in(0, 10)
        it = self._items()[0]
        r = self._dispute(reason='broken', units=5, item_id=it.pk)            # units are always 1 for an item
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data['dispute']['units'], r.data['dispute']['item_id']), (1, it.pk))
        u = self._line()['units']
        self.assertEqual((u['received'], u['missing'], u['over'], u['broken']), (Decimal('10'), 0, 0, Decimal('1')))
        _, pr = self.rows[0]
        pr.refresh_from_db()
        self.assertEqual((pr.qty_dispositioned, pr.queue_status), (10, 'disputed'))   # the item already counted
        # Prior check-ins shows the red dispute sign for it (row_disputed on the item, in items and check-ins).
        detail = self.client.get(f'/api/inventory/orders/{self.order.id}/processing-row-detail/',
                                 {'processing_row_id': pr.id}).data['row']
        flags = {i['id']: i['row_disputed'] for i in detail['items']}
        self.assertEqual((flags[it.pk], sum(flags.values())), (True, 1))
        batch_flags = [i['row_disputed'] for b in detail['itemCheckIns'] for i in b['items'] if i['id'] == it.pk]
        self.assertEqual(batch_flags, [True])
        self.assertIn('already disputed', self._dispute(reason='other', units=1, pct_lost=10, item_id=it.pk).data['detail'])
        self.assertIn('it came', self._dispute(reason='did_not_come', units=1, item_id=self._items()[1].pk).data['detail'])
        # Undo takes it off the numbers, and the item's own (blank) marks do not come back.
        self.client.post(self._url(f'{r.data["dispute"]["id"]}/undo/'), {}, format='json')
        self.assertEqual(self._line()['units']['broken'], 0)

    def test_an_item_on_another_row_is_refused(self):
        self._check_in(1, 1)
        other = self._items(1)[0]
        self.assertIn('not on row 1', self._dispute(idx=0, reason='broken', units=1, item_id=other.pk).data['detail'])

    def _mark(self, item, **fields):
        Item.objects.filter(pk=item.pk).update(**fields)

    def test_fold_turns_item_marks_into_row_disputes_with_the_same_numbers(self):
        from django.core.management import call_command

        from apps.inventory.models import Dispute

        self._check_in(0, 6)
        self._check_in(1, 5)
        a, b, c = self._items()[:3]
        self._mark(a, status='lost', dispute_type='undelivered')
        self._mark(b, status='scrapped', dispute_type='broken', dispute_pct_loss=100)
        self._mark(c, dispute_type='missing_pieces', dispute_pct_loss=30, dispute_description='no lid')
        salvage = self._items(1)[0]
        self._mark(salvage, condition='salvage')
        Dispute.objects.create(purchase_order=self.order, kind='processing', title='Processing dispute (broken) - 1 items',
                               subject_item=b)
        before = self._numbers()
        out = io.StringIO()
        call_command('fold_item_disputes', stdout=out)                       # dry run: nothing kept
        self.assertIn('numbers match (undone: dry run)', out.getvalue())
        self.assertIn('salvage items no longer counted Damaged 1', out.getvalue())
        self.assertIn('salvage_trucks 1', out.getvalue())
        self.assertFalse(ManifestRowDispute.objects.exists())
        self.assertEqual(Dispute.objects.get().status, 'open')

        call_command('fold_item_disputes', '--apply', stdout=io.StringIO())
        self.assertEqual(self._numbers(), before)
        got = {d.item_id: (d.reason, d.units, d.pct_lost) for d in ManifestRowDispute.objects.all()}
        self.assertEqual(got, {a.pk: ('did_not_come', 1, 100), b.pk: ('broken', 1, 100), c.pk: ('missing_parts', 1, 30)})
        self.assertIn('no lid', ManifestRowDispute.objects.get(item=c).note)
        old = Dispute.objects.get()
        self.assertEqual(old.status, 'resolved')
        self.assertIn('Dash Update #102', old.description)
        self.order.refresh_from_db()
        self.assertEqual(self.order.processing_dispute_status, 'resolved')
        # Run again: nothing more to fold, numbers still the same.
        call_command('fold_item_disputes', '--apply', stdout=io.StringIO())
        self.assertEqual(ManifestRowDispute.objects.count(), 3)
        self.assertEqual(self._numbers(), before)
        # The folded disputes show in the row's Dispute window, by item, with Undo.
        _, pr = self.rows[0]
        window = self.client.get(self._url(), {'processing_row': pr.id}).data
        self.assertEqual({d['item_id'] for d in window['disputes']}, {a.pk, b.pk, c.pk})

    def test_only_staff(self):
        outsider = APIClient()
        outsider.force_authenticate(user=get_user_model().objects.create_user(email='x@example.com', first_name='X', last_name='Y', password='pw'))
        _, pr = self.rows[0]
        self.assertEqual(outsider.post(self._url(), {'processing_row_id': pr.id, 'reason': 'broken', 'units': 1},
                                       format='json').status_code, 403)
