"""One LLM routing layer: purpose → model id → provider → API key → completion.

Provider is the catalog's (Settings > AI), else inferred from the model id: ``grok-*`` → xAI,
``gemini-*`` → Google, ``muse-*`` → Meta (Spark), ``gpt-*`` / ``o<digit>*`` / ``chatgpt-*`` → OpenAI,
anything else → Anthropic. ``AI_PROVIDER`` (auto | anthropic | openai | xai | google | meta)
force-overrides the inference for every call.

Application code should use :func:`llm_chat_text` / :func:`llm_chat_tool_input`
with a purpose name (model + effort chosen in Settings > AI), or :func:`llm_complete`
when it needs token usage / stop reason. No feature code should construct an
``anthropic.Anthropic()`` client or read provider API keys directly.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass

from django.conf import settings

from apps.core.ai_config import ai_effort, ai_model, catalog_provider  # noqa: F401 - re-exported router API
from apps.core.services.llm_api_keys import (
    resolve_anthropic_api_key,
    resolve_google_api_key,
    resolve_meta_api_key,
    resolve_openai_api_key,
    resolve_xai_api_key,
)

logger = logging.getLogger(__name__)

GOOGLE_API_BASE = 'https://generativelanguage.googleapis.com/v1beta'
DEFAULT_TIMEOUT_SECONDS = 60.0
DEFAULT_MAX_TOKENS = 4096
# A turn that uses Anthropic's web tools can pause (stop_reason "pause_turn"); it is sent back to continue.
MAX_PAUSE_RESUMES = 5

PROVIDER_KEY_HINT = {
    'anthropic': 'ANTHROPIC_API_KEY',
    'xai': 'XAI_API_KEY (or GROK_API_KEY)',
    'google': 'GOOGLE_API_KEY (or GEMINI_API_KEY)',
    'meta': 'META_API_KEY',
    'openai': 'OPENAI_API_KEY',
}
PROVIDERS = ('anthropic', 'openai', 'xai', 'google', 'meta')

SUGGEST_MAPPINGS_JSON_SCHEMA: dict = {
    'type': 'object',
    'properties': {
        'suggestions': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'target': {'type': 'string'},
                    'formula': {'type': 'string'},
                    'reasoning': {'type': 'string'},
                    'confidence': {
                        'type': 'string',
                        'enum': ['high', 'medium', 'low'],
                    },
                },
                'required': ['target', 'formula'],
            },
        },
    },
    'required': ['suggestions'],
}


class LLMConfigError(Exception):
    """Missing API key or invalid provider configuration."""


class LLMAPIError(Exception):
    """Normalized provider API failure (any provider).

    ``kind``: auth | rate_limit | bad_request | not_found | connection | api.
    ``status_code``: HTTP status when known.
    """

    def __init__(self, message: str, *, kind: str = 'api', status_code: int | None = None):
        super().__init__(message)
        self.kind = kind
        self.status_code = status_code

    @property
    def retryable(self) -> bool:
        return self.kind in ('rate_limit', 'connection')


def plain_failure(exc: Exception) -> str:
    """Why an AI call failed, in words for staff: whether trying again can help, and what to do."""
    status = getattr(exc, 'status_code', None) or 0
    kind = getattr(exc, 'kind', '')
    if isinstance(exc, LLMConfigError) or kind in ('auth', 'not_found') or status in (401, 403, 404):
        return 'The AI is not working because of a settings problem. Trying again will not help: tell a manager.'
    if kind == 'rate_limit':
        return 'The AI is busy right now. Try again in a minute.'
    if kind == 'connection':
        return 'The AI took too long to answer. Try again.'
    if status >= 500:
        return 'The AI service is having trouble. Try again in a few minutes.'
    return 'The AI could not work with this one. Try less text or different photos.'


@dataclass
class LLMResult:
    text: str
    model_used: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_tokens: int = 0
    cache_read_tokens: int = 0
    stop_reason: str = ''
    response_id: str = ''
    tool_input: dict | None = None
    web_search_requests: int = 0
    web_fetch_requests: int = 0


def resolve_provider(model_id: str) -> str:
    """anthropic | openai | xai | google | meta - by model id, unless AI_PROVIDER forces one."""
    raw = (getattr(settings, 'AI_PROVIDER', None) or 'auto').strip().lower()
    if raw in PROVIDERS:
        return raw
    if raw != 'auto':
        logger.warning('Unknown AI_PROVIDER=%r; using auto.', raw)
    catalog = catalog_provider(model_id)
    if catalog:
        return catalog
    mid = (model_id or '').strip().lower()
    if mid.startswith('grok'):
        return 'xai'
    if mid.startswith('gemini'):
        return 'google'
    if mid.startswith('muse'):
        return 'meta'
    if mid.startswith(('gpt', 'chatgpt')) or (len(mid) > 1 and mid[0] == 'o' and mid[1].isdigit()):
        return 'openai'
    return 'anthropic'


def resolve_api_key(provider: str) -> str:
    """Return the API key for a provider; raise LLMConfigError when missing."""
    if provider == 'xai':
        key = resolve_xai_api_key()
    elif provider == 'google':
        key = resolve_google_api_key()
    elif provider == 'anthropic':
        key = resolve_anthropic_api_key()
    elif provider == 'meta':
        key = resolve_meta_api_key()
    elif provider == 'openai':
        key = resolve_openai_api_key()
    else:
        raise LLMConfigError(f'Unknown LLM provider {provider!r}.')
    if not key:
        raise LLMConfigError(
            f'{PROVIDER_KEY_HINT[provider]} is not configured in .env '
            f'(required for {provider} models).',
        )
    return key


def is_provider_configured(model_id: str) -> bool:
    """True when the API key for this model's provider is present."""
    try:
        resolve_api_key(resolve_provider(model_id))
    except LLMConfigError:
        return False
    return True


