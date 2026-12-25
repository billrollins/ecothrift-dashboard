/**
 * The Auctions page's words and arithmetic, in one place, so the list, the lot window and the phone say the same thing.
 * Dash does the pricing (`apps/buying/services/lot_review.py`); here is only what changes as he types, sorts or waits.
 */
import type { DailyBuying, LiveLots, Lot, LotDetail, LotMarks } from '../../../types/buying.types';

export const VIEWS = ['best', 'mine', 'all', 'buy_now'] as const;
export type View = (typeof VIEWS)[number];
export const VIEW_LABEL: Record<View, string> = { best: 'Shortlist', mine: 'Mine', all: 'All', buy_now: 'Buy now' };
/** Buy now has a tab only when there is one to see. */
export const viewsOf = (view: View, buyNow: number): View[] => VIEWS.filter((v) => v !== 'buy_now' || view === 'buy_now' || buyNow > 0);

export const NONE = '–';

// ── Numbers ──────────────────────────────────────────────────────────────────

/** A rough number keeps two figures: 13,642 is 14,000. */
export function twoFigures(n: number): number {
  if (!n) return 0;
  const step = 10 ** Math.max(Math.floor(Math.log10(Math.abs(n))) - 1, 0);
  return Math.round(n / step) * step;
}

/** Thousands: "3.5k", "41k"; under a thousand as it is. */
export function short(n: number | null | undefined): string {
  if (n == null || !Number.isFinite(n)) return NONE;
  const v = Math.abs(twoFigures(n));
  const text = v < 1000 ? String(Math.round(v)) : v < 10_000 ? `${(v / 1000).toFixed(1)}k` : `${Math.round(v / 1000).toLocaleString('en-US')}k`;
  return `${n < 0 ? '−' : ''}${text}`;
}

function write(n: number | null | undefined, rough: boolean, sign: string): string {
  if (n == null || !Number.isFinite(n)) return NONE;
  const v = Math.round(n);
  const text = rough ? short(Math.abs(n)) : Math.abs(v).toLocaleString('en-US');
  return `${rough ? '~' : ''}${v < 0 ? '−' : ''}${sign}${text}`;
}

/** "$6,050"; rough (priced from the title) "~$14k"; below zero "−$2,100". */
export const usd = (n: number | null | undefined, rough = false): string => write(n, rough, '$');

/** The same under a column that says it is money: "6,050", "~14k". */
export const num = (n: number | null | undefined, rough = false): string => write(n, rough, '');

/** A forecast is never known to the dollar: to the hundred ("$6,600"), under a thousand to the ten. */
export function about(n: number | null | undefined, rough = false): string {
  if (n == null || rough) return usd(n, rough);
  const step = Math.abs(n) < 1000 ? 10 : 100;
  return usd(Math.round(n / step) * step);
}

/** "20%"; rough "~20%". */
export function pct(share: number | null | undefined, rough = false): string {
  if (share == null || !Number.isFinite(share)) return NONE;
  return `${rough ? '~' : ''}${Math.round(share * 100)}%`;
}

/** A chance, never finer than the closing-price model can tell: steps of five. */
export function chance(win: number | null | undefined, rough = false): string {
  if (win == null) return NONE;
  if (win <= 0) return '0%';
  if (win >= 0.95) return '95%+';
  if (win < 0.05) return '<5%';
  return `${rough ? '~' : ''}${Math.round(win * 20) * 5}%`;
}

/** The most to bid: his own max when he set one, else ours. */
export const topBid = (lot: Pick<Lot, 'my_max' | 'max'>): number | null => lot.my_max ?? lot.max;

/** The price has passed it, so it leaves nothing. */
export const isOver = (lot: Pick<Lot, 'my_max' | 'max' | 'price'>): boolean => {
  const top = topBid(lot);
  return lot.price != null && top != null && lot.price > top;
};

