"""The daily buying round: orders in, preprocess them, manifests, lots; once a day, one at a time, never signs in."""
from __future__ import annotations

import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.buying.models import (
    Auction, BuyingRun, IntakeOrder, ManifestPullJob, ManifestRow, Marketplace, Outcome, WatchlistEntry,
)
from apps.buying.services import bstock_calls, bstock_orders, daily_buying, live_lots, lot_review, manifest_pull
from apps.buying.services.bstock_token_store import save_token
from apps.buying.services.scraper import BStockUnavailable, ManifestFetch
from apps.buying.tests.test_bstock_orders import ORDERS, _api_line, _jwt, _Resp
from apps.buying.tests.test_bstock_orders import _order as _list_order
from apps.buying.tests.test_intake import IntakeBase, _order, _owner, _staff
from apps.core.models import AppSetting, S3File
from apps.inventory.models import Item, Product, PurchaseOrder, Vendor
from apps.prep_steps.models import PrepRun

OK = {'status': 'ok', 'text': 'fine', 'notes': []}


def steps(**over):
    """The four steps, stubbed."""
    return patch.dict(daily_buying._RUNNERS, {name: over.get(name, lambda user: dict(OK)) for name in daily_buying.STEPS})


def central(hour, day=5):
    return timezone.make_aware(datetime(2026, 1, day, hour, 5))


class DueTests(TestCase):
    def test_once_a_day_from_six_and_only_the_lots_at_other_hours(self):
        with steps(), patch.object(daily_buying, 'step_lots', return_value=dict(OK)) as lots:
            self.assertEqual(daily_buying.run_due(central(5)), 'Lots: fine')
            self.assertFalse(BuyingRun.objects.exists())
            with patch.object(daily_buying.timezone, 'now', return_value=central(6)):
                self.assertIn('orders: fine', daily_buying.run_due())
            self.assertEqual(lots.call_count, 1)
            self.assertEqual(daily_buying.run_due(central(7)), 'Lots: fine')
        self.assertEqual(BuyingRun.objects.get().trigger, BuyingRun.TRIGGER_DAILY)
        with steps(), patch.object(daily_buying.timezone, 'now', return_value=central(9, day=6)):
            daily_buying.run_due()  # the 6 AM job never came: the next one does the day
        self.assertEqual(BuyingRun.objects.count(), 2)

    def test_the_owners_own_run_does_not_use_up_the_day(self):
        with steps():
            daily_buying.run_now(BuyingRun.TRIGGER_BUTTON)
            with patch.object(daily_buying.timezone, 'now', return_value=timezone.now().replace(hour=20)):
                daily_buying.run_due()
        self.assertEqual({r.trigger for r in BuyingRun.objects.all()}, {'button', 'daily'})

    def test_switched_off_only_run_now_does_a_round(self):
        AppSetting.objects.create(key='buying_daily_off', value=True)
        with steps(), patch.object(daily_buying, 'step_lots', return_value=dict(OK)):
            self.assertEqual(daily_buying.run_due(central(9)), 'Lots: fine')
            self.assertFalse(BuyingRun.objects.exists())
            daily_buying.run_now(BuyingRun.TRIGGER_BUTTON)
        self.assertEqual(BuyingRun.objects.count(), 1)
        self.assertTrue(daily_buying.payload()['off'])

    def test_the_page_knows_why_its_prices_are_old(self):
        self.assertEqual(daily_buying.payload()['calls'], {'off': False, 'paused_until': None})
        bstock_calls.start_backoff()
        AppSetting.objects.update_or_create(key='buying_bstock_calls_off', defaults={'value': True})
        calls = daily_buying.payload()['calls']
        self.assertTrue(calls['off'])
        self.assertGreater(calls['paused_until'], timezone.now().isoformat())

    def test_a_round_that_died_is_done_again_the_next_hour_three_times_at_most(self):
        six = central(6)
        BuyingRun.objects.create(trigger=BuyingRun.TRIGGER_DAILY, started_at=six, heartbeat_at=six)  # the dyno stopped in it
        with steps(), patch.object(daily_buying, 'step_lots', return_value=dict(OK)):
            self.assertEqual(daily_buying.run_due(six + timedelta(minutes=2)), 'Lots: fine')  # it may still be alive
            with patch.object(daily_buying.timezone, 'now', return_value=central(7)):
                self.assertIn('orders: fine', daily_buying.run_due())
            self.assertEqual(daily_buying.run_due(central(8)), 'Lots: fine')
            BuyingRun.objects.update(finished_at=None)
            BuyingRun.objects.create(trigger=BuyingRun.TRIGGER_DAILY, started_at=central(8), heartbeat_at=central(8))
            self.assertEqual(daily_buying.run_due(central(9)), 'Lots: fine')
        self.assertEqual(BuyingRun.objects.count(), 3)


