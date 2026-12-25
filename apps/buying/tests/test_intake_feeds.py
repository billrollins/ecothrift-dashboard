"""Grok intake, feeds (b) live lots and (c) bids, and the clean-up of stored file text (Dash #321)."""
from __future__ import annotations

import importlib
import json
from datetime import datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from unittest.mock import patch

from django.utils import timezone
from rest_framework.test import APIClient

from apps.buying.models import (
    Auction, AuctionSnapshot, Bid, IntakeBid, IntakeLot, IntakeLotChange, IntakeOrder, IntakeUpload, ManifestRow,
    ManifestTemplate, Marketplace, Outcome, WatchlistEntry,
)
from apps.buying.services import intake_feeds
from apps.buying.services.manifest_template import compute_header_signature, detect_template, first_upc
from apps.buying.tests.test_intake import EXPORT, MANIFEST, IntakeBase, _order, _staff
from apps.inventory.models import PurchaseOrder

# The export of 2026-12-14 was read at 21:00 UTC; its lots end from 21:19 UTC on.
EXPORT_READ = datetime(2026, 12, 14, 21, 5, tzinfo=dt_timezone.utc)
OWNER_SIDE = ('max_bid', 'buyer_notes', 'shipping_override', 'revenue_override', 'priority', 'priority_override',
              'shipping_quote', 'archived_at', 'purchase_order_id', 'status')


# One clock for the whole run: two files built a second apart must read the same end time.
RUN_START = timezone.now().replace(microsecond=0)


def _at(hours: float = 2) -> str:
    return (RUN_START + timedelta(hours=hours)).strftime('%Y-%m-%dT%H:%M:%SZ')


def _lot(listing_id='6b1ae59b64d0c4e6e2a5493a', **over) -> dict:
    row = {
        'listing_id': listing_id,
        'title': '2 Pallets of Hair Care & More (VAN-0000001), Used - Good, 289 Units, Ext. Retail $15,175, Van Buren Township, MI',
        'lot_id': 'VAN-0000001',
        'retail': 15174.62,
        'units': 289,
        'pallets': 2,
        'city': 'Van Buren Twsp',
        'state': 'MI',
        'close_time_utc': _at(),
        'close_time_approx': True,
        'current_bid': 1303,
        'buy_now_price': None,
        'shipping_quote': None,
        'listing_url': f'https://bstock.com/buy/listings/details/{listing_id}',
    }
    row.update(over)
    return row


class FeedBase(IntakeBase):
    def setUp(self):
        super().setUp()
        # The sellers are seeded by a migration; Costco is the one B-Stock shows only to a signed-in buyer.
        Marketplace.objects.update(requires_login=False)
        self.costco = Marketplace.objects.update_or_create(
            slug='costco', defaults={'name': 'Costco', 'requires_login': True, 'is_active': True},
        )[0]
        self.target = Marketplace.objects.update_or_create(
            slug='target', defaults={'name': 'Target', 'requires_login': False, 'is_active': True},
        )[0]

    def send(self, path, body, client=None):
        raw = body if isinstance(body, (bytes, str)) else json.dumps(body)
        return (client or self.grok).post(f'/api/buying/intake/{path}/', data=raw, content_type='application/json')

    def send_lot_manifest(self, listing_id, raw=MANIFEST, client=None):
        return (client or self.grok).post(
            f'/api/buying/intake/lots/{listing_id}/manifest/', data=raw, content_type='text/csv',
        )

    def dash_lot(self, listing_id, **over) -> Auction:
        """A Costco lot Dash holds from its own reading (no file made it)."""
        fields = {
            'marketplace': self.costco, 'external_id': listing_id, 'title': 'Dash read this', 'status': 'open',
            'end_time': timezone.now() + timedelta(hours=5), 'current_price': Decimal('500'),
            'total_retail_value': Decimal('9000'),
        }
        fields.update(over)
        return Auction.objects.create(**fields)

    def owner_side(self, a: Auction) -> tuple:
        a.refresh_from_db()
        return tuple(getattr(a, f) for f in OWNER_SIDE)