/** Our max for a lot without a manifest is a guess; his own number never is. */
export const topIsRough = (lot: Pick<Lot, 'my_max' | 'rough'>): boolean => lot.rough && lot.my_max == null;

// ── What it is ───────────────────────────────────────────────────────────────

/** The title without what the row shows beside it: pallets, "Amazon-Owned", lot codes. */
export function words(lot: Pick<Lot, 'short_title'>): string {
  return lot.short_title
    .replace(/^Fast Shipping - /i, '')
    .replace(/^(?:Truckload(?:\s*\([^)]*\))?|\d+\s+Pallet(?:\s+Space)?s?)\s+of\s+/i, '')
    .replace(/^Amazon-Owned\s+/i, '')
    .replace(/,\s*\d[\d_-]{7,}/g, '')
    .replace(/\s*\([A-Z]{3}-\d+\)/, '')
    .replace(/[,\s]+$/, '') || lot.short_title;
}

/** What is in it, when the title does not say: "Beauty, Apparel, Toys" beside "General Merchandise". */
export const inside = (lot: Pick<Lot, 'short_title' | 'categories'>): string => (
  /merchandise|\bmixed\b|assorted/i.test(lot.short_title) ? lot.categories.map((x) => x.short).filter((x) => x !== 'Mixed').join(', ') : ''
);

export const isTruck = (lot: Pick<Lot, 'truckload' | 'short_title'>): boolean => lot.truckload || /^Truckload\b/i.test(lot.short_title);

/** "Truck", "4 pallets", or ''. */
export function sizeOf(lot: Pick<Lot, 'truckload' | 'short_title' | 'pallets'>): string {
  if (isTruck(lot)) return 'Truck';
  return lot.pallets ? `${lot.pallets} pallet${lot.pallets === 1 ? '' : 's'}` : '';
}

export const stateOf = (lot: Pick<Lot, 'city'>): string => /,\s*([A-Z]{2})$/.exec(lot.city)?.[1] ?? '';

// ── Time ─────────────────────────────────────────────────────────────────────

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
export const URGENT_MS = 15 * MINUTE;
/** Past the end Dash knows, B-Stock is asked until it says closed (a late bid moves the end), at most this long. */
const PAST_END_MS = 10 * MINUTE;

const clock = new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit' });
const weekday = new Intl.DateTimeFormat('en-US', { weekday: 'short' });
const monthDay = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' });

export const msLeft = (ends: string | null, now: number): number => (ends ? Date.parse(ends) - now : Number.POSITIVE_INFINITY);

export type Phase = 'open' | 'checking' | 'closed';

/** Dash goes on asking about his lots and the one on screen (`asked`); any other just closes at its end. */
export function phaseOf(lot: Pick<Lot, 'ends' | 'closed' | 'mine'>, now: number, asked = lot.mine): Phase {
  const left = msLeft(lot.ends, now);
  if (lot.closed || left <= -PAST_END_MS) return 'closed';
  if (left > 0) return 'open';
  return asked ? 'checking' : 'closed';
}

/** The clock time a lot ends: "2:48 AM" today, "Sat 7:43 PM", "Jan 9 7:43 PM". */
export function endsAt(ends: string | null, now: number): string {
  if (!ends) return NONE;
  const at = new Date(ends);
  const time = clock.format(at);
  if (at.toDateString() === new Date(now).toDateString()) return time;
  return `${(Math.abs(at.getTime() - now) < 6 * DAY ? weekday : monthDay).format(at)} ${time}`;
}

/** When something was seen: "Thu 5:11 PM" this week, "Dec 14" before that. */
export function seenAt(at: string | null, now: number): string {
  if (!at) return 'never';
  return now - Date.parse(at) < 6 * DAY ? endsAt(at, now) : monthDay.format(new Date(at));
}

