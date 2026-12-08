import json
from decimal import Decimal
from io import BytesIO
from unittest import mock

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from PIL import Image, ImageDraw
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import AiAction
from apps.core.services.llm_router import LLMAPIError, LLMResult
from apps.inventory.models import Item, ManifestRow, ProcessingRow, PurchaseOrder, Vendor
from apps.lightbox.models import LightBoxItem, LightBoxTry, PrintJob, PrintStation
from apps.lightbox.services import ai, candidates, codes, match, photos, printing, results

IN_MEMORY = {
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
LLM = 'apps.core.services.llm_router._PROVIDER_CALLS'
PROVIDERS = ('anthropic', 'xai', 'google', 'meta', 'openai')

LAMP_UPC = '786302942636'
READ_LAMP = {'is_item': True, 'title': 'Govvep LED Floor Lamp with Gooseneck', 'brand': 'Govvep', 'model': '',
             'vector_text': 'govvep led floor lamp gooseneck remote', 'category': '', 'subcategory': '',
             'key_specs': [{'name': 'Type', 'value': 'floor lamp'}], 'item_details': [], 'codes': [],
             'packaging': 'sealed_box', 'confidence': 'high'}
READ_WADERS = {**READ_LAMP, 'title': 'DaddyGoFish Chest Waders', 'brand': 'DaddyGoFish',
               'vector_text': 'daddygofish chest waders fishing', 'key_specs': []}
SURE = {'match': 1, 'confidence': 'high', 'need': '', 'updates': {}, 'reason': 'The box says so.'}


def _user(email, role='Employee'):
    user = User.objects.create_user(email=email, first_name='T', last_name=role, password='test-pass-123')
    user.groups.add(Group.objects.get_or_create(name=role)[0])
    return user


def _jpeg(name='item.jpg'):
    """A dark box on a white table."""
    img = Image.new('RGB', (600, 800), (250, 250, 248))
    ImageDraw.Draw(img).rectangle((200, 300, 400, 600), fill=(30, 60, 140))
    buf = BytesIO()
    img.save(buf, format='JPEG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/jpeg')


def _providers(*answers):
    """Every provider answers with these tool inputs, in order. An exception in the list is raised."""
    calls = iter(answers)

    def answer(**_kw):
        out = next(calls)
        if isinstance(out, Exception):
            raise out
        return LLMResult(text='', tool_input=out, model_used='test-model', input_tokens=100, output_tokens=20)

    fake = mock.MagicMock(side_effect=answer)
    return mock.patch.dict(LLM, {p: fake for p in PROVIDERS}), fake


class CodeTests(SimpleTestCase):
    def test_same_code(self):
        self.assertTrue(codes.same_code('036000216066', '36000216066'))          # the manifest dropped the zero
        self.assertTrue(codes.same_code('78630294263', '786302942636'))          # the manifest cut the check digit
        self.assertTrue(codes.same_code('gv-fl100', 'GV FL100'))
        self.assertFalse(codes.same_code('786302942636', '850056482967'))
        self.assertFalse(codes.same_code('1234', '12345'))                       # too short to guess a check digit
        self.assertFalse(codes.same_code('', '0'))

    def test_clean_list(self):
        got = codes.clean_list(['HTTPS://ECOTHRIFT.US/I/ITMABC123', 'https://govvep.com/manual', '0 78630-29426 36',
                                'AB-1234X', 'abc', '0786302942636'])
        self.assertEqual(got, ['ITMABC123', '0786302942636', 'AB-1234X'])

    def test_line_hits_first_code_first(self):
        lines = [
            {'id': 1, 'row_number': 1, 'open': True, 'identifiers': {'upc': '850056482967'}, 'model': ''},
            {'id': 2, 'row_number': 2, 'open': False, 'identifiers': {'upc': LAMP_UPC}, 'model': ''},
            {'id': 3, 'row_number': 3, 'open': True, 'identifiers': {'upc': '786302942636'}, 'model': 'GV-100'},
        ]
        hits = codes.line_hits(lines, [LAMP_UPC, '850056482967'])
        self.assertEqual([(ln['id'], code) for ln, code in hits], [(3, LAMP_UPC), (2, LAMP_UPC), (1, '850056482967')])
        self.assertEqual([ln['id'] for ln, _c in codes.line_hits(lines, ['gv100'])], [3])   # a model number

    def test_outside_item(self):
        data = {'code': 'OK', 'items': [{'title': ' Diet  Coke 12 Pack ', 'brand': 'Diet Coke', 'model': '',
                                         'highest_recorded_price': 9.99}]}
        got = codes._outside_item(data)
        self.assertEqual((got['title'], got['brand'], got['retail_high']), ('Diet Coke 12 Pack', 'Diet Coke', 9.99))
        self.assertIsNone(codes._outside_item({'items': []}))
        self.assertIsNone(codes._outside_item({'items': [{'title': ''}]}))


class CandidateAndAnswerTests(SimpleTestCase):
    LINES = [
        {'id': 1, 'row_number': 1, 'title': 'Govvep LED Floor Lamp with Gooseneck and Remote', 'brand': 'Govvep',
         'model': '', 'text': '', 'identifiers': {'upc': LAMP_UPC}, 'matched_product_id': None},
        {'id': 2, 'row_number': 2, 'title': 'DAYBETTER LED Floor Lamp', 'brand': 'DAYBETTER', 'model': '', 'text': '',
         'identifiers': {}, 'matched_product_id': 77},
        {'id': 3, 'row_number': 3, 'title': 'Govvep LED Floor Lamp with Gooseneck and Remote', 'brand': 'Govvep',
         'model': '', 'text': '', 'identifiers': {'upc': '0786302942636'}, 'matched_product_id': None},
        {'id': 4, 'row_number': 4, 'title': 'Baby Playpen', 'brand': 'Babyeap', 'model': '', 'text': '',
         'identifiers': {}, 'matched_product_id': 77},
    ]

    def test_word_lines(self):
        found = candidates.word_lines('Govvep LED Floor Lamp gooseneck', self.LINES)
        self.assertEqual({ln['id'] for ln, _s in found[:2]}, {1, 3})
        self.assertNotIn(4, [ln['id'] for ln, _s in found])
        self.assertEqual(candidates.word_lines('', self.LINES), [])

    def test_same_answer(self):
        line, product, none = LightBoxItem.KIND_LINE, LightBoxItem.KIND_PRODUCT, LightBoxItem.KIND_NONE
        same = lambda a, b: match.same_answer(a, b, self.LINES)   # noqa: E731
        self.assertTrue(same((line, 1, None), (line, 1, None)))
        self.assertTrue(same((line, 1, None), (line, 3, None)))        # two lines of one product share a code
        self.assertTrue(same((line, 2, None), (line, 4, None)))        # or carry the same product
        self.assertFalse(same((line, 1, None), (line, 2, None)))
        self.assertTrue(same((line, 2, None), (product, None, 77)))    # a line and the product it carries
        self.assertFalse(same((line, 1, None), (product, None, 77)))
        self.assertTrue(same((none, None, None), (none, None, None)))
        self.assertFalse(same((none, None, None), (line, 1, None)))

    def test_clean_decision(self):
        got = ai.clean_decision({'match': '2', 'confidence': 'HIGH', 'need': 'barcode', 'reason': 'x',
                                 'updates': {'brand': 'Govvep', 'retail_estimate': 32.9, 'junk': 1,
                                             'key_specs': [{'name': 'Height', 'value': '65 in'}]}}, 3)
        self.assertEqual((got['match'], got['confidence'], got['need']), (2, 'high', ''))   # sure needs nothing
        self.assertEqual(got['updates'], {'brand': 'Govvep', 'retail_estimate': '32.90', 'key_specs': {'Height': '65 in'}})
        self.assertEqual(ai.clean_decision({'match': 9, 'confidence': 'medium'}, 3)['match'], 0)   # not on the list
        self.assertEqual(ai.clean_decision(None, 3), {'match': 0, 'confidence': 'low', 'need': '', 'updates': {}, 'reason': ''})

    def test_unsure(self):
        self.assertTrue(ai.unsure({'confidence': 'low', 'need': ''}))
        self.assertTrue(ai.unsure({'confidence': 'medium', 'need': 'back label'}))
        self.assertFalse(ai.unsure({'confidence': 'medium', 'need': ''}))
        self.assertFalse(ai.unsure({'confidence': 'high', 'need': ''}))

    def test_clean_read(self):
        got = ai.clean_read({**READ_LAMP, 'category': 'Not a category', 'confidence': 'certain', 'packaging': 'bag',
                             'codes': ['786302942636', '', None]})
        self.assertEqual((got['category'], got['confidence'], got['packaging']), ('', 'low', ''))
        self.assertEqual(got['codes'], ['786302942636'])
        self.assertEqual(got['key_specs'], {'Type': 'floor lamp'})
        self.assertIn('govvep', got['vector_text'])
        self.assertTrue(ai.clean_read({})['is_item'])
        self.assertFalse(ai.clean_read({'is_item': False})['is_item'])


class PhotoTests(SimpleTestCase):
    def test_item_box_and_standard_photo(self):
        img = Image.new('RGB', (600, 800), (250, 250, 248))
        ImageDraw.Draw(img).rectangle((200, 300, 400, 600), fill=(30, 60, 140))
        left, top, right, bottom = photos.item_box(img)
        self.assertLess(abs(left - 200), 12)
        self.assertLess(abs(top - 300), 12)
        self.assertLess(abs(right - 400), 12)
        self.assertLess(abs(bottom - 600), 12)
        square = photos.standard_photo(img)
        self.assertEqual(square.size, (photos.STANDARD_EDGE, photos.STANDARD_EDGE))
        self.assertGreater(sum(square.getpixel((5, 5))), 700)                                  # a white margin
        self.assertLess(sum(square.getpixel((photos.STANDARD_EDGE // 2, photos.STANDARD_EDGE // 2))), 400)   # the item

    def test_blank_photo_gives_the_centre_square(self):
        img = Image.new('RGB', (600, 800), (250, 250, 248))
        self.assertIsNone(photos.item_box(img))
        self.assertEqual(photos.standard_photo(img).size, (photos.STANDARD_EDGE, photos.STANDARD_EDGE))


@override_settings(STORAGES=IN_MEMORY)
class LightBoxFlowTests(TestCase):
    def setUp(self):
        candidates.forget_lines()
        self.user = _user('staff@example.com')
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        vendor = Vendor.objects.create(name='Walmart', code='WLMRT')
        self.order = PurchaseOrder.objects.create(vendor=vendor, order_number='WLMRT-ORC-KLRT',
                                                  ordered_date='2026-11-20', status='processing')
        rows = [('Govvep LED Floor Lamp with Gooseneck and Remote', 'Govvep', LAMP_UPC),
                ('DaddyGoFish Chest Waders with Pocket and Hanger', 'DaddyGoFish', '850056482967'),
                ('Babyeap Baby Playpen Large Play Yard', 'Babyeap', '')]
        self.lamp, self.waders, self.playpen = [
            ProcessingRow.objects.create(purchase_order=self.order, row_number=n, quantity=1, title=title, brand=brand,
                                         identifiers={'upc': upc} if upc else {}, unit_retail=Decimal('30.00'),
                                         shelf_price=Decimal('18.00'))
            for n, (title, brand, upc) in enumerate(rows, start=1)]
        # No threads, no embedding model and no outside service in a test.
        for patcher in (mock.patch.object(match, 'spawn', lambda fn, *args: fn(*args)),
                        mock.patch.object(candidates, '_embed', side_effect=RuntimeError('no model')),
                        mock.patch.object(candidates, 'warm'),
                        mock.patch.object(codes, 'outside_lookup', return_value=None)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def _post(self, url, **data):
        """A request as the page sends it. The background question runs when the request's transaction ends, so the
        answer is read the way the page reads it: by asking for the item again. ``first_state`` is what the request
        itself answered."""
        if 'codes' in data:
            data['codes'] = json.dumps(data['codes'])
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(url, data, format='multipart')
        if r.status_code < 300:
            r.first_state = r.data['state']
            r.data = self.client.get(f"/api/lightbox/items/{r.data['id']}/").data
        return r

    def _verdict(self, item_id, **answer):
        return self.client.post(f'/api/lightbox/items/{item_id}/verdict/', answer, format='json')

    def test_code_on_the_truck_picks_at_once_and_the_photo_is_asked_alone(self):
        patcher, fake = _providers(READ_LAMP, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg(), role='code', codes=[LAMP_UPC])
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.first_state, r.data['state']), ('pick', 'pick'))      # a code on the truck answers at once
        self.assertEqual((r.data['pick']['from'], r.data['pick']['id'], r.data['pick']['kind']), ('code', self.lamp.pk, 'line'))
        item = LightBoxItem.objects.get(pk=r.data['id'])
        kinds = {t.kind: t for t in item.tries.all()}
        self.assertEqual(set(kinds), {LightBoxTry.KIND_CODE, LightBoxTry.KIND_BLIND})
        blind = kinds[LightBoxTry.KIND_BLIND]
        self.assertEqual((blind.status, blind.pick_row_id), (LightBoxTry.STATUS_DONE, self.lamp.pk))
        self.assertEqual(fake.call_count, 2)
        # The photo-only question never sees the scanned code.
        self.assertNotIn(LAMP_UPC, json.dumps(fake.call_args_list[0].kwargs['messages'][0]['content'][0]))
        self.assertEqual(item.rounds, 1)
        self.assertEqual(len(item.photos), 1)
        self.assertEqual(item.photos[0]['standard'], '')          # only a front photo gets the standard copy

        r = self._verdict(item.pk, yes=True)
        self.assertEqual(r.status_code, 200, r.data)
        item.refresh_from_db()
        self.assertEqual((item.verdict, item.outcome, item.blind_right, item.answer_row_id),
                         ('yes', LightBoxItem.OUTCOME_FIRST, True, self.lamp.pk))
        self.assertGreater(item.cost_usd, 0)
        summary = results.summary(self.order.pk)
        self.assertEqual((summary['items'], summary['by_code']['items'], summary['by_code']['first_try_pct']), (1, 1, 100.0))
        self.assertEqual(summary['photo_alone'], {'items': 1, 'right': 1, 'right_pct': 100.0})
        self.assertEqual(self._verdict(item.pk, yes=True).status_code, 200)     # V2: it can change until Print

    def test_a_photo_added_after_a_code_pick_is_not_a_second_question(self):
        patcher, _fake = _providers(READ_LAMP, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg(), role='code', codes=[LAMP_UPC])
            r = self._post(f"/api/lightbox/items/{r.data['id']}/more/", photo=_jpeg())
        self.assertEqual(r.data['state'], 'pick')
        item = LightBoxItem.objects.get(pk=r.data['id'])
        self.assertEqual((item.rounds, item.tries.filter(kind=LightBoxTry.KIND_CODE).count(), len(item.photos)), (1, 1, 2))

    def test_photo_alone_wrong_pick_is_corrected(self):
        patcher, fake = _providers(READ_WADERS, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg())
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.first_state, 'thinking')                 # the request never waits on the AI
        self.assertEqual((r.data['state'], r.data['pick']['from'], r.data['pick']['id']), ('pick', 'ai', self.waders.pk))
        item = LightBoxItem.objects.get(pk=r.data['id'])
        self.assertTrue(item.photos[0]['standard'])                 # the front photo has its standard square copy
        attempt = item.tries.get()
        self.assertEqual((attempt.kind, attempt.model, attempt.prompt_version), ('ai', 'test-model', ai.PROMPT_VERSION))
        self.assertEqual([c['step'] for c in attempt.calls], ['read', 'decide'])
        self.assertEqual(attempt.read['packaging'], 'sealed_box')
        self.assertEqual(fake.call_args_list[0].kwargs['model_id'], ai.model_for(ai.PURPOSE)[0])

        self.assertEqual(self._verdict(item.pk, yes=False).status_code, 400)                 # No needs the answer
        self.assertEqual(self._verdict(item.pk, yes=False, kind='line', id=999999).status_code, 400)
        r = self._verdict(item.pk, yes=False, kind='line', id=self.playpen.pk)
        self.assertEqual(r.status_code, 200, r.data)
        item.refresh_from_db()
        self.assertEqual((item.verdict, item.outcome, item.answer_row_id, item.in_candidates),
                         ('no', LightBoxItem.OUTCOME_WRONG, self.playpen.pk, False))
        self.assertIsNotNone(item.seconds)
        summary = results.summary(self.order.pk)
        self.assertEqual((summary['by_photo']['wrong'], summary['wrong_but_on_the_list']), (1, 0))
        self.assertEqual(results.recent(self.order.pk)[0]['outcome'], LightBoxItem.OUTCOME_WRONG)

    def test_an_unsure_answer_goes_up_to_the_second_model(self):
        unsure = {'match': 1, 'confidence': 'low', 'need': 'barcode', 'reason': 'Two lines look alike.'}
        patcher, fake = _providers(READ_WADERS, unsure, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg())
        attempt = LightBoxItem.objects.get(pk=r.data['id']).tries.get()
        self.assertTrue(attempt.escalated)
        self.assertEqual([c['step'] for c in attempt.calls], ['read', 'decide', 'check'])
        self.assertEqual(fake.call_args_list[2].kwargs['model_id'], ai.model_for(ai.PURPOSE_CHECK)[0])
        self.assertEqual((r.data['need'], r.data['pick']['confidence']), ('', 'high'))

    def test_need_then_another_photo_is_right_after_more(self):
        need = {'match': 1, 'confidence': 'medium', 'need': 'back label', 'reason': 'Could be either size.'}
        patcher, _fake = _providers(READ_WADERS, need, need, READ_WADERS, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg())
            self.assertEqual((r.data['state'], r.data['need']), ('pick', 'back label'))
            r = self._post(f"/api/lightbox/items/{r.data['id']}/more/", photo=_jpeg())
        self.assertEqual((r.data['state'], r.data['need'], r.data['rounds'], len(r.data['photos'])), ('pick', '', 2, 2))
        self._verdict(r.data['id'], yes=True)
        item = LightBoxItem.objects.get(pk=r.data['id'])
        self.assertEqual(item.outcome, LightBoxItem.OUTCOME_EXTRA)
        self.assertEqual(results.summary(self.order.pk)['asked_for_more'], 1)

    def test_a_code_the_ai_reads_off_the_photo_finds_the_line(self):
        read = {**READ_LAMP, 'title': 'LED lamp', 'brand': 'Generic', 'vector_text': 'lamp', 'codes': [LAMP_UPC]}
        patcher, fake = _providers(read, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg())
        self.assertEqual((r.data['pick']['id'], r.data['pick']['why'], r.data['codes']), (self.lamp.pk, candidates.WHY_CODE, [LAMP_UPC]))
        self.assertEqual(r.data['pick']['from'], 'ai')               # the AI still decided; the code led it there

    def test_a_merged_products_barcode_finds_the_product_that_survives(self):
        from apps.inventory.models import Product, ProductProfile

        survivor = Product.objects.create(title='Ninja Blender 1000W', brand='Ninja')
        merged = Product.objects.create(title='Ninja Professional Blender', brand='Ninja', is_active=False,
                                        identifiers={'upc': '622356532273'})
        ProductProfile.objects.create(product=merged, merged_into=survivor)
        other = Product.objects.create(title='Ninja Blender Cup', brand='Ninja', identifiers={'upc': '622356555555'})
        self.assertEqual(codes.product_hits(['0622356532273']), [(survivor.pk, '0622356532273')])
        self.assertEqual(codes.product_hits(['622356555555', 'GV-FL100']), [(other.pk, '622356555555')])
        # A product on file that is not on this truck is a candidate the AI can pick.
        read = {**READ_LAMP, 'title': 'Ninja Blender', 'brand': 'Ninja', 'vector_text': 'ninja blender'}
        patcher, _fake = _providers(read, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg(), codes=['622356532273'])
        self.assertEqual((r.data['pick']['kind'], r.data['pick']['id'], r.data['pick']['why']),
                         ('product', survivor.pk, candidates.WHY_CODE))
        self._verdict(r.data['id'], yes=True)
        item = LightBoxItem.objects.get(pk=r.data['id'])
        self.assertEqual((item.answer_kind, item.answer_product_id, item.outcome), ('product', survivor.pk, 'first_try'))

    def test_nothing_close_is_not_on_the_manifest(self):
        read = {**READ_LAMP, 'title': 'Diet Coke 12 Pack', 'brand': 'Diet Coke', 'vector_text': 'diet coke soda cans'}
        patcher, fake = _providers(read)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg(), codes=['049000028911'])
        self.assertEqual(fake.call_count, 1)                         # nothing to choose from: no second question
        self.assertEqual((r.data['state'], r.data['pick']['kind'], r.data['pick']['title']), ('pick', 'none', 'Diet Coke 12 Pack'))
        self._verdict(r.data['id'], yes=True)
        item = LightBoxItem.objects.get(pk=r.data['id'])
        self.assertEqual((item.answer_kind, item.outcome, item.in_candidates), ('none', LightBoxItem.OUTCOME_FIRST, None))
        self.assertEqual(results.summary(self.order.pk)['not_on_manifest'], 1)

    def test_a_failed_question_can_be_asked_again(self):
        patcher, _fake = _providers(LLMAPIError('boom'), READ_WADERS, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg())
            self.assertEqual((r.data['state'], r.data['error']), ('failed', 'The AI did not answer. Try again.'))
            r = self._post(f"/api/lightbox/items/{r.data['id']}/more/")
        self.assertEqual((r.data['state'], r.data['pick']['id'], r.data['error']), ('pick', self.waders.pk, ''))

    def test_no_item_in_the_photo(self):
        # Bill's first item (12-08): "no item" with a read still goes on to the pick ...
        patcher, _fake = _providers({**READ_LAMP, 'is_item': False}, SURE)
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg())
        self.assertEqual((r.data['state'], r.data['pick']['id']), ('pick', self.lamp.pk))
        # ... and only an empty read stops, with the line still to choose.
        patcher, _fake = _providers({'is_item': False, 'title': '', 'brand': '', 'vector_text': '', 'confidence': 'low'})
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg())
        self.assertEqual((r.data['state'], r.data['error']),
                         ('failed', 'Could not read the item. Take another photo or choose the line.'))

    def test_a_code_alone_that_is_not_on_the_truck_needs_a_photo(self):
        r = self._post('/api/lightbox/items/', codes=['049000028911'])
        self.assertEqual(r.status_code, 400)
        self.assertEqual(LightBoxItem.objects.count(), 0)
        self.assertEqual(self._post('/api/lightbox/items/').status_code, 400)

    def test_start_over_leaves_the_item_out(self):
        r = self._post('/api/lightbox/items/', codes=[LAMP_UPC])       # a code alone that is on the truck answers
        self.assertEqual((r.status_code, r.data['pick']['id']), (201, self.lamp.pk))
        r = self.client.post(f"/api/lightbox/items/{r.data['id']}/drop/")
        self.assertEqual((r.data['state'], r.data['verdict']), ('done', 'dropped'))
        summary = results.summary(self.order.pk)
        self.assertEqual((summary['items'], summary['dropped']), (0, 1))

    def test_state_lines_and_results(self):
        r = self.client.get('/api/lightbox/state/')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['order'], {'id': self.order.pk, 'number': 'WLMRT-ORC-KLRT', 'vendor': 'Walmart',
                                           'lines': 3, 'open_lines': 3})
        self.assertEqual(self.client.get('/api/lightbox/state/', {'order': 999999}).status_code, 404)
        found = self.client.get('/api/lightbox/lines/', {'q': 'playpen'}).data['results']
        self.assertEqual([row['id'] for row in found], [self.playpen.pk])
        self.assertEqual([row['id'] for row in self.client.get('/api/lightbox/lines/', {'q': '2'}).data['results']], [self.waders.pk])
        by_code = self.client.get('/api/lightbox/lines/', {'q': '0' + LAMP_UPC, 'order': self.order.pk}).data['results']
        self.assertEqual([row['id'] for row in by_code], [self.lamp.pk])
        r = self.client.get('/api/lightbox/results/')
        self.assertEqual((r.status_code, r.data['summary']['items'], r.data['recent']), (200, 0, []))

    def test_staff_only(self):
        anonymous = APIClient()
        self.assertEqual(anonymous.get('/api/lightbox/state/').status_code, 401)
        customer = APIClient()
        customer.force_authenticate(_user('shopper@example.com', role='Customer'))
        self.assertEqual(customer.get('/api/lightbox/state/').status_code, 403)
        self.assertEqual(customer.post('/api/lightbox/items/', {'codes': json.dumps([LAMP_UPC])}, format='multipart').status_code, 403)
        self.assertEqual(customer.get('/api/lightbox/results/').status_code, 403)



