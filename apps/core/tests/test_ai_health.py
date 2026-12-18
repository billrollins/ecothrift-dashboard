"""AI jobs that keep failing show on the Owner page, and the router records every failure once (Dash Updates #325)."""
from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.core.ai_config import resolve
from apps.core.models import AiAction, AiModel, AiTier, AIUsage
from apps.core.services.ai_health import failing_jobs
from apps.core.services.ai_usage_log import log_ai_usage
from apps.core.services.llm_router import LLMAPIError, LLMConfigError, llm_complete, plain_failure
from apps.core.services.owner_page import needs_you

GONE = 'HTTP 404 from api.meta.ai: {"error":{"code":"model_not_found"}}'


class FailingJobsTests(TestCase):
    def setUp(self):
        self.model = AiModel.objects.update_or_create(slug='dead-1', defaults={'status': 'active', 'modality': 'text'})[0]
        self.new = AiModel.objects.update_or_create(slug='alive-1', defaults={'status': 'active', 'modality': 'text'})[0]
        self.tier = AiTier.objects.get(key='fast')
        self.tier.model = self.model
        self.tier.save()
        AiAction.objects.filter(purpose='SUGGEST_PRODUCT').update(tier='fast', model=None)

    def _call(self, ok=False, model='dead-1', purpose='SUGGEST_PRODUCT', source='inventory.add_item_ai', ago=0, error=GONE):
        return AIUsage.objects.create(created_at=timezone.now() - timedelta(hours=ago), source=source, purpose=purpose,
                                      model=model, success=ok, error='' if ok else error)

    def test_three_in_a_row_is_a_failing_job_on_the_owner_page(self):
        self._call(ok=True)
        self._call()
        self._call()
        self.assertEqual(failing_jobs(), [])
        self._call()
        job = failing_jobs()[0]
        self.assertEqual((job['job'], job['count'], job['model']), ('SUGGEST_PRODUCT', 3, 'dead-1'))
        row = next(i for i in needs_you()['items'] if i['key'] == 'ai_failing')
        self.assertEqual((row['count'], row['tone']), (1, 'error'))
        self.assertIn('3 in a row, the provider no longer offers the model', row['detail'])

    def test_a_success_or_another_model_clears_it(self):
        for _ in range(4):
            self._call()
        self.tier.model = self.new                 # moved in Settings > AI, not called since
        self.tier.save()
        self.assertEqual(resolve('SUGGEST_PRODUCT')['model'], 'alive-1')
        self.assertEqual(failing_jobs(), [])
        self.tier.model = self.model
        self.tier.save()
        self.assertEqual(len(failing_jobs()), 1)
        self._call(ok=True)
        self.assertEqual(failing_jobs(), [])

    def test_with_no_model_picked_the_codes_own_choice_is_judged(self):
        self.tier.model = None
        self.tier.save()
        for _ in range(3):
            self._call(model='whatever-the-code-chose')
        self.assertEqual(failing_jobs()[0]['count'], 3)

    def test_old_failures_and_the_settings_try_button_do_not_count(self):
        for _ in range(3):
            self._call(ago=24 * 4)
            self._call(purpose='', source='settings_ai_test')
        self.assertEqual(failing_jobs(), [])

    def test_a_job_known_only_by_its_source(self):
        for _ in range(3):
            self._call(purpose='', source='nightly_thing', error='HTTP 429 from api.x.ai: slow down')
        self.assertEqual((failing_jobs()[0]['label'], failing_jobs()[0]['why']),
                         ('nightly_thing', 'over the limit or out of credit'))

    def test_a_later_success_that_carries_a_purpose_clears_failures_logged_without_one(self):
        for _ in range(4):
            self._call(purpose='', source='ai_title_category_estimate')
        self.assertEqual(failing_jobs()[0]['job'], 'ai_title_category_estimate')
        self._call(ok=True, model='alive-1', purpose='TITLE_CATEGORY_ESTIMATE', source='ai_title_category_estimate')
        self.assertEqual(failing_jobs(), [])


@override_settings(AI_PROVIDER='auto', META_API_KEY='meta-k')
class RouterLogsFailuresTests(TestCase):
    def test_a_failure_is_recorded_once_even_when_the_caller_logs_it_too(self):
        boom = mock.Mock(side_effect=LLMAPIError(GONE, kind='not_found', status_code=404))
        with mock.patch.dict('apps.core.services.llm_router._PROVIDER_CALLS', {'meta': boom}):
            try:
                llm_complete(model_id='muse-ember-1.1', user='hi', log_source='suggest_product')
            except LLMAPIError as exc:
                log_ai_usage('suggest_product', 'muse-ember-1.1', success=False, error=str(exc))
        row = AIUsage.objects.get()
        self.assertEqual((row.success, row.source, row.purpose, row.model),
                         (False, 'suggest_product', 'SUGGEST_PRODUCT', 'muse-ember-1.1'))
        log_ai_usage('suggest_product', 'muse-ember-1.1', success=False, error='the answer was not usable')
        self.assertEqual(AIUsage.objects.count(), 2)       # a caller's own failure still counts

    @override_settings(META_API_KEY='')
    def test_a_missing_key_is_recorded(self):
        with self.assertRaises(LLMConfigError):
            llm_complete(model_id='muse-ember-1.1', user='hi', log_source='suggest_product')
        self.assertFalse(AIUsage.objects.get().success)

    def test_the_words_say_whether_trying_again_helps(self):
        self.assertIn('Trying again will not help', plain_failure(LLMAPIError('x', kind='not_found', status_code=404)))
        self.assertIn('Trying again will not help', plain_failure(LLMConfigError('no key')))
        self.assertIn('in a minute', plain_failure(LLMAPIError('x', kind='rate_limit', status_code=429)))
        self.assertIn('too long', plain_failure(LLMAPIError('x', kind='connection')))
        self.assertIn('in a few minutes', plain_failure(LLMAPIError('x', status_code=503)))
        self.assertIn('different photos', plain_failure(LLMAPIError('x', kind='bad_request', status_code=400)))
