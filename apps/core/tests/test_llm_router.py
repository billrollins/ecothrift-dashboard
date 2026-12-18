"""LLM router: provider/key resolution and per-provider completion routing.

All HTTP/SDK traffic is mocked - no network calls. One routing test per provider
(anthropic SDK, xAI REST, Google REST) plus error normalization and purpose lookup.
"""

import json
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, override_settings

from apps.core.services.llm_router import (
    LLMAPIError,
    LLMResult,
    effort_payload,
    LLMConfigError,
    ai_model,
    is_provider_configured,
    llm_chat_text,
    llm_chat_tool_input,
    llm_complete,
    resolve_api_key,
    resolve_provider,
)


@override_settings(AI_PROVIDER='auto')
class ResolveProviderTests(SimpleTestCase):
    def test_model_id_prefixes(self):
        self.assertEqual(resolve_provider('grok-4.3'), 'xai')
        self.assertEqual(resolve_provider('grok-4-1-fast'), 'xai')
        self.assertEqual(resolve_provider('gemini-2.5-flash'), 'google')
        self.assertEqual(resolve_provider('claude-sonnet-4-6'), 'anthropic')
        self.assertEqual(resolve_provider(''), 'anthropic')

    @override_settings(AI_PROVIDER='xai')
    def test_forced_provider_overrides_model_id(self):
        self.assertEqual(resolve_provider('claude-sonnet-4-6'), 'xai')

    @override_settings(AI_PROVIDER='google')
    def test_forced_google(self):
        self.assertEqual(resolve_provider('grok-4.3'), 'google')


@override_settings(
    AI_PROVIDER='auto',
    ANTHROPIC_API_KEY='',
    XAI_API_KEY='',
    GOOGLE_API_KEY='',
    GEMINI_API_KEY='',
)
class ResolveApiKeyTests(SimpleTestCase):
    def test_missing_keys_raise_config_error(self):
        for provider in ('anthropic', 'xai', 'google'):
            with self.assertRaises(LLMConfigError):
                resolve_api_key(provider)

    @override_settings(XAI_API_KEY='xai-k', GOOGLE_API_KEY='goo-k', ANTHROPIC_API_KEY='ant-k')
    def test_present_keys_returned(self):
        self.assertEqual(resolve_api_key('xai'), 'xai-k')
        self.assertEqual(resolve_api_key('google'), 'goo-k')
        self.assertEqual(resolve_api_key('anthropic'), 'ant-k')

    @override_settings(GOOGLE_API_KEY='', GEMINI_API_KEY='gem-k')
    def test_gemini_alias(self):
        self.assertEqual(resolve_api_key('google'), 'gem-k')

    @override_settings(XAI_API_KEY='xai-k')
    def test_is_provider_configured(self):
        self.assertTrue(is_provider_configured('grok-4.3'))
        self.assertFalse(is_provider_configured('claude-sonnet-4-6'))
        self.assertFalse(is_provider_configured('gemini-2.5-flash'))


class _FakeHTTPResponse:
    def __init__(self, payload, status_code=200, text=''):
        self._payload = payload
        self.status_code = status_code
        self.text = text or json.dumps(payload)

    def json(self):
        return self._payload


class _FakeAnthropicBlock:
    def __init__(self, type_, **attrs):
        self.type = type_
        for k, v in attrs.items():
            setattr(self, k, v)


class _FakeAnthropicUsage:
    input_tokens = 11
    output_tokens = 7
    cache_creation_input_tokens = 0
    cache_read_input_tokens = 0


class _FakeAnthropicResponse:
    def __init__(self, blocks):
        self.content = blocks
        self.usage = _FakeAnthropicUsage()
        self.model = 'claude-sonnet-4-6'
        self.stop_reason = 'end_turn'
        self.id = 'msg_test'