class RunTests(TestCase):
    def test_a_failed_step_is_recorded_and_the_rest_still_run(self):
        def boom(user):
            raise RuntimeError('no such truck')

        with steps(prep=boom):
            run = daily_buying.run_now()
        self.assertIsNotNone(run.finished_at)
        self.assertEqual(run.steps['prep'], {'status': 'failed', 'text': 'Failed', 'notes': ['no such truck']})
        self.assertEqual([s['name'] for s in daily_buying.payload()['run']['steps']], ['orders', 'prep', 'manifests', 'lots'])
        self.assertEqual(run.steps['lots']['status'], 'ok')

    def test_one_round_at_a_time_and_a_dead_one_does_not_block(self):
        now = timezone.now()
        live = BuyingRun.objects.create(trigger='login', started_at=now, heartbeat_at=now)
        with steps():
            self.assertEqual(daily_buying.run_now().pk, live.pk)
            self.assertTrue(daily_buying.payload()['run']['running'])
            BuyingRun.objects.update(heartbeat_at=now - timedelta(minutes=30))
            self.assertFalse(daily_buying.payload()['run']['running'])
            self.assertNotEqual(daily_buying.run_now().pk, live.pk)

    def test_a_long_step_keeps_its_round_alive(self):
        run = BuyingRun.objects.create(trigger='daily', started_at=timezone.now(), heartbeat_at=timezone.now())
        beats = []
        with patch.object(daily_buying, 'PULSE_SECONDS', 0.01), patch.object(daily_buying.connections, 'close_all'), \
                patch.object(daily_buying, 'BuyingRun') as model:
            model.objects.filter.return_value.update.side_effect = lambda **kw: beats.append(kw)
            with daily_buying._pulse(run):
                for _ in range(200):
                    if len(beats) > 1:
                        break
                    time.sleep(0.01)
        self.assertGreater(len(beats), 1)
        self.assertEqual(set(beats[0]), {'heartbeat_at'})
        n = len(beats)
        time.sleep(0.05)
        self.assertLessEqual(len(beats), n + 1)  # it stops with the round

    def test_a_login_sent_while_a_round_ran_without_one_gets_its_own(self):
        owner = _owner()
        ran = []

        def orders(user):
            ran.append(user)
            if len(ran) == 1:
                save_token(_jwt(), user=owner)  # his tap lands a moment after this step looked
                return {**OK, 'status': 'needs_login'}
            return dict(OK)

        with steps(orders=orders):
            daily_buying.run_now()
        self.assertEqual(ran, [None, owner])
        self.assertEqual([r.trigger for r in BuyingRun.objects.order_by('pk')], ['daily', 'login'])
        with steps(orders=lambda user: {**OK, 'status': 'needs_login'}):
            daily_buying.run_now()  # an older login that B-Stock refused: no second round
        self.assertEqual(BuyingRun.objects.count(), 3)

    def test_a_round_without_a_login_shows_what_the_last_real_one_did(self):
        lost = {
            'status': 'failed', 'text': '1 order added, 1 not added', 'orders': [{'id': 5, 'order_number': 'TRGET-ABC-0001'}],
            'notes': ['ZZZZZ-OAB-0001: Dash does not know this seller.'],
        }
        no_login = {'status': 'needs_login', 'text': 'B-Stock not checked', 'notes': []}
        blank = {'status': 'needs_login', 'text': 'No manifests pulled', 'notes': []}

        def shown(name):
            return next(s for s in daily_buying.payload()['run']['steps'] if s['name'] == name)

        with steps(orders=lambda u: dict(no_login), manifests=lambda u: dict(blank)):
            daily_buying.run_now()
        self.assertEqual(shown('orders'), {'name': 'orders', **no_login})  # nothing before it to show
        with steps(orders=lambda u: dict(lost), manifests=lambda u: {**OK, 'text': '9 manifests pulled'}):
            real = daily_buying.run_now()
        with steps(orders=lambda u: dict(no_login), manifests=lambda u: dict(blank)):
            daily_buying.run_now()
        self.assertEqual(shown('orders'), {'name': 'orders', **lost, 'at': real.started_at.isoformat()})
        self.assertEqual((shown('manifests')['status'], shown('manifests')['text']), ('needs_login', '9 manifests pulled'))
        # What this round did itself is never covered by an older one.
        with steps(orders=lambda u: {**no_login, 'text': '1 order added'}):
            daily_buying.run_now()
        self.assertEqual((shown('orders')['text'], 'at' in shown('orders')), ('1 order added', False))
        # Once that order has its PO and manifest there is nothing left to say.
        vendor = Vendor.objects.create(code='ZZZZZ', name='Newell', vendor_type='liquidation')
        PurchaseOrder.objects.create(vendor=vendor, order_number='ZZZZZ-OAB-0001', ordered_date=timezone.localdate(),
                                     manifest=S3File.objects.create(key='m.csv', filename='m.csv', size=1))
        with steps(orders=lambda u: dict(no_login)):
            daily_buying.run_now()
        self.assertEqual(shown('orders')['text'], 'B-Stock not checked')

    def test_the_command(self):
        with steps():
            call_command('daily_buying', verbosity=0)
        self.assertEqual(BuyingRun.objects.count(), 1)