class LotsFileTests(FeedBase):
    def test_groks_lots_file_loads_as_sent(self):
        with patch('django.utils.timezone.now', return_value=EXPORT_READ):
            r = self.send('lots', (EXPORT / 'costco_lots.json').read_bytes())
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['status'], r.data['counts']['new'], r.data['counts']['rejected']), ('loaded', 3, 0), r.data)
        self.assertEqual(r.data['errors'], [])  # lot_id and listing_url are read past
        a = Auction.objects.get(external_id='00000000000000000000a001')
        self.assertEqual((a.marketplace_id, a.total_retail_value, a.lot_size, a.pallet_count),
                         (self.costco.pk, Decimal('15174.62'), 289, 2))
        self.assertEqual((a.origin_city, a.current_price, a.buy_now_price), ('Van Buren Twsp, MI', Decimal('1303.00'), None))
        self.assertEqual(a.end_time.isoformat(), '2026-12-14T21:19:50+00:00')
        self.assertEqual(a.url, 'https://bstock.com/buy/listings/details/00000000000000000000a001')
        self.assertTrue(a.title.startswith('2 Pallets of Massage/Relaxation'))
        self.assertEqual((a.status, a.last_listed_at.isoformat()), ('open', '2026-12-14T21:00:00+00:00'))
        upload = IntakeUpload.objects.get()
        self.assertEqual(upload.kind, 'lots')
        # What B-Stock shows for shipping stays on Grok's side: never on the lot's freight fields.
        shown = {s.listing_id[-4:]: s.shown_shipping for s in IntakeLot.objects.all()}
        self.assertEqual(shown, {'a001': None, 'a002': Decimal('35.00'), 'a003': Decimal('0.00')})
        self.assertFalse(Auction.objects.exclude(shipping_quote=None).exists())
        self.assertFalse(Auction.objects.exclude(shipping_quote_info=None).exists())
        # Every lot a file makes is traced to that file, with what it wrote.
        side = IntakeLot.objects.get(auction=a)
        self.assertEqual((side.made_by_file, side.first_upload_id, side.last_upload_id, side.end_approx),
                         (True, upload.pk, upload.pk, True))
        self.assertEqual(side.end_time_written, a.end_time)
        trail = IntakeLotChange.objects.get(lot=side)
        self.assertEqual((trail.upload_id, trail.made), (upload.pk, True))
        self.assertEqual(trail.fields['current_price'], [None, '1303.00'])
        self.assertEqual(trail.fields['end_time'], [None, '2026-12-14T21:19:50+00:00'])
        b = Auction.objects.get(external_id='00000000000000000000a002')
        self.assertEqual((b.lot_size, b.pallet_count), (None, None))

    def test_a_live_lot_shows_in_the_read_and_on_the_page(self):
        r = self.send('lots', [_lot()])
        self.assertEqual(r.data['results'], [
            {'listing_id': '6b1ae59b64d0c4e6e2a5493a', 'result': 'new', 'manifest': False, 'freight': False},
        ])
        a = Auction.objects.get()
        self.assertEqual(a.status, 'open')
        self.assertIsNotNone(a.last_listed_at)  # the live list at /buying/auctions keys on it
        have = self.grok.get('/api/buying/intake/have/').data
        # Ids and yes/no only: no Dash id, no money, no times.
        self.assertEqual(have['lots_in_dash'], [{'listing_id': '6b1ae59b64d0c4e6e2a5493a', 'manifest': False, 'freight': False}])
        self.assertEqual([(w['listing_id'], w['needs']) for w in have['lots_wanted']],
                         [('6b1ae59b64d0c4e6e2a5493a', ['manifest'])])
        page = self.boss.get('/api/buying/intake/lots/').data
        self.assertEqual(page['counts'], {
            'live': 1, 'with_manifest': 0, 'shipping_shown': 0, 'ending_24h': 1, 'last_file_at': page['counts']['last_file_at'],
        })
        row = page['lots'][0]
        self.assertEqual((row['auction_id'], row['retail'], row['shown_shipping'], row['ends_approx']),
                         (a.pk, '15174.62', None, True))

    def test_nothing_a_file_sends_reaches_the_owners_side_of_a_lot(self):
        self.send('lots', [_lot()])
        a = Auction.objects.get()
        Auction.objects.filter(pk=a.pk).update(
            max_bid=Decimal('2100'), buyer_notes='mine', shipping_override=Decimal('900'), revenue_override=Decimal('5000'),
            priority=77, priority_override=True,
        )
        before = self.owner_side(a)
        self.assertEqual(self.send('lots', [_lot()]).data['status'], 'duplicate')
        hostile = _lot(
            current_bid=1500, buy_now_price=4000, shipping_quote='$812.40',
            max_bid=1, buyer_notes='x', shipping_override=1, revenue_override=1, priority=1, priority_override=False,
            status='cancelled', archived_at='2026-01-01T00:00:00Z', purchase_order=1, purchase_order_id=1,
            outcome={'win': True}, hammer_price=5, manifest_rows=[{'title': 'x'}], url='https://evil.example/x',
        )
        r = self.send('lots', [hostile])
        self.assertEqual((r.data['status'], r.data['counts']['changed']), ('loaded', 1), r.data)
        self.assertIn('max_bid', r.data['errors'][-1]['reason'])  # named, never read
        self.assertEqual(self.owner_side(a), before)
        self.assertEqual((a.current_price, a.buy_now_price), (Decimal('1500.00'), Decimal('4000.00')))
        self.assertEqual(a.url, 'https://bstock.com/buy/listings/details/6b1ae59b64d0c4e6e2a5493a')
        self.assertEqual((Outcome.objects.count(), Bid.objects.count(), ManifestRow.objects.count()), (0, 0, 0))
        # The shipping figure is shown, never applied; the file is on the trail with old and new.
        side = IntakeLot.objects.get(auction=a)
        self.assertEqual(side.shown_shipping, Decimal('812.40'))
        trail = IntakeLotChange.objects.filter(lot=side).order_by('-pk').first()
        self.assertEqual((trail.upload_id, trail.made), (r.data['upload_id'], False))
        self.assertEqual(trail.fields, {
            'current_price': ['1303.00', '1500.00'], 'buy_now_price': [None, '4000.00'], 'shown_shipping': [None, '812.40'],
        })
        self.assertEqual(list(AuctionSnapshot.objects.order_by('pk').values_list('price', flat=True)),
                         [Decimal('1303.00'), Decimal('1500.00')])
        same = self.send('lots', {'lots': [_lot(current_bid=1500, buy_now_price=4000, shipping_quote=812.4, units=289)]})
        self.assertEqual(same.data['counts']['same'], 1, same.data)
        self.assertEqual((AuctionSnapshot.objects.count(), IntakeLotChange.objects.count()), (2, 2))

    def test_a_freight_value_in_a_file_leaves_the_lots_three_freight_fields_as_they_were(self):
        quoted_at = timezone.now() - timedelta(hours=3)
        info = {'carrier': 'XPO', 'source': 'dash'}
        quoted = self.dash_lot('lotquoted', shipping_quote=Decimal('1206.00'), shipping_quote_at=quoted_at,
                               shipping_quote_info=info)
        bare = self.dash_lot('lotbare')
        for value in ('$35.00', 'Free shipping', 0, 35, '812.40', '$1,237.00', 'not captured on the page'):
            r = self.send('lots', [_lot('lotquoted', shipping_quote=value, current_bid=600),
                                   _lot('lotbare', shipping_quote=value, current_bid=600),
                                   _lot('lotnew', shipping_quote=value)])
            self.assertEqual(r.status_code, 200, (value, r.data))
            quoted.refresh_from_db()
            self.assertEqual((quoted.shipping_quote, quoted.shipping_quote_at, quoted.shipping_quote_info),
                             (Decimal('1206.00'), quoted_at, info), value)
            for a in (bare, Auction.objects.get(external_id='lotnew')):
                a.refresh_from_db()
                self.assertEqual((a.shipping_quote, a.shipping_quote_at, a.shipping_quote_info), (None, None, None), value)
        flags = {x['listing_id']: x['freight'] for x in self.grok.get('/api/buying/intake/have/').data['lots_in_dash']}
        self.assertEqual(flags, {'lotquoted': True, 'lotbare': False, 'lotnew': False})
        self.assertEqual(IntakeLot.objects.exclude(shown_shipping=None).count(), 3)  # kept on Grok's side, with the upload

    def test_dash_never_asks_grok_for_freight(self):
        """No file can give pallet freight, so `lots_wanted` asks for manifests only, run after run."""
        self.send('lots', [_lot('lotshown', shipping_quote='$35.00'), _lot('lotplain')])
        public = Auction.objects.create(
            marketplace=self.target, external_id='tgtwatched', title='Target lot', status='open',
            end_time=timezone.now() + timedelta(hours=4),
        )
        for a in [*Auction.objects.filter(marketplace=self.costco), public]:
            WatchlistEntry.objects.create(auction=a, status=WatchlistEntry.STATUS_WATCHING)
        for _ in range(2):
            wanted = self.grok.get('/api/buying/intake/have/').data['lots_wanted']
            self.assertEqual({w['listing_id']: w['needs'] for w in wanted},
                             {'lotshown': ['manifest'], 'lotplain': ['manifest'], 'tgtwatched': ['manifest']})

    def test_a_field_left_out_or_null_keeps_what_dash_holds(self):
        self.send('lots', [_lot(shipping_quote=35)])
        self.send('lots', [{'listing_id': '6b1ae59b64d0c4e6e2a5493a', 'current_bid': '1,400.00', 'units': None}])
        a = Auction.objects.get()
        self.assertEqual((a.current_price, a.lot_size, a.pallet_count, a.origin_city),
                         (Decimal('1400.00'), 289, 2, 'Van Buren Twsp, MI'))
        self.assertEqual(IntakeLot.objects.get().shown_shipping, Decimal('35.00'))

    def test_a_lot_dash_holds_as_finished_is_never_touched(self):
        closed = self.dash_lot('lotclosed', status='closed')
        archived = self.dash_lot('lotarchived', archived_at=timezone.now())
        po = PurchaseOrder.objects.create(vendor=self.cst, order_number='C5TC0-AAA-0001', ordered_date=timezone.localdate())
        on_po = self.dash_lot('lotonpo', purchase_order=po)
        won = self.dash_lot('lotwon')
        Outcome.objects.create(auction=won, win=True, hammer_price=Decimal('700'))
        lost = self.dash_lot('lotlost')
        WatchlistEntry.objects.create(auction=lost, status=WatchlistEntry.STATUS_LOST)
        fine = self.dash_lot('lotfine')
        lots = [closed, archived, on_po, won, lost, fine]
        before = {a.pk: (a.title, a.current_price, a.end_time, a.total_retail_value) for a in lots}
        r = self.send('lots', [_lot(a.external_id, current_bid=650, title='From the file') for a in lots])
        self.assertEqual((r.data['status'], r.data['counts']['changed'], r.data['counts']['rejected']), ('partly', 1, 5), r.data)
        reasons = {e['record']: e['reason'] for e in r.data['errors']}
        self.assertIn('closed', reasons['lotclosed'])
        self.assertIn('archived', reasons['lotarchived'])
        self.assertIn('purchase order', reasons['lotonpo'])
        self.assertIn('result', reasons['lotwon'])
        self.assertIn('result', reasons['lotlost'])
        for a in lots[:5]:
            a.refresh_from_db()
            self.assertEqual((a.title, a.current_price, a.end_time, a.total_retail_value), before[a.pk])
        self.assertEqual(IntakeLot.objects.count(), 1)
        fine.refresh_from_db()
        self.assertEqual((fine.title, fine.current_price), ('From the file', Decimal('650.00')))

    def test_an_approximate_end_time_never_replaces_one_dash_read(self):
        own_end = timezone.now() + timedelta(hours=5)
        a = self.dash_lot('lotdash', end_time=own_end)
        r = self.send('lots', [_lot('lotdash', close_time_utc=_at(9), close_time_approx=True, current_bid=600)])
        self.assertEqual(r.data['counts']['changed'], 1, r.data)
        a.refresh_from_db()
        self.assertEqual((a.end_time, a.current_price), (own_end, Decimal('600.00')))  # the bid moved, the end time stayed
        row = self.boss.get('/api/buying/intake/lots/').data['lots'][0]
        self.assertFalse(row['ends_approx'])
        # Left out counts as approximate too.
        no_flag = _lot('lotdash', close_time_utc=_at(9), current_bid=601)
        del no_flag['close_time_approx']
        self.send('lots', [no_flag])
        a.refresh_from_db()
        self.assertEqual(a.end_time, own_end)
        # An exact reading may replace it.
        exact = _at(8)
        self.send('lots', [_lot('lotdash', close_time_utc=exact, close_time_approx=False, current_bid=602)])
        a.refresh_from_db()
        self.assertEqual(a.end_time.strftime('%Y-%m-%dT%H:%M:%SZ'), exact)

    def test_groks_own_approximate_end_time_is_marked_and_may_be_refreshed(self):
        self.send('lots', [_lot(close_time_utc=_at(3))])
        later = _at(4)
        r = self.send('lots', [_lot(close_time_utc=later)])
        self.assertEqual(r.data['counts']['changed'], 1, r.data)
        a = Auction.objects.get()
        self.assertEqual(a.end_time.strftime('%Y-%m-%dT%H:%M:%SZ'), later)
        self.assertTrue(self.boss.get('/api/buying/intake/lots/').data['lots'][0]['ends_approx'])
        # Once Dash reads the lot itself, its end time stands and the mark goes.
        own = timezone.now() + timedelta(hours=6)
        Auction.objects.filter(pk=a.pk).update(end_time=own)
        self.send('lots', [_lot(close_time_utc=_at(7), current_bid=1400)])
        a.refresh_from_db()
        self.assertEqual(a.end_time, own)
        self.assertFalse(self.boss.get('/api/buying/intake/lots/').data['lots'][0]['ends_approx'])

    def test_an_earlier_reading_never_goes_on_top_of_a_later_one(self):
        def read(minutes_ago):
            return (timezone.now() - timedelta(minutes=minutes_ago)).strftime('%Y-%m-%dT%H:%M:%SZ')

        self.send('lots', [_lot(current_bid=1000, captured_at=read(120))])
        a = Auction.objects.get()
        # The lot is as fresh as its reading, not as the moment the file reached Dash.
        self.assertLess(a.last_listed_at, timezone.now() - timedelta(minutes=110))
        newer = self.send('lots', [_lot(current_bid=1500, captured_at=read(30))])
        self.assertEqual(newer.data['counts']['changed'], 1, newer.data)
        older = self.send('lots', [_lot(current_bid=900, captured_at=read(90))])
        self.assertEqual(older.data['counts']['older'], 1, older.data)
        a.refresh_from_db()
        self.assertEqual(a.current_price, Decimal('1500.00'))
        self.assertGreater(a.last_listed_at, timezone.now() - timedelta(minutes=40))
        ahead = self.send('lots', [_lot(current_bid=1600, captured_at=_at(48))])
        self.assertEqual(ahead.data['counts']['changed'], 1, ahead.data)
        a.refresh_from_db()
        self.assertLessEqual(a.last_updated_at, timezone.now())  # a clock ahead of Dash's never dates a lot in the future

    def test_only_signed_in_sellers_lots_are_taken(self):
        Auction.objects.create(marketplace=self.target, external_id='tgt-listing-1', title='Target lot')
        r = self.send('lots', [
            _lot('aaa111', seller='Target'),
            _lot('tgt-listing-1'),
            _lot('bbb222', seller='Costco Wholesale Liquidations'),
        ])
        self.assertEqual((r.data['status'], r.data['counts']['new'], r.data['counts']['rejected']), ('partly', 1, 2), r.data)
        reasons = {e['record']: e['reason'] for e in r.data['errors']}
        self.assertIn('public list', reasons['aaa111'])
        self.assertIn('another seller', reasons['tgt-listing-1'])
        self.assertEqual(Auction.objects.get(external_id='tgt-listing-1').title, 'Target lot')
        self.assertEqual(Auction.objects.filter(marketplace=self.costco).count(), 1)

    def test_an_odd_value_refuses_the_whole_record_and_nothing_of_it_is_written(self):
        ended = (timezone.now() - timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M:%SZ')
        no_end = _lot('noend1')
        del no_end['close_time_utc']
        held = self.dash_lot('heldlot', total_retail_value=Decimal('800'), current_price=Decimal('500'))
        r = self.send('lots', [
            {'title': 'no id'},
            _lot('bad id!'),
            _lot('ccc333', close_time_utc='soon'),
            _lot('ddd444', current_bid=-5),
            _lot('eee555', state='Michigan'),
            'not an object',
            _lot('zero01', retail=0),
            _lot('zero02', units=0),
            _lot('zero03', current_bid=0),
            _lot('zero04', buy_now_price=0),
            _lot('bidhigh', retail=1000, current_bid=1200),
            _lot('ended1', close_time_utc=ended),
            _lot('approx1', close_time_approx='yes'),
            no_end,
            {'listing_id': 'heldlot', 'current_bid': 900},
            _lot('fff666', secret_note='x', payment_method='card'),
        ])
        self.assertEqual((r.data['counts']['new'], r.data['counts']['rejected']), (1, 15), r.data)
        reasons = {e['record']: e['reason'] for e in r.data['errors']}
        self.assertIn('retail', reasons['zero01'])
        self.assertIn('units', reasons['zero02'])
        self.assertIn('current_bid', reasons['zero03'])
        self.assertIn('buy_now_price', reasons['zero04'])
        self.assertIn('above the retail', reasons['bidhigh'])
        self.assertIn('already ended', reasons['ended1'])
        self.assertIn('close_time_approx', reasons['approx1'])
        self.assertIn('required for a lot Dash does not hold', reasons['noend1'])
        self.assertIn('above the retail value Dash holds', reasons['heldlot'])
        self.assertIn('close_time_utc', reasons['ccc333'])
        self.assertIn('state', reasons['eee555'])
        self.assertIn('payment_method, secret_note', r.data['errors'][-1]['reason'])
        self.assertEqual(r.data['counts']['ignored_fields'], 2)
        self.assertEqual(list(Auction.objects.filter(marketplace=self.costco).values_list('external_id', flat=True).order_by('external_id')),
                         ['fff666', 'heldlot'])
        held.refresh_from_db()
        self.assertEqual(held.current_price, Decimal('500.00'))

    def test_what_does_not_parse_is_refused_and_still_logged(self):
        self.assertEqual(self.send('lots', '{not json').status_code, 400)
        self.assertEqual(self.send('lots', {'lots': 'nope'}).status_code, 400)
        self.assertEqual(self.send('lots', [_lot(f'id{i}') for i in range(1001)]).status_code, 400)
        self.assertEqual(self.send('lots', b'x' * (2 * 1024 * 1024 + 1)).status_code, 413)
        self.assertEqual(list(IntakeUpload.objects.values_list('status', flat=True)), ['rejected'] * 4)
        self.assertEqual(Auction.objects.count(), 0)


class LotManifestTests(FeedBase):
    def setUp(self):
        super().setUp()
        self.send('lots', [_lot('00000000000000000000a001')])
        self.lot = Auction.objects.get()
        self.csv = (EXPORT / 'manifest_costco.csv').read_bytes()
        self.other = b'Thing,How Many,Each\r\nBlender,2,49.99\r\n'

    def test_costcos_real_csv_header_is_a_layout_dash_knows(self):
        header = self.csv.decode('utf-8-sig').splitlines()[0].split(',')
        self.assertEqual(len(header), 15)
        self.assertEqual((header[0], header[-1]), ('Lot ID', 'Warehouse'))
        seeded = importlib.import_module('apps.buying.migrations.0044_grok_lots_bids')
        self.assertEqual(compute_header_signature(header), seeded.COSTCO_CSV_SIGNATURE)
        layout = detect_template(self.costco, header)
        self.assertIsNotNone(layout)
        self.assertTrue(layout.is_reviewed)
        self.assertEqual(ManifestTemplate.objects.filter(marketplace=self.costco).count(), 1)

    def test_bstocks_csv_loads_through_the_existing_loader_with_no_ai_step(self):
        with patch('apps.buying.services.manifest_upload.propose_manifest_template_with_ai') as ai:
            r = self.send_lot_manifest('00000000000000000000a001', self.csv)
        ai.assert_not_called()
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['status'], r.data['counts']['lines']), ('loaded', 3))
        first = ManifestRow.objects.filter(auction=self.lot).order_by('row_number').first()
        self.assertEqual((first.title, first.quantity, first.retail_value), ('BELLA 10-IN-1 8.5QT MULTI', 6, Decimal('79.99')))
        # Costco writes the UPC column as "829486354809," : the clean code is stored.
        self.assertIn(b',"829486354809,",', self.csv)
        self.assertEqual(list(ManifestRow.objects.filter(auction=self.lot).order_by('row_number').values_list('upc', flat=True)),
                         ['829486354809', '063562700993', '086279275196'])
        self.lot.refresh_from_db()
        self.assertTrue(self.lot.has_manifest)
        have = self.grok.get('/api/buying/intake/have/').data
        self.assertTrue(have['lots_in_dash'][0]['manifest'])
        self.assertEqual(have['lots_wanted'], [])
        up = IntakeUpload.objects.filter(kind='lot_manifest').get()
        self.assertEqual((up.subject, up.sent_by_id, up.via), ('00000000000000000000a001', self.grok_user.pk, 'token'))

    def test_the_first_clean_upc_of_a_cell_is_the_one_stored(self):
        self.assertEqual(first_upc('829486354809,'), '829486354809')
        self.assertEqual(first_upc('063562700993, 063562700994,'), '063562700993')
        self.assertEqual(first_upc(' ,829486354809;829486354810 '), '829486354809')
        self.assertEqual(first_upc('0829486354809'), '0829486354809')
        self.assertEqual(first_upc('N/A, 829486354809'), '829486354809')
        self.assertEqual(first_upc('8.29486E+11,'), '8.29486E+11')  # no clean code: kept as it reads
        self.assertEqual(first_upc('B00ABC1234'), 'B00ABC1234')
        self.assertEqual(first_upc(''), '')
        self.assertEqual(first_upc(',,'), '')

    def test_a_manifest_never_touches_a_lot_dash_holds_as_finished(self):
        po = PurchaseOrder.objects.create(vendor=self.cst, order_number='C5TC0-AAA-0002', ordered_date=timezone.localdate())
        won = self.dash_lot('mwon')
        Outcome.objects.create(auction=won, win=True, hammer_price=Decimal('700'))
        lost = self.dash_lot('mlost')
        WatchlistEntry.objects.create(auction=lost, status=WatchlistEntry.STATUS_LOST)
        finished = {
            'mclosed': self.dash_lot('mclosed', status='closed'),
            'mcancelled': self.dash_lot('mcancelled', status='cancelled'),
            'marchived': self.dash_lot('marchived', archived_at=timezone.now()),
            'monpo': self.dash_lot('monpo', purchase_order=po),
            'mwon': won,
            'mlost': lost,
        }
        with patch('apps.buying.services.manifest_upload.process_manifest_upload') as loader:
            for lid in finished:
                r = self.send_lot_manifest(lid, self.csv)
                self.assertEqual((r.status_code, r.data['code']), (400, 'lot_finished'), lid)
                self.assertIn('Nothing changed', r.data['detail'], lid)
                up = IntakeUpload.objects.filter(kind='lot_manifest', subject=lid).get()
                self.assertEqual((up.status, up.raw), ('rejected', ''), lid)
        loader.assert_not_called()
        self.assertEqual(ManifestRow.objects.count(), 0)
        self.assertFalse(Auction.objects.filter(pk__in=[a.pk for a in finished.values()], has_manifest=True).exists())
        # A watched lot with no result is not finished.
        watched = self.dash_lot('mwatched')
        WatchlistEntry.objects.create(auction=watched, status=WatchlistEntry.STATUS_WATCHING)
        self.assertEqual(self.send_lot_manifest('mwatched', self.csv).data['status'], 'loaded')

    def test_the_owners_click_never_loads_a_held_file_onto_a_finished_lot(self):
        held_id = self.send_lot_manifest('00000000000000000000a001', self.other).data['upload_id']
        Auction.objects.filter(pk=self.lot.pk).update(status='closed')
        with patch('apps.buying.services.manifest_upload.propose_manifest_template_with_ai') as ai, \
                patch('apps.buying.services.manifest_upload.process_manifest_upload') as loader:
            r = self.boss.post(f'/api/buying/intake/uploads/{held_id}/learn-layout/')
        ai.assert_not_called()
        loader.assert_not_called()
        self.assertEqual((r.status_code, r.data['code']), (400, 'lot_finished'))
        self.assertIn('Nothing changed', r.data['detail'])
        held = IntakeUpload.objects.get(pk=held_id)
        self.assertEqual((held.status, held.raw), ('rejected', ''))
        self.assertEqual(ManifestRow.objects.count(), 0)

    def test_a_manifest_never_replaces_one_the_lot_has(self):
        self.send_lot_manifest('00000000000000000000a001', self.csv)
        other = self.csv.replace(b'BELLA 10-IN-1', b'SOMETHING ELSE')
        r = self.send_lot_manifest('00000000000000000000a001', other)
        self.assertEqual((r.status_code, r.data['status']), (200, 'skipped'))
        self.assertEqual(ManifestRow.objects.filter(auction=self.lot).count(), 3)
        self.assertFalse(ManifestRow.objects.filter(title__contains='SOMETHING ELSE').exists())
        self.assertEqual(self.send_lot_manifest('00000000000000000000a001', self.csv).data['status'], 'duplicate')

    def test_unknown_lot_and_bad_files_are_refused_with_the_reason(self):
        r = self.send_lot_manifest('nope999', self.csv)
        self.assertEqual((r.status_code, r.data['code']), (404, 'unknown_lot'))
        self.assertEqual(self.send_lot_manifest('00000000000000000000a001', b'<html><body>Sign in</body></html>').status_code, 400)
        self.assertEqual(self.send_lot_manifest('00000000000000000000a001', b'').status_code, 400)
        self.assertEqual(self.send_lot_manifest('bad id!', self.csv).status_code, 400)
        self.assertEqual(ManifestRow.objects.count(), 0)

    def test_a_layout_dash_does_not_know_is_held_and_no_file_starts_the_ai_step(self):
        with patch('apps.buying.services.manifest_upload.propose_manifest_template_with_ai') as ai, \
                patch('apps.buying.services.manifest_upload.process_manifest_upload') as loader:
            r = self.send_lot_manifest('00000000000000000000a001', self.other)
            again = self.send_lot_manifest('00000000000000000000a001', self.other)
            by_owner = self.send_lot_manifest('00000000000000000000a001', self.other + b'Kettle,1,20\r\n', client=self.boss)
        ai.assert_not_called()
        loader.assert_not_called()
        self.assertEqual((r.status_code, r.data['status']), (200, 'held'), r.data)
        self.assertIn('holds the file', r.data['detail'])
        self.assertEqual(again.data['status'], 'duplicate')
        self.assertEqual(by_owner.data['status'], 'held')  # a sent file never starts it, whoever sends it
        held = IntakeUpload.objects.get(pk=r.data['upload_id'])
        self.assertTrue(held.raw)
        self.assertEqual((ManifestRow.objects.count(), ManifestTemplate.objects.filter(marketplace=self.costco).count()), (0, 1))
        files = {u['id']: u for u in self.boss.get('/api/buying/intake/uploads/').data['uploads']}
        self.assertEqual((files[held.pk]['status'], files[held.pk]['subject']), ('held', '00000000000000000000a001'))

    def test_the_owners_click_learns_the_layout_and_loads_the_held_file(self):
        held_id = self.send_lot_manifest('00000000000000000000a001', self.other).data['upload_id']
        path = f'/api/buying/intake/uploads/{held_id}/learn-layout/'
        emp = APIClient()
        emp.force_authenticate(_staff())
        self.assertEqual(self.grok.post(path).status_code, 401)  # the token is not read on a click
        self.assertEqual(emp.post(path).status_code, 403)
        self.assertEqual(IntakeUpload.objects.get(pk=held_id).status, 'held')

        def learn(stub, marketplace, columns, rows, *, auction_id):
            stub.column_map = {'title': 'Thing', 'quantity': ['How Many'], 'retail_value': ['Each']}
            stub.is_reviewed = True
            stub.save()
            return True

        with patch('apps.buying.services.manifest_upload.propose_manifest_template_with_ai', side_effect=learn) as ai, \
                patch('apps.core.services.llm_router.is_provider_configured', return_value=True):
            r = self.boss.post(path)
        ai.assert_called_once()
        self.assertEqual((r.status_code, r.data['status'], r.data['counts']['lines']), (200, 'loaded', 1), r.data)
        row = ManifestRow.objects.get(auction=self.lot)
        self.assertEqual((row.title, row.quantity, row.retail_value), ('Blender', 2, Decimal('49.99')))
        self.assertEqual(self.boss.post(path).status_code, 400)  # not waiting any more

    def test_a_click_that_cannot_work_out_the_layout_leaves_the_file_held(self):
        held_id = self.send_lot_manifest('00000000000000000000a001', self.other).data['upload_id']
        with patch('apps.buying.services.manifest_upload.propose_manifest_template_with_ai', return_value=False), \
                patch('apps.core.services.llm_router.is_provider_configured', return_value=True):
            r = self.boss.post(f'/api/buying/intake/uploads/{held_id}/learn-layout/')
        self.assertEqual(r.status_code, 400)
        held = IntakeUpload.objects.get(pk=held_id)
        self.assertEqual((held.status, bool(held.raw)), ('held', True))
        self.assertIn('could not work out', held.errors[0]['reason'])
        self.assertEqual(ManifestRow.objects.count(), 0)

    def test_a_held_file_is_not_needed_once_the_lot_has_its_manifest(self):
        held_id = self.send_lot_manifest('00000000000000000000a001', self.other).data['upload_id']
        self.send_lot_manifest('00000000000000000000a001', self.csv)
        r = self.boss.post(f'/api/buying/intake/uploads/{held_id}/learn-layout/')
        self.assertEqual((r.status_code, r.data['status']), (200, 'skipped'))
        self.assertEqual(ManifestRow.objects.filter(auction=self.lot).count(), 3)