@override_settings(STORAGES=IN_MEMORY)
class PrintForPhonesTests(TestCase):
    """V2 (Bill 12-08): Print checks one unit in on the answer's line and a desk computer prints its tag."""

    KEY = 'desk-key-0001'
    _post = LightBoxFlowTests._post

    def setUp(self):
        LightBoxFlowTests.setUp(self)
        for row in (self.lamp, self.waders):
            row.manifest_row = ManifestRow.objects.create(purchase_order=self.order, row_number=row.row_number,
                                                          title=row.title, brand=row.brand,
                                                          unit_retail=Decimal('30.00'))
            row.save(update_fields=['manifest_row'])
        self.desk = APIClient()
        self.desk.force_authenticate(_user('desk@example.com'))

    def _beat(self, **extra):
        r = self.desk.post('/api/lightbox/print/heartbeat/', {'key': self.KEY, 'name': 'Processing desk',
                                                               'printer': 'ZD421', **extra}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        return r.data['jobs']

    def _print(self, item_id, **extra):
        return self.client.post(f'/api/lightbox/items/{item_id}/print/', {'station': self._station_id(), **extra},
                                format='json')

    def _station_id(self):
        return PrintStation.objects.filter(key=self.KEY).values_list('pk', flat=True).first()

    def test_a_phone_prints_through_the_desk(self):
        lamp = self._post('/api/lightbox/items/', codes=[LAMP_UPC])            # the code picks the lamp's line
        self.assertEqual(self.client.get('/api/lightbox/print/stations/').data, {'stations': []})
        self.assertEqual(self._beat(), [])
        self.assertEqual(self.client.get('/api/lightbox/print/stations/').data['stations'],
                         [{'id': self._station_id(), 'name': 'Processing desk', 'printer': 'ZD421'}])

        r = self._print(lamp.data['id'])
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['state'], r.data['verdict'], r.data['job']['status'], r.data['job']['station']),
                         ('printing', 'yes', 'queued', 'Processing desk'))
        unit = Item.objects.get()
        self.assertEqual((unit.manifest_row_id, unit.price, unit.status), (self.lamp.manifest_row_id, Decimal('18.00'), 'on_shelf'))
        self.assertEqual(r.data['unit'], {'id': unit.pk, 'sku': unit.sku, 'price': '18.00'})
        self.assertEqual(r.data['answer']['id'], self.lamp.pk)

        jobs = self._beat()
        self.assertEqual([(j['item_ids'], j['labels'][0]['sku'], j['labels'][0]['price']) for j in jobs],
                         [([unit.pk], unit.sku, '18.00')])
        self.assertEqual(self._beat(), [])                                     # a job goes to one asker only
        self.assertEqual(self.client.get(f"/api/lightbox/items/{lamp.data['id']}/").data['state'], 'printing')
        done = self.desk.post(f"/api/lightbox/print/jobs/{jobs[0]['id']}/done/", {'key': self.KEY, 'ok': True}, format='json')
        self.assertEqual(done.data['status'], 'printed')
        self.assertEqual(self.client.get(f"/api/lightbox/items/{lamp.data['id']}/").data['state'], 'printed')
        unit.refresh_from_db()
        self.assertIsNotNone(unit.label_printed_at)

        again = self._print(lamp.data['id'])                                    # Print again: the same unit
        self.assertEqual((again.data['state'], again.data['unit']['id']), ('printing', unit.pk))
        self.assertEqual((Item.objects.count(), PrintJob.objects.count()), (1, 2))
        self.assertEqual(self._verdict(lamp.data['id'], yes=False, kind='line', id=self.waders.pk).status_code, 400)

    def test_not_it_prints_the_chosen_line(self):
        self._beat()
        lamp = self._post('/api/lightbox/items/', codes=[LAMP_UPC])
        self.assertEqual(self._verdict(lamp.data['id'], yes=True).status_code, 200)
        r = self._verdict(lamp.data['id'], yes=False, kind='line', id=self.waders.pk)   # changed before Print
        self.assertEqual((r.data['state'], r.data['answer']['id'], r.data['outcome']), ('answered', self.waders.pk, 'wrong'))
        r = self._print(lamp.data['id'])
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(Item.objects.get().manifest_row_id, self.waders.manifest_row_id)
        # Start over: an answer not printed yet is left out; a printed one keeps its unit.
        self.client.post(f"/api/lightbox/items/{lamp.data['id']}/drop/")
        self.assertEqual(LightBoxItem.objects.get(pk=lamp.data['id']).verdict, 'no')
        other = self._post('/api/lightbox/items/', codes=['850056482967'])
        self._verdict(other.data['id'], yes=True)
        dropped = self.client.post(f"/api/lightbox/items/{other.data['id']}/drop/").data
        self.assertEqual((dropped['state'], dropped['verdict']), ('done', 'dropped'))
        self.assertEqual(results.summary(self.order.pk)['dropped'], 1)

    def test_the_line_can_be_chosen_before_any_pick(self):
        self._beat()
        patcher, _fake = _providers({'is_item': False, 'title': '', 'brand': '', 'vector_text': '', 'confidence': 'low'})
        with patcher:
            r = self._post('/api/lightbox/items/', photo=_jpeg())
        self.assertEqual(r.data['state'], 'failed')
        self.assertEqual(self._verdict(r.data['id'], yes=True).status_code, 400)            # nothing to say Yes to
        chosen = self._verdict(r.data['id'], yes=False, kind='line', id=self.lamp.pk)
        self.assertEqual((chosen.data['state'], chosen.data['outcome'], chosen.data['answer']['id']),
                         ('answered', 'wrong', self.lamp.pk))
        self.assertEqual(self._print(r.data['id']).data['state'], 'printing')

    def test_print_refused(self):
        lamp = self._post('/api/lightbox/items/', codes=[LAMP_UPC])
        r = self.client.post(f"/api/lightbox/items/{lamp.data['id']}/print/", {'station': 999}, format='json')
        self.assertEqual((r.status_code, r.data['detail']),
                         (400, 'That printer is offline. Open Dash on its computer, or pick another printer.'))
        self._beat(ready=False)                                                # the desk's print server is down
        self.assertEqual(self.client.get('/api/lightbox/print/stations/').data['stations'], [])
        self.assertEqual(self._print(lamp.data['id']).status_code, 400)
        self._beat()
        self._verdict(lamp.data['id'], yes=False, kind='none')
        r = self._print(lamp.data['id'])
        self.assertEqual((r.status_code, r.data['detail']),
                         (400, 'Print needs a line of this truck. Check this one in with Add item.'))
        self.assertEqual(self._post('/api/lightbox/items/', codes=['850056482967']).data['pick']['id'], self.waders.pk)
        playpen = LightBoxItem.objects.create(purchase_order=self.order, started_at=self.order.created_at,
                                              pick_kind='line', pick_row=self.playpen)
        r = self._print(playpen.pk)                                             # a line with no manifest line
        self.assertEqual((r.status_code, r.data['detail']),
                         (400, 'Finalize preprocessing with a linked manifest row before check-in.'))
        self.assertEqual(Item.objects.count(), 0)
        self.assertEqual(LightBoxItem.objects.get(pk=playpen.pk).verdict, '')   # nothing kept from a refused Print
        bad = self.desk.post('/api/lightbox/print/heartbeat/', {'key': 'x', 'name': 'Desk'}, format='json')
        self.assertEqual(bad.status_code, 400)

    def test_a_flagged_retail_asks_first(self):
        from apps.inventory.services import tag_retail

        self._beat()
        lamp = self._post('/api/lightbox/items/', codes=[LAMP_UPC])

        def check(found, answer, **_kw):
            if answer != 'confirm':
                raise tag_retail.RetailCheckNeeded({'code': 'retail_check', 'retail': '30.00', 'price': '18.00'})
            return tag_retail.CHECK_CONFIRMED

        with mock.patch.object(tag_retail, 'resolve', side_effect=check):
            r = self._print(lamp.data['id'])
            self.assertEqual((r.status_code, r.data['code'], r.data['retail']), (409, 'retail_check', '30.00'))
            self.assertEqual((Item.objects.count(), LightBoxItem.objects.get().verdict), (0, ''))
            r = self._print(lamp.data['id'], retail_check='confirm')
        self.assertEqual((r.status_code, r.data['state']), (200, 'printing'))

    def test_jobs_that_never_print_fail(self):
        from datetime import timedelta

        from django.utils import timezone

        self._beat()
        lamp = self._post('/api/lightbox/items/', codes=[LAMP_UPC])
        self._print(lamp.data['id'])
        PrintJob.objects.update(created_at=timezone.now() - timedelta(minutes=3))
        r = self.client.get(f"/api/lightbox/items/{lamp.data['id']}/")
        self.assertEqual((r.data['state'], r.data['job']['error']),
                         ('print_failed', 'No desk took it. Is Dash open on that computer?'))
        self.assertEqual(self._beat(), [])                                     # an expired tag never prints later
        job = PrintJob.objects.get()
        wrong = self.desk.post(f'/api/lightbox/print/jobs/{job.pk}/done/', {'key': 'other-key-0001', 'ok': True}, format='json')
        self.assertEqual(wrong.status_code, 400)
        late = self.desk.post(f'/api/lightbox/print/jobs/{job.pk}/done/', {'key': self.KEY, 'ok': True}, format='json')
        self.assertEqual(late.data['status'], 'printed')                       # a late "printed" still wins

    def test_one_tap_is_one_unit_and_carries_the_light_box_mark(self):
        from apps.inventory.models import ItemHistory

        self._beat()
        lamp = self._post('/api/lightbox/items/', codes=[LAMP_UPC])
        first = self._print(lamp.data['id'], key='tap-0000-0001')
        self.assertEqual(first.status_code, 200, first.data)
        retry = self._print(lamp.data['id'], key='tap-0000-0001')             # lost connection: the same tap again
        double = self._print(lamp.data['id'], key='tap-0000-0002')            # a second tap while it is on the way
        self.assertEqual({first.data['job']['id'], retry.data['job']['id'], double.data['job']['id']},
                         {first.data['job']['id']})
        self.assertEqual((Item.objects.count(), PrintJob.objects.count()), (1, 1))
        other = self._post('/api/lightbox/items/', codes=['850056482967'])
        self.assertEqual(self._print(other.data['id'], key='tap-0000-0001').status_code, 400)

        unit = Item.objects.get()
        self.assertEqual(list(Item.objects.filter(lightbox_items__isnull=False)), [unit])   # the mark to list by
        self.assertIsNotNone(unit.checked_in_by_id)
        note = ItemHistory.objects.get(item=unit, event_type='note').note
        self.assertEqual(note, f"Checked in by the light box (item {lamp.data['id']}, 1 try, by code).")

        job = self._beat()[0]
        self.desk.post(f"/api/lightbox/print/jobs/{job['id']}/done/", {'key': self.KEY, 'ok': True}, format='json')
        self.assertEqual(self._beat(), [])                                     # the desk takes each job once
        self.assertEqual(self._print(lamp.data['id'], key='tap-0000-0001').data['job']['id'], job['id'])
        again = self._print(lamp.data['id'], key='tap-0000-0003')             # Print again: a new tag, same unit
        self.assertEqual((Item.objects.count(), PrintJob.objects.count(), again.data['unit']['id']), (1, 2, unit.pk))
        job = self._beat()[0]                                                  # that tag fails at the printer
        self.desk.post(f"/api/lightbox/print/jobs/{job['id']}/done/", {'key': self.KEY, 'ok': False}, format='json')
        after_fail = self._print(lamp.data['id'], key='tap-0000-0004')         # Print again after a failure
        self.assertEqual((after_fail.data['state'], after_fail.data['unit']['id']), ('printing', unit.pk))
        self.assertEqual((Item.objects.count(), PrintJob.objects.count()), (1, 3))

    def _verdict(self, item_id, **answer):
        return self.client.post(f'/api/lightbox/items/{item_id}/verdict/', answer, format='json')