class OrderStepTests(IntakeBase):
    """With real parts: Grok's held orders, B-Stock's orders list, the PO, its lot, Preprocessing."""

    def lot(self, **kw):
        mp = Marketplace.objects.update_or_create(slug='costco', defaults={'name': 'Costco', 'is_active': True})[0]
        a = Auction.objects.create(**{
            'marketplace': mp, 'external_id': 'x', 'title': 'x', 'end_time': timezone.now() - timedelta(days=1),
            'current_price': Decimal('900'), **kw,
        })
        WatchlistEntry.objects.create(auction=a)
        return a

    def test_no_login_groks_orders_come_in_tied_to_their_lot_and_preprocessed(self):
        self.send_orders([_order(), _order('ZZZZZ-AAA-0001', seller='Nobody We Know')])
        self.send_manifest()
        won = self.lot(external_id='6b16e472aa')
        with patch('apps.buying.services.bstock_orders.requests.get') as get:
            out = daily_buying.step_orders(self.owner)
        get.assert_not_called()
        self.assertEqual((out['status'], out['text'], out['added']), ('needs_login', '1 order added, 1 not added', ['C5TC0-OE0-KPFE']))
        self.assertEqual(len(out['notes']), 1)  # the seller nobody knows is a note, not a stop
        po = PurchaseOrder.objects.get()
        self.assertEqual(out['orders'], [{'id': po.pk, 'order_number': 'C5TC0-OE0-KPFE'}])  # the page links to it
        won.refresh_from_db()
        self.assertEqual(won.purchase_order_id, po.pk)
        outcome = Outcome.objects.get(auction=won)
        self.assertEqual((outcome.win, outcome.hammer_price, outcome.total_cost), (True, Decimal('1000.00'), Decimal('1553.44')))
        self.assertEqual(WatchlistEntry.objects.get(auction=won).status, 'won')

        prep = daily_buying.step_prep(self.owner)
        self.assertEqual((prep['status'], prep['text']), ('ok', '1 truck preprocessed'))
        run = PrepRun.objects.get(purchase_order=po)
        self.assertEqual(run.lines.count(), 2)
        self.assertIsNone(PurchaseOrder.objects.get().finalized_at)  # it stops before Send
        self.assertEqual(daily_buying.step_prep(self.owner)['text'], 'Nothing to preprocess')
        self.assertEqual(daily_buying.step_orders(self.owner)['text'], '1 order not added')
        IntakeOrder.objects.filter(order_number__startswith='ZZZZZ').delete()
        self.assertEqual(daily_buying.step_orders(self.owner)['text'], 'B-Stock not checked')

    def _lines(self, lot, *retails):
        for n, retail in enumerate(retails, 1):
            ManifestRow.objects.create(
                auction=lot, row_number=n, title=f'Item {n}', quantity=2, retail_value=Decimal(retail),
                raw_data={'Item Description': f'Item {n}', 'Qty': '2', 'Unit Retail': str(retail)},
            )

    def test_the_manifest_of_the_lot_he_won_goes_on_its_po(self):
        """He dropped it before he bid; no login and no file from Grok."""
        won = self.lot(external_id='6b16e472aa', total_retail_value=Decimal('200'))
        self._lines(won, 60, 40)
        self.send_orders([_order()])
        out = daily_buying.step_orders(self.owner)
        self.assertEqual((out['text'], out['manifests'], out['notes']), ('1 order added, 1 manifest added', ['C5TC0-OE0-KPFE'], []))
        po = PurchaseOrder.objects.get()
        self.assertEqual((po.manifest_row_count, po.item_count, po.retail_value), (2, 4, Decimal('200.00')))
        self.assertEqual(daily_buying.step_prep(self.owner)['text'], '1 truck preprocessed')
        self.assertEqual(daily_buying.step_orders(self.owner)['manifests'], [])

    def test_a_manifest_dash_pulled_goes_on_the_po_in_b_stocks_columns(self):
        """The pulled lines are API records: Preprocessing must get titles, brands and retail, not their keys."""
        won = self.lot(external_id='6b16e472aa', total_retail_value=Decimal('119.96'))
        manifest_pull.save_api_manifest(won, [_api_line(1), _api_line(2)])
        self.send_orders([_order()])
        self.assertEqual(daily_buying.step_orders(self.owner)['text'], '1 order added, 1 manifest added')
        self.assertEqual(daily_buying.step_prep(self.owner)['text'], '1 truck preprocessed')
        po = PurchaseOrder.objects.get()
        self.assertEqual(po.manifest_headers[:4], ['Lot ID', 'Item Description', 'Qty', 'Unit Retail'])
        self.assertEqual((po.item_count, po.retail_value), (4, Decimal('119.96')))
        line = PrepRun.objects.get(purchase_order=po).lines.order_by('pk').first()
        self.assertEqual((line.title, line.brand, line.retail), ('Dash Popcorn Maker 1', 'Dash', Decimal('29.99')))
        self.assertIsNotNone(line.price)

    def test_a_manifest_that_is_not_the_lots_stays_off_its_po(self):
        won = self.lot(external_id='6b16e472aa', total_retail_value=Decimal('900'))
        self._lines(won, 60, 40)
        self.send_orders([_order()])
        out = daily_buying.step_orders(self.owner)
        self.assertEqual((out['text'], out['manifests'], len(out['notes'])), ('1 order added', [], 1))
        self.assertIsNone(PurchaseOrder.objects.get().manifest_id)

    def test_with_a_login_the_orders_list_is_read_once_and_known_orders_are_tied_to_their_lots(self):
        save_token(_jwt())
        PurchaseOrder.objects.create(vendor=self.cst, order_number='C5TC0-OAA-AGGH', status='delivered',
                                     ordered_date=timezone.localdate(), purchase_cost=Decimal('1055'))
        old, new = self.lot(external_id='o', lot_id='lot-old'), self.lot(external_id='n', lot_id='lot-owa')
        fetch = ManifestFetch(items=[_api_line(1)], total=1, api_calls=1, complete=True)
        with patch('apps.buying.services.bstock_orders.requests.get', return_value=_Resp(200, ORDERS)) as get, \
                patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', return_value=fetch):
            out = daily_buying.step_orders(self.owner)
        self.assertEqual(get.call_count, 2)  # the list, and the lot of the PO that had no manifest
        self.assertEqual((out['status'], out['text']), ('ok', '2 orders added, 1 manifest added'))
        old.refresh_from_db()
        new.refresh_from_db()
        self.assertEqual(old.purchase_order.order_number, 'C5TC0-OAA-AGGH')
        self.assertEqual(new.purchase_order.order_number, 'C5TC0-OE0-KPFE')

    def test_a_manifest_that_came_after_its_order_goes_on_the_po(self):
        self.send_orders([_order(), _order('C5TC0-OEN-0QGE', listing_id='other')])
        first = daily_buying.step_orders(self.owner)
        self.assertEqual(len(first['added']), 2)
        [note] = first['notes']  # the same reason for both: one line
        self.assertRegex(note, r'^C5TC0-OE[0N]-\w{4}, C5TC0-OE[0N]-\w{4}: ')
        self.assertEqual(daily_buying.step_prep(self.owner)['text'], 'Nothing to preprocess')
        self.send_manifest()
        out = daily_buying.step_orders(self.owner)
        self.assertEqual((out['text'], out['manifests'], out['notes']), ('1 manifest added', ['C5TC0-OE0-KPFE'], []))
        self.assertEqual(daily_buying.step_prep(self.owner)['text'], '1 truck preprocessed')
        self.assertEqual(daily_buying.step_orders(self.owner)['manifests'], [])
        # A truck already in Processing is never touched.
        PurchaseOrder.objects.filter(order_number='C5TC0-OEN-0QGE').update(finalized_at=timezone.now())
        self.send_manifest('C5TC0-OEN-0QGE')
        self.assertEqual(daily_buying.step_orders(self.owner)['manifests'], [])
        self.assertEqual(IntakeOrder.objects.filter(manifest_upload__isnull=False).count(), 2)

    def test_with_a_login_b_stock_is_asked_for_the_missing_manifest(self):
        save_token(_jwt())
        PurchaseOrder.objects.create(vendor=self.cst, order_number='C5TC0-OAA-AGGH', status='ordered', ordered_date=timezone.localdate())
        body = {'orders': [o for o in ORDERS['orders'] if o['formattedPrettyId'] == 'C5TC0-OAA-AGGH']}
        fetch = ManifestFetch(items=[_api_line(1)], total=1, api_calls=1, complete=True)
        with patch('apps.buying.services.bstock_orders.requests.get', return_value=_Resp(200, body)), \
                patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', return_value=fetch) as pull:
            out = daily_buying.step_orders(self.owner)
        self.assertEqual((out['status'], out['text']), ('ok', '1 manifest added'))
        self.assertEqual(pull.call_args.args[0], 'lot-old')
        self.assertEqual(daily_buying.step_prep(self.owner)['text'], '1 truck preprocessed')

    def test_a_seller_dash_does_not_know_is_a_note_never_a_new_vendor(self):
        save_token(_jwt())
        before = Vendor.objects.count()
        body = {'orders': [_list_order('ZZZZZ-OAB-0001', 'A lot', 100, 10, 115, 'lot-z', fee=5, storefront='nobody',
                                       created=timezone.now().isoformat())]}
        with patch('apps.buying.services.bstock_orders.requests.get', return_value=_Resp(200, body)), \
                patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', side_effect=ValueError('none')):
            out = daily_buying.step_orders(self.owner)
            self.assertEqual((out['status'], out['text'], len(out['notes'])), ('failed', '1 order not added', 1))
            self.assertIn('Add a vendor with the code ZZZZZ.', out['notes'][0])
            self.assertEqual((PurchaseOrder.objects.count(), Vendor.objects.count()), (0, before))
            newell = Vendor.objects.create(code='ZZZZZ', name='Newell', vendor_type='liquidation')
            self.assertEqual(daily_buying.step_orders(self.owner)['added'], ['ZZZZZ-OAB-0001'])
        self.assertEqual(PurchaseOrder.objects.get().vendor, newell)

    def test_one_order_dash_cannot_read_never_stops_the_next(self):
        save_token(_jwt())
        body = {'orders': [_list_order(f'C5TC0-{x}-0001', 'A lot', 100, 50, 150, f'lot-{x}', created=timezone.now().isoformat()) for x in ('BAD', 'GUD')]}
        real = bstock_orders.make_po

        def one_breaks(order, **kw):
            if 'BAD' in order['order_number']:
                raise bstock_orders.OrdersError('Purchase is missing.', code='bad_order')
            return real(order, **kw)

        fetch = ManifestFetch(items=[_api_line(1)], total=1, api_calls=1, complete=True)
        with patch('apps.buying.services.bstock_orders.requests.get', return_value=_Resp(200, body)), \
                patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', return_value=fetch), \
                patch.object(bstock_orders, 'make_po', side_effect=one_breaks):
            out = daily_buying.step_orders(self.owner)
        self.assertEqual((out['status'], out['text']), ('failed', '1 order added, 1 not added'))
        self.assertEqual((out['added'], out['notes']), (['C5TC0-GUD-0001'], ['C5TC0-BAD-0001: Purchase is missing.']))

    def test_a_po_with_items_keeps_its_costs(self):
        """A late manifest changes the retail total that every item's cost is a share of."""
        self.send_orders([_order()])
        daily_buying.step_orders(self.owner)
        Item.objects.create(sku='ITMT1', product=Product.objects.create(title='Doll'), purchase_order=PurchaseOrder.objects.get(), price=Decimal('5'))
        self.send_manifest()
        self.assertEqual(daily_buying.step_orders(self.owner)['manifests'], [])
        self.assertEqual(bstock_orders._no_manifest(['c5tc0-oe0-kpfe']), set())

    def test_paused_half_way_every_order_still_comes_in_and_the_reason_is_said_once(self):
        save_token(_jwt())
        now = timezone.now().isoformat()
        orders = [_list_order(f'C5TC0-AAA-{n:04d}', f'2 Pallets of Toys {n}', 100, 10, 113, f'lot-{n}', fee=3, retail=500, created=now) for n in range(5)]
        got = {'orders': orders + orders[:1] * 45}  # a full page, so there is a second one
        limited = BStockUnavailable('B-Stock is rate limiting right now.')
        with patch.object(bstock_orders, 'PAGE_GAP_SECONDS', 0), \
                patch('apps.buying.services.bstock_orders.requests.get', side_effect=[_Resp(200, got), _Resp(500, {})]), \
                patch('apps.buying.services.bstock_orders.scraper.fetch_manifest_items', side_effect=limited) as pull:
            out = daily_buying.step_orders(self.owner)
        self.assertEqual(pull.call_count, 1)
        self.assertEqual((out['status'], out['text']), ('ok', '4 orders added'))  # the page's last order waits for its other records
        self.assertEqual(len(out['notes']), 3, out['notes'])
        self.assertIn('did not return the older orders', out['notes'][0])
        self.assertTrue(out['notes'][2].startswith('C5TC0-AAA-0002, C5TC0-AAA-0003, C5TC0-AAA-0004: '), out['notes'])

    def test_a_refused_login_says_so(self):
        save_token(_jwt())
        with patch.object(bstock_orders, 'preview', side_effect=bstock_orders.OrdersError('Send it again.', code='no_login')):
            out = daily_buying.step_orders(self.owner)
        self.assertEqual((out['status'], out['notes']), ('needs_login', ['Send it again.']))
        with patch.object(bstock_orders, 'preview', side_effect=bstock_orders.OrdersError('Down.', code='bstock')):
            self.assertEqual(daily_buying.step_orders(self.owner)['status'], 'failed')

    def test_one_bad_manifest_never_stops_the_other_trucks(self):
        self.send_orders([_order(), _order('C5TC0-OEN-0QGE', listing_id='other')])
        self.send_manifest()
        self.send_manifest('C5TC0-OEN-0QGE')
        daily_buying.step_orders(self.owner)
        from apps.prep_steps.services import truck
        real = truck.start_final

        def one_breaks(order, **kw):
            if order.order_number == 'C5TC0-OE0-KPFE':
                raise ValueError('odd file')
            return real(order, **kw)

        with patch.object(truck, 'start_final', side_effect=one_breaks):
            out = daily_buying.step_prep(self.owner)
        self.assertEqual((out['status'], out['text'], out['notes']), ('failed', '1 truck preprocessed, 1 failed', ['C5TC0-OE0-KPFE: odd file']))

    def test_what_is_not_an_open_b_stock_truck_is_left_alone(self):
        self.send_orders([_order()])
        self.send_manifest()
        daily_buying.step_orders(self.owner)
        for change in ({'finalized_at': timezone.now()}, {'order_number': 'C5TC0-OE0-KPFE-PT'}, {'status': 'complete'},
                       {'ordered_date': timezone.localdate() - timedelta(days=61)}):
            with self.subTest(change=list(change)):
                keep = PurchaseOrder.objects.values(*change).get()
                PurchaseOrder.objects.update(**change)
                self.assertFalse(daily_buying._prep_orders().exists())
                PurchaseOrder.objects.update(**keep)
        self.assertTrue(daily_buying._prep_orders().exists())