EFFORT_SCALE = ('off', 'low', 'medium', 'high', 'max')
# Models that cannot stop thinking (reasoning_effort "none" is a 400).
ALWAYS_THINKS_PREFIXES = ('gpt-6', 'muse-ember')


def effort_payload(provider: str, model_id: str, effort: str | None) -> str | None:
    """Provider-specific effort value, or None when nothing should be sent.

    anthropic: output_config.effort low|medium|high|max
    xai:       reasoning_effort low|medium|high, max -> xhigh
    openai:    reasoning.effort low|medium|high, max -> xhigh (dropped on a 400)
    meta:      reasoning_effort low|medium|high, max -> high (dropped on a 400)
    google:    thinkingConfig.thinkingLevel low|medium|high (max -> high), gemini-3* only

    "off" sends nothing, except to a model that always thinks: sent nothing, it thinks at its own default and can
    use up the whole answer limit (Muse Ember failed 10 of 10 clean-ups that way, #325), so it gets its lowest level.
    """
    e = str(effort or 'off').strip().lower()
    if e not in EFFORT_SCALE:
        return None
    if e == 'off':
        always = str(model_id or '').strip().lower().startswith(ALWAYS_THINKS_PREFIXES)
        return 'low' if always and provider in ('openai', 'meta') else None
    if provider == 'anthropic':
        return e
    if provider in ('xai', 'openai'):
        return 'xhigh' if e == 'max' else e
    if provider == 'meta':
        return 'high' if e == 'max' else e
    if provider == 'google':
        if not str(model_id or '').strip().lower().startswith('gemini-3'):
            return None
        return 'high' if e == 'max' else e
    return None


# Anthropic models that return 400 on ANY non-default temperature / top_p / top_k.
# Prefix match: 'claude-opus-5' also covers claude-opus-5-5.
NO_SAMPLING_PREFIXES = (
    'claude-opus-5', 'claude-opus-4-8', 'claude-opus-4-7',
    'claude-sonnet-5', 'claude-haiku-5', 'claude-fable', 'claude-mythos',
)
# Anthropic models that return 400 on tool_choice type "tool" or "any".
NO_FORCED_TOOL_PREFIXES = (
    'claude-opus-5-5', 'claude-sonnet-5-5',
    'claude-fable-5-1', 'claude-fable-5-2', 'claude-mythos-5-1', 'claude-mythos-5-2',
)
# OpenAI reasoning models: 400 on temperature.
OPENAI_NO_SAMPLING_PREFIXES = ('gpt-5', 'gpt-6', 'o1', 'o3', 'o4')