class BidsFileTests(FeedBase):
    def send_export(self):
        return self.send('bids', (EXPORT / 'bids.json').read_bytes())

    def test_groks_bids_file_loads_as_sent(self):
        r = self.send_export()
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['status'], r.data['counts']['new'], r.data['counts']['rejected']), ('loaded', 3, 0), r.data)
        self.assertEqual(r.data['errors'], [])  # close_time and listing_url are read past
        won = IntakeBid.objects.get(listing_id='00000000000000000000b001')
        self.assertEqual((won.key, won.seller, won.max_bid, won.winning_bid, won.result, won.close_date.isoformat()),
                         ('00000000000000000000b001', 'Target', Decimal('27000.00'), Decimal('25600.00'), 'won', '2025-08-02'))
        lost = IntakeBid.objects.filter(result='lost').order_by('close_date').first()
        self.assertTrue(lost.key.startswith('h:'))  # B-Stock shows no listing id on a lost bid
        self.assertEqual((lost.listing_id, lost.winning_bid, lost.max_bid), ('', None, Decimal('3150.00')))

    def test_same_file_twice_and_a_changed_result(self):
        self.send_export()
        self.assertEqual(self.send_export().data['status'], 'duplicate')
        bids = json.loads((EXPORT / 'bids.json').read_text(encoding='utf-8'))
        bids[0]['my_max_bid'] = 3300
        r = self.send('bids', {'bids': bids})
        self.assertEqual((r.data['counts']['changed'], r.data['counts']['same'], r.data['counts']['new']), (1, 2, 0), r.data)
        self.assertEqual(IntakeBid.objects.count(), 3)

    def test_bad_bids_are_refused_with_the_reason(self):
        r = self.send('bids', [
            {'title': 'no id and no date', 'seller': 'Target', 'result': 'lost'},
            {'listing_id': 'abc123', 'result': 'maybe'},
            {'listing_id': 'abc124', 'my_max_bid': 'lots'},
            {'listing_id': 'abc125', 'my_max_bid': 500, 'result': 'Won', 'card_number': 'x'},
        ])
        self.assertEqual((r.data['status'], r.data['counts']['new'], r.data['counts']['rejected']), ('partly', 1, 3), r.data)
        self.assertIn('card_number', r.data['errors'][-1]['reason'])
        self.assertNotIn("'x'", str(r.data))

    def test_bids_are_shown_and_change_nothing_in_dash(self):
        lot = Auction.objects.create(
            marketplace=self.target, external_id='00000000000000000000b001', title='Truckload', max_bid=Decimal('26000'),
        )
        po = PurchaseOrder.objects.create(vendor=self.cst, order_number='TRGET-AAA-0001', ordered_date=timezone.localdate())
        Auction.objects.filter(pk=lot.pk).update(purchase_order=po)
        self.send_export()
        lot.refresh_from_db()
        self.assertEqual(lot.max_bid, Decimal('26000.00'))
        self.assertEqual((Outcome.objects.count(), Bid.objects.count()), (0, 0))
        page = self.boss.get('/api/buying/intake/bids/').data
        self.assertEqual(page['counts'], {
            'bids': 3, 'won': 1, 'lost': 2, 'win_rate': 33, 'last_file_at': page['counts']['last_file_at'],
        })
        self.assertEqual([b['close_date'] for b in page['bids']], ['2026-12-09', '2025-08-02', '2025-08-01'])
        won = page['bids'][1]
        self.assertEqual((won['auction_id'], won['dash_max'], won['po_number'], won['winning_bid']),
                         (lot.pk, '26000.00', 'TRGET-AAA-0001', '25600.00'))
        self.assertEqual((page['bids'][0]['auction_id'], page['bids'][0]['po_number']), (None, ''))

    def test_a_win_names_its_order_and_then_its_po(self):
        self.send_orders([_order(listing_id='00000000000000000000b001')])
        self.send_export()
        won = next(b for b in self.boss.get('/api/buying/intake/bids/').data['bids'] if b['result'] == 'won')
        self.assertEqual((won['po_id'], won['po_number'], won['auction_id']), (None, 'C5TC0-OE0-KPFE', None))
        made = self.boss.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/create-po/').data
        won = next(b for b in self.boss.get('/api/buying/intake/bids/').data['bids'] if b['result'] == 'won')
        self.assertEqual((won['po_id'], won['po_number']), (made['po_id'], 'C5TC0-OE0-KPFE'))