@override_settings(
    AI_PROVIDER='auto',
    ANTHROPIC_API_KEY='ant-k',
    XAI_API_KEY='xai-k',
    GOOGLE_API_KEY='goo-k',
    XAI_API_BASE='https://api.x.ai/v1',
)
class RouterCompletionTests(SimpleTestCase):
    def test_anthropic_route(self):
        fake = _FakeAnthropicResponse([_FakeAnthropicBlock('text', text='hello')])
        client = mock.MagicMock()
        client.messages.create.return_value = fake
        with mock.patch('anthropic.Anthropic', return_value=client) as ctor:
            result = llm_complete(
                model_id='claude-sonnet-4-6',
                system='sys',
                user='hi',
                max_tokens=64,
            )
        ctor.assert_called_once_with(api_key='ant-k')
        kwargs = client.messages.create.call_args.kwargs
        self.assertEqual(kwargs['model'], 'claude-sonnet-4-6')
        self.assertEqual(kwargs['max_tokens'], 64)
        self.assertEqual(result.text, 'hello')
        self.assertEqual(result.model_used, 'claude-sonnet-4-6')
        self.assertEqual(result.input_tokens, 11)
        self.assertEqual(result.output_tokens, 7)

    def test_anthropic_tool_input(self):
        fake = _FakeAnthropicResponse([
            _FakeAnthropicBlock('tool_use', name='suggest_mappings', input={'suggestions': []}),
        ])
        client = mock.MagicMock()
        client.messages.create.return_value = fake
        tools = [{'name': 'suggest_mappings', 'description': '', 'input_schema': {'type': 'object'}}]
        with mock.patch('anthropic.Anthropic', return_value=client):
            result = llm_complete(
                model_id='claude-sonnet-4-6',
                system='sys',
                user='hi',
                tool_name='suggest_mappings',
                tools=tools,
            )
        self.assertEqual(result.tool_input, {'suggestions': []})
        kwargs = client.messages.create.call_args.kwargs
        self.assertEqual(kwargs['tool_choice'], {'type': 'tool', 'name': 'suggest_mappings'})

    def test_xai_route(self):
        payload = {
            'id': 'cmpl-1',
            'model': 'grok-4.3',
            'choices': [{'message': {'content': 'grok says hi'}, 'finish_reason': 'stop'}],
            'usage': {'prompt_tokens': 5, 'completion_tokens': 3},
        }
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(payload)) as post:
            result = llm_complete(model_id='grok-4.3', system='sys', user='hi', temperature=0)
        url = post.call_args.args[0]
        self.assertIn('api.x.ai', url)
        sent = post.call_args.kwargs['json']
        self.assertEqual(sent['model'], 'grok-4.3')
        self.assertEqual(sent['temperature'], 0)
        self.assertEqual(sent['messages'][0], {'role': 'system', 'content': 'sys'})
        self.assertEqual(
            post.call_args.kwargs['headers']['Authorization'], 'Bearer xai-k',
        )
        self.assertEqual(result.text, 'grok says hi')
        self.assertEqual(result.input_tokens, 5)

    def test_google_route(self):
        payload = {
            'modelVersion': 'gemini-2.5-flash',
            'candidates': [
                {'content': {'parts': [{'text': 'gemini says hi'}]}, 'finishReason': 'STOP'},
            ],
            'usageMetadata': {'promptTokenCount': 9, 'candidatesTokenCount': 4},
        }
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(payload)) as post:
            result = llm_complete(model_id='gemini-2.5-flash', system='sys', user='hi')
        url = post.call_args.args[0]
        self.assertIn('generativelanguage.googleapis.com', url)
        self.assertIn('gemini-2.5-flash:generateContent', url)
        self.assertEqual(post.call_args.kwargs['headers']['x-goog-api-key'], 'goo-k')
        sent = post.call_args.kwargs['json']
        self.assertEqual(sent['systemInstruction'], {'parts': [{'text': 'sys'}]})
        self.assertEqual(result.text, 'gemini says hi')
        self.assertEqual(result.output_tokens, 4)

    def test_a_photo_reaches_xai_and_google_too(self):
        """Anthropic-style image blocks (Add item's AI fill photo) are turned into each provider's own form."""
        content = [{'type': 'text', 'text': 'what is it'},
                   {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': 'QUJD'}}]
        xai = {'model': 'grok-4.3', 'choices': [{'message': {'content': 'a lamp'}}], 'usage': {}}
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(xai)) as post:
            llm_complete(model_id='grok-4.3', messages=[{'role': 'user', 'content': content}])
        self.assertEqual(post.call_args.kwargs['json']['messages'][0]['content'], [
            {'type': 'text', 'text': 'what is it'},
            {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,QUJD'}},
        ])
        google = {'candidates': [{'content': {'parts': [{'text': 'a lamp'}]}}], 'usageMetadata': {}}
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(google)) as post:
            llm_complete(model_id='gemini-2.5-flash', messages=[{'role': 'user', 'content': content}])
        self.assertEqual(post.call_args.kwargs['json']['contents'][0]['parts'], [
            {'text': 'what is it'}, {'inline_data': {'mime_type': 'image/jpeg', 'data': 'QUJD'}},
        ])
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(xai)) as post:   # text alone is unchanged
            llm_complete(model_id='grok-4.3', user='hi')
        self.assertEqual(post.call_args.kwargs['json']['messages'][0]['content'], 'hi')

    def test_google_tool_input(self):
        payload = {
            'candidates': [
                {
                    'content': {
                        'parts': [
                            {'functionCall': {'name': 'suggest_mappings', 'args': {'suggestions': [{'target': 't', 'formula': 'f'}]}}},
                        ],
                    },
                },
            ],
        }
        tools = [{'name': 'suggest_mappings', 'description': '', 'input_schema': {'type': 'object'}}]
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(payload)) as post:
            data, model_used = llm_chat_tool_input(
                purpose='PREPROCESSING_SUGGEST',
                model_override='gemini-2.5-flash',
                system='sys',
                user='hi',
                tool_name='suggest_mappings',
                tools=tools,
            )
        sent = post.call_args.kwargs['json']
        self.assertEqual(
            sent['toolConfig'],
            {'functionCallingConfig': {'mode': 'ANY', 'allowedFunctionNames': ['suggest_mappings']}},
        )
        self.assertEqual(data['suggestions'][0]['formula'], 'f')
        self.assertEqual(model_used, 'gemini-2.5-flash')

    def test_xai_tool_input(self):
        payload = {
            'model': 'grok-4.3',
            'choices': [
                {
                    'message': {
                        'content': '',
                        'tool_calls': [
                            {'function': {'name': 'suggest_mappings', 'arguments': json.dumps({'suggestions': []})}},
                        ],
                    },
                },
            ],
        }
        tools = [{'name': 'suggest_mappings', 'description': '', 'input_schema': {'type': 'object'}}]
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(payload)) as post:
            data, _ = llm_chat_tool_input(
                purpose='PREPROCESSING_SUGGEST',
                model_override='grok-4.3',
                system='sys',
                user='hi',
                tool_name='suggest_mappings',
                tools=tools,
            )
        sent = post.call_args.kwargs['json']
        self.assertEqual(sent['tool_choice'], {'type': 'function', 'function': {'name': 'suggest_mappings'}})
        self.assertEqual(data, {'suggestions': []})

    def test_missing_tool_call_raises_value_error(self):
        payload = {'choices': [{'message': {'content': 'no tool'}}]}
        tools = [{'name': 'suggest_mappings', 'description': '', 'input_schema': {'type': 'object'}}]
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(payload)):
            with self.assertRaises(ValueError):
                llm_chat_tool_input(
                    purpose='PREPROCESSING_SUGGEST',
                    model_override='grok-4.3',
                    system='sys',
                    user='hi',
                    tool_name='suggest_mappings',
                    tools=tools,
                )

    def test_http_429_normalized_to_retryable_rate_limit(self):
        with mock.patch(
            'requests.post',
            return_value=_FakeHTTPResponse({}, status_code=429, text='slow down'),
        ):
            with self.assertRaises(LLMAPIError) as ctx:
                llm_complete(model_id='grok-4.3', system='', user='hi')
        self.assertEqual(ctx.exception.kind, 'rate_limit')
        self.assertTrue(ctx.exception.retryable)
        self.assertEqual(ctx.exception.status_code, 429)

    def test_http_401_normalized_to_auth(self):
        with mock.patch(
            'requests.post',
            return_value=_FakeHTTPResponse({}, status_code=401, text='bad key'),
        ):
            with self.assertRaises(LLMAPIError) as ctx:
                llm_complete(model_id='gemini-2.5-flash', system='', user='hi')
        self.assertEqual(ctx.exception.kind, 'auth')
        self.assertFalse(ctx.exception.retryable)

    @override_settings(XAI_API_KEY='')
    def test_missing_key_raises_config_error_before_any_call(self):
        with mock.patch('requests.post') as post:
            with self.assertRaises(LLMConfigError):
                llm_complete(model_id='grok-4.3', system='', user='hi')
        post.assert_not_called()


