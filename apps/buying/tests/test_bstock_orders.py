"""Dash #269: Load B-Stock orders. Won B-Stock orders become POs with their manifests."""
from __future__ import annotations

import base64
import csv
import io
import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.core.files.storage import default_storage
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.buying.models import Auction, BStockCall, BStockToken, Marketplace
from apps.buying.services import bstock_calls, bstock_orders
from apps.buying.services.bstock_token_store import save_token
from apps.buying.services.scraper import BStockAuthError, BStockLotRefused, BStockUnavailable, ManifestFetch
from apps.core.models import AppSetting
from apps.inventory.models import PurchaseOrder, Vendor

IN_MEMORY = {
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}

OWA_TITLE = (
    '3 Pallets of Small Kitchen Appliances, Cookware, Massage/Relaxation & More (OWA-7219704), '
    'Used - Fair, 151 Units, Ext. Retail $9,827, Owatonna, MN'
)
VAN_TITLE = (
    '2 Pallets of Oral Care, Air Treatment Appliances, Lighting & More (VAN-7229245), '
    'Used - Good, 195 Units, Ext. Retail $8,901, Van Buren Twp, MI'
)


ACCOUNT = '6392c91004888b2405e91eee'
COSTCO_STOREFRONT = '671006ab361622722de6a918'


def _jwt(minutes: int = 30, **claims) -> str:
    def seg(obj) -> str:
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip('=')

    claims.setdefault('accountId', ACCOUNT)
    exp = int((timezone.now() + timedelta(minutes=minutes)).timestamp())
    return f"{seg({'alg': 'RS256', 'typ': 'JWT'})}.{seg({'exp': exp, **claims})}.sig"


def _owner() -> User:
    user = User.objects.create_user('owner@x.test', 'Own', 'Er', password='x', is_superuser=True)
    user.groups.add(Group.objects.get_or_create(name='Admin')[0])
    return user


def _order(number, title, bid, shipping, total, lot_id, *, label='', retail=None, condition='USED_FAIR',
           fee=None, created='2026-12-08T21:36:08.651Z', storefront=COSTCO_STOREFRONT, canceled=False):
    """One order the way B-Stock's order service sends it (money in cents)."""
    cents = lambda v: int(round(v * 100))  # noqa: E731
    lines = [{'category': 'LISTING', 'name': 'PRICE', 'amount': cents(bid)}]
    if fee is not None:
        lines.append({'category': 'FEE', 'name': 'BUYERS_PREMIUM', 'amount': cents(fee)})
    lines += [
        {'category': 'SHIPPING', 'name': 'COST', 'amount': cents(shipping) - 3424},
        {'category': 'SHIPPING', 'name': 'MARKUP', 'amount': 3424},
        {'category': 'PAYMENT', 'name': 'ORDER', 'amount': cents(total)},
    ]
    return {
        '_id': f'uuid-{number}',
        'formattedPrettyId': number,
        'createdAt': created,
        'status': 'OPEN',
        'storeFrontId': storefront,
        'buyerAccountId': ACCOUNT,
        'isCanceled': canceled,
        'totalAmount': cents(total),
        'payment': {'status': 'PROCESSING', 'updatedAt': '2026-12-08T21:42:04.160Z'},
        'lineItems': lines,
        'listing': {
            'lotId': lot_id,
            'storefrontId': storefront,
            'lot': {
                '_id': lot_id,
                'title': title,
                'sellerLotId': [label] if label else [],
                'retailValue': cents(retail) if retail is not None else None,
                'displayedCondition': condition,
            },
        },
    }


def _api_line(n: int) -> dict:
    return {
        '_id': f'row{n}',
        'quantity': 2,
        'categories': ['MIXED_SMALL_APPLIANCES'],
        'customAttributes': {'subCategory': 'Small Kitchen Appliances'},
        'itemCondition': 'USED_FAIR',
        'uniqueIds': {'itemNumber': [f'27335{n}']},
        'attributes': {
            'description': f'DASH POPCORN MAKER {n}',
            'brandName': 'Dash',
            'unitRetail': 2999,
            'extRetail': 5998,
            'ids': {'upc': [f'81013739865{n}']},
        },
    }


class _Resp:
    def __init__(self, status: int, body=None):
        self.status_code = status
        self._body = body

    def json(self):
        if self._body is None:
            raise ValueError('no body')
        return self._body


