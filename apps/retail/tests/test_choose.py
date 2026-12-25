"""AI choose's picks: the facts, the bounds, the plain rule, what an AI answer is held to, and every night's run. The AI
is never asked here: ``choose._call`` is patched."""
import json
from datetime import timedelta
from decimal import Decimal as D
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from apps.core.models import AiAction
from apps.core.services.llm_router import LLMResult
from apps.core.testing import SeedKeepingTransactionTestCase
from apps.inventory.models import Item
from apps.inventory.services.pricing_standards import money
from apps.retail.models import Pick
from apps.retail.services import choose
from apps.retail.tests.helpers import Shop
from apps.thriftplus.models import ItemReward, RestrictedProduct


def ai(answer=None, *, lose=(), fail=False):
    """A stand-in for ``choose._call``. ``answer(item)`` gives a line's answer; titles in ``lose`` are left out once."""
    lost, asked = set(lose), []

    def call(items, *, timeout):
        asked.append([i['title'] for i in items])
        if fail:
            raise RuntimeError('the AI is down')
        out = []
        for i in items:
            if i['title'] in lost:
                lost.discard(i['title'])
                continue
            out.append({'id': i['id'], **(answer(i) if answer else {'action': 'price', 'new_price': i['highest'], 'why': 'A good brand'})})
        return out, {'calls': 1, 'tokens_in': 100, 'tokens_out': 10, 'cost': D('0.001'), 'model': 'test-model'}

    patched = mock.patch.object(choose, '_call', side_effect=call)
    patched.asked = asked
    return patched


def line(**kw):
    """One row's facts."""
    return {'title': 'Brass floor lamp', 'brand': 'Acme', 'category': 'Home décor & lighting', 'price': '20.00', 'retail': '50.00',
            'on_shelf': 1, 'unsold': 1, 'sold_90_days': 0, 'last_sale_days_ago': None, 'days_at_price': 40,
            'bins_allowed': True, 'lowest': '10.00', 'highest': '15.00', **kw}


