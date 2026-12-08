"""The two AI questions of the Light box loop (Bill's design, 2026-12-08), both through the router.

1. ``read``: the photos and any scanned codes in; the product vector text out (the product standard's format), with
   the brand, model, category, key specs, every code readable in the photos, and the packaging state.
2. ``decide``: the photos beside the numbered candidates in; ``match`` (a number, or 0), ``need`` (when unsure, the
   one thing that would settle it) and ``updates`` (field JSON; with 0 it carries every field of a new product) out.

Models (Settings > AI): ``LIGHTBOX_MATCH`` is the cheap, fast vision model that asks both questions. Only an unsure
answer goes up to ``LIGHTBOX_CHECK`` (Sonnet 5.5 at medium effort, the house ladder), which decides again.
The first model is Haiku 5.5 with thinking off, not the Fast tier's Spark Contributor: timed on this read on
2026-12-08, Spark took 13 to 22 seconds a call (it thinks at length) where Haiku took 5 to 7, at the same price
for what goes in. A person is standing at the light box waiting on it.
The dedupe rule is in the prompt: when in doubt, match an existing candidate over making a new product.
"""
from __future__ import annotations

import json
import time
from decimal import Decimal
from typing import Any

PROMPT_VERSION = 'lb-2'   # lb-2 (2026-12-08): is_item false only for no product at all (a box is an item)
PURPOSE = 'LIGHTBOX_MATCH'
PURPOSE_CHECK = 'LIGHTBOX_CHECK'
AI_FEATURE = 'lightbox'
# What runs when Settings > AI has no row or no model for the purpose (a test database, a fresh install).
DEFAULT_MODEL = {PURPOSE: 'claude-haiku-5-5', PURPOSE_CHECK: 'claude-sonnet-5-5'}
DEFAULT_EFFORT = {PURPOSE: 'off', PURPOSE_CHECK: 'medium'}
CONFIDENCES = ('high', 'medium', 'low')
PACKAGING = ('sealed_box', 'open_box', 'loose')
TIMEOUT = 45.0


class LightBoxAIError(Exception):
    pass


def model_for(purpose: str) -> tuple[str, str]:
    """(model id, effort) for a purpose: Settings > AI when it names a model there, else the default above."""
    from apps.core.ai_config import resolve

    r = resolve(purpose)
    if r['model_from'] == 'env':
        return DEFAULT_MODEL[purpose], DEFAULT_EFFORT[purpose]
    return r['model'], r['effort']


def _categories_table() -> str:
    from apps.inventory.services import standardize as std

    return std._section(std.TAXONOMY.read_text(encoding='utf-8'), 'Categories and subcategories')


DESK = ('You are at the receiving desk of a thrift store that buys truckloads of store returns and overstock. '
        'A person holds a phone over ONE item on a white background.')


def read_system() -> str:
    return f"""{DESK} You get one or more photos of that item, and sometimes codes that were scanned off it with what
those codes are called on file. Read the item and call the tool `read_item`.

# What to report
- is_item: false only when the photos show no product at all (an empty table, only a hand, a total blur). A
  box, a package, a bag or part of an item is an item: read what you can.
- title: the product the way a catalog writes it: brand, the line or model name, what it is, then the key product
  specs (size, count, capacity). Title Case, at most 120 characters. No colour, no condition words.
- brand: the consumer brand printed on the item, correctly cased; "Generic" when none shows. Never invent one. A
  license (Disney, Marvel) or a retailer is not the brand.
- model: the base model number printed on the item or its box, else "".
- vector_text: the words a search would use to find exactly this product: brand, line or model name, type, use,
  material, audience, the product specs, and 2 to 4 synonyms. Lowercase, space separated, no filler words (no
  "the", "for", "with", "of"). Never the colour, pattern, finish, apparel size or condition: two items of the same
  product must get the same vector text.
- category, subcategory: exact names from the table below.
- key_specs: the facts that make this a different product from a similar one, each as a name and a value: size,
  count or pack size, capacity, wattage, screen size, piece count, bed size, age grade. Only what the photos or the
  codes' names state. Short values with units.
- item_details: colour, pattern, apparel size, each as a name and a value: details of this one item.
- codes: every code you can read in the photos, exactly as printed: the digits under a barcode (UPC or EAN), a
  model or part number, an item or SKU number. Never guess a digit; leave a code out when any digit is unclear.
- packaging: sealed_box (a factory-sealed retail box or package), open_box (a retail box that was opened or
  re-taped), loose (no retail packaging).
- confidence: high when the brand and what it is are printed and readable; medium when you know what it is but not
  exactly which one; low when you are guessing.

# Categories and subcategories
{_categories_table()}"""