class FeedTokenTests(FeedBase):
    def test_token_sends_files_and_never_reads_the_page_views(self):
        self.assertEqual(self.send('lots', [_lot()]).status_code, 200)
        self.assertEqual(self.send('bids', (EXPORT / 'bids.json').read_bytes()).status_code, 200)
        for path in ('lots', 'bids'):
            page = self.grok.get(f'/api/buying/intake/{path}/')
            self.assertIn(page.status_code, (401, 403))
            self.assertNotIn(path, page.data)

    def test_no_token_and_plain_staff_cannot_send_and_staff_see_the_views(self):
        emp = APIClient()
        emp.force_authenticate(_staff())
        for path, body in (('lots', [_lot()]), ('bids', [{'listing_id': 'abc', 'result': 'won'}])):
            self.assertEqual(self.send(path, body, client=APIClient()).status_code, 401)
            self.assertEqual(self.send(path, body, client=emp).status_code, 403)
            self.assertEqual(emp.get(f'/api/buying/intake/{path}/').status_code, 200)
        self.assertEqual(self.send_lot_manifest('abc', client=APIClient()).status_code, 401)
        self.assertEqual(self.send_lot_manifest('abc', client=emp).status_code, 403)
        self.assertEqual((IntakeUpload.objects.count(), Auction.objects.count(), IntakeBid.objects.count()), (0, 0, 0))

    def test_the_token_opens_only_the_read_and_the_five_posts(self):
        """Every intake route, by token: `have` and the five POSTs answer; every other one refuses it."""
        self.send_orders([_order()])
        self.send('lots', [_lot('00000000000000000000a001')])
        held = self.send_lot_manifest('00000000000000000000a001', b'Thing,How Many\r\nBlender,2\r\n').data['upload_id']
        base = '/api/buying/intake/'
        self.assertEqual(self.grok.get(base + 'have/').status_code, 200)
        opened = {
            'orders/': self.send_orders([_order(carrier='XPO')]).status_code,
            'orders/C5TC0-OE0-KPFE/manifest/': self.send_manifest().status_code,
            'lots/': self.send('lots', [_lot('00000000000000000000a001', current_bid=1400)]).status_code,
            'lots/00000000000000000000a001/manifest/': self.send_lot_manifest(
                '00000000000000000000a001', (EXPORT / 'manifest_costco.csv').read_bytes()).status_code,
            'bids/': self.send('bids', (EXPORT / 'bids.json').read_bytes()).status_code,
        }
        self.assertEqual(set(opened.values()), {200}, opened)
        refused = {
            'GET orders/': self.grok.get(base + 'orders/'),
            'GET uploads/': self.grok.get(base + 'uploads/'),
            'GET lots/': self.grok.get(base + 'lots/'),
            'GET bids/': self.grok.get(base + 'bids/'),
            'POST create-po': self.grok.post(base + 'orders/C5TC0-OE0-KPFE/create-po/'),
            'POST apply': self.grok.post(base + 'orders/C5TC0-OE0-KPFE/apply/'),
            'POST learn-layout': self.grok.post(base + f'uploads/{held}/learn-layout/'),
            'POST have/': self.grok.post(base + 'have/'),
        }
        for name, answer in refused.items():
            self.assertIn(answer.status_code, (401, 403, 405), name)
            self.assertNotIn('orders', answer.data or {}, name)
        self.assertEqual(PurchaseOrder.objects.count(), 0)
        # The routes above are every intake route there is: a new one must be added here.
        from apps.buying import urls

        routes = sorted(str(p.pattern) for p in urls.urlpatterns if str(p.pattern).startswith('intake/'))
        self.assertEqual(routes, [
            'intake/bids/', 'intake/have/', 'intake/lots/', 'intake/lots/<str:listing_id>/manifest/', 'intake/orders/',
            'intake/orders/<str:order_number>/apply/', 'intake/orders/<str:order_number>/create-po/',
            'intake/orders/<str:order_number>/manifest/', 'intake/uploads/', 'intake/uploads/<int:upload_id>/learn-layout/',
        ])

    def test_owner_signed_in_can_send_a_file_too(self):
        r = self.send('lots', [_lot()], client=self.boss)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(IntakeUpload.objects.get().via, 'sign_in')