class ManifestStepTests(TestCase):
    def setUp(self):
        cache.clear()
        for slug, name, needs in (('costco', 'Costco', True), ('target', 'Target', False)):
            Marketplace.objects.update_or_create(slug=slug, defaults={'name': name, 'is_active': True, 'requires_login': needs})

    def test_no_login_no_calls(self):
        with patch('apps.buying.services.pipeline.run_discovery') as search:
            out = daily_buying.step_manifests(None)
        search.assert_not_called()
        self.assertEqual((out['status'], out['text']), ('needs_login', 'No manifests pulled'))

    def test_costco_is_read_then_the_pages_own_list_is_pulled(self):
        save_token(_jwt())

        lots = [self.lot('a'), self.lot('b')]
        with patch('apps.buying.services.pipeline.run_discovery') as search, self.b_stock() as asked:
            out = self.step(lots)
        search.assert_called_once_with('costco')
        self.assertEqual((out['status'], out['text'], out['notes']), ('ok', '2 manifests pulled', []))
        self.assertEqual(asked, ['lot-a', 'lot-b'])
        self.assertEqual(ManifestPullJob.objects.get().auction_ids, [a.pk for a in lots])

    def lot(self, name):
        now = timezone.now()
        return Auction.objects.create(
            marketplace=Marketplace.objects.get(slug='target'), external_id=name, lot_id=f'lot-{name}', title=f'Lot {name}',
            url=f'https://bstock.com/x/{name}', status='open', end_time=now + timedelta(hours=9), last_listed_at=now, last_updated_at=now,
        )

    @contextmanager
    def b_stock(self, *, slow_after=None):
        """B-Stock as the real pull sees it: one line for each lot, no quote, no AI. Gives the lots it was asked for."""
        asked = []

        def fetch(lot_id, *, on_page=None, **kw):
            asked.append(lot_id)
            if slow_after is not None and len(asked) > slow_after:
                raise manifest_pull.JobDeadline()
            return ManifestFetch(items=[_api_line(1)], total=1, api_calls=1, complete=True)

        with patch.object(manifest_pull.scraper, 'fetch_manifest_items', side_effect=fetch), \
                patch.object(manifest_pull, 'try_refresh_shipping_quote', return_value=None), \
                patch.object(manifest_pull, 'map_categories_and_value', return_value=0):
            yield asked

    def step(self, wanted, *, sleep=lambda n: None):
        """The real manifests step and the real pull; ``sleep(n)`` is what happens while it waits the nth time."""
        naps = []

        def nap(seconds):
            if seconds == daily_buying.PULL_WAIT_SECONDS:
                naps.append(seconds)
                sleep(len(naps))
                self.assertLess(len(naps), 50, 'it never stops waiting')

        with patch('apps.buying.services.lot_review.review_live', return_value={'failed': 0}), \
                patch.object(live_lots, 'lots_to_pull', return_value=[a.pk for a in wanted]), \
                patch('time.sleep', side_effect=nap):
            return daily_buying.step_manifests(None)

    def tap(self, lot, **kw):
        """A Get manifest tap's pull at work on another dyno."""
        now = timezone.now()
        return ManifestPullJob.objects.create(**{
            'kind': ManifestPullJob.KIND_REQUESTS, 'status': 'running', 'runner': 'web', 'started_at': now, 'heartbeat_at': now,
            'auction_ids': [lot.pk], **kw,
        })

    def came_in(self, job, *lots):
        Auction.objects.filter(pk__in=[a.pk for a in lots]).update(manifest_pulled_at=timezone.now(), manifest_source='auto')
        ManifestPullJob.objects.filter(pk=job.pk).update(status='done', ok_count=len(lots), finished_at=timezone.now())

    def test_tapped_pulls_go_first_then_the_rounds_own_list(self):
        """Also one tapped while the round waits: it is newer than the round's start, but it is not the round's list."""
        save_token(_jwt())
        a, b, c, d = (self.lot(x) for x in 'abcd')
        taps = [self.tap(c)]

        def while_waiting(n):
            if n == 1:
                self.came_in(taps[0], c)
                taps.append(self.tap(d))
            else:
                self.came_in(taps[1], d)

        with patch('apps.buying.services.pipeline.run_discovery'), self.b_stock() as asked:
            out = self.step([a, b], sleep=while_waiting)
        self.assertEqual(asked, ['lot-a', 'lot-b'])
        self.assertEqual((out['status'], out['text'], out['notes']), ('ok', '4 manifests pulled', []))

    def test_an_older_list_it_finishes_first_counts_too(self):
        save_token(_jwt())
        a, b, c = (self.lot(x) for x in 'abc')
        ManifestPullJob.objects.create(status='queued', auction_ids=[c.pk], total=1)  # yesterday's, out of time
        with patch('apps.buying.services.pipeline.run_discovery'), self.b_stock() as asked:
            out = self.step([a, b])
        self.assertEqual(asked, ['lot-c', 'lot-a', 'lot-b'])
        self.assertEqual((out['status'], out['text'], out['notes']), ('ok', '3 manifests pulled', []))

    def test_a_pull_that_never_ends_is_said_and_what_came_in_counts(self):
        save_token(_jwt())
        a, c = self.lot('a'), self.lot('c')
        self.tap(c)
        with patch('apps.buying.services.pipeline.run_discovery'), self.b_stock() as asked, patch.object(daily_buying, 'PULL_MINUTES', 0):
            out = self.step([a])
            self.assertEqual((out['status'], out['text'], out['notes']), ('failed', 'No manifests pulled', ['Another pull was still at work.']))
            with patch.object(daily_buying.timezone, 'now', return_value=timezone.now() - timedelta(minutes=1)):
                Auction.objects.filter(pk=c.pk).update(manifest_pulled_at=timezone.now(), manifest_source='auto')
                out = self.step([a])
        self.assertEqual((out['status'], out['text']), ('ok', '1 manifest pulled'))
        self.assertEqual(out['notes'], ['Another pull was still at work.'])
        self.assertEqual(asked, [])
        self.assertEqual(ManifestPullJob.objects.count(), 1)

    def test_a_list_cut_short_says_what_is_left(self):
        save_token(_jwt())
        lots = [self.lot(x) for x in 'abc']
        with patch('apps.buying.services.pipeline.run_discovery'), self.b_stock(slow_after=1):
            out = self.step(lots)
        self.assertEqual((out['status'], out['text']), ('ok', '1 manifest pulled'))
        self.assertEqual(out['notes'], ['2 manifests still to pull; Dash goes on while the login lasts.'])
        self.assertEqual(ManifestPullJob.objects.get().status, 'queued')

    def test_calls_switched_off_is_a_failed_step_with_its_reason(self):
        save_token(_jwt())
        AppSetting.objects.update_or_create(key='buying_bstock_calls_off', defaults={'value': True})
        with patch('apps.buying.services.pipeline.run_discovery') as search:
            out = daily_buying.step_manifests(None)
        search.assert_not_called()
        self.assertEqual((out['status'], out['text'], len(out['notes'])), ('failed', 'No manifests pulled', 1))

    def test_nothing_wanted_starts_no_job(self):
        save_token(_jwt())
        with patch('apps.buying.services.pipeline.run_discovery', side_effect=RuntimeError('down')), \
                patch.object(live_lots, 'lots_to_pull', return_value=[]):
            out = daily_buying.step_manifests(None)
        self.assertEqual((out['text'], out['notes']), ('No manifests to pull', ['Costco lots not read: down']))
        self.assertFalse(ManifestPullJob.objects.exists())