def model_quirks(provider: str, model_id: str) -> dict:
    """What this model accepts. Applied BEFORE the call so known models never get a 400."""
    mid = str(model_id or '').strip().lower()
    if provider == 'openai':
        return {'temperature': not mid.startswith(OPENAI_NO_SAMPLING_PREFIXES), 'forced_tool': True}
    if provider == 'meta':
        # Meta takes only tool_choice "auto"; asking for a named tool cost one refused call each time (#325).
        return {'temperature': True, 'forced_tool': False}
    if provider != 'anthropic':
        return {'temperature': True, 'forced_tool': True}
    return {
        'temperature': not mid.startswith(NO_SAMPLING_PREFIXES),
        'forced_tool': not mid.startswith(NO_FORCED_TOOL_PREFIXES),
    }


def _relax_call_for_error(call: dict, exc: 'LLMAPIError') -> bool:
    """Drop the one optional parameter a provider rejected. True when something changed.

    Order matters: tool_choice and temperature errors can also mention "thinking",
    so they are checked before effort.
    """
    if exc.status_code not in (400, 422):
        return False
    msg = str(exc).lower()
    if call.get('tool_name') and call.get('force_tool') and 'tool_choice' in msg:
        call['force_tool'] = False
        return True
    if call.get('temperature') is not None and 'temperature' in msg:
        call['temperature'] = None
        return True
    if call.get('effort') and ('effort' in msg or 'thinking' in msg or 'reasoning' in msg):
        call['effort'] = None
        return True
    return False


def suggest_mappings_tools() -> list[dict]:
    """Tool list for the suggest-formulas endpoint (Anthropic input_schema format)."""
    return [
        {
            'name': 'suggest_mappings',
            'description': (
                'Return CSV column formula suggestions for manifest standardization.'
            ),
            'input_schema': SUGGEST_MAPPINGS_JSON_SCHEMA,
        },
    ]


# ── message helpers ──────────────────────────────────────────────────────────

