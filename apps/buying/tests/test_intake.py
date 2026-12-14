"""Dash #321: Grok intake. Grok Bot's B-Stock files are stored, checked and held; a PO only on a click."""
from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import AccessSet, User
from apps.accounts.services import access
from apps.buying.models import IntakeOrder, IntakeUpload
from apps.buying.services import intake
from apps.inventory.models import PurchaseOrder, Vendor

IN_MEMORY = {
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
TOKEN = 'test-grok-token'
# Grok's first export (2026-12-14), trimmed, with made-up order numbers and ids.
EXPORT = Path(__file__).parent / 'fixtures' / 'grok_export'
OWA_TITLE = (
    '3 Pallets of Small Kitchen Appliances, Cookware, Massage/Relaxation & More (OWA-7219704), '
    'Used - Fair, 151 Units, Ext. Retail $9,827, Owatonna, MN'
)
MANIFEST = (
    'Lot ID,Item Description,Qty,Unit Retail,Ext. Retail,Item #,UPC,Brand,Category\r\n'
    'OWA-7219704,DASH POPCORN MAKER,2,29.99,59.98,273351,810137398651,Dash,Small Appliances\r\n'
    'OWA-7219704,"LODGE SKILLET, 12 IN",1,"1,039.90","1,039.90",273352,810137398652,Lodge,Cookware\r\n'
).encode('utf-8')


def _today(days: int = 0) -> str:
    return (timezone.localdate() - timedelta(days=days)).isoformat()


def _order(number='C5TC0-OE0-KPFE', **over) -> dict:
    row = {
        'order_number': number,
        'listing_id': '6b16e472aa',
        'seller': 'Costco',
        'title': OWA_TITLE,
        'units': 151,
        'bid': 1000,
        'fee': '30.00',
        'shipping': '$523.44',
        'total': '1,553.44',
        'ordered_date': _today(3),
        'paid': True,
        'payment_date': _today(2),
        'shipment_status': 'Awaiting pickup',
    }
    row.update(over)
    return row


def _owner() -> User:
    user = User.objects.create_user('owner@x.test', 'Own', 'Er', password='x', is_superuser=True)
    user.groups.add(Group.objects.get_or_create(name='Admin')[0])
    return user


def _staff() -> User:
    user = User.objects.create_user('emp@x.test', 'Em', 'Ployee', password='x')
    user.groups.add(Group.objects.get_or_create(name='Employee')[0])
    return user


@override_settings(GROK_INTAKE_TOKEN=TOKEN, GROK_INTAKE_USER='grokbot', STORAGES=IN_MEMORY)
class IntakeBase(APITestCase):
    def setUp(self):
        cache.clear()
        call_command('make_grok_user', verbosity=0)
        self.grok_user = User.objects.get(username='grokbot')
        self.cst = Vendor.objects.update_or_create(code='CST', defaults={'name': 'Costco', 'vendor_type': 'liquidation'})[0]
        self.grok = APIClient()
        self.grok.credentials(HTTP_X_GROK_TOKEN=TOKEN)
        self.owner = _owner()
        self.boss = APIClient()
        self.boss.force_authenticate(self.owner)

    def send_orders(self, orders, client=None):
        body = json.dumps({'orders': orders})
        return (client or self.grok).post('/api/buying/intake/orders/', data=body, content_type='application/json')

    def send_manifest(self, number='C5TC0-OE0-KPFE', raw=MANIFEST, client=None):
        return (client or self.grok).post(
            f'/api/buying/intake/orders/{number}/manifest/', data=raw, content_type='text/csv',
        )


class GrokUserTests(IntakeBase):
    def test_login_is_buying_only_with_no_password_and_no_employee_record(self):
        user = self.grok_user
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.email, 'grokbot@dash.invalid')  # token only: no mail can reach it
        self.assertEqual(user.role, 'Employee')
        self.assertFalse(hasattr(user, 'employee') and user.employee is not None and user.employee.pk)
        steps = access.resolve(user).steps
        self.assertEqual(steps['buying'], 2)
        self.assertEqual({a: s for a, s in steps.items() if a != 'buying' and s}, {})

    def test_second_run_changes_nothing(self):
        before = AccessSet.objects.get(key=f'person:{self.grok_user.pk}').areas
        call_command('make_grok_user', email='other@x.test', verbosity=0)
        self.assertEqual(User.objects.filter(username='grokbot').count(), 1)
        self.assertEqual(User.objects.get(username='grokbot').email, 'grokbot@dash.invalid')
        self.assertEqual(AccessSet.objects.get(key=f'person:{self.grok_user.pk}').areas, before)