/** The time left: "<1 min", "9 min", "2h 30m", "1d 19h". */
export function timeLeft(ends: string | null, now: number): string {
  const left = msLeft(ends, now);
  if (!Number.isFinite(left)) return NONE;
  if (left <= 0) return 'Closed';
  if (left < MINUTE) return '<1 min';
  if (left < HOUR) return `${Math.floor(left / MINUTE)} min`;
  if (left < DAY) return `${Math.floor(left / HOUR)}h ${Math.floor((left % HOUR) / MINUTE)}m`;
  return `${Math.floor(left / DAY)}d ${Math.floor((left % DAY) / HOUR)}h`;
}

export interface Closes { day: string; time: string; tone: 'soon' | 'today' | 'later' | 'over' }

/** The list's Closes: its day ("Today", "Sat", "Jan 9"), and the clock, or the minutes in the last hour. */
export function closes(ends: string | null, now: number): Closes {
  if (!ends) return { day: '', time: NONE, tone: 'later' };
  const left = msLeft(ends, now);
  const at = new Date(ends);
  const today = at.toDateString() === new Date(now).toDateString();
  const day = today ? 'Today' : (Math.abs(left) < 6 * DAY ? weekday : monthDay).format(at);
  if (left <= 0) return { day, time: 'Closed', tone: 'over' };
  if (left < HOUR) return { day, time: timeLeft(ends, now), tone: 'soon' };
  return { day, time: clock.format(at), tone: today ? 'today' : 'later' };
}

/** The time left, in seconds for the last `from`: "4:07". */
export function countdown(ends: string | null, now: number, from = 5 * MINUTE): string {
  const left = msLeft(ends, now);
  if (left <= 0 || left >= from) return timeLeft(ends, now);
  return `${Math.floor(left / MINUTE)}:${String(Math.floor((left % MINUTE) / 1000)).padStart(2, '0')}`;
}

/** The time left (in seconds for the last `from`), "Checking" past the end until B-Stock says closed, then "Closed". */
export function leftText(lot: Pick<Lot, 'ends' | 'closed' | 'mine'>, now: number, from = 0, asked = lot.mine): string {
  const phase = phaseOf(lot, now, asked);
  if (phase === 'open') return countdown(lot.ends, now, from);
  return phase === 'checking' ? 'Checking' : 'Closed';
}

export function age(at: string | null, now: number): string {
  if (!at) return 'never';
  const old = now - Date.parse(at);
  if (old < MINUTE) return 'now';
  if (old < HOUR) return `${Math.floor(old / MINUTE)} min ago`;
  if (old < DAY) return `${Math.floor(old / HOUR)}h ago`;
  return `${Math.floor(old / DAY)}d ago`;
}

const OLD_MS = 25 * MINUTE;

/** When prices were read: the middle lot's time, so one lot read by itself does not make the rest look fresh. */
export function readAt(data: LiveLots | undefined): string | null {
  const seen = (data?.lots ?? []).map((lot) => lot.seen).filter((at): at is string => !!at).sort();
  return seen.length ? seen[Math.floor(seen.length / 2)] : data?.last_listed_at ?? null;
}

/** This lot's price is older than the others' (B-Stock is read every ten minutes; the page says how old they all are). */
export const lagsBehind = (lot: Pick<Lot, 'seen'>, read: string | null): boolean => (
  !lot.seen || (!!read && Date.parse(read) - Date.parse(lot.seen) > OLD_MS)
);

/** Minutes left on his B-Stock login; 0 = Dash has none. */
export const loginMinutes = (daily: DailyBuying | undefined, now: number): number => (
  daily?.login.connected && daily.login.expires_at ? Math.max(0, Math.floor((Date.parse(daily.login.expires_at) - now) / MINUTE)) : 0
);

/** What the price is. The least B-Stock takes next stands in for a price Dash has not read, or read too long ago. */
export function priceName(lot: Pick<Lot, 'price' | 'next_bid' | 'buy_now'>, live: boolean): string {
  if (!live) return 'Last price';
  if (lot.buy_now) return 'Buy now';
  if (lot.next_bid == null) return 'Price';
  return lot.next_bid === lot.price ? 'Next bid' : `Price, next ${usd(lot.next_bid)}`;
}