@override_settings(
    AI_PROVIDER='auto',
    XAI_API_KEY='xai-k',
    AI_MODEL='grok-4-1-fast',
)
class PurposeResolutionTests(SimpleTestCase):
    def test_ai_model_purpose_lookup_and_override(self):
        # No database here, so every purpose uses the AI_MODEL fallback.
        self.assertEqual(ai_model('AI_CHAT'), 'grok-4-1-fast')
        self.assertEqual(ai_model('AI_CHAT', 'gemini-2.5-flash'), 'gemini-2.5-flash')
        self.assertEqual(ai_model('NO_SUCH_PURPOSE'), 'grok-4-1-fast')

    def test_llm_chat_text_uses_purpose_model(self):
        payload = {
            'model': 'grok-4-1-fast',
            'choices': [{'message': {'content': 'ok'}}],
        }
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(payload)) as post:
            text, model_used = llm_chat_text(purpose='AI_CHAT', system='s', user='u')
        self.assertEqual(post.call_args.kwargs['json']['model'], 'grok-4-1-fast')
        self.assertEqual(text, 'ok')
        self.assertEqual(model_used, 'grok-4-1-fast')


@override_settings(
    AI_PROVIDER='auto',
    ANTHROPIC_API_KEY='ant-k',
    XAI_API_KEY='xai-k',
    GOOGLE_API_KEY='goo-k',
    XAI_API_BASE='https://api.x.ai/v1',
)
class EffortAndCompatRetryTests(SimpleTestCase):
    XAI_OK = {'choices': [{'message': {'content': 'ok'}, 'finish_reason': 'stop'}], 'model': 'grok-4.7'}
    GOOGLE_OK = {'candidates': [{'content': {'parts': [{'text': 'ok'}]}, 'finishReason': 'STOP'}]}

    def _anthropic_client(self):
        client = mock.MagicMock()
        client.messages.create.return_value = _FakeAnthropicResponse(
            [_FakeAnthropicBlock('text', text='ok')],
        )
        return client

    def test_effort_payload_mapping(self):
        self.assertIsNone(effort_payload('anthropic', 'claude-opus-5-5', 'off'))
        self.assertIsNone(effort_payload('anthropic', 'claude-opus-5-5', None))
        self.assertEqual(effort_payload('anthropic', 'claude-opus-5-5', 'max'), 'max')
        self.assertEqual(effort_payload('xai', 'grok-4.7', 'medium'), 'medium')
        self.assertEqual(effort_payload('xai', 'grok-4.7', 'max'), 'xhigh')
        self.assertEqual(effort_payload('google', 'gemini-3.8-flash', 'medium'), 'medium')
        self.assertEqual(effort_payload('google', 'gemini-3.8-flash', 'max'), 'high')
        self.assertIsNone(effort_payload('google', 'gemini-2.5-flash', 'high'))
        self.assertIsNone(effort_payload('xai', 'grok-4.7', 'bogus'))

    def test_anthropic_effort_goes_in_extra_body(self):
        client = self._anthropic_client()
        with mock.patch('anthropic.Anthropic', return_value=client):
            llm_complete(model_id='claude-sonnet-4-6', user='hi', effort='high')
        kwargs = client.messages.create.call_args.kwargs
        self.assertEqual(kwargs['extra_body'], {'output_config': {'effort': 'high'}})

    def test_anthropic_effort_off_sends_nothing(self):
        client = self._anthropic_client()
        with mock.patch('anthropic.Anthropic', return_value=client) as ctor:
            llm_complete(model_id='claude-sonnet-4-6', user='hi', effort='off')
        self.assertNotIn('extra_body', client.messages.create.call_args.kwargs)
        ctor.assert_called_once_with(api_key='ant-k')

    def test_anthropic_max_retries_is_passed_to_client(self):
        client = self._anthropic_client()
        with mock.patch('anthropic.Anthropic', return_value=client) as ctor:
            llm_complete(model_id='claude-sonnet-4-6', user='hi', max_retries=0)
        ctor.assert_called_once_with(api_key='ant-k', max_retries=0)

    def test_xai_reasoning_effort(self):
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(self.XAI_OK)) as post:
            llm_complete(model_id='grok-4.7', user='hi', effort='max')
        self.assertEqual(post.call_args.kwargs['json']['reasoning_effort'], 'xhigh')

    def test_google_thinking_level(self):
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(self.GOOGLE_OK)) as post:
            llm_complete(model_id='gemini-3.8-flash', user='hi', effort='low')
        sent = post.call_args.kwargs['json']
        self.assertEqual(sent['generationConfig']['thinkingConfig'], {'thinkingLevel': 'low'})

    def test_retry_drops_rejected_effort(self):
        bad = _FakeHTTPResponse(
            {}, status_code=400,
            text='Model grok-4.20-0309-reasoning does not support parameter reasoningEffort.',
        )
        with mock.patch('requests.post', side_effect=[bad, _FakeHTTPResponse(self.XAI_OK)]) as post:
            result = llm_complete(model_id='grok-4.20-0309-reasoning', user='hi', effort='high')
        self.assertEqual(result.text, 'ok')
        self.assertEqual(post.call_count, 2)
        self.assertIn('reasoning_effort', post.call_args_list[0].kwargs['json'])
        self.assertNotIn('reasoning_effort', post.call_args_list[1].kwargs['json'])

    def test_unrelated_400_is_not_retried(self):
        bad = _FakeHTTPResponse({}, status_code=400, text='bad field')
        with mock.patch('requests.post', side_effect=[bad]) as post:
            with self.assertRaises(LLMAPIError):
                llm_complete(model_id='grok-4.7', user='hi', effort='high')
        self.assertEqual(post.call_count, 1)

    def test_retry_drops_temperature_then_forced_tool(self):
        stub = mock.Mock(side_effect=[
            LLMAPIError('temperature is not supported for this model', kind='bad_request', status_code=400),
            LLMAPIError('tool_choice: type "tool" and "any" are not supported for this model.', kind='bad_request', status_code=400),
            LLMResult(text='', model_used='claude-opus-5-5', tool_input={'a': 1}),
        ])
        tools = [{'name': 't', 'description': '', 'input_schema': {'type': 'object', 'properties': {}}}]
        # A model NOT on the quirk lists, so this exercises the retry backstop.
        with mock.patch.dict('apps.core.services.llm_router._PROVIDER_CALLS', {'anthropic': stub}):
            result = llm_complete(
                model_id='claude-sonnet-4-6', user='hi', temperature=0.0, tool_name='t', tools=tools,
            )
        self.assertEqual(result.tool_input, {'a': 1})
        self.assertEqual(stub.call_count, 3)
        self.assertIsNone(stub.call_args_list[1].kwargs['temperature'])
        self.assertTrue(stub.call_args_list[1].kwargs['force_tool'])
        self.assertFalse(stub.call_args_list[2].kwargs['force_tool'])

    def test_anthropic_request_fits_installed_sdk(self):
        # Real client, create() autospecced from the installed SDK: an unknown kwarg
        # raises TypeError here exactly as it does in production. No network.
        import anthropic
        from anthropic.resources.messages import Messages

        client = anthropic.Anthropic(api_key='ant-k')
        tools = [{'name': 't', 'description': '', 'input_schema': {'type': 'object', 'properties': {}}}]
        with mock.patch('anthropic.Anthropic', return_value=client), mock.patch.object(
            Messages, 'create', autospec=True,
            return_value=_FakeAnthropicResponse([_FakeAnthropicBlock('text', text='ok')]),
        ) as create:
            result = llm_complete(
                model_id='claude-haiku-4-5', system='sys', user='hi', temperature=0.2,
                timeout=30, effort='low', tool_name='t', tools=tools,
            )
        self.assertEqual(result.text, 'ok')
        kwargs = create.call_args.kwargs
        self.assertNotIn('temperature', kwargs)
        self.assertEqual(
            kwargs['extra_body'], {'temperature': 0.2, 'output_config': {'effort': 'low'}},
        )
        self.assertEqual(kwargs['model'], 'claude-haiku-4-5')
        self.assertEqual(kwargs['timeout'], 30)
        self.assertEqual(kwargs['tool_choice'], {'type': 'tool', 'name': 't'})

    def test_opus_5_5_is_compatible_up_front(self):
        client = self._anthropic_client()
        client.messages.create.return_value = _FakeAnthropicResponse(
            [_FakeAnthropicBlock('tool_use', name='t', input={'a': 1})],
        )
        tools = [{'name': 't', 'description': '', 'input_schema': {'type': 'object', 'properties': {}}}]
        with mock.patch('anthropic.Anthropic', return_value=client):
            result = llm_complete(
                model_id='claude-opus-5-5', system='sys', user='hi', temperature=0.0,
                tool_name='t', tools=tools,
            )
        self.assertEqual(client.messages.create.call_count, 1)
        kwargs = client.messages.create.call_args.kwargs
        self.assertNotIn('temperature', kwargs)
        self.assertNotIn('extra_body', kwargs)
        self.assertEqual(kwargs['tool_choice'], {'type': 'auto'})
        self.assertIn('You must answer by calling the tool `t`', kwargs['system'][0]['text'])
        self.assertEqual(result.tool_input, {'a': 1})