class TokenTests(IntakeBase):
    def test_no_token_and_no_sign_in_is_refused(self):
        self.assertEqual(APIClient().get('/api/buying/intake/have/').status_code, 401)

    def test_wrong_token_is_refused(self):
        bad = APIClient()
        bad.credentials(HTTP_X_GROK_TOKEN='nope')
        self.assertEqual(bad.get('/api/buying/intake/have/').status_code, 401)
        self.assertEqual(bad.post('/api/buying/intake/orders/', data='{}', content_type='application/json').status_code, 401)
        self.assertEqual(IntakeUpload.objects.count(), 0)

    def test_wrong_token_no_token_and_no_grok_login_all_answer_the_same(self):
        none = APIClient().get('/api/buying/intake/have/')
        bad = APIClient()
        bad.credentials(HTTP_X_GROK_TOKEN='nope')
        wrong = bad.get('/api/buying/intake/have/')
        self.grok_user.is_active = False
        self.grok_user.save(update_fields=['is_active'])
        no_login = self.grok.get('/api/buying/intake/have/')
        for r in (wrong, no_login):
            self.assertEqual((r.status_code, r.data), (none.status_code, none.data))
        self.assertEqual(none.status_code, 401)
        self.assertNotIn('token', str(none.data).lower())

    def test_token_in_the_address_or_the_body_opens_nothing(self):
        c = APIClient()
        self.assertEqual(c.get(f'/api/buying/intake/have/?token={TOKEN}&X-Grok-Token={TOKEN}').status_code, 401)
        body = json.dumps({'token': TOKEN, 'X-Grok-Token': TOKEN, 'orders': [_order()]})
        self.assertEqual(c.post('/api/buying/intake/orders/', data=body, content_type='application/json').status_code, 401)
        self.assertEqual(IntakeUpload.objects.count(), 0)

    @override_settings(GROK_INTAKE_TOKEN='')
    def test_blank_server_token_turns_token_intake_off(self):
        blank = APIClient()
        blank.credentials(HTTP_X_GROK_TOKEN='')
        self.assertEqual(blank.get('/api/buying/intake/have/').status_code, 401)
        self.assertEqual(self.grok.get('/api/buying/intake/have/').status_code, 401)

    def test_many_wrong_tokens_pause_that_address(self):
        bad = APIClient()
        bad.credentials(HTTP_X_GROK_TOKEN='nope')
        for _ in range(20):
            self.assertEqual(bad.get('/api/buying/intake/have/').status_code, 401)
        self.assertEqual(bad.get('/api/buying/intake/have/').status_code, 429)

    def test_token_runs_as_grok_and_never_as_an_owner_login(self):
        r = self.send_orders([_order()])
        self.assertEqual(r.status_code, 200, r.data)
        up = IntakeUpload.objects.get()
        self.assertEqual(up.sent_by_id, self.grok_user.pk)
        self.assertEqual(up.via, 'token')
        self.grok_user.is_superuser = True
        self.grok_user.save(update_fields=['is_superuser'])
        self.assertEqual(self.grok.get('/api/buying/intake/have/').status_code, 401)

    def test_token_opens_only_the_three_grok_endpoints(self):
        self.assertEqual(self.send_orders([_order()]).status_code, 200)
        self.assertEqual(self.send_manifest().status_code, 200)
        self.assertEqual(self.grok.get('/api/buying/intake/have/').status_code, 200)
        # The page's reads (PO ids, changes, the files list) are for people signed in.
        page = self.grok.get('/api/buying/intake/orders/')
        self.assertIn(page.status_code, (401, 403))
        self.assertNotIn('new', page.data)
        self.assertNotIn('po_id', json.dumps(page.data))
        files = self.grok.get('/api/buying/intake/uploads/')
        self.assertIn(files.status_code, (401, 403))
        self.assertNotIn('uploads', files.data)

    def test_staff_signed_in_still_read_the_page_and_the_files(self):
        self.send_orders([_order()])
        emp = APIClient()
        emp.force_authenticate(_staff())
        self.assertEqual(emp.get('/api/buying/intake/orders/').status_code, 200)
        self.assertEqual(emp.get('/api/buying/intake/uploads/').status_code, 200)
        self.assertEqual(self.boss.get('/api/buying/intake/orders/').status_code, 200)

    def test_token_cannot_make_or_change_a_po(self):
        self.send_orders([_order()])
        self.assertIn(self.grok.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/create-po/').status_code, (401, 403))
        self.assertIn(self.grok.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/apply/').status_code, (401, 403))
        self.assertEqual(PurchaseOrder.objects.count(), 0)

    def test_plain_staff_cannot_send_files_or_click_but_sees_the_page(self):
        emp = APIClient()
        emp.force_authenticate(_staff())
        self.assertEqual(self.send_orders([_order()], client=emp).status_code, 403)
        self.assertEqual(emp.get('/api/buying/intake/have/').status_code, 403)
        self.send_orders([_order()])
        self.assertEqual(emp.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/create-po/').status_code, 403)
        page = emp.get('/api/buying/intake/orders/')
        self.assertEqual(page.status_code, 200)
        self.assertFalse(page.data['can_write'])
        self.assertEqual(len(page.data['new']), 1)
        self.assertEqual(emp.get('/api/buying/intake/uploads/').status_code, 200)

    def test_grok_login_without_the_token_cannot_send_or_click(self):
        # The login cannot sign in (no password, no mail). Even if it could, only the token sends files.
        signed = APIClient()
        signed.force_authenticate(self.grok_user)
        self.assertEqual(self.send_orders([_order()], client=signed).status_code, 403)
        self.assertEqual(signed.get('/api/buying/intake/have/').status_code, 403)
        self.send_orders([_order()])
        self.assertEqual(signed.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/create-po/').status_code, 403)


class OrdersFileTests(IntakeBase):
    def test_file_is_stored_and_logged_and_no_po_is_made(self):
        r = self.send_orders([_order(), _order('C5TC0-OEN-0QGE', total='1036.22', bid=500, fee=15, shipping=521.22)])
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['status'], 'loaded')
        self.assertEqual(r.data['counts'], {'records': 2, 'new': 2, 'changed': 0, 'same': 0, 'rejected': 0})
        self.assertEqual(r.data['manifests_wanted'], ['C5TC0-OE0-KPFE', 'C5TC0-OEN-0QGE'])
        up = IntakeUpload.objects.get()
        self.assertEqual((up.kind, up.status, up.size > 0, len(up.sha256)), ('orders', 'loaded', True, 64))
        self.assertIn('C5TC0-OE0-KPFE', up.raw)
        o = IntakeOrder.objects.get(order_number='C5TC0-OE0-KPFE')
        self.assertEqual((o.bid, o.fee, o.shipping, o.total), (Decimal('1000.00'), Decimal('30.00'), Decimal('523.44'), Decimal('1553.44')))
        self.assertEqual((o.units, o.paid, o.shipment_status), (151, True, 'Awaiting pickup'))
        self.assertEqual(PurchaseOrder.objects.count(), 0)

    def test_same_file_twice_changes_nothing(self):
        orders = [_order()]
        self.send_orders(orders)
        before = IntakeOrder.objects.get()
        stamp = (before.changed_at, before.last_upload_id)
        r = self.send_orders(orders)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['status'], 'duplicate')
        after = IntakeOrder.objects.get()
        self.assertEqual((after.changed_at, after.last_upload_id), stamp)
        dup = IntakeUpload.objects.order_by('-pk').first()
        self.assertEqual((dup.status, dup.raw, dup.duplicate_of_id), ('duplicate', '', before.first_upload_id))

    def test_same_orders_in_a_new_file_count_as_same_and_a_changed_fact_as_changed(self):
        self.send_orders([_order()])
        r = self.send_orders([_order(), _order('C5TC0-OEN-0QGE')])
        self.assertEqual(r.data['counts'], {'records': 2, 'new': 1, 'changed': 0, 'same': 1, 'rejected': 0})
        r = self.send_orders([_order(shipment_status='In transit', carrier='XPO', delivery_date=_today(-2))])
        self.assertEqual(r.data['counts']['changed'], 1)
        o = IntakeOrder.objects.get(order_number='C5TC0-OE0-KPFE')
        self.assertEqual((o.shipment_status, o.carrier), ('In transit', 'XPO'))
        self.assertEqual(IntakeOrder.objects.count(), 2)

    def test_a_field_left_out_keeps_what_dash_holds(self):
        self.send_orders([_order()])
        self.send_orders([{'order_number': 'c5tc0-oe0-kpfe', 'carrier': 'XPO'}])
        o = IntakeOrder.objects.get()
        self.assertEqual((o.total, o.title, o.carrier), (Decimal('1553.44'), OWA_TITLE, 'XPO'))

    def test_bad_records_are_refused_with_the_reason_and_good_ones_load(self):
        r = self.send_orders([
            _order(),
            _order('not an order number'),
            _order('C5TC0-AAA-0001', bid='lots'),
            _order('C5TC0-AAA-0002', total=-5),
            _order('C5TC0-AAA-0003', ordered_date='yesterday'),
            _order('C5TC0-AAA-0004', listing_id='<script>alert(1)</script>'),
            _order('C5TC0-AAA-0005', units=1.5),
            _order('C5TC0-AAA-0006', paid='maybe'),
            _order('C5TC0-AAA-0007', seller='x' * 121),
            'just text',
        ])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['status'], 'partly')
        self.assertEqual(r.data['counts']['new'], 1)
        self.assertEqual(r.data['counts']['rejected'], 9)
        reasons = {e['record']: e['reason'] for e in r.data['errors']}
        self.assertIn('not a B-Stock order number', reasons['not an order number'])
        self.assertEqual(reasons['C5TC0-AAA-0001'], 'bid: a dollar amount expected.')
        self.assertEqual(reasons['C5TC0-AAA-0002'], 'total: out of range.')
        self.assertEqual(reasons['C5TC0-AAA-0003'], 'ordered_date: a date expected (YYYY-MM-DD).')
        self.assertEqual(reasons['C5TC0-AAA-0004'], 'listing_id: letters, digits, - and _ only.')
        self.assertEqual(reasons['C5TC0-AAA-0005'], 'units: a whole number expected.')
        self.assertEqual(reasons['C5TC0-AAA-0006'], 'paid: true or false expected.')
        self.assertEqual(reasons['C5TC0-AAA-0007'], 'seller: longer than 120 characters.')
        self.assertEqual(reasons['#10'], 'An order must be an object.')
        self.assertEqual(IntakeOrder.objects.count(), 1)

    def test_what_does_not_parse_is_refused_and_still_logged(self):
        cases = [
            ('{not json', 'The file is not valid JSON.', 400),
            ('{"orders": "x"}', 'Send {"orders": [...]}: a list of orders.', 400),
            ('', 'The file is empty.', 400),
        ]
        for body, reason, code in cases:
            r = self.grok.post('/api/buying/intake/orders/', data=body, content_type='application/json')
            self.assertEqual((r.status_code, r.data['detail']), (code, reason))
        r = self.grok.post('/api/buying/intake/orders/', data=b'\xff\xfe\x00bad', content_type='application/json')
        self.assertEqual(r.data['detail'], 'The file is not UTF-8 text.')
        logged = list(IntakeUpload.objects.order_by('pk').values_list('status', flat=True))
        self.assertEqual(logged, ['rejected'] * 4)
        self.assertEqual(IntakeUpload.objects.order_by('pk').first().errors[0]['reason'], 'The file is not valid JSON.')
        self.assertEqual(IntakeOrder.objects.count(), 0)

    def test_size_and_count_limits(self):
        with patch.object(intake, 'MAX_JSON_BYTES', 200):
            r = self.send_orders([_order(), _order('C5TC0-OEN-0QGE')])
        self.assertEqual((r.status_code, r.data['code']), (413, 'too_big'))
        up = IntakeUpload.objects.get()
        self.assertEqual((up.status, up.raw), ('rejected', ''))
        with patch.object(intake, 'MAX_ORDERS_PER_FILE', 1):
            r = self.send_orders([_order(), _order('C5TC0-OEN-0QGE')])
        self.assertEqual((r.status_code, r.data['code']), (400, 'too_many'))
        self.assertEqual(IntakeOrder.objects.count(), 0)

    def test_one_order_listed_twice_keeps_the_largest_total(self):
        r = self.send_orders([_order(total='489.20'), _order(total='1553.44'), _order(total='108.24')])
        self.assertEqual(r.data['counts']['new'], 1)
        self.assertEqual(IntakeOrder.objects.get().total, Decimal('1553.44'))

    def test_other_names_for_a_field_and_page_style_dates_are_read(self):
        r = self.send_orders([{
            'Order #': 'c5tc0-oe0-kpfe', 'Winning Bid': '$1,000.00', "Buyer's Premium": '30', 'Freight': '523.44',
            'Order Total': '1,553.44', 'Order Date': 'Dec 8, 2026', 'paymentStatus': 'PAID', 'ETA': '12/18/2026',
            'something_else': {'ignored': True},
        }])
        self.assertEqual(r.data['counts']['new'], 1, r.data)
        o = IntakeOrder.objects.get()
        self.assertEqual(o.order_number, 'C5TC0-OE0-KPFE')
        self.assertEqual((o.bid, o.fee, o.shipping, o.total), (Decimal('1000.00'), Decimal('30.00'), Decimal('523.44'), Decimal('1553.44')))
        self.assertEqual((o.ordered_date.isoformat(), o.delivery_date.isoformat(), o.paid), ('2026-12-08', '2026-12-18', True))

    def test_owner_signed_in_can_send_a_file_too(self):
        r = self.send_orders([_order()], client=self.boss)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(IntakeUpload.objects.get().via, 'sign_in')


class ManifestFileTests(IntakeBase):
    def test_manifest_is_held_unchanged_for_its_order(self):
        self.send_orders([_order()])
        r = self.send_manifest()
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['status'], r.data['counts']['lines']), ('loaded', 2))
        o = IntakeOrder.objects.get()
        self.assertEqual(o.manifest_rows, 2)
        self.assertEqual(o.manifest_upload.raw.encode('utf-8'), MANIFEST)
        self.assertEqual(o.manifest_upload.subject, 'C5TC0-OE0-KPFE')
        self.assertEqual(self.grok.get('/api/buying/intake/have/').data['manifests_wanted'], [])

    def test_multipart_file_works_and_keeps_its_name(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.send_orders([_order()])
        r = self.grok.post(
            '/api/buying/intake/orders/C5TC0-OE0-KPFE/manifest/',
            data={'file': SimpleUploadedFile('OWA-7219704.csv', MANIFEST, content_type='text/csv')}, format='multipart',
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(IntakeUpload.objects.filter(kind='order_manifest').get().filename, 'OWA-7219704.csv')

    def test_same_manifest_twice_changes_nothing(self):
        self.send_orders([_order()])
        self.send_manifest()
        held = IntakeOrder.objects.get().manifest_upload_id
        r = self.send_manifest()
        self.assertEqual(r.data['status'], 'duplicate')
        self.assertEqual(IntakeOrder.objects.get().manifest_upload_id, held)

    def test_unknown_order_and_bad_files_are_refused_with_the_reason(self):
        r = self.send_manifest('C5TC0-ZZZ-9999')
        self.assertEqual((r.status_code, r.data['code']), (404, 'unknown_order'))
        self.send_orders([_order()])
        for raw, reason in (
            (b'<!DOCTYPE html><html><body>Sign in</body></html>', "That is a web page, not B-Stock's Download CSV."),
            (b'Lot ID,Item Description,Qty\r\n', 'The manifest has no lines.'),
            (b'justoneword\r\nx\r\n', 'The file has no header row of columns.'),
        ):
            r = self.send_manifest(raw=raw)
            self.assertEqual((r.status_code, r.data['detail']), (400, reason))
        self.assertIsNone(IntakeOrder.objects.get().manifest_upload_id)
        r = self.grok.post('/api/buying/intake/orders/drop%20table/manifest/', data=MANIFEST, content_type='text/csv')
        self.assertEqual((r.status_code, r.data['code']), (400, 'bad_order'))

    def test_a_po_that_has_a_manifest_is_never_replaced(self):
        po = PurchaseOrder.objects.create(
            vendor=self.cst, order_number='C5TC0-OE0-KPFE', ordered_date=timezone.localdate(), manifest_row_count=40,
        )
        r = self.send_manifest()
        self.assertEqual((r.status_code, r.data['status']), (200, 'skipped'))
        po.refresh_from_db()
        self.assertEqual(po.manifest_row_count, 40)
        self.assertEqual(IntakeOrder.objects.count(), 0)

    def test_manifest_for_a_po_without_one_is_held_until_a_click(self):
        po = PurchaseOrder.objects.create(vendor=self.cst, order_number='c5tc0-oe0-kpfe', ordered_date=timezone.localdate())
        r = self.send_manifest()
        self.assertEqual(r.data['status'], 'loaded')
        po.refresh_from_db()
        self.assertIsNone(po.manifest_id)
        self.assertEqual(IntakeOrder.objects.get().purchase_order_id, po.pk)

    def test_manifest_totals_read_the_files_own_columns(self):
        header, rows = intake.parse_manifest(MANIFEST.decode())
        self.assertEqual(intake.manifest_totals(header, rows), (3, Decimal('1099.88')))
        self.assertEqual(intake.manifest_totals(['SKU', 'Name'], [['1', 'x']]), (None, None))


class HaveTests(IntakeBase):
    def test_have_lists_bstock_pos_with_manifest_yes_or_no_and_what_is_wanted(self):
        PurchaseOrder.objects.create(
            vendor=self.cst, order_number='C5TC0-OAA-AGGH', status='delivered', ordered_date=timezone.localdate(),
            purchase_cost=Decimal('1055'), shipping_cost=Decimal('919'), fees=Decimal('31.65'), manifest_row_count=120,
        )
        PurchaseOrder.objects.create(vendor=self.cst, order_number='c5tc0-o58-c408', ordered_date=timezone.localdate())
        PurchaseOrder.objects.create(vendor=self.cst, order_number='Truck 12 hand typed', ordered_date=timezone.localdate())
        self.send_orders([_order(), _order('C5TC0-XXX-CANC', cancelled=True)])
        data = self.grok.get('/api/buying/intake/have/').data
        by = {o['order_number']: o for o in data['orders_in_dash']}
        self.assertEqual(set(by), {'C5TC0-OAA-AGGH', 'C5TC0-O58-C408'})
        self.assertTrue(by['C5TC0-OAA-AGGH']['manifest'])
        self.assertEqual(by['C5TC0-OAA-AGGH']['total'], '2005.65')
        self.assertFalse(by['C5TC0-O58-C408']['manifest'])
        self.assertEqual({o['order_number'] for o in data['orders_sent_not_in_dash']}, {'C5TC0-OE0-KPFE', 'C5TC0-XXX-CANC'})
        self.assertEqual(sorted(data['manifests_wanted']), ['C5TC0-O58-C408', 'C5TC0-OE0-KPFE'])
    def test_stored_manifest_lines_count_as_a_manifest_and_a_split_po_is_not_a_bstock_number(self):
        from apps.inventory.models import ManifestRow

        old = PurchaseOrder.objects.create(vendor=self.cst, order_number='C5TC0-O58-C408', ordered_date=timezone.localdate())
        ManifestRow.objects.create(purchase_order=old, row_number=1, title='A line from an old import')
        PurchaseOrder.objects.create(vendor=self.cst, order_number='C5TC0-O58-C408-PT', ordered_date=timezone.localdate())
        data = self.grok.get('/api/buying/intake/have/').data
        self.assertEqual([(o['order_number'], o['manifest']) for o in data['orders_in_dash']], [('C5TC0-O58-C408', True)])
        self.assertEqual(data['manifests_wanted'], [])

        self.assertEqual(data['lots_wanted'], [])


class PageAndClickTests(IntakeBase):
    def test_preview_follows_the_269_rules_and_older_orders_sit_apart(self):
        PurchaseOrder.objects.create(vendor=self.cst, order_number='c5tc0-oaa-aggh', ordered_date=timezone.localdate())
        self.send_orders([
            _order(),
            _order('C5TC0-OAA-AGGH'),
            _order('C5TC0-XXX-CANC', cancelled=True),
            _order('C5TC0-OLD-0001', ordered_date=_today(61)),
            _order('C5TC0-NEW-0060', ordered_date=_today(60)),
        ])
        data = self.boss.get('/api/buying/intake/orders/').data
        self.assertTrue(data['can_write'])
        self.assertEqual({o['order_number'] for o in data['new']}, {'C5TC0-OE0-KPFE', 'C5TC0-NEW-0060'})
        self.assertEqual([o['order_number'] for o in data['older']], ['C5TC0-OLD-0001'])
        self.assertEqual(data['counts']['on_bstock'], 4)
        self.assertEqual(data['counts']['in_dash'], 1)
        self.assertEqual(data['counts']['not_in_dash'], 3)
        self.assertEqual(data['counts']['cancelled'], 1)

    def test_click_makes_the_po_with_the_held_manifest(self):
        self.send_orders([_order(fee='15.00')])  # 1000 + 15 + 523.44 != 1553.44: the rest is a fee (#269)
        self.send_manifest()
        r = self.boss.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/create-po/')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['skipped'], r.data['manifest_note']), (False, ''))
        po = PurchaseOrder.objects.get()
        self.assertEqual((po.order_number, po.vendor.code, po.status), ('C5TC0-OE0-KPFE', 'CST', 'paid'))  # B-Stock says paid
        self.assertEqual((po.purchase_cost, po.fees, po.shipping_cost, po.total_cost),
                         (Decimal('1000.00'), Decimal('30.00'), Decimal('523.44'), Decimal('1553.44')))
        self.assertEqual((po.condition, po.pallet_count, po.created_by_id), ('fair', 3, self.owner.pk))
        self.assertEqual((po.manifest_row_count, po.item_count, po.retail_value), (2, 3, Decimal('1099.88')))
        self.assertIsNotNone(po.manifest_id)
        self.assertEqual(po.manifest.size, len(MANIFEST))
        self.assertEqual(IntakeOrder.objects.get().purchase_order_id, po.pk)
        again = self.boss.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/create-po/')
        self.assertTrue(again.data['skipped'])
        self.assertEqual(PurchaseOrder.objects.count(), 1)
        page = self.boss.get('/api/buying/intake/orders/').data
        self.assertEqual((page['new'], page['counts']['in_dash']), ([], 1))

    def test_click_without_a_manifest_makes_the_po_and_says_so(self):
        self.send_orders([_order()])
        r = self.boss.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/create-po/')
        self.assertEqual(r.status_code, 200)
        self.assertIn('No manifest yet', r.data['manifest_note'])
        self.assertEqual(PurchaseOrder.objects.get().item_count, 151)

    def test_click_refuses_cancelled_no_bid_and_unknown_seller(self):
        self.send_orders([
            _order('C5TC0-XXX-CANC', cancelled=True),
            {'order_number': 'C5TC0-AAA-0001', 'carrier': 'XPO'},
            _order('ZZZZZ-AAA-0001', seller='Nobody We Know'),
        ])
        for number, code in (('C5TC0-XXX-CANC', 'cancelled'), ('C5TC0-AAA-0001', 'bad_order'), ('ZZZZZ-AAA-0001', 'no_vendor')):
            r = self.boss.post(f'/api/buying/intake/orders/{number}/create-po/')
            self.assertEqual((r.status_code, r.data['code']), (400, code))
        self.assertEqual(self.boss.post('/api/buying/intake/orders/C5TC0-NOT-SENT/create-po/').status_code, 404)
        self.assertEqual(PurchaseOrder.objects.count(), 0)
        self.assertEqual(Vendor.objects.filter(name__iexact='Nobody We Know').count(), 0)

    def test_update_shows_changes_first_and_applies_them_only_on_the_click(self):
        po = PurchaseOrder.objects.create(
            vendor=self.cst, order_number='C5TC0-OE0-KPFE', status='ordered', ordered_date=timezone.localdate(),
            purchase_cost=Decimal('1000'), fees=Decimal('30'), shipping_cost=Decimal('500'), total_cost=Decimal('1530'),
        )
        self.send_orders([_order(shipment_status='In transit', carrier='XPO', shipped_date=_today(1), delivery_date=_today(-3))])
        self.send_manifest()
        po.refresh_from_db()
        self.assertEqual((po.status, po.shipped_date, po.manifest_id), ('ordered', None, None))
        row = self.boss.get('/api/buying/intake/orders/').data['updates'][0]
        self.assertEqual({c['field']: c['to'] for c in row['changes']}, {
            'paid_date': _today(2), 'shipped_date': _today(1), 'expected_delivery': _today(-3),
            'status': 'shipped', 'manifest': '2 lines',
        })
        self.assertEqual(row['differs'], [
            {'label': 'Shipping', 'bstock': '523.44', 'dash': '500.00'},
            {'label': 'Total', 'bstock': '1553.44', 'dash': '1530.00'},
        ])
        r = self.boss.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/apply/')
        self.assertEqual(r.status_code, 200, r.data)
        po.refresh_from_db()
        self.assertEqual((po.status, po.shipped_date.isoformat(), po.expected_delivery.isoformat()), ('shipped', _today(1), _today(-3)))
        self.assertEqual(po.manifest_row_count, 2)
        # Money is shown, never applied.
        self.assertEqual((po.shipping_cost, po.total_cost), (Decimal('500.00'), Decimal('1530.00')))
        row = self.boss.get('/api/buying/intake/orders/').data['updates'][0]
        self.assertEqual(row['changes'], [])

    def test_a_delivered_po_only_takes_a_missing_manifest(self):
        po = PurchaseOrder.objects.create(
            vendor=self.cst, order_number='C5TC0-OE0-KPFE', status='delivered', ordered_date=timezone.localdate(),
        )
        self.send_orders([_order(shipment_status='Delivered', shipped_date=_today(5), delivery_date=_today(1))])
        self.assertEqual(intake.po_changes(IntakeOrder.objects.get(), po), [])

    def test_not_shipped_words_never_mark_a_po_shipped(self):
        po = PurchaseOrder.objects.create(vendor=self.cst, order_number='C5TC0-OE0-KPFE', status='paid', ordered_date=timezone.localdate())
        for said, shipped in (('Not shipped', False), ('Awaiting pickup', False), ('Pickup scheduled', False),
                              ('Shipped', True), ('In transit', True), ('Delivered', True)):
            self.send_orders([_order(shipment_status=said, payment_date=None, paid=None)])
            fields = {c['field']: c['to'] for c in intake.po_changes(IntakeOrder.objects.get(), po)}
            self.assertEqual(fields.get('status'), 'shipped' if shipped else None, said)

    def test_uploads_list_says_who_when_kind_counts_and_why(self):
        self.send_orders([_order(), _order('bad')])
        self.send_manifest(raw=b'<html></html>')
        rows = self.boss.get('/api/buying/intake/uploads/').data['uploads']
        self.assertEqual([(u['kind'], u['status'], u['sent_by']) for u in rows],
                         [('order_manifest', 'rejected', 'Grok Bot'), ('orders', 'partly', 'Grok Bot')])
        self.assertEqual(rows[0]['subject'], 'C5TC0-OE0-KPFE')
        self.assertEqual(rows[1]['counts']['rejected'], 1)
        self.assertNotIn('raw', rows[0])


class GrokExportTests(IntakeBase):
    """The files exactly as Grok's export writes them: orders.json (a bare list) and B-Stock's CSVs."""

    def setUp(self):
        super().setUp()
        Vendor.objects.update_or_create(code='TRGET', defaults={'name': 'Target', 'vendor_type': 'liquidation'})

    def send_export_orders(self):
        raw = (EXPORT / 'orders.json').read_bytes()
        return self.grok.post('/api/buying/intake/orders/', data=raw, content_type='application/json')

    def test_orders_file_loads_as_sent(self):
        r = self.send_export_orders()
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['counts']['new'], r.data['counts']['rejected']), (2, 0), r.data)
        o = IntakeOrder.objects.get(order_number='TRGET-ZZC-TST3')
        self.assertEqual((o.bid, o.fee, o.shipping, o.total),
                         (Decimal('2850.00'), Decimal('142.50'), Decimal('1079.46'), Decimal('4194.12')))
        self.assertEqual((o.ordered_date, o.payment_date, o.paid), (date(2026, 12, 9), date(2026, 12, 9), True))
        self.assertEqual((o.seller, o.units, o.condition, o.shipment_status), ('Target', 8, 'Used Good', 'BOOKED'))
        self.assertEqual((o.carrier, o.tracking, o.lot_id), ('RXO Logistics', 'TRGET-ZZC-TST3', ''))
        # Payment method, ship-to and the rest are not in the shape: named, never read or kept on the order.
        note = r.data['errors'][-1]['reason']
        for name in ('payment_method', 'ship_to_city', 'ship_to_state', 'amount_paid', 'tax'):
            self.assertIn(name, note)
        for value in ('Anytown', 'convenience', 'ACH'):
            self.assertNotIn(value, json.dumps(r.data))
        self.assertEqual((r.data['status'], r.data['counts']['ignored_fields']), ('loaded', 8))
        self.assertFalse(hasattr(o, 'payment_method'))
        self.assertEqual(o.listing_id, '000000000000000000000003')
        self.assertTrue(o.title.startswith("6 Pallets of Bedding, Children's Décor"))
        costco = IntakeOrder.objects.get(order_number='C5TC0-ZZA-TST1')
        self.assertEqual((costco.lot_id, costco.tracking), ('ATL-0000001', ''))

    def test_manifests_load_as_bstock_wrote_them(self):
        self.send_export_orders()
        for number, name, lines, units, retail in (
            ('C5TC0-ZZA-TST1', 'manifest_costco.csv', 3, 14, '759.86'),
            ('TRGET-ZZC-TST3', 'manifest_target.csv', 2, 8, '672.00'),
        ):
            raw = (EXPORT / name).read_bytes()
            r = self.send_manifest(number, raw)
            self.assertEqual(r.status_code, 200, r.data)
            header, rows = intake.parse_manifest(raw.decode('utf-8-sig'))[:2]
            self.assertEqual(len(rows), lines)
            self.assertEqual(intake.manifest_totals(header, rows), (units, Decimal(retail)))
            self.assertEqual(IntakeOrder.objects.get(order_number=number).manifest_rows, lines)

    def test_a_card_fee_lands_in_the_pos_fees_and_is_not_shown_as_a_difference(self):
        self.send_export_orders()
        self.send_manifest('TRGET-ZZC-TST3', (EXPORT / 'manifest_target.csv').read_bytes())
        rows = self.boss.get('/api/buying/intake/orders/').data
        row = next(o for o in rows['new'] + rows['older'] if o['order_number'] == 'TRGET-ZZC-TST3')
        self.assertEqual((row['fee'], row['total'], row['pallets']), ('264.66', '4194.12', 6))
        r = self.boss.post('/api/buying/intake/orders/TRGET-ZZC-TST3/create-po/')
        self.assertEqual(r.status_code, 200, r.data)
        po = PurchaseOrder.objects.get(order_number='TRGET-ZZC-TST3')
        self.assertEqual((po.purchase_cost, po.fees, po.shipping_cost, po.total_cost),
                         (Decimal('2850.00'), Decimal('264.66'), Decimal('1079.46'), Decimal('4194.12')))
        self.assertEqual((po.vendor.code, po.condition, po.pallet_count), ('TRGET', 'good', 6))
        self.assertEqual((po.manifest_row_count, po.item_count, po.retail_value), (2, 8, Decimal('672.00')))
        self.assertEqual((po.ordered_date, po.paid_date, po.status), (date(2026, 12, 9), date(2026, 12, 9), 'paid'))
        page = self.boss.get('/api/buying/intake/orders/').data
        self.assertEqual([o for o in page['updates'] if o['order_number'] == 'TRGET-ZZC-TST3'], [])


class ConditionTests(TestCase):
    def test_condition_comes_from_the_titles_own_condition_part(self):
        self.assertEqual(intake.condition_from(OWA_TITLE), 'fair')
        self.assertEqual(intake.condition_from('2 Pallets of Sporting Goods & More, New, 80 Units'), 'new')
        self.assertEqual(intake.condition_from('Sporting Goods and New Arrivals'), 'mixed')
        self.assertEqual(intake.condition_from('USED_GOOD'), 'good')