// ── A bid ────────────────────────────────────────────────────────────────────

export interface Receipt {
  bid: number;
  /** B-Stock's fee, and the card fee where there is one. */
  fee: number;
  freight: number | null;
  lands: number | null;
  ofSells: number | null;
  ofRetail: number | null;
  /** What sells at its price, and what the rest brings in THE BINS. */
  sells: number | null;
  bins: number | null;
  /** Null for a bid B-Stock would not take: it wins nothing. */
  profit: number | null;
  win: number | null;
}

/** What a bid would mean, for any number he types. Parts are rounded before they are added, so the column adds up as shown. */
export function receipt(bid: number, d: Pick<LotDetail, 'lot' | 'money' | 'odds'>, rough = false): Receipt {
  const { lot, money, odds } = d;
  const round = rough ? twoFigures : Math.round;
  const freight = lot.freight == null ? null : round(lot.freight);
  const fee = round(bid * money.fee_rate + (bid * (1 + money.fee_rate) + (lot.freight ?? 0)) * money.card_rate);
  const lands = freight == null ? null : round(bid) + fee + freight;
  const sells = lot.at_price == null ? null : round(lot.at_price);
  const bins = lot.at_price == null || lot.brings == null ? null : round(lot.brings - lot.at_price);
  const low = bid < (lot.next_bid ?? lot.price ?? 0);
  const win = !odds.length ? null
    : low ? 0
      : Math.min(0.97, odds.reduce((sum, [close, weight]) => (close <= bid ? sum + weight : sum), 0));
  return {
    bid, fee, freight, lands, sells, bins, win,
    ofSells: lands != null && lot.sells_for ? lands / lot.sells_for : null,
    ofRetail: lands != null && lot.retail ? lands / lot.retail : null,
    profit: !low && lands != null && sells != null && bins != null ? sells + bins - lands : null,
  };
}