class MathTests(SimpleTestCase):
    def test_bounds(self):
        for price, retail, want in (
            ('20.00', '50.00', ('10.00', '15.00')),       # half to 75% of the Price
            ('999.00', '2400.00', ('500.00', '749.00')),  # whole dollars, inside
            ('14.00', None, ('7.00', '10.00')),           # no Retail: the Price stands in
            ('8.75', '20.00', ('4.50', '6.50')),          # half dollars under $10
            ('2.00', '5.00', ('1.00', '1.50')),
            ('1.50', '5.00', ('1.00', '1.00')),
            ('1.34', '5.00', ('1.00', '1.00')),
            ('1.33', '5.00', ('0.50', '0.50')),           # no step in between: not $1.00
            ('1.00', '5.00', ('0.50', '0.50')),
            ('0.60', '5.00', ('0.50', '0.50')),           # the high end never goes under the low end
            ('1.20', '0.80', ('0.75', '0.75')),           # Retail under $1: quarters
            ('0.50', '5.00', None),                       # nothing lower
            ('0.25', '5.00', None),
        ):
            got = choose.bounds(D(price), D(retail) if retail else None)
            self.assertEqual(got, want and (D(want[0]), D(want[1])), price)
        for cents in range(51, 6000):  # always lower, and on the house's steps
            price = D(cents) / 100
            low, high = choose.bounds(price, D('100'))
            self.assertTrue(D('0.50') <= low <= high < price, price)
            self.assertEqual((low, high), (money(low, D('100')), money(high, D('100'))), price)
            if cents >= 134:
                self.assertTrue(price / 2 <= low and high <= price * 3 / 4, price)

    def test_the_rule(self):
        for facts, want in (
            (dict(unsold=1), ('price', '14.00')),                              # 70% of the Price
            (dict(unsold=24, sold_90_days=1), ('bins', '14.00')),              # 1,080 days of supply
            (dict(unsold=5), ('bins', '14.00')),                               # 450 days
            (dict(unsold=4), ('price', '14.00')),                              # under 5 units
            (dict(unsold=10, sold_90_days=4), ('price', '14.00')),             # 180 days exactly: not over
            (dict(unsold=11, sold_90_days=4), ('bins', '14.00')),
            (dict(unsold=24, sold_90_days=1, bins_allowed=False), ('price', '14.00')),
            (dict(highest='13.00'), ('price', '13.00')),                       # inside the bounds
            (dict(price='2.00', lowest='1.00', highest='1.50'), ('price', '1.50')),
            (dict(price='1.50', lowest='1.00', highest='1.00'), ('price', '1.00')),    # one cheap piece is not volume
            (dict(price='1.50', lowest='1.00', highest='1.00', unsold=5), ('bins', '1.00')),
            (dict(price='0.50', lowest=None, highest=None), ('bins', None)),
            (dict(price='0.50', lowest=None, highest=None, bins_allowed=False), ('price', None)),
        ):
            got = choose.rule(line(**facts))
            self.assertEqual((got['action'], got['new_price']), (want[0], want[1] and D(want[1])), facts)
        self.assertEqual(choose.rule(line(unsold=24, sold_90_days=1))['why'], '24 here, 1 sold in 90 days')
        self.assertEqual(choose.rule(line())['why'], '1 here, none sold in 90 days')

    def test_an_ai_answer_is_held_to_what_the_store_allows(self):
        def held(answer, **facts):
            got = choose._checked(line(**facts), {'action': 'price', 'new_price': 13, 'why': 'A good brand', **answer}, 'm')
            return got and (got['action'], str(got['new_price']), got['why'])

        fact = '1 here, none sold in 90 days'
        self.assertEqual(held({}), ('price', '13.00', 'A good brand'))
        self.assertEqual(held({'action': ' BINS '}, unsold=5), ('bins', '13.00', 'A good brand'))
        self.assertEqual(held({'action': 'bins'}, unsold=5, bins_allowed=False), ('price', '13.00', '5 here, none sold in 90 days'))
        self.assertEqual(held({'action': 'bins'}, unsold=4), ('price', '13.00', '4 here, none sold in 90 days'))  # not volume
        self.assertIsNone(held({'action': 'donate'}))
        self.assertIsNone(held({'action': None}))
        # The new Price: inside the bounds, on the house's steps; none given, the rule's.
        for sent, want in ((40, '15.00'), (2, '10.00'), ('$11.60', '12.00'), (12.3, '12.00'), (None, '14.00'), ('soon', '14.00'),
                           (0, '14.00'), (-3, '14.00'), ('NaN', '14.00'), ('Infinity', '14.00')):
            self.assertEqual(held({'new_price': sent})[1], want, sent)
        self.assertEqual(held({'new_price': 5.3}, price='8.00', lowest='4.00', highest='6.00')[1], '5.50')
        self.assertEqual(held({}, lowest=None, highest=None), ('bins', 'None', fact))
        # Its words: ours, short, no long dash.
        for sent, want in (('Needs a markdown', fact), ('Discounted twice', fact), ('Tag too high', fact), ('Marked down before', fact), ('', fact),
                           ('Strong  brand \u2014 fair Price', 'Strong brand, fair Price'), ('Vintage piece', 'Vintage piece'), (None, fact)):
            self.assertEqual(held({'why': sent})[2], want, sent)
        long = held({'why': 'word ' * 40})[2]
        self.assertTrue(len(long) <= 80 and long.endswith('word'))