class OutsideLookupTests(TestCase):
    def test_found_once_then_kept(self):
        answer = mock.Mock(status_code=200, headers={})
        answer.json.return_value = {'items': [{'title': 'Diet Coke 12 Pack', 'brand': 'Diet Coke'}]}
        with mock.patch('requests.get', return_value=answer) as get:
            first = codes.outside_lookup('49000028911')
            second = codes.outside_lookup('049000028911')
        self.assertEqual((first['title'], second['title']), ('Diet Coke 12 Pack', 'Diet Coke 12 Pack'))
        self.assertEqual(get.call_count, 1)
        self.assertEqual(get.call_args.kwargs['params'], {'upc': '049000028911'})     # only the digits go out

    def test_too_many_requests_pauses_it(self):
        with mock.patch('requests.get', return_value=mock.Mock(status_code=429, headers={'Retry-After': '120'})) as get:
            self.assertIsNone(codes.outside_lookup('012345678905'))
            self.assertIsNone(codes.outside_lookup('012345678912'))
        self.assertEqual(get.call_count, 1)

    def test_switch_off_and_not_a_barcode(self):
        from apps.core.models import AppSetting

        with mock.patch('requests.get') as get:
            self.assertIsNone(codes.outside_lookup('GV-FL100'))
            AppSetting.objects.create(key=codes.OUTSIDE_SWITCH, value=False)
            self.assertIsNone(codes.outside_lookup('012345678905'))
        get.assert_not_called()


class SeedTests(TestCase):
    def test_the_two_ai_rows_are_seeded(self):
        rows = {a.purpose: a for a in AiAction.objects.filter(purpose__in=[ai.PURPOSE, ai.PURPOSE_CHECK])}
        self.assertEqual(set(rows), {ai.PURPOSE, ai.PURPOSE_CHECK})
        self.assertEqual((rows[ai.PURPOSE].workspace, rows[ai.PURPOSE].page), ('Processing', 'Light box'))
        self.assertEqual(rows[ai.PURPOSE_CHECK].effort, 'medium')