/** What he typed in a money box: "6,050", "$6050", "6.5k". Null when it is not a number ("6,070700" is two); 0 when it is empty. */
export function readMoney(text: string): number | null {
  const t = text.replace(/[$\s]/g, '').toLowerCase();
  if (!t) return 0;
  const m = /^(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(k?)$/.exec(t);
  return m ? Math.round(Number(m[1].replace(/,/g, '')) * (m[2] ? 1000 : 1) * 100) / 100 : null;
}

// ── The list ─────────────────────────────────────────────────────────────────

export interface Filters {
  view: View;
  seller: string;
  category: string;
  text: string;
}

export function inView(lot: Lot, view: View): boolean {
  if (view === 'best') return !lot.passed && (lot.short || lot.mine);
  if (view === 'buy_now') return lot.buy_now && !lot.passed;
  if (view === 'mine') return lot.mine;
  return true;
}

function hasText(lot: Lot, text: string): boolean {
  const hay = `${lot.title} ${lot.seller} ${lot.city} ${lot.notes} ${lot.categories.map((c) => c.name).join(' ')}`.toLowerCase();
  return text.toLowerCase().split(/\s+/).filter(Boolean).every((word) => hay.includes(word));
}

/** A category counts when it is a fifth of the lot or more (as `category_facts` in Dash). */
export function pickLots(lots: Lot[], f: Filters): Lot[] {
  return lots.filter((lot) => inView(lot, f.view)
    && (!f.seller || lot.seller_slug === f.seller)
    && (!f.category || lot.categories.some((c) => c.name === f.category && c.share >= 0.2))
    && (!f.text || hasText(lot, f.text)));
}

/** `top_profit` = Mine's Profit: at his max, where the list has it at the likely close. */
export type SortKey = 'best' | 'ends' | 'seller' | 'size' | 'lot' | 'retail' | 'sells' | 'price' | 'max' | 'win' | 'profit' | 'top_profit';
export interface Sort { key: SortKey; dir: 1 | -1 }

export const SOONEST: Sort = { key: 'ends', dir: 1 };

/** Money sorts high to low first; words and times low to high. */
export const firstDir = (key: SortKey): 1 | -1 => (['ends', 'seller', 'lot', 'best'].includes(key) ? 1 : -1);

const SORT_VALUE: Record<Exclude<SortKey, 'best'>, (lot: Lot) => number | string | null> = {
  ends: (lot) => lot.ends,
  seller: (lot) => lot.seller,
  size: (lot) => (isTruck(lot) ? 99 : lot.pallets),
  lot: (lot) => words(lot).toLowerCase(),
  sells: (lot) => lot.sells_for,
  max: topBid,
  price: (lot) => lot.price,
  win: (lot) => lot.likely?.win ?? null,
  profit: (lot) => (isOver(lot) ? null : lot.profit), // as shown
  top_profit: (lot) => (isOver(lot) ? null : lot.top_profit),
  retail: (lot) => lot.retail,
};

/** `best` keeps Dash's own order. Blanks go last both ways, and Dash's order settles ties. */
export function sortLots(lots: Lot[], { key, dir }: Sort): Lot[] {
  if (key === 'best') return dir === 1 ? lots : [...lots].reverse();
  const value = SORT_VALUE[key];
  return [...lots].sort((x, y) => {
    const a = value(x);
    const b = value(y);
    if (a == null || b == null) return a == null ? (b == null ? 0 : 1) : -1;
    return (a < b ? -1 : a > b ? 1 : 0) * dir;
  });
}

/**
 * The rows on screen, kept where they are while he reads: prices and ranks move under a row, the row does not. What is
 * new goes to the end. A lot that closes stays (as "Closed"; `gone` = sold or withdrawn before its end), and so does one
 * he passes or stops watching, with the way back beside it, until the list is built again.
 */
export function steady(shown: Lot[], fresh: Lot[], all: Lot[], gone: number[] = []): Lot[] {
  const now = new Map(all.map((lot) => [lot.id, lot]));
  const kept = shown.map((lot) => now.get(lot.id) ?? (gone.includes(lot.id) ? { ...lot, closed: true } : lot));
  const have = new Set(kept.map((lot) => lot.id));
  return [...kept, ...fresh.filter((lot) => !have.has(lot.id))];
}

/** A pasted B-Stock link, or its 24-character id: the listing's id, else ''. */
export function listingId(text: string): string {
  return (/\/details\/([0-9a-z]+)/i.exec(text)?.[1] ?? /^\s*([0-9a-f]{24})\s*$/i.exec(text)?.[1] ?? '').toLowerCase();
}

export function findListing(data: LiveLots | undefined, id: string): Lot | undefined {
  return id ? [...(data?.lots ?? []), ...(data?.ended ?? [])].find((lot) => lot.url.toLowerCase().includes(id)) : undefined;
}

// ── His marks ────────────────────────────────────────────────────────────────

/** The row as the server will return it after a mark, so the page answers at once. */
export function withMarks(lot: Lot, marks: LotMarks): Lot {
  const next = { ...lot };
  if (marks.max_bid !== undefined) {
    next.my_max = marks.max_bid === null || marks.max_bid === '' ? null : Number(marks.max_bid);
    if (next.my_max != null) Object.assign(next, { mine: true, passed: false });
  }
  if (marks.freight !== undefined && marks.freight !== null && marks.freight !== '') {
    next.freight = Number(marks.freight);
    next.freight_basis = 'yours';
  }
  if (marks.buyer_notes !== undefined) next.notes = marks.buyer_notes;
  if (marks.watch !== undefined) {
    next.passed = false;
    next.mine = marks.watch || next.my_max != null; // his max keeps it his
  }
  if (marks.passed !== undefined) {
    next.passed = marks.passed;
    next.mine = !marks.passed && next.my_max != null;
  }
  if (marks.result !== undefined) next.result = marks.result;
  return next;
}