DECIDE_SYSTEM = f"""{DESK} You get the photos of that item, what was already read off it, and a numbered list of
candidates: lines of the manifest of the truck being unloaded (from "this truck"), then products already in the
store's catalog (from "catalog"). Decide which candidate is this exact product and call the tool `decide_match`.

# The same product
The same brand, the same line or model, the same kind of thing, the same size, count and capacity. Colour, pattern
and condition do not matter: they are details of one item. A manifest line names the product the way the seller
wrote it, often shorter or longer than the box; that is still the same product. A candidate whose `why` is
"same code" carries a code that was scanned or read off the item: it is the product unless the photos plainly show
something else.

# The rule for doubt
Prefer a candidate over 0. A wrong match is cheaper to fix than the same product made twice, so when a candidate
could be this product and nothing in the photos rules it out, choose it. Answer 0 only when no candidate could be
this product. When a "this truck" line and a "catalog" product are both this product, choose the line.

# The answer
- match: the number of the candidate, or 0.
- confidence: high (the photos show it is this one), medium (most likely this one), low (a guess between
  candidates, or a 0 you doubt).
- need: when confidence is not high, the ONE thing that would settle it, in 2 to 4 words a person can act on:
  "barcode", "back label", "model plate", "front of box", "size label", "side with the count". "" when confidence
  is high.
- updates: an object of fields.
  - With a match: only fields the photos show that the candidate lacks or has plainly wrong (brand, model_number,
    upc, key_specs as names and values, display_title). An empty object when there is nothing to add.
  - With match 0: every field of the new product: display_title, short_name (at most 28 characters), brand,
    model_number, category and subcategory (the exact names given in the read), key_specs, upc, and retail_estimate
    (what it sells for new in a US store, a number; 0 when you cannot tell).
- reason: one short sentence."""

# Facts as a list of name and value: a free-keyed object is refused by one provider's tool format.
_PAIRS = {
    'type': 'array',
    'items': {'type': 'object', 'properties': {'name': {'type': 'string'}, 'value': {'type': 'string'}},
              'required': ['name', 'value']},
}

READ_TOOL = {
    'name': 'read_item',
    'description': 'What the photos show about the one item in hand.',
    'input_schema': {
        'type': 'object',
        'properties': {
            'is_item': {'type': 'boolean'},
            'title': {'type': 'string'},
            'brand': {'type': 'string'},
            'model': {'type': 'string'},
            'vector_text': {'type': 'string'},
            'category': {'type': 'string'},
            'subcategory': {'type': 'string'},
            'key_specs': _PAIRS,
            'item_details': _PAIRS,
            'codes': {'type': 'array', 'items': {'type': 'string'}},
            'packaging': {'type': 'string', 'enum': list(PACKAGING)},
            'confidence': {'type': 'string', 'enum': list(CONFIDENCES)},
        },
        'required': ['is_item', 'title', 'brand', 'vector_text', 'confidence'],
    },
}

DECIDE_TOOL = {
    'name': 'decide_match',
    'description': 'Which numbered candidate this item is, or 0.',
    'input_schema': {
        'type': 'object',
        'properties': {
            'match': {'type': 'integer', 'description': 'The number of the candidate, or 0.'},
            'confidence': {'type': 'string', 'enum': list(CONFIDENCES)},
            'need': {'type': 'string'},
            'updates': {
                'type': 'object',
                'properties': {
                    'display_title': {'type': 'string'},
                    'short_name': {'type': 'string'},
                    'brand': {'type': 'string'},
                    'model_number': {'type': 'string'},
                    'category': {'type': 'string'},
                    'subcategory': {'type': 'string'},
                    'upc': {'type': 'string'},
                    'retail_estimate': {'type': 'number'},
                    'key_specs': _PAIRS,
                },
            },
            'reason': {'type': 'string'},
        },
        'required': ['match', 'confidence'],
    },
}


