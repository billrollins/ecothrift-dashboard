"""AI choose (owner 2026-12-24, rulebook P12): THE BINS or a new Price, for a product at its Price.

His words: "The ones it sends to the bins are high volume and not really high demand, and the ones that it just chooses
to reprice are more specialized items or just ones that we think that there's a good chance they'll sell if they have a
better price."

- One pick per product and Price (``Pick``), made at night for every row that needs attention (``nightly``, at the end
  of ``recompute_rewards``) or the moment an item is scanned (``pick_for``).
- The AI (Settings > AI: Retail > AI choose) reads plain facts, 25 products a question, and its answer is held to what
  the store allows: a new Price inside ``bounds`` on the house's rounding steps, never THE BINS when they may not take it
  or for fewer than ``MANY`` units.
- No AI, or no answer from it: the plain ``rule`` decides, so there is always a pick. A person can always switch it.
- Never in the facts: the manifest's condition (unreliable) and cost.
"""
from __future__ import annotations

import json
import logging
import re
import textwrap
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Iterable, Iterator

from django.conf import settings
from django.db import IntegrityError, close_old_connections, connections, transaction
from django.db.models import Count, F, Max, Min, Q
from django.utils import timezone

from apps.inventory.models import Product
from apps.inventory.services.pricing_standards import _unit, money, money_up
from apps.retail.models import Pick
from apps.retail.services import attention

logger = logging.getLogger(__name__)

PURPOSE = 'RETAIL_CHOOSE'
MIN_PRICE = Decimal('0.50')
KEEP_DAYS = 45  # an older pick is asked again
DROP_DAYS = 60  # an older pick that is not on the list any more is deleted
BATCH = 25      # products in one question
WORKERS = 8     # questions at a time
CHUNK = 500     # rows whose facts are read together
GIVE_UP = 4     # questions in a row with no answer: the AI is down, the rule takes the rest of the night
MANY = 5        # unsold units that are "high volume"; with fewer it is a new Price, whoever picks

Key = tuple[int, Decimal]  # (product id, Price)


# ── The facts ──────────────────────────────────────────────────────────────────