ORDERS = {
    'orders': [
        _order('C5TC0-OE0-KPFE', OWA_TITLE, 1000, 523.44, 1553.44, 'lot-owa', label='OWA-7219704', retail=9826.69, fee=30),
        _order('C5TC0-OEN-0QGE', VAN_TITLE, 500, 521.22, 1036.22, 'lot-van', label='VAN-7229245', retail=8900.65,
               condition='USED_GOOD', fee=15),
        _order('C5TC0-OAA-AGGH', 'An older truck', 1055, 919, 2005.65, 'lot-old', fee=31.65),
        _order('C5TC0-XXX-CANC', 'A cancelled one', 100, 50, 153, 'lot-c', fee=3, canceled=True),
    ],
    'total': 4,
    'limit': 50,
    'offset': 0,
}


@override_settings(STORAGES=IN_MEMORY)
class LoadBstockOrdersTests(TestCase):
    def setUp(self):
        self.owner = _owner()
        self.cst = Vendor.objects.update_or_create(code='CST', defaults={'name': 'Costco', 'vendor_type': 'liquidation'})[0]
        PurchaseOrder.objects.create(
            vendor=self.cst, order_number='c5tc0-oaa-aggh', status='delivered',
            ordered_date=timezone.localdate(), total_cost=Decimal('2005.65'),
        )
        AppSetting.objects.update_or_create(key='buying_manifest_pull_max_per_run', defaults={'value': 40})

    def _preview(self, body=ORDERS, status=200):
        with patch('apps.buying.services.bstock_orders.requests.get', return_value=_Resp(status, body)) as get:
            out = bstock_orders.preview()
        return out, get

    def test_no_login_says_so_and_calls_nothing(self):
        with patch('apps.buying.services.bstock_orders.requests.get') as get:
            with self.assertRaises(bstock_orders.OrdersError) as ctx:
                bstock_orders.preview()
        self.assertEqual(ctx.exception.code, 'no_login')
        get.assert_not_called()

    def test_preview_is_one_direct_call_and_leaves_out_orders_that_are_pos(self):
        token = _jwt()
        save_token(token)
        out, get = self._preview()
        self.assertEqual(get.call_count, 1)
        kwargs = get.call_args.kwargs
        self.assertEqual(kwargs['headers']['Authorization'], f'Bearer {token}')
        self.assertEqual(kwargs['proxies'], {})
        self.assertEqual(get.call_args.args[0], 'https://order.bstock.com/v1/orders')
        self.assertEqual(kwargs['params'], {
            'limit': 50, 'offset': 0, 'sortBy': 'createdAt', 'sortOrder': 'desc', 'buyerAccountId': ACCOUNT,
        })
        self.assertEqual([o['order_number'] for o in out['orders']], ['C5TC0-OE0-KPFE', 'C5TC0-OEN-0QGE'])
        self.assertEqual(out['already_pos'], 1)
        owa = out['orders'][0]
        self.assertEqual(owa['vendor_code'], 'CST')
        self.assertEqual((owa['bid'], owa['fees'], owa['shipping'], owa['total']), ('1000.00', '30.00', '523.44', '1553.44'))
        self.assertEqual(owa['lot_label'], 'OWA-7219704')
        self.assertEqual((owa['pallets'], owa['condition'], owa['retail']), (3, 'fair', '9826.69'))
        self.assertEqual((owa['lot_id'], owa['ordered_date'], owa['paid_date']), ('lot-owa', '2026-12-08', '2026-12-08'))
        self.assertEqual(out['orders'][1]['condition'], 'good')
        self.assertEqual(out['orders'][1]['fees'], '15.00')
        self.assertEqual(BStockCall.objects.filter(kind='orders').count(), 1)

    def test_it_reads_on_until_the_last_60_days_are_in(self):
        """B-Stock lists an order four times, so 50 records are about 12 orders."""
        save_token(_jwt())
        day = lambda n: (timezone.now() - timedelta(days=n)).isoformat()  # noqa: E731
        pages = [
            [_order(f'C5TC0-AAA-{n:04d}', 'Costco lot', 100, 10, 113, f'l{n}', fee=3, created=day(n // 10)) for n in range(50)],
            [_order(f'C5TC0-BBB-{n:04d}', 'Costco lot', 100, 10, 113, f'm{n}', fee=3, created=day(20 + n)) for n in range(50)],
        ]
        with patch.object(bstock_orders, 'PAGE_GAP_SECONDS', 0), \
                patch('apps.buying.services.bstock_orders.requests.get', side_effect=[_Resp(200, {'orders': p}) for p in pages]) as get:
            records, unread = bstock_orders.fetch_orders(bstock_orders.current_token())
        self.assertEqual([c.kwargs['params']['offset'] for c in get.call_args_list], [0, 50])
        self.assertEqual((len(records), unread), (100, ''))  # the second page went past 60 days: nothing is cut
        self.assertEqual(BStockCall.objects.filter(kind='orders').count(), 2)

    def test_when_it_stops_early_the_last_order_is_left_for_the_next_time(self):
        save_token(_jwt())
        page = [_order(f'C5TC0-AAA-{n // 4:04d}', 'x', 100, 10, 113, 'l', fee=3, created=timezone.now().isoformat()) for n in range(50)]
        with patch.object(bstock_orders, 'MAX_ORDER_PAGES', 1), \
                patch('apps.buying.services.bstock_orders.requests.get', return_value=_Resp(200, {'orders': page})) as get:
            records, unread = bstock_orders.fetch_orders(bstock_orders.current_token())
        self.assertEqual(get.call_count, 1)
        self.assertEqual({r['formattedPrettyId'] for r in records}, {f'C5TC0-AAA-{n:04d}' for n in range(12)})  # 12 is cut in half
        self.assertIn('Older orders', unread)

    def test_a_later_page_that_fails_keeps_the_orders_already_read(self):
        now = timezone.now().isoformat()
        page = [_order(f'C5TC0-AAA-{n // 4:04d}', 'x', 100, 10, 113, 'l', fee=3, retail=500, created=now) for n in range(50)]
        for status, left in ((500, 'did not return the older orders'), (429, None), (401, None)):
            with self.subTest(status=status), patch.object(bstock_orders, 'PAGE_GAP_SECONDS', 0), \
                    patch('apps.buying.services.bstock_orders.requests.get', side_effect=[_Resp(200, {'orders': page}), _Resp(status, {})]):
                save_token(_jwt())
                if left:
                    out = bstock_orders.preview()
                    self.assertEqual(len(out['orders']), 12)
                    self.assertIn(left, out['unread'])
                else:  # refused: nothing more may go out, so nothing goes on
                    with self.assertRaises(bstock_orders.OrdersError):
                        bstock_orders.preview()

    def test_an_open_po_without_its_manifest_gets_it_and_a_finished_one_is_left_alone(self):
        save_token(_jwt())
        PurchaseOrder.objects.update(status='ordered')
        with patch('apps.buying.services.bstock_orders.requests.get', return_value=_Resp(200, ORDERS)):
            self.assertNotIn('no_manifest', bstock_orders.preview())
            out = bstock_orders.preview(missing=True)
        self.assertEqual([o['order_number'] for o in out['no_manifest']], ['C5TC0-OAA-AGGH'])
        fetch = ManifestFetch(items=[_api_line(1)], total=1, api_calls=1, complete=True)
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', return_value=fetch) as pull:
            self.assertEqual(bstock_orders.add_manifest(out['no_manifest'][0], user=self.owner), '')
            self.assertEqual(bstock_orders.add_manifest(out['no_manifest'][0], user=self.owner), '')  # it has one now
        self.assertEqual(pull.call_count, 1)
        self.assertEqual(PurchaseOrder.objects.get().manifest_row_count, 1)
        for change in ({'finalized_at': timezone.now()}, {'status': 'complete'}):
            PurchaseOrder.objects.update(**{'manifest': None, 'manifest_row_count': None, 'finalized_at': None, 'status': 'ordered', **change})
            with patch('apps.buying.services.bstock_orders.requests.get', return_value=_Resp(200, ORDERS)):
                self.assertEqual(bstock_orders.preview(missing=True)['no_manifest'], [])

    def test_old_orders_are_history_not_new_wins(self):
        save_token(_jwt())
        old = (timezone.now() - timedelta(days=90)).isoformat()
        body = {'orders': [_order('TRGET-OLD-0001', 'Old Target truck', 100, 10, 115, 'lot-x', created=old)]}
        out, _ = self._preview(body)
        self.assertEqual(out['orders'], [])

    def test_kill_switch_stops_the_call(self):
        save_token(_jwt())
        AppSetting.objects.update_or_create(key='buying_bstock_calls_off', defaults={'value': True})
        with patch('apps.buying.services.bstock_orders.requests.get') as get:
            with self.assertRaises(bstock_orders.OrdersError) as ctx:
                bstock_orders.preview()
        self.assertEqual(ctx.exception.code, 'paused')
        get.assert_not_called()

    def test_a_wrong_address_is_one_call_and_says_nothing_was_made(self):
        save_token(_jwt())
        for status, body in ((404, {'message': 'Not Found'}), (200, {'something': 'else'}), (200, None)):
            with self.subTest(status=status):
                with self.assertRaises(bstock_orders.OrdersError) as ctx:
                    _, get = self._preview(body=body, status=status)
                self.assertIn('did not return your orders', str(ctx.exception))
                self.assertIn('Nothing was created', str(ctx.exception))
        self.assertEqual(BStockCall.objects.filter(kind='orders').count(), 3)
        self.assertEqual(PurchaseOrder.objects.count(), 1)
        self.assertTrue(BStockToken.objects.exists())

    def test_refused_login_is_forgotten(self):
        save_token(_jwt())
        with self.assertRaises(bstock_orders.OrdersError) as ctx:
            self._preview(status=401)
        self.assertEqual(ctx.exception.code, 'no_login')
        self.assertFalse(BStockToken.objects.exists())

    def test_create_makes_the_po_with_its_manifest_and_needs_no_auction(self):
        token = _jwt()
        save_token(token)
        out, _ = self._preview()
        owa = out['orders'][0]
        fetch = ManifestFetch(items=[_api_line(1), _api_line(2)], total=2, api_calls=1, complete=True)
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', return_value=fetch) as pull:
            result = bstock_orders.create_po(owa, user=self.owner)
        pull.assert_called_once()
        self.assertEqual(pull.call_args.args[0], 'lot-owa')
        self.assertEqual(pull.call_args.kwargs['bearer'], token)
        self.assertFalse(result['skipped'])
        self.assertEqual(result['manifest_note'], '')
        po = PurchaseOrder.objects.get(pk=result['po_id'])
        self.assertEqual(po.vendor, self.cst)
        self.assertEqual(po.status, 'ordered')
        self.assertEqual((po.purchase_cost, po.fees, po.shipping_cost, po.total_cost),
                         (Decimal('1000.00'), Decimal('30.00'), Decimal('523.44'), Decimal('1553.44')))
        self.assertEqual(str(po.ordered_date), owa['ordered_date'])
        self.assertEqual(str(po.paid_date), owa['paid_date'])
        self.assertEqual(po.description, OWA_TITLE)
        self.assertEqual((po.condition, po.pallet_count), ('fair', 3))
        # The manifest's own retail and units go on the PO.
        self.assertEqual((po.retail_value, po.item_count), (Decimal('119.96'), 4))
        self.assertEqual(po.manifest_row_count, 2)
        self.assertEqual(po.manifest_headers[:5], ['Lot ID', 'Item Description', 'Qty', 'Unit Retail', 'Ext. Retail'])
        with default_storage.open(po.manifest.key) as fh:
            rows = list(csv.DictReader(io.StringIO(fh.read().decode('utf-8'))))
        self.assertEqual(rows[0]['Lot ID'], 'OWA-7219704')
        self.assertEqual(rows[0]['Item Description'], 'DASH POPCORN MAKER 1')
        self.assertEqual((rows[0]['Qty'], rows[0]['Unit Retail'], rows[0]['Ext. Retail']), ('2', '29.99', '59.98'))
        self.assertEqual((rows[0]['Item #'], rows[0]['UPC'], rows[0]['Brand']), ('273351', '810137398651', 'Dash'))
        self.assertEqual(rows[0]['Seller Category'], 'Small Kitchen Appliances')
        self.assertFalse(Auction.objects.exists())

    def test_second_create_is_skipped_and_calls_nothing(self):
        save_token(_jwt())
        out, _ = self._preview()
        owa = out['orders'][0]
        fetch = ManifestFetch(items=[_api_line(1)], total=1, api_calls=1, complete=True)
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', return_value=fetch) as pull:
            first = bstock_orders.create_po(owa, user=self.owner)
            again = bstock_orders.create_po(owa, user=self.owner)
        self.assertEqual(pull.call_count, 1)
        self.assertTrue(again['skipped'])
        self.assertEqual(again['po_id'], first['po_id'])
        self.assertEqual(PurchaseOrder.objects.filter(order_number='C5TC0-OE0-KPFE').count(), 1)
        # And the next load no longer lists it.
        out2, _ = self._preview()
        self.assertEqual([o['order_number'] for o in out2['orders']], ['C5TC0-OEN-0QGE'])

    def test_a_failed_manifest_keeps_the_po_and_says_why(self):
        token = _jwt()
        save_token(token)
        out, _ = self._preview()
        van = out['orders'][1]
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', side_effect=BStockAuthError('401')):
            result = bstock_orders.create_po(van, user=self.owner)
        self.assertIn('refused the login', result['manifest_note'])
        po = PurchaseOrder.objects.get(pk=result['po_id'])
        self.assertIsNone(po.manifest_id)
        self.assertEqual(po.total_cost, Decimal('1036.22'))
        self.assertFalse(BStockToken.objects.exists())

    def test_a_429_on_a_manifest_pauses_the_calls_and_the_other_orders_still_become_pos(self):
        save_token(_jwt())
        out, _ = self._preview()
        limited = BStockUnavailable('B-Stock is rate limiting right now.')
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', side_effect=limited) as pull:
            notes = [bstock_orders.create_po(o, user=self.owner)['manifest_note'] for o in out['orders']]
        self.assertEqual(pull.call_count, 1)  # the second order's manifest is not asked for
        self.assertIsNotNone(bstock_calls.backoff_until())
        self.assertEqual(BStockCall.objects.get(kind='order_manifest').status, '429')
        self.assertIn('slow down', notes[1])
        self.assertEqual(PurchaseOrder.objects.filter(manifest__isnull=True, status='ordered').count(), 2)

    def test_a_refused_lot_stops_nothing_else(self):
        save_token(_jwt())
        out, _ = self._preview()
        fetch = ManifestFetch(items=[_api_line(1)], total=1, api_calls=1, complete=True)
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', side_effect=[BStockLotRefused('HTTP 403'), fetch]):
            notes = [bstock_orders.create_po(o, user=self.owner)['manifest_note'] for o in out['orders']]
        self.assertIn('HTTP 403', notes[0])
        self.assertEqual(notes[1], '')
        self.assertIsNone(bstock_calls.backoff_until())

    def test_a_manifest_dash_cannot_write_keeps_the_po(self):
        save_token(_jwt())
        out, _ = self._preview()
        fetch = ManifestFetch(items=[_api_line(1)], total=1, api_calls=1, complete=True)
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', return_value=fetch), \
                patch.object(bstock_orders, 'manifest_csv_from_items', side_effect=ZeroDivisionError('division by zero')):
            result = bstock_orders.create_po(out['orders'][0], user=self.owner)
        self.assertIn('did not save', result['manifest_note'])
        self.assertTrue(PurchaseOrder.objects.filter(pk=result['po_id']).exists())

    def test_target_card_fee_lands_in_fees(self):
        save_token(_jwt())
        Vendor.objects.update_or_create(code='TRGET', defaults={'name': 'Target', 'vendor_type': 'liquidation'})
        body = {'orders': [_order('TRGET-ODH-78G9', 'Target lot', 2150, 709.92, 3056.44, 'lot-t', fee=107.50,
                                  condition='NEW', storefront='681ba6075fcfe8a77834e039')]}
        out, _ = self._preview(body)
        t = out['orders'][0]
        self.assertEqual((t['vendor_code'], t['fees'], t['condition']), ('TRGET', '196.52', 'new'))

    def test_a_login_without_an_account_calls_nothing(self):
        save_token(_jwt(accountId=''))
        with patch('apps.buying.services.bstock_orders.requests.get') as get:
            with self.assertRaises(bstock_orders.OrdersError) as ctx:
                bstock_orders.preview()
        self.assertEqual(ctx.exception.code, 'no_login')
        get.assert_not_called()

    def test_unknown_seller_falls_back_to_the_marketplace_name(self):
        save_token(_jwt())
        from apps.buying.models import Marketplace
        Marketplace.objects.update_or_create(slug='wayfair', defaults={'name': 'Wayfair', 'external_id': 'wf-1'})
        Vendor.objects.update_or_create(code='WFR', defaults={'name': 'Wayfair', 'vendor_type': 'liquidation'})
        body = {'orders': [_order('ZZZZZ-OAB-0001', 'Wayfair lot', 100, 10, 115, 'lot-w', fee=5, storefront='wf-1')]}
        out, _ = self._preview(body)
        self.assertEqual(out['orders'][0]['vendor_code'], 'WFR')

    def test_four_party_records_give_one_row_the_buyers(self):
        """B-Stock sends one record per party (carrier, seller, B-Stock, buyer); only the buyer's shows."""
        save_token(_jwt())
        n = 'C5TC0-OE0-KPFE'
        carrier = _order(n, '', 0, 489.20, 489.20, '')
        seller = _order(n, '', 1044, 0, 956, '')
        buyer = _order(n, 'Costco Mixed 3 Pallets', 1000, 523.44, 1553.44, 'lot-owa', fee=30, label='OWA-7219704')
        cut = _order(n, '', 44, 34.24, 108.24, '', fee=30)
        out, _ = self._preview({'orders': [carrier, seller, buyer, cut]})
        self.assertEqual(len(out['orders']), 1)
        row = out['orders'][0]
        self.assertEqual((row['bid'], row['fees'], row['shipping'], row['total']), ('1000.00', '30.00', '523.44', '1553.44'))
        self.assertEqual(row['lot_label'], 'OWA-7219704')

    def test_missing_lot_details_come_from_the_listing_dash_keeps(self):
        save_token(_jwt())
        from apps.buying.models import Marketplace
        mp = Marketplace.objects.update_or_create(slug='costco', defaults={'name': 'Costco', 'external_id': COSTCO_STOREFRONT})[0]
        Auction.objects.create(
            marketplace=mp, external_id='listing-owa', lot_id='lot-owa', title='Costco Mixed Lot 3 Pallets',
            total_retail_value=Decimal('9826.69'), pallet_count=3, condition_summary='Used - Fair',
        )
        raw = _order('C5TC0-OE0-KPFE', '', 1000, 523.44, 1553.44, '', fee=30)
        raw['listing'] = {'_id': 'listing-owa'}
        out, _ = self._preview({'orders': [raw]})
        row = out['orders'][0]
        self.assertEqual((row['title'], row['retail'], row['pallets'], row['condition'], row['lot_id']),
                         ('Costco Mixed Lot 3 Pallets', '9826.69', 3, 'fair', 'lot-owa'))


    def _bare(self, number, bid, shipping, total, fee, uuid):
        """A list record the way B-Stock sends it: money and dates, no listing."""
        raw = _order(number, '', bid, shipping, total, '', fee=fee)
        raw.pop('listing')
        raw['_id'] = uuid
        return raw

    def _details(self, number, title, lot_id, label, retail, condition):
        return _order(number, title, 0, 0, 0, lot_id, label=label, retail=retail, condition=condition)

    def _routed(self, list_body, details_by_id, status_by_id=None):
        status_by_id = status_by_id or {}

        def fake_get(url, *args, **kwargs):
            if url == bstock_orders.ORDERS_URL:
                return _Resp(200, list_body)
            order_id = url.rsplit('/', 1)[-1]
            return _Resp(status_by_id.get(order_id, 200), details_by_id.get(order_id, {}))

        return patch('apps.buying.services.bstock_orders.requests.get', side_effect=fake_get)

    def test_each_new_order_gets_one_details_call_that_fills_the_lot(self):
        save_token(_jwt())
        body = {'orders': [
            self._bare('C5TC0-OE0-KPFE', 1000, 523.44, 1553.44, 30, 'uuid-owa'),
            self._bare('C5TC0-OEN-0QGE', 500, 521.22, 1036.22, 15, 'uuid-van'),
            self._bare('C5TC0-OAA-AGGH', 1500, 400, 2005.65, 45, 'uuid-old-po'),
        ]}
        details = {
            'uuid-owa': self._details('C5TC0-OE0-KPFE', '3 Pallets of Small Kitchen Appliances (OWA-7219704), Used - Fair, 151 Units, Ext. Retail $9,827',
                                      'lot-owa', 'OWA-7219704', 9826.69, 'USED_FAIR'),
            'uuid-van': self._details('C5TC0-OEN-0QGE', '2 Pallets of Oral Care (VAN-7229245), Used - Good, 195 Units',
                                      'lot-van', 'VAN-7229245', 8900.65, 'USED_GOOD'),
        }
        with self._routed(body, details) as get:
            out = bstock_orders.preview()
        urls = [c.args[0] for c in get.call_args_list]
        self.assertEqual(urls, [
            'https://order.bstock.com/v1/orders',
            'https://order.bstock.com/v1/orders/uuid-owa',
            'https://order.bstock.com/v1/orders/uuid-van',
        ])  # nothing for the order that is already a PO
        owa, van = out['orders']
        self.assertEqual((owa['lot_id'], owa['lot_label'], owa['retail'], owa['condition'], owa['pallets']),
                         ('lot-owa', 'OWA-7219704', '9826.69', 'fair', 3))
        self.assertTrue(owa['title'].startswith('3 Pallets of Small Kitchen'))
        self.assertEqual((owa['bid'], owa['fees'], owa['shipping'], owa['total']), ('1000.00', '30.00', '523.44', '1553.44'))
        self.assertEqual((van['lot_id'], van['condition'], van['pallets']), ('lot-van', 'good', 2))
        self.assertEqual(BStockCall.objects.filter(kind='order_detail').count(), 2)

    def test_a_failed_details_call_ends_them_for_this_load(self):
        save_token(_jwt())
        body = {'orders': [
            self._bare('C5TC0-OE0-KPFE', 1000, 523.44, 1553.44, 30, 'uuid-owa'),
            self._bare('C5TC0-OEN-0QGE', 500, 521.22, 1036.22, 15, 'uuid-van'),
        ]}
        with self._routed(body, {}, {'uuid-owa': 404}) as get:
            out = bstock_orders.preview()
        self.assertEqual(get.call_count, 2)  # the list, one details try, then none
        self.assertEqual(len(out['orders']), 2)  # the rows still show with their money
        self.assertEqual(out['orders'][0]['total'], '1553.44')
        self.assertTrue(BStockToken.objects.exists())

    def test_no_details_call_while_calls_are_paused(self):
        """Not after the off switch went on while the list was read, nor for the second list after a 429 in the first."""
        PurchaseOrder.objects.update(status='ordered')
        body = {'orders': [
            self._bare('C5TC0-OE0-KPFE', 1000, 523.44, 1553.44, 30, 'uuid-owa'),
            self._bare('C5TC0-OAA-AGGH', 1500, 400, 2005.65, 45, 'uuid-old-po'),
        ]}
        save_token(_jwt())
        with self._routed(body, {}, {'uuid-owa': 429}) as get:
            out = bstock_orders.preview(missing=True)
        self.assertEqual([c.args[0].rsplit('/', 1)[-1] for c in get.call_args_list], ['orders', 'uuid-owa'])
        self.assertEqual([len(out['orders']), len(out['no_manifest'])], [1, 1])
        self.assertIsNotNone(bstock_calls.backoff_until())
        bstock_calls._clear_backoff()
        read = bstock_orders.fetch_orders

        def then_off(token):
            got = read(token)
            AppSetting.objects.update_or_create(key='buying_bstock_calls_off', defaults={'value': True})
            return got

        with self._routed(body, {}) as get, patch.object(bstock_orders, 'fetch_orders', side_effect=then_off):
            bstock_orders.preview(missing=True)
        self.assertEqual(get.call_count, 1)  # the list only

    def test_a_po_made_without_its_lot_gets_it_the_next_time(self):
        save_token(_jwt())
        body = {'orders': [self._bare('C5TC0-OE0-KPFE', 1000, 523.44, 1553.44, 30, 'uuid-owa')]}
        won = Auction.objects.create(
            marketplace=Marketplace.objects.get_or_create(slug='costco', defaults={'name': 'Costco'})[0], external_id='l1', lot_id='lot-owa',
            title='', end_time=timezone.now() - timedelta(days=1),
        )
        with self._routed(body, {}, {'uuid-owa': 500}):
            [order] = bstock_orders.preview()['orders']
        made = bstock_orders.create_po(order, user=self.owner)
        self.assertEqual(made['manifest_note'], bstock_orders.LOT_UNREAD)  # not "B-Stock gave no lot id"
        po = PurchaseOrder.objects.get(pk=made['po_id'])
        self.assertEqual((po.description, po.condition, po.pallet_count, po.total_cost), ('', 'mixed', None, Decimal('1553.44')))
        PurchaseOrder.objects.filter(pk=po.pk).update(pallet_count=2)  # someone counted them
        details = {'uuid-owa': self._details('C5TC0-OE0-KPFE', OWA_TITLE, 'lot-owa', 'OWA-7219704', 9826.69, 'SALVAGE')}
        with self._routed(body, details):
            [order] = bstock_orders.preview(missing=True)['no_manifest']
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', side_effect=BStockLotRefused('HTTP 403')):
            self.assertIn('HTTP 403', bstock_orders.add_manifest(order, user=self.owner))
        po.refresh_from_db()
        self.assertEqual((po.description, po.condition, po.pallet_count, po.retail_value), (OWA_TITLE, 'salvage', 2, Decimal('9826.69')))
        self.assertIn('small kitchen', po.search_text)
        won.refresh_from_db()
        self.assertEqual(won.purchase_order_id, po.pk)
        PurchaseOrder.objects.filter(pk=po.pk).update(description='Kitchen truck', condition='mixed')  # his own words stay
        with patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', side_effect=BStockLotRefused('HTTP 403')):
            bstock_orders.add_manifest(order, user=self.owner)
        po.refresh_from_db()
        self.assertEqual((po.description, po.condition), ('Kitchen truck', 'mixed'))

    def test_a_refused_login_on_details_is_forgotten_and_stops(self):
        save_token(_jwt())
        body = {'orders': [
            self._bare('C5TC0-OE0-KPFE', 1000, 523.44, 1553.44, 30, 'uuid-owa'),
            self._bare('C5TC0-OEN-0QGE', 500, 521.22, 1036.22, 15, 'uuid-van'),
        ]}
        body['orders'].insert(0, self._bare('C5TC0-BAD-0001', 10, 1, 11, 0, '../../admin?x=1'))
        with self._routed(body, {}, {'uuid-owa': 401}) as get:
            bstock_orders.preview()
        self.assertEqual(get.call_count, 2)  # the odd id got no call at all
        self.assertNotIn('admin', ' '.join(c.args[0] for c in get.call_args_list))
        self.assertEqual(bstock_orders.current_token(), '')

    def test_details_calls_stop_when_the_time_budget_is_spent(self):
        save_token(_jwt())
        body = {'orders': [
            self._bare('C5TC0-OE0-KPFE', 1000, 523.44, 1553.44, 30, 'uuid-owa'),
            self._bare('C5TC0-OEN-0QGE', 500, 521.22, 1036.22, 15, 'uuid-van'),
        ]}
        with patch.object(bstock_orders, 'DETAILS_BUDGET_SECONDS', 0), self._routed(body, {}) as get:
            out = bstock_orders.preview()
        self.assertEqual(get.call_count, 1)  # the list only
        self.assertEqual(len(out['orders']), 2)

    def test_orders_with_their_lot_already_need_no_details_call(self):
        save_token(_jwt())
        raw = _order('C5TC0-OE0-KPFE', 'Costco 3 Pallets', 1000, 523.44, 1553.44, 'lot-owa', fee=30, retail=9826.69)
        with self._routed({'orders': [raw]}, {}) as get:
            bstock_orders.preview()
        self.assertEqual(get.call_count, 1)


@override_settings(STORAGES=IN_MEMORY)
class LoadBstockOrdersApiTests(APITestCase):
    def test_superuser_only(self):
        staff = User.objects.create_user('staff@x.test', 'S', 'T', password='x')
        staff.groups.add(Group.objects.get_or_create(name='Manager')[0])
        self.client.force_authenticate(staff)
        self.assertEqual(self.client.get('/api/buying/bstock-orders/').status_code, 403)

    def test_no_login_is_409_with_its_code(self):
        self.client.force_authenticate(_owner())
        r = self.client.get('/api/buying/bstock-orders/')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.data['code'], 'no_login')

    def test_post_needs_an_order(self):
        self.client.force_authenticate(_owner())
        r = self.client.post('/api/buying/bstock-orders/', {}, format='json')
        self.assertEqual(r.status_code, 400)