@mock.patch.object(choose.time, 'sleep')
class PickTests(Shop, TestCase):
    def setUp(self):
        self.open_shop()

    def facts(self, item):
        key = (item.product_id, item.price)
        return choose.facts([key], item=item)[key]

    # ── the facts ──

    def test_the_facts_of_a_row(self, _sleep):
        lamp = self.product(category='Home décor & lighting')
        self.item(lamp, days=40, condition='salvage', cost=D('3.33'))
        self.item(lamp, days=75)
        self.item(lamp, status='processing')
        self.item(lamp, status='scrapped')
        self.item(lamp, price='30.00', days=300)
        changed = self.item(lamp, days=200)
        ItemReward.objects.filter(pk=changed.pk).update(starting_price=D('25.00'))  # it had another Price last night
        self.sell(self.item(lamp), 12)
        self.sell(self.item(lamp), 100)
        got = choose.facts([(lamp.pk, D('20.00')), (lamp.pk, D('99.00'))])
        self.assertEqual(got, {(lamp.pk, D('20.00')): {
            'title': 'Brass floor lamp', 'brand': 'Acme', 'category': 'Home décor & lighting', 'price': '20.00', 'retail': '50.00',
            'on_shelf': 3, 'unsold': 5, 'sold_90_days': 1, 'last_sale_days_ago': 12, 'days_at_price': 75,
            'bins_allowed': True, 'lowest': '10.00', 'highest': '15.00'}})
        self.assertNotIn('salvage', json.dumps(list(got.values())))
        self.assertNotIn('3.33', json.dumps(list(got.values())))

    def test_the_bins_may_take_it_when_there_is_room_and_it_is_not_18(self, _sleep):
        knife, full, lamp = self.product('Hunting knife'), self.product('Mugs'), self.product()
        RestrictedProduct.objects.create(product=knife)
        for i in self.items(full, 10):
            self.bin(i)
        self.assertEqual([self.facts(self.item(p))['bins_allowed'] for p in (knife, full, lamp)], [False, False, True])
        self.assertFalse(self.facts(self.item(self.product('On consignment'), source='consignment'))['bins_allowed'])

    # ── asking ──

    def test_25_a_question_and_a_line_left_out_is_asked_once_more(self, _sleep):
        rows = [line(title=f'Thing {n}') for n in range(30)]
        with ai(lose=['Thing 3', 'Thing 27']) as _, mock.patch.object(choose, 'rule', side_effect=AssertionError('not needed')):
            use = {}
            got = choose.pick_many(rows, use=use)
        self.assertEqual([len(got), {p['source'] for p in got}, use['calls'], use['tokens_in'], use['cost']],
                         [30, {'ai'}, 4, 400, D('0.004')])
        asked = ai(lose=['Thing 1'])
        with asked:
            choose.pick_many(rows[:3])
        self.assertEqual(asked.asked, [['Thing 0', 'Thing 1', 'Thing 2'], ['Thing 1']])

    def test_the_rule_answers_for_a_line_the_ai_never_does(self, _sleep):
        def answer(i):
            return {'action': 'price', 'new_price': 11, 'why': 'Fine'} if i['title'] != 'Odd' else {'action': '?'}

        with ai(answer):
            got = choose.pick_many([line(), line(title='Odd'), line()])
        self.assertEqual([(p['source'], p['new_price'], p['model']) for p in got],
                         [('ai', D('11.00'), 'test-model'), ('rule', D('14.00'), ''), ('ai', D('11.00'), 'test-model')])
        use = {}
        down = ai(fail=True)
        with down:
            got = choose.pick_many([line()], use=use)
        self.assertEqual((got[0]['source'], len(down.asked), use), ('rule', 2, {'error': 'the AI is down'}))

    def test_tests_never_reach_the_ai(self, sleep):
        with mock.patch('apps.core.services.llm_router.llm_complete') as llm:
            self.assertEqual(choose.pick_many([line()])[0]['source'], 'rule')
        llm.assert_not_called()
        sleep.assert_not_called()  # as with no key: it does not wait to ask again

    @override_settings(RUNNING_TESTS=False)
    def test_what_the_ai_is_sent(self, _sleep):
        """Through the app's router, as its own job in Settings > AI, with the date and the facts and nothing else."""
        said = LLMResult(text='```json\n[{"id": 1, "action": "bins", "new_price": 11, "why": "Too many here"}]\n```', model_used='m-1',
                         input_tokens=900, output_tokens=40)
        with mock.patch('apps.core.services.llm_router.llm_complete', autospec=True, return_value=said) as llm, \
                mock.patch.object(choose, '_ensured', False):
            got = choose.pick_many([line(unsold=12)], timeout=8, tries=1)
        self.assertEqual((got[0]['action'], got[0]['new_price'], got[0]['why'], got[0]['model']), ('bins', D('11.00'), 'Too many here', 'm-1'))
        sent = llm.call_args.kwargs
        self.assertEqual(json.loads(sent['user']), [{'id': 1, **line(unsold=12)}])
        self.assertEqual((sent['timeout'], sent['max_retries'], sent['log_source'], sent['log_purpose']), (8, 0, 'retail', 'RETAIL_CHOOSE'))
        self.assertIn(f'Today is {timezone.localdate():%A, %B %d, %Y}.', sent['system'])
        self.assertNotIn('{today}', sent['system'])
        for never in ('condition', 'cost', '\u2014'):
            self.assertNotIn(never, sent['system'])
        row = AiAction.objects.get(purpose='RETAIL_CHOOSE')
        self.assertEqual((row.workspace, row.page, row.label, row.tier), ('Retail', 'Quick reprice', 'AI choose', 'fast'))

    # ── one item ──

    def test_a_saved_pick_lasts_45_days(self, _sleep):
        item = self.item(self.product())
        saved = Pick.objects.create(product=item.product, price=item.price, action='price', new_price=D('11.00'), source='rule',
                                    picked_on=self.today - timedelta(days=45))
        asked = ai()
        with asked:
            self.assertEqual(choose.pick_for(item), saved)
            self.assertEqual(asked.asked, [])
            Pick.objects.update(picked_on=self.today - timedelta(days=46))
            got = choose.pick_for(item)
        self.assertEqual((got.action, got.new_price, got.source, got.picked_on, got.facts['price']), ('price', D('15.00'), 'ai', self.today, '20.00'))
        saved.refresh_from_db()
        self.assertEqual((Pick.objects.count(), saved.source, saved.model, saved.why), (1, 'ai', 'test-model', 'A good brand'))

    def test_a_pick_for_the_bins_ends_when_only_the_last_few_units_are_left(self, _sleep):
        units = self.items(self.product(), 17)
        saved = Pick.objects.create(product=units[0].product, price=units[0].price, action='bins', new_price=D('11.00'), source='ai',
                                    why='17 here, none sold', picked_on=self.today - timedelta(days=40))
        for unit in units[5:]:
            self.sell(unit)
        with mock.patch.object(choose, '_call', side_effect=AssertionError('asked')):
            self.assertEqual((choose.pick_for(units[0]), choose.nightly()['new']), (saved, 0))  # 5 left: still high volume
            self.sell(units[4])
            self.assertEqual(choose.pick_for(units[0], live=False).action, 'price')
        with ai(fail=True):  # the rule's is saved over it: what it had is not true any more
            self.assertEqual(choose.nightly()['new'], 1)
        got = Pick.objects.get()
        self.assertEqual((got.action, got.new_price, got.why, got.source), ('price', D('14.00'), '4 here, 13 sold in 90 days', 'rule'))
        # A Price that can not go lower goes to THE BINS however few there are.
        Pick.objects.update(action='bins', new_price=None, source='ai')
        self.assertEqual(choose.pick_for(units[0]).action, 'bins')

    def test_one_scan_asks_once_for_8_seconds_and_falls_back_on_the_rule(self, sleep):
        item = self.item(self.product(), status='processing', reward_status=None)  # not on the shelf, never flagged
        with mock.patch.object(choose, '_call', side_effect=RuntimeError('slow')) as call:
            got = choose.pick_for(item)
        call.assert_called_once()
        self.assertEqual(call.call_args.kwargs['timeout'], 8)
        sleep.assert_not_called()
        self.assertEqual((got.source, got.action, got.new_price, got.why), ('rule', 'price', D('14.00'), '1 here, none sold in 90 days'))
        self.assertEqual(Pick.objects.get().source, 'rule')

    def test_not_live_never_asks_and_saves_nothing(self, _sleep):
        with mock.patch.object(choose, '_call', side_effect=AssertionError('asked')):
            got = choose.pick_for(self.item(self.product()), live=False)
        self.assertEqual((got.new_price, got.source, Pick.objects.count()), (D('14.00'), 'rule', 0))

    def test_a_consignment_items_pick_is_not_kept_for_the_stores_own(self, _sleep):
        product = self.product()
        self.items(product, 12)
        theirs = self.item(product, source='consignment')
        with ai(lambda i: {'action': 'bins', 'new_price': 12, 'why': 'Too many'}):
            self.assertEqual((choose.pick_for(theirs).action, Pick.objects.count()), ('price', 0))
            self.assertEqual((choose.pick_for(Item.objects.exclude(pk=theirs.pk).first()).action, Pick.objects.get().action), ('bins', 'bins'))

    # ── every night ──

    def picks(self):
        return {p.product.title: (p.source, str(p.new_price)) for p in Pick.objects.select_related('product')}

    def test_every_row_gets_a_pick_the_ai_first_for_the_most_money(self, _sleep):
        for n, price in enumerate(('40.00', '30.00', '20.00', '10.00')):
            self.item(self.product(f'Thing {n}'), price)
        said = []
        with ai():
            out = choose.nightly(limit=2, say=said.append)
        self.assertEqual(self.picks(), {'Thing 0': ('ai', '30.00'), 'Thing 1': ('ai', '22.00'), 'Thing 2': ('rule', '14.00'), 'Thing 3': ('rule', '7.00')})
        self.assertEqual({k: out[k] for k in ('rows', 'new', 'again', 'saved', 'ai', 'rule', 'price', 'bins', 'calls', 'cost', 'deleted', 'error')},
                         {'rows': 4, 'new': 4, 'again': 0, 'saved': 4, 'ai': 2, 'rule': 2, 'price': 4, 'bins': 0, 'calls': 1,
                          'cost': '0.0010', 'deleted': 0, 'error': ''})
        self.assertTrue(json.dumps(out) and said[-1].startswith('Retail picks: 4 of 4'))
        # The next night: only what the rule picked is asked, and a third run has nothing to do.
        asked = ai()
        with asked:
            again = choose.nightly()
            third = choose.nightly()
        self.assertEqual((asked.asked, again['new'], again['again'], third['again'], third['calls']), ([['Thing 2', 'Thing 3']], 0, 2, 0, 0))
        self.assertEqual({source for source, _ in self.picks().values()}, {'ai'})

    def test_old_picks_are_asked_again_and_kept_when_the_ai_is_down(self, _sleep):
        item = self.item(self.product())
        Pick.objects.create(product=item.product, price=item.price, action='price', new_price=D('11.00'), source='ai', why='Kept',
                            picked_on=self.today - timedelta(days=46))
        with ai(fail=True):
            out = choose.nightly()
        self.assertEqual((out['again'], out['saved'], out['error'], Pick.objects.get().why), (1, 0, 'the AI is down', 'Kept'))
        with ai():
            choose.nightly()
        self.assertEqual((Pick.objects.get().why, Pick.objects.get().picked_on), ('A good brand', self.today))

    def test_picks_of_rows_long_gone_are_deleted(self, _sleep):
        on, off, lately = (self.product(t) for t in ('On the list', 'Long gone', 'Gone lately'))
        self.item(on)
        for p in (on, off, lately):
            Pick.objects.create(product=p, price=D('20.00'), action='price', new_price=D('9.00'), source='ai', picked_on=self.today)
        Pick.objects.exclude(product=lately).update(updated_at=timezone.now() - timedelta(days=61))
        self.assertEqual(choose.nightly()['deleted'], 1)
        self.assertEqual(set(self.picks()), {'On the list', 'Gone lately'})

    def test_no_time_no_ai_or_an_ai_that_is_down_leaves_the_rule(self, _sleep):
        for n in range(200):
            self.item(self.product(f'Thing {n}'))
        for how in ({'seconds': 0}, {'rule_only': True}):
            Pick.objects.all().delete()
            with mock.patch.object(choose, '_call', side_effect=AssertionError('asked')):
                out = choose.nightly(**how)
            self.assertEqual((out['rule'], out['ai'], Pick.objects.count()), (200, 0, 200), how)
        Pick.objects.all().delete()
        down = ai(fail=True)
        with down, mock.patch.object(choose, 'WORKERS', 1):
            out = choose.nightly()
        self.assertEqual((out['rule'], Pick.objects.count(), out['error']), (200, 200, 'the AI is down'))
        self.assertLess(len(down.asked), 16)  # 8 batches, two tries each: it stopped asking

    def test_the_night_run_of_the_thriftbucks_ends_with_the_picks(self, _sleep):
        self.item(self.product())
        out = StringIO()
        with ai():
            call_command('recompute_rewards', stdout=out)
        self.assertIn('Retail picks: {', out.getvalue())
        self.assertEqual(Pick.objects.get().source, 'ai')

    def test_the_command(self, _sleep):
        for n in range(45):
            self.item(self.product(f'Thing {n}'))
        out = StringIO()
        with ai():
            call_command('retail_picks', '--dry-run', stdout=out)
        self.assertEqual((out.getvalue().count('New Price $20.00 -> $15.00'), Pick.objects.count()), (40, 0))
        self.assertIn('"calls": 2', out.getvalue())
        out = StringIO()
        with mock.patch.object(choose, '_call', side_effect=AssertionError('asked')):
            call_command('retail_picks', '--rule-only', stdout=out)
        self.assertEqual((Pick.objects.filter(source='rule').count(), '"rule": 45' in out.getvalue()), (45, True))


class ThreadTests(Shop, SeedKeepingTransactionTestCase):
    def test_the_threads_leave_no_connection_open(self):
        """The usage log writes in the thread that asked, which opens a connection there."""
        self.open_shop()
        for n in range(120):
            self.item(self.product(f'Thing {n}'))

        def open_now():
            with connection.cursor() as cur:
                cur.execute('SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()')
                return cur.fetchone()[0]

        def call(items, *, timeout):
            AiAction.objects.count()
            return [], {'calls': 1, 'tokens_in': 1, 'tokens_out': 1, 'cost': D('0'), 'model': 'm'}

        before = open_now()
        with mock.patch.object(choose, '_call', side_effect=call), mock.patch.object(choose, 'BATCH', 10):
            out = choose.nightly()
        self.assertEqual((out['rule'], Pick.objects.count()), (120, 120))
        self.assertEqual(open_now(), before)