class LotStepTests(TestCase):
    def test_our_sales_are_read_again_each_hour(self):
        cache.clear()
        with patch.object(lot_review, 'load_rates', return_value=lot_review.Rates()) as load:
            self.assertEqual(daily_buying.step_lots()['text'], '0 lots reviewed')
        self.assertEqual(load.call_args_list[0].kwargs, {'use_cache': False})


class ApiTests(APITestCase):
    url = '/api/buying/daily/'

    def test_a_login_starts_the_round_unless_it_is_switched_off(self):
        self.client.force_authenticate(_owner())
        with patch.object(daily_buying, 'start') as start, patch('apps.buying.services.manifest_requests.kick') as kick:
            self.client.post('/api/buying/bstock-login/', {'token': _jwt()}, format='json')
            self.assertEqual((start.call_count, kick.call_count), (1, 0))
            AppSetting.objects.create(key='buying_daily_off', value=True)
            self.client.post('/api/buying/bstock-login/', {'token': _jwt()}, format='json')
            self.assertEqual((start.call_count, kick.call_count), (1, 1))  # his Get manifest taps still run

    def test_staff_see_it_and_only_the_owner_runs_it(self):
        self.client.force_authenticate(_staff())
        r = self.client.get(self.url)
        self.assertEqual((r.status_code, r.data['run'], r.data['login']['connected']), (200, None, False))
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.client.force_authenticate(_owner())
        with patch.object(daily_buying.threading, 'Thread') as thread, self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(self.url)
            self.assertTrue(r.data['run']['running'])
            self.client.post(self.url)
        thread.assert_called_once()