class PruneTests(FeedBase):
    def age(self, upload_id, days):
        IntakeUpload.objects.filter(pk=upload_id).update(received_at=timezone.now() - timedelta(days=days))

    def test_refused_and_old_loaded_files_lose_their_text_and_keep_their_log(self):
        bad = self.send('lots', '{not json').data
        refused = IntakeUpload.objects.get(status='rejected')
        fresh = self.send('lots', [_lot()]).data['upload_id']
        old = self.send('bids', (EXPORT / 'bids.json').read_bytes()).data['upload_id']
        almost = self.send_orders([_order()]).data['upload_id']
        self.age(refused.pk, 8)
        self.age(old, 31)
        self.age(almost, 29)
        out = intake_feeds.prune_raw()
        self.assertEqual((out['refused'], out['loaded']), (1, 1), (out, bad))
        refused.refresh_from_db()
        self.assertEqual((refused.raw, refused.status, bool(refused.errors), refused.size > 0), ('', 'rejected', True, True))
        kept = IntakeUpload.objects.get(pk=old)
        self.assertEqual((kept.raw, kept.status, len(kept.sha256), kept.counts['new']), ('', 'loaded', 64, 3))
        self.assertTrue(IntakeUpload.objects.get(pk=fresh).raw)
        self.assertTrue(IntakeUpload.objects.get(pk=almost).raw)
        # The same bids file again is still known as a repeat.
        self.assertEqual(self.send('bids', (EXPORT / 'bids.json').read_bytes()).data['status'], 'duplicate')

    def test_an_orders_held_manifest_is_kept_until_the_po_has_it(self):
        self.send_orders([_order()])
        held = self.send_manifest().data['upload_id']
        self.age(held, 100)
        self.assertEqual(intake_feeds.prune_raw()['order_manifests'], 0)
        self.assertTrue(IntakeUpload.objects.get(pk=held).raw)
        r = self.boss.post('/api/buying/intake/orders/C5TC0-OE0-KPFE/create-po/')
        self.assertEqual((r.status_code, r.data['manifest_note']), (200, ''), r.data)
        self.assertEqual(intake_feeds.prune_raw()['order_manifests'], 1)
        self.assertEqual(IntakeUpload.objects.get(pk=held).raw, '')
        self.assertTrue(PurchaseOrder.objects.get().manifest_id)
        have = self.grok.get('/api/buying/intake/have/').data
        self.assertEqual((have['orders_in_dash'][0]['manifest'], have['manifests_wanted']), (True, []))

    def test_a_held_manifest_nobody_claimed_is_let_go_and_asked_for_again(self):
        self.send_orders([_order()])
        held = self.send_manifest().data['upload_id']
        self.age(held, 181)
        self.assertEqual(intake_feeds.prune_raw()['order_manifests'], 1)
        self.assertEqual(IntakeUpload.objects.get(pk=held).raw, '')
        self.assertIsNone(IntakeOrder.objects.get().manifest_upload_id)
        self.assertEqual(self.grok.get('/api/buying/intake/have/').data['manifests_wanted'], ['C5TC0-OE0-KPFE'])
        again = self.send_manifest()
        self.assertEqual(again.data['status'], 'loaded', again.data)  # not "same file again"
        self.assertIsNotNone(IntakeOrder.objects.get().manifest_upload_id)

    def test_a_held_lot_manifest_loses_its_text_after_a_week_and_its_click_says_so(self):
        self.send('lots', [_lot('00000000000000000000a001')])
        held = self.send_lot_manifest('00000000000000000000a001', b'Thing,How Many\r\nBlender,2\r\n').data['upload_id']
        self.age(held, 8)
        self.assertEqual(intake_feeds.prune_raw()['lot_manifests'], 1)
        r = self.boss.post(f'/api/buying/intake/uploads/{held}/learn-layout/')
        self.assertEqual((r.status_code, r.data['code']), (400, 'gone'))
        # The same file sent again is held afresh, not called a repeat.
        again = self.send_lot_manifest('00000000000000000000a001', b'Thing,How Many\r\nBlender,2\r\n')
        self.assertEqual(again.data['status'], 'held')

    def test_the_trail_of_lot_changes_is_kept_90_days_and_the_making_row_for_good(self):
        self.send('lots', [_lot()])
        self.send('lots', [_lot(current_bid=1500)])
        IntakeLotChange.objects.update(at=timezone.now() - timedelta(days=91))
        self.assertEqual(intake_feeds.prune_raw()['lot_changes'], 1)
        self.assertEqual(list(IntakeLotChange.objects.values_list('made', flat=True)), [True])

    def test_a_lots_manifest_text_goes_a_week_after_it_loaded(self):
        self.send('lots', [_lot('00000000000000000000a001')])
        up = self.send_lot_manifest('00000000000000000000a001', (EXPORT / 'manifest_costco.csv').read_bytes()).data['upload_id']
        self.age(up, 6)
        self.assertEqual(intake_feeds.prune_raw()['lot_manifests'], 0)
        self.age(up, 8)
        self.assertEqual(intake_feeds.prune_raw()['lot_manifests'], 1)
        self.assertEqual(ManifestRow.objects.count(), 3)