def bounds(price: Decimal, retail: Decimal | None) -> tuple[Decimal, Decimal] | None:
    """The lowest and the highest new Price: half the Price ($0.50 at least) to 75% of it, on the house's rounding steps.
    None when nothing lower is possible. From our own past cuts (1,750 units): 42% of what went 25 to 35% down sold
    within 30 days, about 20% of what went down less, and half off sold no better than a third off."""
    retail = retail or price
    low, high = money_up(max(MIN_PRICE, price * Decimal('0.50')), retail), price * Decimal('0.75')
    if low > high:  # $1.01 to $1.33 has no step in between, and $1.00 is hardly lower
        low = MIN_PRICE
    if low >= price:
        return None
    step = _unit(retail, high)
    return low, max(low, high // step * step)


def facts(keys: Iterable[Key], item=None) -> dict[Key, dict]:
    """What a pick is made from, for each product at its Price: what the AI is sent and what ``Pick.facts`` keeps. A row
    with nothing left on the shelf is left out, unless it is the scanned ``item``'s own."""
    wanted = dict.fromkeys(keys)
    ids = {pid for pid, _price in wanted}
    clock = Q(thrift_reward__starting_price=F('price'))  # ThriftBucks of another Price say nothing about this one
    here = {(r['product_id'], r['price']): r for r in attention.shelf_units().filter(product_id__in=ids)
            .values('product_id', 'price').annotate(
                units=Count('pk'), since=Min(attention.SINCE, filter=clock), retail=Max('retail'), unit=Max('pk')).order_by()}
    if item is not None:
        here.setdefault((item.product_id, item.price), {'units': 1, 'since': None, 'retail': item.retail, 'unit': item.pk})
    here = {key: here[key] for key in wanted if key in here}
    named, stock = attention.names(r['unit'] for r in here.values()), attention.stock(ids)
    today = timezone.localdate()
    out = {}
    for key, r in here.items():
        price, s, name = key[1], stock[key[0]], named[r['unit']]
        retail = r['retail'] if (r['retail'] or 0) > 0 else None
        low, high = bounds(price, retail) or (None, None)
        out[key] = {
            'title': name['title'], 'brand': name['brand'], 'category': name['category'],
            'price': f'{price:.2f}', 'retail': f'{retail:.2f}' if retail else None,
            'on_shelf': r['units'], 'unsold': max(1, s['for_sale']), 'sold_90_days': s['sold_90'],
            'last_sale_days_ago': (today - timezone.localdate(s['last_sold'])).days if s['last_sold'] else None,
            'days_at_price': (today - r['since']).days if r['since'] else 0,
            'bins_allowed': s['room'] > 0 and not (item is not None and item.source == 'consignment'),
            'lowest': f'{low:.2f}' if low else None, 'highest': f'{high:.2f}' if high else None,
        }
    return out


def fact_line(f: dict) -> str:
    """The deciding fact in plain numbers: "24 here, 1 sold in 90 days"."""
    return f"{f['unsold']} here, {f['sold_90_days'] or 'none'} sold in 90 days"


def _fit(amount: Decimal, f: dict) -> Decimal | None:
    """``amount`` as a new Price: rounded the house way, inside the bounds. None when nothing lower is possible."""
    if f['lowest'] is None:
        return None
    return min(max(money(amount, Decimal(f['retail'] or f['price'])), Decimal(f['lowest'])), Decimal(f['highest']))


# ── The rule ───────────────────────────────────────────────────────────────────


def rule(f: dict) -> dict:
    """The pick with no AI. THE BINS: ``MANY`` or more units with over 180 days of supply (sales as if one more sold now),
    or a Price that can not go lower. Else a new Price: 70% of the Price."""
    new = _fit(Decimal(f['price']) * Decimal('0.70'), f)
    supply_days = f['unsold'] / ((f['sold_90_days'] + 1) / attention.SOLD_DAYS)
    bins = f['bins_allowed'] and (new is None or (f['unsold'] >= MANY and supply_days > 180))
    return {'action': Pick.BINS if bins else Pick.PRICE, 'new_price': new, 'why': fact_line(f), 'source': Pick.RULE, 'model': ''}


# ── The AI ─────────────────────────────────────────────────────────────────────

PROMPT = """You run the sales floor of Eco-Thrift, a store in Omaha, Nebraska that sells store returns and overstock far \
below retail. Each line you get is one product that has been on our shelf at one Price without selling out. Decide what \
we do with it now. Today is {today}.

"action" is one of two:
- "price": a new, lower Price. The product stays on its shelf.
- "bins": THE BINS, our flush sale. What is in it gets cheaper every day from Friday to Thursday, when it is free. It \
clears the shelf, and it pays us little.

The owner's rule, in his words: "The ones it sends to the bins are high volume and not really high demand, and the ones \
that it just chooses to reprice are more specialized items or just ones that we think that there's a good chance \
they'll sell if they have a better price."

What the facts say:
- "price": the Price now. "retail": the price new in a store; it can be missing or wrong, so trust what you know of the \
product more.
- "on_shelf": units at this Price. "unsold": every unit of the product we have. "sold_90_days": units sold in the last \
90 days. "last_sale_days_ago": null when we never sold one. "days_at_price": how long it has had this Price.
- "bins_allowed": false means "action" must be "price".

How to choose:
- "bins" is for volume: about 5 or more unsold with few sales. Hold "unsold" against "sold_90_days": 24 unsold and 1 \
sold is years of stock.
- Under 5 unsold is always "price", also for a plain thing with no sale yet: the right person has not seen it at the \
right Price.
- When the best new Price is still over about $20 it is nearly always "price", because THE BINS pay little.
- A product that still sells is "price", also out of its season, unless we have more than half a year of it.
- Many units of something nobody buys in the next two months go to "bins". Look at the date.
- Shoppers dig through THE BINS. What breaks or loses parts when it is tossed around (glass, china, opened sets) is \
better as "price".

"new_price", for every line, also for "bins" (our staff may switch it):
- Dollars, from "lowest" to "highest" (when they are the same, that is it). Whole dollars from $10 up, half dollars \
under $10.
- About 30% below "price" is usual. When we lowered Prices before, 42% of the units that went down 25 to 35% sold \
within 30 days, and only about 20% of those that went down less.
- Go toward half only when the Price is clearly over what people pay for it. Half sold no better than 30% lower.

"why": the fact that decided it, for our staff, in at most 8 plain words. Like "24 here, 1 sold in 90 days" or \
"DeWalt battery, priced over most shoppers". Only the fact: they see your choice beside it, so never write the \
choice. Never say tag, markdown or discount.

Answer with a JSON array and nothing else, one object for each line, with its "id":
[{"id": 1, "action": "price", "new_price": 12, "why": "One left, a brand people look for"}]"""

# Words we never use for what we do to a Price (house rule); a why with one gets the plain fact instead.
_NOT_OURS = re.compile(r'\b(tags?|marked[ -]?down|mark[ -]?downs?|discount\w*)\b', re.I)
_ensured = False


def _ensure_action() -> None:
    """Make AI choose's row in Settings > AI once per process (a row the owner changed is never touched)."""
    global _ensured
    if _ensured:
        return
    try:
        from apps.core.models import AiAction

        AiAction.objects.get_or_create(purpose=PURPOSE, defaults={
            'label': 'AI choose', 'modality': 'text', 'tier': 'fast', 'workspace': 'Retail', 'page': 'Quick reprice',
            'description': 'THE BINS or a new Price, for what needs attention. Every night, and per scan. Bulk, cheap.'})
        _ensured = True
    except Exception:  # noqa: BLE001 - the app's default model still answers
        logger.exception('retail: could not make the Settings > AI row')


def _call(items: list[dict], *, timeout: float) -> tuple[list[dict], dict]:
    """Ask the AI about up to ``BATCH`` lines: its answers, and what the question used."""
    from apps.core.services.ai_usage_log import estimate_cost_usd
    from apps.core.services.llm_router import LLMConfigError, llm_complete
    from apps.prep_steps.services.ai import model_for, parse_answer

    if settings.RUNNING_TESTS:
        raise LLMConfigError('Tests never ask the AI: patch choose._call.')
    _ensure_action()
    model, effort = model_for(PURPOSE, 'fast')
    res = llm_complete(
        model_id=model, effort=effort or None, system=PROMPT.replace('{today}', f'{timezone.localdate():%A, %B %d, %Y}'),
        user=json.dumps(items, ensure_ascii=False), max_tokens=8000, timeout=timeout, max_retries=0,
        log_source='retail', log_purpose=PURPOSE, log_detail=f'{len(items)} products')
    cost = estimate_cost_usd(res.model_used, res.input_tokens, res.output_tokens, res.cache_creation_tokens, res.cache_read_tokens)
    return parse_answer(res.text), {'calls': 1, 'tokens_in': res.input_tokens, 'tokens_out': res.output_tokens,
                                    'cost': Decimal(str(cost or 0)), 'model': res.model_used}


def _checked(f: dict, answer: dict, model: str) -> dict | None:
    """An AI answer held to what the store allows. None when it did not choose."""
    action = said = str(answer.get('action') or '').strip().lower()
    if action not in (Pick.BINS, Pick.PRICE):
        return None
    try:
        amount = Decimal(str(answer.get('new_price')).replace('$', '').replace(',', ''))
        new = _fit(amount, f) if amount.is_finite() and amount > 0 else rule(f)['new_price']
    except InvalidOperation:
        new = rule(f)['new_price']
    if not f['bins_allowed'] or (new is not None and f['unsold'] < MANY):
        action = Pick.PRICE
    elif new is None:
        action = Pick.BINS
    why = textwrap.shorten(str(answer.get('why') or '').replace('\u2014', ', ').replace(' ,', ','), 80, placeholder='')
    if not why or action != said or _NOT_OURS.search(why):
        why = fact_line(f)
    return {'action': action, 'new_price': new, 'why': why, 'source': Pick.AI, 'model': model}


def pick_many(rows: list[dict], *, timeout: float = 90, tries: int = 2, use: dict | None = None) -> list[dict]:
    """The picks for ``facts`` rows, in their order: the AI's, 25 a question. A line it left out is asked once more, then
    the rule decides it. ``use`` adds up calls, tokens and cost, and keeps the last error."""
    from apps.core.services.llm_router import LLMConfigError

    use = {} if use is None else use
    out = []
    for i in range(0, len(rows), BATCH):
        part, got = rows[i:i + BATCH], {}
        for turn in range(tries):
            left = [n for n in range(len(part)) if n not in got]
            if not left:
                break
            try:
                answers, spent = _call([{'id': n + 1, **part[n]} for n in left], timeout=timeout)
            except Exception as exc:  # noqa: BLE001 - whatever is wrong with the AI, the rule still decides
                use['error'] = str(exc)[:200]
                if isinstance(exc, LLMConfigError):  # no key: asking again does not help
                    break
                if turn + 1 < tries:
                    time.sleep(2)
                continue
            for name in ('calls', 'tokens_in', 'tokens_out', 'cost'):
                use[name] = use.get(name, 0) + spent[name]
            for a in answers:
                n = int(a['id']) - 1 if str(a.get('id')).isdigit() else -1
                pick = _checked(part[n], a, spent['model']) if n in left else None
                if pick:
                    got[n] = pick
        out += [got.get(n) or rule(f) for n, f in enumerate(part)]
    return out


# ── The picks ──────────────────────────────────────────────────────────────────


def _pick(key: Key, f: dict, pick: dict) -> Pick:
    return Pick(product_id=key[0], price=key[1], facts=f, picked_on=timezone.localdate(), **pick)


def _save(picks: list[Pick]) -> int:
    """Save the picks over the ones that were there. A product that is gone by now is left out."""
    ids = set(Product.objects.filter(pk__in={p.product_id for p in picks}).values_list('pk', flat=True))
    picks = [p for p in picks if p.product_id in ids]
    try:
        with transaction.atomic():
            Pick.objects.bulk_create(picks, update_conflicts=True, unique_fields=['product', 'price'], update_fields=[
                'action', 'new_price', 'why', 'source', 'model', 'facts', 'picked_on', 'updated_at'])
    except IntegrityError:  # deleted this very moment: tomorrow's run picks the others
        logger.exception('retail: %s picks not saved', len(picks))
        return 0
    return len(picks)


def _outgrown(picks: Iterable[Pick]) -> set[Key]:
    """The picks for THE BINS that no longer hold: their product was high volume then and is down to its last few units
    (under ``MANY``), which get a new Price."""
    bins = [p for p in picks if p.action == Pick.BINS and p.new_price is not None]
    stock = attention.stock({p.product_id for p in bins}) if bins else {}
    return {(p.product_id, p.price) for p in bins if p.product_id in stock and stock[p.product_id]['for_sale'] < MANY}


def pick_for(item, *, live: bool = True) -> Pick:
    """The pick for one item at its Price: the saved one (45 days, ``_outgrown``), else the AI's right now (8 seconds, asked
    once), else the rule's. Works for any item with a Price. ``live=False`` never asks the AI, and saves nothing."""
    saved = Pick.objects.filter(product_id=item.product_id, price=item.price).first()
    if saved and (timezone.localdate() - saved.picked_on).days <= KEEP_DAYS and not _outgrown([saved]):
        return saved
    key = (item.product_id, item.price)
    f = facts([key], item=item)[key]
    pick = _pick(key, f, pick_many([f], timeout=8, tries=1)[0] if live else rule(f))
    if live and item.source != 'consignment':  # its pick never says THE BINS; the store's own units may go in
        _save([pick])
    return pick


# ── Every night ────────────────────────────────────────────────────────────────


def _on_the_list() -> list[Key]:
    """Every row that needs attention, most money first."""
    rows = sorted(attention.groups(), key=lambda r: (-r['units'] * r['price'], r['product_id'], r['price']))
    return [(r['product_id'], r['price']) for r in rows]


def _batches(plan: list[tuple[Key, bool]]) -> Iterator[tuple[list[tuple[Key, dict]], bool]]:
    """(rows with their facts, ask the AI), ``BATCH`` at a time; the facts are read ``CHUNK`` rows at a time, as needed."""
    for ask in (True, False):
        keys = [key for key, wanted in plan if wanted is ask]
        for i in range(0, len(keys), CHUNK):
            rows = list(facts(keys[i:i + CHUNK]).items())
            for j in range(0, len(rows), BATCH):
                yield rows[j:j + BATCH], ask


def _decided(plan: list[tuple[Key, bool]], deadline: float) -> Iterator[tuple[list[Pick], dict]]:
    """(picks, what they used) of each batch as it is done, ``WORKERS`` at a time. The threads only ask the AI; the caller
    saves. After the deadline, or once the AI gives no answers, the rule decides what is left."""
    down = threading.Event()

    def work(rows: list[tuple[Key, dict]], ask: bool) -> tuple[list[Pick], dict]:
        use: dict[str, Any] = {}
        close_old_connections()
        try:
            asking = ask and not down.is_set() and time.monotonic() < deadline
            picks = pick_many([f for _key, f in rows], use=use) if asking else [rule(f) for _key, f in rows]
            return [_pick(key, f, pick) for (key, f), pick in zip(rows, picks)], use
        finally:
            connections.close_all()  # the usage log opens one in this thread

    todo, running, silent = _batches(plan), set(), 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        while True:
            while len(running) < WORKERS * 2 and (batch := next(todo, None)):
                running.add(pool.submit(work, *batch))
            if not running:
                return
            done, running = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                picks, use = future.result()
                if use:
                    silent = 0 if use.get('calls') else silent + 1
                if silent >= GIVE_UP:
                    down.set()
                yield picks, use


def nightly(limit: int = 4000, seconds: int = 600, *, rule_only: bool = False, say: Callable[[str], Any] | None = None) -> dict:
    """A pick for every row that needs attention and has none that holds (``_outgrown``): the AI's for up to ``limit`` rows
    and ``seconds``, most money first, the rule's for the rest. Then, inside the same limit, the rule's picks and those over 45 days old are
    asked again. Old picks of rows that left the list are deleted. Each batch is saved as it comes, so a run that stops
    half way keeps what it did, and a second run goes on from there. Answers the counts, tokens and cost."""
    started, say = time.monotonic(), say or logger.info
    today = timezone.localdate()
    listed = _on_the_list()
    have = {(p.product_id, p.price): p for p in Pick.objects.defer('facts', 'why')}
    for key in _outgrown(have[k] for k in listed if k in have):
        del have[key]
    new = [k for k in listed if k not in have]
    again = [k for k in listed if k in have and (have[k].source == Pick.RULE or (today - have[k].picked_on).days > KEEP_DAYS)]
    limit = 0 if rule_only else max(0, limit)
    plan = [(k, True) for k in (new + again)[:limit]] + [(k, False) for k in new[limit:]]
    out: dict[str, Any] = {'rows': len(listed), 'new': len(new), 'again': len(again), 'saved': 0, 'ai': 0, 'rule': 0, 'bins': 0,
                           'price': 0, 'calls': 0, 'tokens_in': 0, 'tokens_out': 0, 'cost': Decimal('0'), 'error': ''}
    done = 0
    for picks, use in _decided(plan, started + seconds):
        for name in ('calls', 'tokens_in', 'tokens_out', 'cost'):
            out[name] += use.get(name, 0)
        out['error'] = use.get('error') or out['error']
        # Asked again with no answer: what it had is better than the rule.
        keep = [p for p in picks if p.source == Pick.AI or (p.product_id, p.price) not in have]
        out['saved'] += _save(keep)
        for p in keep:
            out[p.source] += 1
            out[p.action] += 1
        before, done = done, done + len(picks)
        if done // CHUNK > before // CHUNK or done == len(plan):
            say(f"Retail picks: {done:,} of {len(plan):,}, {time.monotonic() - started:.0f} s, ${out['cost']:.4f}")
    old = Pick.objects.filter(updated_at__lt=timezone.now() - timedelta(days=DROP_DAYS)).values_list('pk', 'product_id', 'price')
    on_it = set(listed)
    out['deleted'] = Pick.objects.filter(pk__in=[pk for pk, p, price in old if (p, price) not in on_it]).delete()[0]
    return {**out, 'cost': f"{out['cost']:.4f}", 'seconds': round(time.monotonic() - started)}


def sample(size: int = 40, *, rule_only: bool = False, use: dict | None = None) -> list[tuple[dict, dict]]:
    """(facts, pick) of ``size`` rows spread over the whole list, saved nowhere: to read before a real run."""
    listed = _on_the_list()
    rows = list(facts(listed[::max(1, len(listed) // size)][:size]).values())
    return list(zip(rows, [rule(f) for f in rows] if rule_only else pick_many(rows, use=use)))