def _text(value, limit: int) -> str:
    return ' '.join(str(value or '').split())[:limit] if not isinstance(value, (dict, list)) else ''


def _pairs(value, limit: int = 12) -> dict[str, str]:
    """Facts as {name: value}, from the tool's list of name and value (or from an object, when a model sends one)."""
    if isinstance(value, list):
        value = {str(p.get('name') or ''): p.get('value') for p in value if isinstance(p, dict)}
    if not isinstance(value, dict):
        return {}
    out: dict[str, str] = {}
    for k, v in value.items():
        key, val = _text(k, 40), _text(v, 120)
        if key and val:
            out[key] = val
        if len(out) >= limit:
            break
    return out


def clean_read(raw: dict) -> dict[str, Any]:
    """The AI's read cut to our rules: canon category names, the code rule on vector text, known enum values.
    Pure but for the taxonomy file, so it is tested on its own."""
    from apps.inventory.services import standardize as std

    raw = raw if isinstance(raw, dict) else {}
    cats = std.canon()
    category = _text(raw.get('category'), 100)
    category = category if category in cats else ''
    subcategory = _text(raw.get('subcategory'), 100)
    subcategory = subcategory if subcategory in cats.get(category, []) else ''
    specs, details = _pairs(raw.get('key_specs')), _pairs(raw.get('item_details'))
    confidence = _text(raw.get('confidence'), 10).lower()
    packaging = _text(raw.get('packaging'), 12).lower()
    codes = [_text(c, 40) for c in (raw.get('codes') if isinstance(raw.get('codes'), list) else [])]
    return {
        'is_item': raw.get('is_item') is not False,
        'title': _text(raw.get('title'), 120),
        'brand': _text(raw.get('brand'), 120) or 'Generic',
        'model': _text(raw.get('model'), 80),
        # The code rule on top of the model's words: every product-spec value in, every item-detail value out.
        'vector_text': std.vector_text(_text(raw.get('vector_text'), 400), specs, details),
        'category': category,
        'subcategory': subcategory,
        'key_specs': specs,
        'item_details': details,
        'codes': [c for c in codes if c][:8],
        'packaging': packaging if packaging in PACKAGING else '',
        'confidence': confidence if confidence in CONFIDENCES else 'low',
    }


UPDATE_FIELDS = ('display_title', 'short_name', 'brand', 'model_number', 'category', 'subcategory', 'upc')


def clean_decision(raw: dict, candidate_count: int) -> dict[str, Any]:
    """The AI's decision cut to the answer shape. A number that is not on the list is 0. Pure."""
    raw = raw if isinstance(raw, dict) else {}
    try:
        match = int(raw.get('match'))
    except (TypeError, ValueError):
        match = 0
    if not 0 <= match <= candidate_count:
        match = 0
    confidence = _text(raw.get('confidence'), 10).lower()
    confidence = confidence if confidence in CONFIDENCES else 'low'
    need = '' if confidence == 'high' else _text(raw.get('need'), 60)
    given = raw.get('updates') if isinstance(raw.get('updates'), dict) else {}
    updates: dict[str, Any] = {f: _text(given.get(f), 200) for f in UPDATE_FIELDS if _text(given.get(f), 200)}
    specs = _pairs(given.get('key_specs'))
    if specs:
        updates['key_specs'] = specs
    try:
        retail = Decimal(str(given.get('retail_estimate'))).quantize(Decimal('0.01'))
        if Decimal('0') < retail < Decimal('100000'):
            updates['retail_estimate'] = str(retail)
    except Exception:  # noqa: BLE001 - none given, or not a number
        pass
    return {'match': match, 'confidence': confidence, 'need': need, 'updates': updates,
            'reason': _text(raw.get('reason'), 240)}


def unsure(decision: dict) -> bool:
    """Does this answer go up to the second model? Low confidence, or anything it still needs."""
    return decision.get('confidence') == 'low' or bool(decision.get('need'))