@override_settings(AI_PROVIDER='auto', META_API_KEY='meta-k', META_API_BASE='https://api.meta.ai/v1')
class MetaSparkTests(SimpleTestCase):
    OK = {
        'id': 'cmpl-m',
        'model': 'muse-spark-1.3',
        'choices': [{'message': {'content': 'Household'}, 'finish_reason': 'stop'}],
        'usage': {'prompt_tokens': 9, 'completion_tokens': 40},
    }

    def test_muse_models_route_to_meta(self):
        self.assertEqual(resolve_provider('muse-spark-1.3-contributor'), 'meta')
        self.assertEqual(resolve_api_key('meta'), 'meta-k')

    @override_settings(META_API_KEY='')
    def test_missing_meta_key(self):
        with self.assertRaises(LLMConfigError):
            resolve_api_key('meta')

    def test_meta_route_and_effort(self):
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(self.OK)) as post:
            result = llm_complete(model_id='muse-spark-1.3', system='sys', user='hi', effort='max')
        self.assertEqual(post.call_args.args[0], 'https://api.meta.ai/v1/chat/completions')
        self.assertEqual(post.call_args.kwargs['headers']['Authorization'], 'Bearer meta-k')
        self.assertEqual(post.call_args.kwargs['json']['reasoning_effort'], 'high')
        self.assertEqual(result.text, 'Household')
        self.assertEqual(result.output_tokens, 40)
        self.assertEqual(effort_payload('meta', 'muse-spark-1.3', 'low'), 'low')

    def test_a_tool_is_asked_for_in_words_because_meta_takes_only_auto(self):
        tools = [{'name': 'draft', 'description': 'd', 'input_schema': {'type': 'object', 'properties': {}}}]
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(self.OK)) as post:
            llm_complete(model_id='muse-ember-1.1', system='sys', user='hi', tools=tools, tool_name='draft')
        sent = post.call_args.kwargs['json']
        self.assertEqual((post.call_count, sent['tool_choice']), (1, 'auto'))
        self.assertIn('calling the tool `draft`', sent['messages'][0]['content'])