def _message_text(content) -> str:
    """Flatten anthropic-style content blocks to plain text for xAI/Google."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get('type') == 'text':
                parts.append(str(block.get('text') or ''))
            elif isinstance(block, str):
                parts.append(block)
        return '\n'.join(parts)
    return str(content or '')


def _message_images(content) -> list[tuple[str, str]]:
    """Anthropic-style base64 image blocks as (media type, base64 data), for xAI/Google/Spark."""
    if not isinstance(content, list):
        return []
    out = []
    for block in content:
        source = block.get('source') if isinstance(block, dict) and block.get('type') == 'image' else None
        if isinstance(source, dict) and source.get('type') == 'base64' and source.get('data'):
            out.append((str(source.get('media_type') or 'image/jpeg'), str(source['data'])))
    return out


def _build_messages(user, messages) -> list[dict]:
    if messages:
        return list(messages)
    return [{'role': 'user', 'content': user or ''}]


# ── provider calls ───────────────────────────────────────────────────────────

def _anthropic_complete(
    *,
    model_id: str,
    api_key: str,
    system: str,
    messages: list[dict],
    max_tokens: int | None,
    temperature: float | None,
    timeout: float | None,
    tool_name: str | None,
    tools: list[dict] | None,
    effort: str | None = None,
    force_tool: bool = True,
    max_retries: int | None = None,
    server_tools: list[dict] | None = None,
) -> LLMResult:
    """One Anthropic call. ``server_tools`` are Anthropic-run tools (web search, web fetch): the call is
    streamed (a search turn can be quiet for minutes) and a paused turn is sent back until it finishes."""
    import anthropic as anthropic_lib

    client_kwargs: dict = {'api_key': api_key}
    if max_retries is not None:
        client_kwargs['max_retries'] = max_retries
    client = anthropic_lib.Anthropic(**client_kwargs)
    kwargs: dict = {
        'model': model_id,
        'max_tokens': max_tokens or DEFAULT_MAX_TOKENS,
        'messages': messages,
    }
    if system:
        kwargs['system'] = [
            {'type': 'text', 'text': system, 'cache_control': {'type': 'ephemeral'}},
        ]
    # Body fields the pinned SDK's messages.create() has no keyword for (anthropic 1.x
    # dropped temperature; a kwarg there is a TypeError before any request). extra_body
    # sends them on every SDK version.
    extra_body: dict = {}
    if temperature is not None:
        extra_body['temperature'] = temperature
    if timeout is not None:
        kwargs['timeout'] = timeout
    if tools or server_tools:
        kwargs['tools'] = [*(tools or []), *(server_tools or [])]
        if tools and tool_name:
            kwargs['tool_choice'] = (
                {'type': 'tool', 'name': tool_name} if force_tool else {'type': 'auto'}
            )
    if effort:
        extra_body['output_config'] = {'effort': effort}
    if extra_body:
        kwargs['extra_body'] = extra_body

    def send():
        if not server_tools:
            return client.messages.create(**kwargs)
        with client.messages.stream(**kwargs) as stream:
            return stream.get_final_message()

    try:
        response = send()
        turns = [response]
        while getattr(response, 'stop_reason', '') == 'pause_turn' and len(turns) <= MAX_PAUSE_RESUMES:
            # The paused assistant turn goes back unchanged; the server picks up where it stopped.
            kwargs['messages'] = [*kwargs['messages'], {'role': 'assistant', 'content': response.content}]
            response = send()
            turns.append(response)
    except anthropic_lib.AuthenticationError as e:
        raise LLMAPIError(str(e), kind='auth', status_code=401) from e
    except anthropic_lib.RateLimitError as e:
        raise LLMAPIError(str(e), kind='rate_limit', status_code=429) from e
    except anthropic_lib.BadRequestError as e:
        raise LLMAPIError(str(e), kind='bad_request', status_code=400) from e
    except anthropic_lib.NotFoundError as e:
        raise LLMAPIError(str(e), kind='not_found', status_code=404) from e
    except anthropic_lib.APIConnectionError as e:
        raise LLMAPIError(str(e), kind='connection') from e
    except anthropic_lib.APIError as e:
        raise LLMAPIError(str(e), status_code=getattr(e, 'status_code', None)) from e

    text = ''
    tool_input = None
    for block in response.content:
        btype = getattr(block, 'type', '')
        if btype == 'text':
            text += block.text
        elif btype == 'tool_use' and tool_name and getattr(block, 'name', '') == tool_name:
            inp = getattr(block, 'input', None)
            if isinstance(inp, dict) and tool_input is None:
                tool_input = inp

    def total(field: str, of: str = '') -> int:
        """A usage count added up over every request of the turn (each resume is billed)."""
        n = 0
        for turn in turns:
            usage = getattr(turn, 'usage', None)
            if of:
                usage = getattr(usage, of, None)
            value = getattr(usage, field, 0)
            n += value if isinstance(value, int) else 0
        return n

    return LLMResult(
        text=text,
        model_used=getattr(response, 'model', None) or model_id,
        input_tokens=total('input_tokens'),
        output_tokens=total('output_tokens'),
        cache_creation_tokens=total('cache_creation_input_tokens'),
        cache_read_tokens=total('cache_read_input_tokens'),
        stop_reason=str(getattr(response, 'stop_reason', '') or ''),
        response_id=str(getattr(response, 'id', '') or ''),
        tool_input=tool_input,
        web_search_requests=total('web_search_requests', of='server_tool_use'),
        web_fetch_requests=total('web_fetch_requests', of='server_tool_use'),
    )


def _requests_post(url: str, *, headers: dict, payload: dict, timeout: float | None) -> dict:
    import requests

    try:
        resp = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=timeout or DEFAULT_TIMEOUT_SECONDS,
        )
    except requests.RequestException as e:
        raise LLMAPIError(str(e), kind='connection') from e
    if resp.status_code >= 400:
        body = (resp.text or '')[:500]
        kind = {401: 'auth', 403: 'auth', 404: 'not_found', 429: 'rate_limit', 400: 'bad_request'}.get(
            resp.status_code, 'api',
        )
        raise LLMAPIError(
            f'HTTP {resp.status_code} from {url.split("/")[2]}: {body}',
            kind=kind,
            status_code=resp.status_code,
        )
    return resp.json()


def _openai_compatible_complete(
    *,
    base_url: str,
    provider_label: str,
    model_id: str,
    api_key: str,
    system: str,
    messages: list[dict],
    max_tokens: int | None,
    temperature: float | None,
    timeout: float | None,
    tool_name: str | None,
    tools: list[dict] | None,
    effort: str | None = None,
    force_tool: bool = True,
    max_retries: int | None = None,
) -> LLMResult:
    """POST {base_url}/chat/completions in the OpenAI format (xAI, Meta). OpenAI itself: ``_openai_complete``."""
    base_url = base_url.strip().rstrip('/')
    oai_messages = []
    if system:
        oai_messages.append({'role': 'system', 'content': system})
    for m in messages:
        text, images = _message_text(m.get('content')), _message_images(m.get('content'))
        content = text if not images else [{'type': 'text', 'text': text}] + [
            {'type': 'image_url', 'image_url': {'url': f'data:{media};base64,{data}'}} for media, data in images
        ]
        oai_messages.append({'role': m.get('role', 'user'), 'content': content})

    payload: dict = {'model': model_id, 'messages': oai_messages}
    if max_tokens is not None:
        payload['max_tokens'] = max_tokens
    if temperature is not None:
        payload['temperature'] = temperature
    if effort:
        payload['reasoning_effort'] = effort
    if tools:
        payload['tools'] = [
            {
                'type': 'function',
                'function': {
                    'name': t['name'],
                    'description': t.get('description', ''),
                    'parameters': t['input_schema'],
                },
            }
            for t in tools
        ]
        if tool_name:
            payload['tool_choice'] = (
                {'type': 'function', 'function': {'name': tool_name}} if force_tool else 'auto'
            )

    data = _requests_post(
        f'{base_url}/chat/completions',
        headers={'Authorization': f'Bearer {api_key}'},
        payload=payload,
        timeout=timeout,
    )

    choice = (data.get('choices') or [{}])[0]
    message = choice.get('message') or {}
    tool_input = None
    if tool_name:
        for tc in message.get('tool_calls') or []:
            fn = tc.get('function') or {}
            if fn.get('name') == tool_name:
                try:
                    parsed = json.loads(fn.get('arguments') or '{}')
                except json.JSONDecodeError as e:
                    raise ValueError(f'Invalid {provider_label} tool arguments JSON: {e}') from e
                if isinstance(parsed, dict):
                    tool_input = parsed
                    break

    usage = data.get('usage') or {}
    prompt, completion = int(usage.get('prompt_tokens') or 0), int(usage.get('completion_tokens') or 0)
    # Thinking is billed as output. OpenAI counts it inside completion_tokens; xAI reports it apart (then
    # total_tokens is larger than prompt + completion), so it is added here and the logged cost includes it.
    reasoning = int((usage.get('completion_tokens_details') or {}).get('reasoning_tokens') or 0)
    if reasoning and int(usage.get('total_tokens') or 0) >= prompt + completion + reasoning:
        completion += reasoning
    return LLMResult(
        text=str(message.get('content') or ''),
        model_used=str(data.get('model') or model_id),
        input_tokens=prompt,
        output_tokens=completion,
        stop_reason=str(choice.get('finish_reason') or ''),
        response_id=str(data.get('id') or ''),
        tool_input=tool_input,
    )


def _xai_complete(**kwargs) -> LLMResult:
    base_url = (getattr(settings, 'XAI_API_BASE', None) or 'https://api.x.ai/v1')
    return _openai_compatible_complete(base_url=base_url, provider_label='Grok', **kwargs)


OPENAI_MIN_OUTPUT_TOKENS = 16  # a lower max_output_tokens is a 400


def _openai_complete(
    *,
    model_id: str,
    api_key: str,
    system: str,
    messages: list[dict],
    max_tokens: int | None,
    temperature: float | None,
    timeout: float | None,
    tool_name: str | None,
    tools: list[dict] | None,
    effort: str | None = None,
    force_tool: bool = True,
    max_retries: int | None = None,
) -> LLMResult:
    """POST {base}/responses. On /chat/completions every gpt-6 model refuses tools while it thinks, and it always
    thinks (#325), so all OpenAI calls use the Responses API. Nothing is stored at OpenAI (``store`` false)."""
    base_url = (getattr(settings, 'OPENAI_API_BASE', None) or 'https://api.openai.com/v1').strip().rstrip('/')
    items = []
    for m in messages:
        role = m.get('role', 'user')
        text, images = _message_text(m.get('content')), _message_images(m.get('content'))
        content = text if not images else [{'type': 'input_text', 'text': text}] + [
            {'type': 'input_image', 'image_url': f'data:{media};base64,{data}'} for media, data in images
        ]
        items.append({'role': role, 'content': content})

    payload: dict = {'model': model_id, 'input': items, 'store': False}
    if system:
        payload['instructions'] = system
    if max_tokens is not None:
        payload['max_output_tokens'] = max(OPENAI_MIN_OUTPUT_TOKENS, max_tokens)
    if temperature is not None:
        payload['temperature'] = temperature
    if effort:
        payload['reasoning'] = {'effort': effort}
    if tools:
        # strict defaults to true here, which refuses our open-ended schemas (free-form specifications).
        payload['tools'] = [
            {'type': 'function', 'name': t['name'], 'description': t.get('description', ''),
             'parameters': t['input_schema'], 'strict': False}
            for t in tools
        ]
        if tool_name:
            payload['tool_choice'] = {'type': 'function', 'name': tool_name} if force_tool else 'auto'

    data = _requests_post(
        f'{base_url}/responses', headers={'Authorization': f'Bearer {api_key}'}, payload=payload, timeout=timeout,
    )
    if data.get('status') == 'failed':
        raise LLMAPIError(f"OpenAI: {(data.get('error') or {}).get('message') or 'the response failed'}")

    text, tool_input = '', None
    stop = str((data.get('incomplete_details') or {}).get('reason') or data.get('status') or '')
    for item in data.get('output') or []:
        if item.get('type') == 'message':
            text += ''.join(str(c.get('text') or '') for c in item.get('content') or [] if c.get('type') == 'output_text')
        elif item.get('type') == 'function_call' and tool_name and item.get('name') == tool_name and tool_input is None:
            try:
                parsed = json.loads(item.get('arguments') or '{}')
            except json.JSONDecodeError as e:
                if stop != 'completed':
                    continue  # cut off at the answer limit: no usable tool call, same as the other providers
                raise ValueError(f'Invalid OpenAI tool arguments JSON: {e}') from e
            if isinstance(parsed, dict):
                tool_input = parsed

    usage = data.get('usage') or {}
    cached = int((usage.get('input_tokens_details') or {}).get('cached_tokens') or 0)
    return LLMResult(
        text=text,
        model_used=str(data.get('model') or model_id),
        input_tokens=max(0, int(usage.get('input_tokens') or 0) - cached),  # input_tokens counts the cached ones too
        output_tokens=int(usage.get('output_tokens') or 0),                # thinking included
        cache_read_tokens=cached,
        stop_reason='max_tokens' if stop == 'max_output_tokens' else stop,
        response_id=str(data.get('id') or ''),
        tool_input=tool_input,
    )


def _meta_complete(**kwargs) -> LLMResult:
    base_url = (getattr(settings, 'META_API_BASE', None) or 'https://api.meta.ai/v1')
    return _openai_compatible_complete(base_url=base_url, provider_label='Spark', **kwargs)


def _google_complete(
    *,
    model_id: str,
    api_key: str,
    system: str,
    messages: list[dict],
    max_tokens: int | None,
    temperature: float | None,
    timeout: float | None,
    tool_name: str | None,
    tools: list[dict] | None,
    effort: str | None = None,
    force_tool: bool = True,
    max_retries: int | None = None,
) -> LLMResult:
    contents = []
    for m in messages:
        role = 'model' if m.get('role') == 'assistant' else 'user'
        parts = [{'text': _message_text(m.get('content'))}] + [
            {'inline_data': {'mime_type': media, 'data': data}} for media, data in _message_images(m.get('content'))
        ]
        contents.append({'role': role, 'parts': parts})

    generation_config: dict = {}
    if temperature is not None:
        generation_config['temperature'] = temperature
    if max_tokens is not None:
        generation_config['maxOutputTokens'] = max_tokens
    if effort:
        generation_config['thinkingConfig'] = {'thinkingLevel': effort}

    payload: dict = {'contents': contents}
    if system:
        payload['systemInstruction'] = {'parts': [{'text': system}]}
    if generation_config:
        payload['generationConfig'] = generation_config
    if tools:
        payload['tools'] = [
            {
                'functionDeclarations': [
                    {
                        'name': t['name'],
                        'description': t.get('description', ''),
                        # Plain JSON Schema. `parameters` is Google's own subset: a 400 on additionalProperties
                        # and on an empty enum value.
                        'parametersJsonSchema': t['input_schema'],
                    }
                    for t in tools
                ],
            },
        ]
        if tool_name:
            payload['toolConfig'] = {
                'functionCallingConfig': (
                    {'mode': 'ANY', 'allowedFunctionNames': [tool_name]}
                    if force_tool
                    else {'mode': 'AUTO'}
                ),
            }

    data = _requests_post(
        f'{GOOGLE_API_BASE}/models/{model_id}:generateContent',
        headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key},
        payload=payload,
        timeout=timeout,
    )

    candidate = (data.get('candidates') or [{}])[0]
    parts = ((candidate.get('content') or {}).get('parts') or [])
    text = ''.join(str(p.get('text', '')) for p in parts)
    tool_input = None
    if tool_name:
        for p in parts:
            fc = p.get('functionCall')
            if isinstance(fc, dict) and fc.get('name') == tool_name and isinstance(fc.get('args'), dict):
                tool_input = fc['args']
                break

    usage = data.get('usageMetadata') or {}
    return LLMResult(
        text=text,
        model_used=str(data.get('modelVersion') or model_id),
        input_tokens=int(usage.get('promptTokenCount') or 0),
        # Gemini bills its thinking (thoughtsTokenCount) as output, apart from the answer.
        output_tokens=int(usage.get('candidatesTokenCount') or 0) + int(usage.get('thoughtsTokenCount') or 0),
        stop_reason=str(candidate.get('finishReason') or ''),
        response_id=str(data.get('responseId') or ''),
        tool_input=tool_input,
    )