class LinkTests(TestCase):
    def setUp(self):
        mp = Marketplace.objects.update_or_create(slug='target', defaults={'name': 'Target'})[0]
        self.lot = Auction.objects.create(marketplace=mp, external_id='x1', lot_id='L1', title='x', current_price=Decimal('800'))
        vendor = Vendor.objects.update_or_create(code='TRGET', defaults={'name': 'Target', 'vendor_type': 'liquidation'})[0]
        self.po = PurchaseOrder.objects.create(
            vendor=vendor, order_number='TRGET-ABC-1234', ordered_date=timezone.localdate(),
            purchase_cost=Decimal('810'), fees=Decimal('40'), shipping_cost=Decimal('200'), total_cost=Decimal('1050'),
        )

    def test_a_win_he_tapped_first_takes_the_orders_money(self):
        from apps.buying.services.won_to_po import link_order, record_win

        record_win(self.lot)
        self.assertFalse(Auction.objects.filter(purchase_order__isnull=False).exists())
        self.assertEqual(link_order(self.po, lot_id='L1'), self.lot)
        o = Outcome.objects.get()
        self.assertEqual((o.win, o.hammer_price, o.total_cost), (True, Decimal('810'), Decimal('1050')))

    def test_a_win_dash_learns_from_the_order_is_dated_when_the_lot_closed(self):
        from apps.buying.services.won_to_po import link_order

        closed = timezone.now() - timedelta(days=9)
        Auction.objects.filter(pk=self.lot.pk).update(end_time=closed)
        link_order(self.po, lot_id='L1')
        self.assertEqual(Outcome.objects.get().captured_at, closed)

    def test_one_lot_per_order_and_nothing_guessed(self):
        from apps.buying.services.won_to_po import link_order

        self.assertIsNone(link_order(self.po))
        self.assertIsNone(link_order(self.po, lot_id='nope'))
        self.assertEqual(link_order(self.po, listing_id='x1'), self.lot)
        self.assertIsNone(link_order(self.po, listing_id='x1'))