def _call(*, step: str, purpose: str, system: str, content: list[dict], tool: dict, detail: str) -> tuple[dict, dict]:
    """One routed call. Returns (the tool answer, the call record: step, model, tokens, cost, ms)."""
    from apps.core.services.ai_usage_log import estimate_cost_usd, log_ai_usage, model_prices
    from apps.core.services.llm_router import LLMAPIError, LLMConfigError, llm_complete

    model_id, effort = model_for(purpose)
    started = time.monotonic()
    try:
        result = llm_complete(
            model_id=model_id, system=system, messages=[{'role': 'user', 'content': content}],
            tools=[tool], tool_name=tool['name'], max_tokens=1200, effort=effort, timeout=TIMEOUT,
            log_source=AI_FEATURE, log_purpose=purpose, log_detail=detail,
        )
    except (LLMAPIError, LLMConfigError) as exc:
        log_ai_usage(AI_FEATURE, model_id, purpose=purpose, duration_ms=int((time.monotonic() - started) * 1000),
                     detail=detail, success=False, error=str(exc)[:500])
        raise LightBoxAIError('The AI did not answer. Try again.') from exc
    raw = result.tool_input
    if raw is None:
        from apps.inventory.services.category_taxonomy import extract_json_object

        try:
            raw = extract_json_object(result.text or '')
        except Exception:  # noqa: BLE001 - nothing usable came back
            raise LightBoxAIError('The AI answer was not usable. Try again.')
    # Price on the model we asked for when the provider names a dated copy our price list does not hold.
    priced = result.model_used if model_prices(result.model_used) is not None else model_id
    cost = estimate_cost_usd(priced, result.input_tokens, result.output_tokens, result.cache_creation_tokens,
                             result.cache_read_tokens)
    record = {'step': step, 'model': result.model_used or model_id, 'input_tokens': result.input_tokens,
              'output_tokens': result.output_tokens, 'cache_read_tokens': result.cache_read_tokens,
              'cost': str(cost), 'ms': int((time.monotonic() - started) * 1000)}
    return (raw if isinstance(raw, dict) else {}), record


def read(images: list[dict], *, codes: list[str], on_file: list[dict]) -> tuple[dict, dict]:
    """Question 1. ``on_file``: what the scanned codes are called ([{code, where, title, brand}])."""
    facts = {'photos': len(images), 'scanned_codes': codes, 'what_the_codes_are_called': on_file}
    content: list[dict] = [{'type': 'text', 'text': json.dumps(facts, ensure_ascii=False)}, *images]
    raw, record = _call(step='read', purpose=PURPOSE, system=read_system(), content=content, tool=READ_TOOL,
                        detail=f'Light box read ({len(images)} photos, {len(codes)} codes)')
    return clean_read(raw), record


def candidate_lines(candidates: list[dict]) -> list[dict]:
    """The candidates as the AI sees them: short, numbered, where each is from."""
    out = []
    for c in candidates:
        row = {'n': c['n'], 'from': 'this truck' if c['kind'] == 'line' else 'catalog', 'title': c['title']}
        for key in ('brand', 'model', 'upc', 'retail'):
            if c.get(key):
                row[key] = c[key]
        if c.get('specs'):
            row['specs'] = c['specs']
        if c.get('why') == 'same code':
            row['why'] = 'same code'
        out.append(row)
    return out


def decide(images: list[dict], *, read_out: dict, candidates: list[dict], codes: list[str], on_file: list[dict],
           check: bool = False) -> tuple[dict, dict]:
    """Question 2, on the fast model, or on the second model when ``check``."""
    facts = {
        'read_off_the_item': {k: read_out.get(k) for k in ('title', 'brand', 'model', 'category', 'subcategory',
                                                           'key_specs', 'item_details', 'packaging', 'confidence')},
        'codes_on_the_item': codes,
        'what_the_codes_are_called': on_file,
        'candidates': candidate_lines(candidates),
    }
    content: list[dict] = [{'type': 'text', 'text': json.dumps(facts, ensure_ascii=False)}, *images]
    raw, record = _call(step='check' if check else 'decide', purpose=PURPOSE_CHECK if check else PURPOSE,
                        system=DECIDE_SYSTEM, content=content, tool=DECIDE_TOOL,
                        detail=f'Light box {"second look" if check else "decide"} ({len(candidates)} candidates)')
    return clean_decision(raw, len(candidates)), record