@override_settings(AI_PROVIDER='auto', OPENAI_API_KEY='oai-k', OPENAI_API_BASE='https://api.openai.com/v1', GOOGLE_API_KEY='goo-k')
class OpenAIResponsesTests(SimpleTestCase):
    """OpenAI through /responses, so gpt-6 models can use tools (#325)."""

    SCHEMA = {'type': 'object', 'properties': {'c': {'type': 'string', 'enum': ['new', '']}}, 'additionalProperties': False}
    TOOLS = [{'name': 'draft', 'description': 'd', 'input_schema': SCHEMA}]
    PHOTO = {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': 'QUJD'}}

    def _ok(self, **over):
        return {'id': 'resp-1', 'model': 'gpt-6.2-sol', 'status': 'completed', 'incomplete_details': None,
                'output': [{'type': 'reasoning', 'summary': []},
                           {'type': 'function_call', 'name': 'draft', 'arguments': '{"c": "new"}'},
                           {'type': 'message', 'content': [{'type': 'output_text', 'text': 'done'}]}],
                'usage': {'input_tokens': 100, 'input_tokens_details': {'cached_tokens': 60}, 'output_tokens': 20}, **over}

    def test_tools_photo_and_effort(self):
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(self._ok())) as post:
            result = llm_complete(model_id='gpt-6.2-sol', system='sys', temperature=0.0, effort='max', max_tokens=5,
                                  messages=[{'role': 'user', 'content': [{'type': 'text', 'text': 'hi'}, self.PHOTO]}],
                                  tool_name='draft', tools=self.TOOLS)
        self.assertEqual(post.call_count, 1)                       # nothing refused and sent again
        self.assertEqual(post.call_args.args[0], 'https://api.openai.com/v1/responses')
        sent = post.call_args.kwargs['json']
        self.assertEqual((sent['instructions'], sent['reasoning'], sent['store'], sent['max_output_tokens']),
                         ('sys', {'effort': 'xhigh'}, False, 16))
        self.assertNotIn('temperature', sent)
        self.assertEqual(sent['input'][0]['content'], [
            {'type': 'input_text', 'text': 'hi'}, {'type': 'input_image', 'image_url': 'data:image/png;base64,QUJD'}])
        self.assertEqual(sent['tools'], [{'type': 'function', 'name': 'draft', 'description': 'd',
                                          'parameters': self.SCHEMA, 'strict': False}])
        self.assertEqual(sent['tool_choice'], {'type': 'function', 'name': 'draft'})
        self.assertEqual((result.tool_input, result.text, result.stop_reason), ({'c': 'new'}, 'done', 'completed'))
        self.assertEqual((result.input_tokens, result.cache_read_tokens, result.output_tokens), (40, 60, 20))

    def test_a_cut_off_answer_is_no_tool_call(self):
        cut = self._ok(status='incomplete', incomplete_details={'reason': 'max_output_tokens'},
                       output=[{'type': 'function_call', 'name': 'draft', 'arguments': '{"c": "ne'}])
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(cut)):
            result = llm_complete(model_id='gpt-6.2-sol', user='hi', tool_name='draft', tools=self.TOOLS)
        self.assertEqual((result.tool_input, result.stop_reason), (None, 'max_tokens'))

    def test_a_failed_response_is_an_error(self):
        bad = self._ok(status='failed', error={'message': 'server trouble'}, output=[])
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(bad)), self.assertRaises(LLMAPIError) as caught:
            llm_complete(model_id='gpt-6.2-sol', user='hi')
        self.assertIn('server trouble', str(caught.exception))

    def test_effort_off_is_low_for_a_model_that_always_thinks(self):
        self.assertEqual(effort_payload('openai', 'gpt-6.3-astra', 'off'), 'low')
        self.assertEqual(effort_payload('meta', 'muse-ember-1.1', None), 'low')
        self.assertIsNone(effort_payload('meta', 'muse-spark-1.3', 'off'))
        self.assertIsNone(effort_payload('openai', 'gpt-5.4', 'off'))

    def test_gemini_gets_the_schema_as_plain_json_schema(self):
        answer = {'candidates': [{'content': {'parts': [{'functionCall': {'name': 'draft', 'args': {'c': ''}}}]}}]}
        with mock.patch('requests.post', return_value=_FakeHTTPResponse(answer)) as post:
            result = llm_complete(model_id='gemini-4-neon', user='hi', tool_name='draft', tools=self.TOOLS)
        declared = post.call_args.kwargs['json']['tools'][0]['functionDeclarations'][0]
        self.assertEqual(declared['parametersJsonSchema'], self.SCHEMA)
        self.assertNotIn('parameters', declared)
        self.assertEqual(result.tool_input, {'c': ''})