_PROVIDER_CALLS = {
    'anthropic': _anthropic_complete,
    'xai': _xai_complete,
    'google': _google_complete,
    'meta': _meta_complete,
    'openai': _openai_complete,
}


# ── public completion API ────────────────────────────────────────────────────

def llm_complete(
    *,
    model_id: str,
    system: str = '',
    user: str | None = None,
    messages: list[dict] | None = None,
    max_tokens: int | None = DEFAULT_MAX_TOKENS,
    temperature: float | None = None,
    timeout: float | None = None,
    api_key: str | None = None,
    tool_name: str | None = None,
    tools: list[dict] | None = None,
    log_source: str = '',
    log_detail: str = '',
    log_auction_id: int | None = None,
    log_marketplace: str | None = None,
    log_purpose: str = '',
    effort: str | None = None,
    max_retries: int | None = None,
    server_tools: list[dict] | None = None,
) -> LLMResult:
    """One completion call routed by model id. Raises LLMConfigError / LLMAPIError.

    Pass either ``user`` (single-turn) or ``messages`` (multi-turn, anthropic-style
    role/content dicts; content blocks are flattened to text for xAI/Google).

    ``server_tools`` gives the model Anthropic-run web tools, e.g.
    ``[{'type': 'web_search_20260209', 'name': 'web_search', 'max_uses': 10}]``. Anthropic models only.
    The searches made are on the result (``web_search_requests``) and their fee is added to the logged cost.

    Every call is recorded in ``AIUsage`` (the Owner page's AI spend), with ``log_source`` as the feature (else the
    purpose). A failed one is recorded here too, so ``ai_health`` sees every job that keeps failing; a caller that
    logs the same failure while handling it adds no second row (``log_ai_usage``).
    """
    mid = (model_id or '').strip()
    provider = resolve_provider(mid)
    if server_tools and provider != 'anthropic':
        raise LLMConfigError('Web search tools need an Anthropic model.')
    started = time.monotonic()

    def log_failure(exc: Exception) -> None:
        from apps.core.services.ai_usage_log import log_ai_usage

        log_ai_usage(
            log_source or (log_purpose or 'llm').lower(), mid, auction_id=log_auction_id, marketplace=log_marketplace,
            purpose=log_purpose or _source_purpose(log_source), detail=log_detail,
            duration_ms=int((time.monotonic() - started) * 1000), success=False, error=str(exc)[:500],
        )
        exc.usage_logged = True

    try:
        key = api_key or resolve_api_key(provider)
    except LLMConfigError as exc:
        log_failure(exc)
        raise

    quirks = model_quirks(provider, mid)
    if tools and tool_name and not quirks['forced_tool']:
        # tool_choice becomes "auto" for this model, so ask for the tool in the prompt instead.
        system = (system + '\n\n' if system else '') + (
            f'You must answer by calling the tool `{tool_name}`. Do not answer in plain text.'
        )
    call = {
        'model_id': mid,
        'api_key': key,
        'system': system,
        'messages': _build_messages(user, messages),
        'max_tokens': max_tokens,
        'temperature': temperature if quirks['temperature'] else None,
        'timeout': timeout,
        'tool_name': tool_name,
        'tools': tools,
        'effort': effort_payload(provider, mid, effort),
        'force_tool': quirks['forced_tool'],
        'max_retries': max_retries,
    }
    if server_tools:
        call['server_tools'] = server_tools
    for attempt in range(4):
        try:
            result = _PROVIDER_CALLS[provider](**call)
            break
        except LLMAPIError as exc:
            if attempt == 3 or not _relax_call_for_error(call, exc):
                log_failure(exc)
                raise
            logger.warning(
                'LLM %s rejected an optional parameter; retrying without it: %s', mid, exc,
            )

    try:
        from apps.core.services.ai_usage_log import WEB_SEARCH_USD, estimate_cost_usd, log_ai_usage

        web = None
        cost = None
        if result.web_search_requests or result.web_fetch_requests:
            web = {'web_searches': result.web_search_requests, 'web_fetches': result.web_fetch_requests}
            cost = estimate_cost_usd(
                result.model_used, result.input_tokens, result.output_tokens,
                result.cache_creation_tokens, result.cache_read_tokens,
            ) + WEB_SEARCH_USD * result.web_search_requests
        log_ai_usage(
            log_source or (log_purpose or 'llm').lower(),
            result.model_used,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            cache_creation_tokens=result.cache_creation_tokens,
            cache_read_tokens=result.cache_read_tokens,
            auction_id=log_auction_id,
            marketplace=log_marketplace,
            purpose=log_purpose or _source_purpose(log_source),
            duration_ms=int((time.monotonic() - started) * 1000),
            context=web,
            cost_usd=cost,
            detail=log_detail,
            success=True,
            error=None,
        )
    except Exception:  # noqa: BLE001 - usage logging must never fail a call
        logger.exception('AI usage logging failed for %s', log_source or log_purpose)
    return result