class _FakeServerToolUse:
    def __init__(self, searches, fetches):
        self.web_search_requests = searches
        self.web_fetch_requests = fetches


class _FakeStream:
    """``client.messages.stream(...)`` as a context manager that hands back one final message."""

    def __init__(self, message):
        self._message = message

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_final_message(self):
        return self._message


@override_settings(AI_PROVIDER='auto', ANTHROPIC_API_KEY='ant-k', XAI_API_KEY='xai-k')
class ServerToolTests(SimpleTestCase):
    """Anthropic-run web tools through the router (Dash Update #110)."""

    WEB = [{'type': 'web_search_20260209', 'name': 'web_search', 'max_uses': 3}]
    TOOLS = [{'name': 'report', 'description': '', 'input_schema': {'type': 'object'}}]

    def _turn(self, blocks, stop_reason, searches, fetches):
        turn = _FakeAnthropicResponse(blocks)
        turn.model = 'claude-opus-5-5'
        turn.stop_reason = stop_reason
        turn.usage.server_tool_use = _FakeServerToolUse(searches, fetches)
        return turn

    def test_web_tools_stream_resume_a_paused_turn_and_count_the_searches(self):
        paused = self._turn([_FakeAnthropicBlock('server_tool_use', name='web_search')], 'pause_turn', 2, 1)
        final = self._turn([_FakeAnthropicBlock('tool_use', name='report', input={'ok': True})], 'tool_use', 1, 0)
        client = mock.MagicMock()
        client.messages.stream.side_effect = [_FakeStream(paused), _FakeStream(final)]
        with mock.patch('anthropic.Anthropic', return_value=client), mock.patch(
            'apps.core.services.ai_usage_log.log_ai_usage',
        ) as log, mock.patch('apps.core.services.ai_usage_log.estimate_cost_usd', return_value=Decimal('0.5')):
            result = llm_complete(
                model_id='claude-opus-5-5', system='sys', user='check these', effort='high',
                tools=self.TOOLS, tool_name='report', server_tools=self.WEB, log_source='ai_price_check',
            )
        client.messages.create.assert_not_called()  # a web turn is streamed
        first, second = [c.kwargs for c in client.messages.stream.call_args_list]
        self.assertEqual(first['tools'], [*self.TOOLS, *self.WEB])
        self.assertEqual(first['tool_choice'], {'type': 'auto'})  # Opus 5.5 takes no forced tool
        self.assertEqual(first['extra_body'], {'output_config': {'effort': 'high'}})
        self.assertEqual(first['messages'], [{'role': 'user', 'content': 'check these'}])
        # The paused assistant turn goes back unchanged, with no extra user message.
        self.assertEqual(second['messages'][1:], [{'role': 'assistant', 'content': paused.content}])
        self.assertEqual(result.tool_input, {'ok': True})
        self.assertEqual((result.web_search_requests, result.web_fetch_requests), (3, 1))
        self.assertEqual((result.input_tokens, result.output_tokens), (22, 14))  # both requests are billed
        logged = log.call_args.kwargs
        self.assertEqual(logged['context'], {'web_searches': 3, 'web_fetches': 1})
        self.assertEqual(logged['cost_usd'], Decimal('0.53'))  # tokens plus $0.01 a search

    def test_a_plain_call_is_not_streamed_and_logs_no_web_cost(self):
        client = mock.MagicMock()
        client.messages.create.return_value = _FakeAnthropicResponse([_FakeAnthropicBlock('text', text='ok')])
        with mock.patch('anthropic.Anthropic', return_value=client), mock.patch(
            'apps.core.services.ai_usage_log.log_ai_usage',
        ) as log:
            result = llm_complete(model_id='claude-sonnet-4-6', user='hi')
        client.messages.stream.assert_not_called()
        self.assertEqual((result.web_search_requests, result.web_fetch_requests), (0, 0))
        self.assertIsNone(log.call_args.kwargs['context'])
        self.assertIsNone(log.call_args.kwargs['cost_usd'])

    def test_web_tools_need_an_anthropic_model(self):
        with self.assertRaises(LLMConfigError):
            llm_complete(model_id='grok-4.7', user='hi', server_tools=self.WEB)