def _source_purpose(source: str) -> str:
    """The Settings > AI action a log source belongs to, for callers that pass no purpose."""
    from apps.core.services.ai_actions import SOURCE_PURPOSE

    return SOURCE_PURPOSE.get(source or '', '')


def llm_chat_text(
    *,
    purpose: str,
    system: str,
    user: str | None = None,
    messages: list[dict] | None = None,
    model_override: str | None = None,
    max_tokens: int = 2048,
    temperature: float | None = None,
    timeout: float | None = None,
    log_source: str = '',
    log_detail: str = '',
    log_auction_id: int | None = None,
    log_marketplace: str | None = None,
    effort: str | None = None,
) -> tuple[str, str]:
    """Single chat completion for a configured purpose. Returns (text, model_used)."""
    result = llm_complete(
        model_id=ai_model(purpose, model_override),
        system=system,
        user=user,
        messages=messages,
        max_tokens=max_tokens,
        effort=effort if effort is not None else ai_effort(purpose),
        temperature=temperature,
        timeout=timeout,
        log_source=log_source,
        log_detail=log_detail,
        log_auction_id=log_auction_id,
        log_marketplace=log_marketplace,
        log_purpose=purpose,
    )
    return result.text, result.model_used


def llm_chat_tool_input(
    *,
    purpose: str,
    system: str,
    user: str,
    tool_name: str,
    tools: list[dict],
    model_override: str | None = None,
    temperature: float = 0.0,
    max_tokens: int = 4096,
    timeout: float | None = None,
    log_source: str = '',
    log_detail: str = '',
    effort: str | None = None,
) -> tuple[dict, str]:
    """Forced tool call for a configured purpose; returns (tool input dict, model_used).

    Raises ValueError when the response contains no usable tool call.
    """
    result = llm_complete(
        model_id=ai_model(purpose, model_override),
        system=system,
        user=user,
        max_tokens=max_tokens,
        effort=effort if effort is not None else ai_effort(purpose),
        temperature=temperature,
        timeout=timeout,
        tool_name=tool_name,
        tools=tools,
        log_source=log_source,
        log_detail=log_detail,
        log_purpose=purpose,
    )
    if not isinstance(result.tool_input, dict) or not result.tool_input:
        raise ValueError(f'Model response missing tool call input for {tool_name}')
    return result.tool_input, result.model_used
