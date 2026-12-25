/**
 * Quick reprice without its screen: the modes and what this browser remembers of them, today's scans, and what a scan
 * prints. The page is `QuickRepricePage.tsx`; its card, list and sold window are the `quickReprice*.tsx` files beside it.
 */
import { useEffect, useSyncExternalStore } from 'react';
import type { BinTagData } from '../../api/bins.api';
import type { QuickRepriceResponse, QuickRepriceType } from '../../api/inventory.api';
import type { Chosen } from '../../api/retail.api';
import { LOAD_PINK, printBinTag } from '../../printing/binTag';
import { printPriceTags } from '../../printing/printTags';
import { printErrorMessage, type LocalPrintRequest } from '../../services/localPrintService';
import { formatCurrency } from '../../utils/format';
import { skuFromScan } from '../../utils/scanCode';

/** THE BINS pink, as on THE BINS page. */
export const PINK = '#e0267d';

// ── Modes, and what this browser remembers of them ────────────────────────────

/** AI choose; then the three set by hand: % off the Price, $ off the Price, the Price set to % off Retail (#328). */
export type RepriceMode = 'ai' | QuickRepriceType;
export const MODES: RepriceMode[] = ['ai', 'percent', 'fixed', 'retail_percent'];
export const MODE_LABELS: Record<RepriceMode, string> = {
  ai: 'AI choose', percent: '% off', fixed: '$ off', retail_percent: '% off retail',
};
export const MODE_CHIPS: Record<QuickRepriceType, string[]> = {
  percent: ['10', '25', '50'], fixed: ['1', '5', '10'], retail_percent: ['30', '40', '50'],
};
const MODE_DEFAULT: Record<QuickRepriceType, string> = { percent: '10', fixed: '5', retail_percent: '40' };
export const isMode = (value: unknown): value is RepriceMode => MODES.includes(value as RepriceMode);
export const isPercentMode = (mode: RepriceMode) => mode === 'percent' || mode === 'retail_percent';

/** A percent or dollars a scan can use: not an empty box, nor one a tag was scanned into. */
export const isUsable = (mode: QuickRepriceType, value: string | undefined) =>
  Number(value) > 0 && Number(value) <= (isPercentMode(mode) ? 100 : 10_000);

export interface RepricePrefs {
  /** The last mode used; AI choose on a first visit. */
  mode: RepriceMode;
  /** The last percent or dollars of each mode. */
  values: Record<QuickRepriceType, string>;
}

export const REPRICE_PREFS_KEY = 'quick_reprice_prefs';

export function readRepricePrefs(): RepricePrefs {
  let saved: { mode?: unknown; values?: Partial<Record<QuickRepriceType, string>> } = {};
  try {
    saved = JSON.parse(localStorage.getItem(REPRICE_PREFS_KEY) ?? '{}') ?? {};
  } catch {
    // Nothing that can be read: the defaults.
  }
  const value = (mode: QuickRepriceType) =>
    (isUsable(mode, saved.values?.[mode]) ? String(saved.values?.[mode]) : MODE_DEFAULT[mode]);
  return {
    mode: isMode(saved.mode) ? saved.mode : 'ai',
    values: { percent: value('percent'), fixed: value('fixed'), retail_percent: value('retail_percent') },
  };
}

export function writeRepricePrefs(prefs: RepricePrefs): void {
  try {
    localStorage.setItem(REPRICE_PREFS_KEY, JSON.stringify(prefs));
  } catch {
    // Storage blocked: the defaults are used next time.
  }
}

// ── Today's scans ─────────────────────────────────────────────────────────────

/** What a scan is to do, as it was set at the moment of the scan. AI choose uses neither number. */
export interface RepriceAs {
  mode: RepriceMode;
  /** The percent or the dollars. */
  value: number;
  /** Never below. */
  min: number;
}

/** A label to print: the white price tag, or the pink one of THE BINS. */
export type ScanLabel = { kind: 'price'; label: LocalPrintRequest } | { kind: 'bin'; tag: BinTagData };

/** `sold`: its window waits for an answer. `problem`: nothing was done, and `problem` says why. */
export type ScanState = 'working' | 'sold' | 'done' | 'undone' | 'problem';

export interface Scan {
  id: number;
  /** When it was scanned (ISO) and when it was done (ms). */
  at: string;
  doneAt: number;
  as: RepriceAs;
  /** The SKU scanned, and the item's now: a copy of a sold item has its own. */
  code: string;
  sku: string;
  itemId: number | null;
  title: string;
  state: ScanState;
  /** What was done: AI choose's answer, or the set percent's or dollars'. */
  chosen: Chosen | null;
  repriced: QuickRepriceResponse | null;
  problem: { code: string; text: string } | null;
  /** What Print again prints. */
  label: ScanLabel | null;
  /** The label did not print; `note` says why. */
  unprinted: boolean;
  /** What went wrong after it was done: the label, the switch or the undo. */
  note: string;
}

/** The SKU in a scan: a tag link or a plain SKU. AI choose takes a pink label (`BN-<SKU>`) for the item it is on. */
export function codeOf(raw: string, mode: RepriceMode): string {
  const code = skuFromScan(raw).toUpperCase();
  return mode === 'ai' ? code.replace(/^BN-/, '') : code;
}

const DOUBLE_READ_MS = 60_000;

/** Nothing is decided yet: it is being worked on, or its sold window waits. */
const isOpen = (scan: Scan) => scan.state === 'working' || scan.state === 'sold';

/**
 * The scan that this one repeats, if any: scanners read twice. A tag still being worked on, up to its label (`printing`),
 * is never sent again, and AI choose leaves alone what it did within the last minute (unless that was undone). In the
 * set modes a second scan of a finished item is a second New Price, as it always was.
 */
export function sameScan(scans: Scan[], code: string, mode: RepriceMode, printing: number | null): Scan | undefined {
  const last = scans.find((s) => s.code === code || s.sku === code);
  if (!last || isOpen(last) || last.id === printing) return last;
  const justChosen = last.as.mode === 'ai' && last.state === 'done' && Date.now() - last.doneAt < DOUBLE_READ_MS;
  return mode === 'ai' && justChosen ? last : undefined;
}

const SCANS_KEY = 'ecothrift_quick_reprice_session_v2';

/** Local calendar date YYYY-MM-DD (midnight boundary follows this machine's local timezone). */
function getLocalDateKey(): string {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

function loadScans(): Scan[] {
  try {
    const saved = JSON.parse(localStorage.getItem(SCANS_KEY) ?? '{}') as { date?: string; scans?: Scan[] } | null;
    if (saved?.date !== getLocalDateKey() || !Array.isArray(saved.scans)) return [];
    // The browser closed on these: nobody saw how they went. One that was being changed is still done.
    return saved.scans.map((s) => {
      if (!isOpen(s)) return s;
      return s.chosen ? { ...s, state: 'done', note: 'The page closed before it was changed. Check its Price.' }
        : { ...s, state: 'problem', problem: { code: '', text: 'The page closed before it was done. Check its Price.' } };
    });
  } catch {
    return [];
  }
}

/** Today's scans, newest first, and the one whose turn it is or was last. */
interface Today {
  day: string;
  scans: Scan[];
  turn: number | null;
}

/**
 * One list for as long as Dash is open in this browser tab: a page that is left goes on with its scans, and shows them
 * when it comes back. It is also saved in this browser, for after a reload.
 */
let today: Today | null = null;
const watchers = new Set<() => void>();
const watch = (tell: () => void) => {
  watchers.add(tell);
  return () => { watchers.delete(tell); };
};

const read = (): Today => (today ??= { day: getLocalDateKey(), scans: loadScans(), turn: null });

function write(part: Partial<Today>) {
  today = { ...read(), ...part };
  try {
    localStorage.setItem(SCANS_KEY, JSON.stringify({ date: today.day, scans: today.scans }));
  } catch {
    // Storage full or blocked: the list lasts until the tab closes.
  }
  watchers.forEach((tell) => tell());
}

/** A new list after midnight. One being worked on right now still gets its label. */
function startNewDay() {
  if (read().day !== getLocalDateKey()) write({ day: getLocalDateKey(), scans: read().scans.filter(isOpen) });
}

/** The list as of this moment, also when React has not drawn it yet. */
export const scansNow = (): Scan[] => read().scans;
export const setTurn = (id: number) => write({ turn: id });

export function addScan(code: string, as: RepriceAs): number {
  startNewDay();
  const id = (scansNow()[0]?.id ?? 0) + 1;
  write({ scans: [{
    id, at: new Date().toISOString(), doneAt: 0, as, code, sku: code, itemId: null, title: '', state: 'working',
    chosen: null, repriced: null, problem: null, label: null, unprinted: false, note: '',
  }, ...scansNow()] });
  return id;
}

export const changeScan = (id: number, part: Partial<Scan>) =>
  write({ scans: scansNow().map((s) => (s.id === id ? { ...s, ...part } : s)) });

export function useToday(): Today {
  useEffect(() => {
    startNewDay();
    const id = window.setInterval(startNewDay, 60_000);
    return () => window.clearInterval(id);
  }, []);
  return useSyncExternalStore(watch, read);
}

/** What a reload of the browser does: the next look reads what was saved. For tests. */
export const forgetToday = () => { today = null; };

// ── How a scan went ───────────────────────────────────────────────────────────

/** Its old Price and its Price now, once it was done. */
export function pricesOf(scan: Scan): { old: string; now: string } | null {
  const done = scan.state === 'undone' ? null : scan.chosen ?? scan.repriced;
  return done && { old: done.old_price, now: done.new_price };
}
export const wentInBins = (scan: Scan) => scan.state !== 'undone' && scan.chosen?.action === 'bins';

const PROBLEM_WORDS: Record<string, string> = {
  NOT_FOUND: 'Not found', ITEM_SOLD: 'Sold', NOT_ACTIVE: 'Not in stock', ALREADY_IN: 'In THE BINS',
  NO_LOWER: 'No lower Price', NO_PRICE: 'No Price', ITEM_WRAPPED: 'Wrapped gift',
};

/** How it went in a word or a Price, for its row and big on the card. */
export function scanWords(scan: Scan): { text: string; color: string } {
  if (scan.state === 'working') {
    const word = scan.chosen ? 'Changing…' : scan.as.mode === 'ai' ? 'Choosing…' : 'Repricing…';
    return { text: word, color: 'text.secondary' };
  }
  if (scan.state === 'undone') return { text: 'Undone', color: 'text.secondary' };
  if (scan.state === 'done') {
    return wentInBins(scan) ? { text: 'THE BINS', color: PINK } : { text: formatCurrency(pricesOf(scan)?.now), color: 'success.main' };
  }
  const code = scan.state === 'sold' ? 'ITEM_SOLD' : scan.problem?.code ?? '';
  return { text: PROBLEM_WORDS[code] ?? 'Not done', color: code === 'ALREADY_IN' ? PINK : 'error.main' };
}

/** Signed money: "−$5.00" for a cut, "+$4.00" when the Price went up. */
export function signedOff(amount: number): string {
  const money = Math.abs(amount).toFixed(2);
  return `${money === '0.00' ? '' : amount < 0 ? '+' : '−'}$${money}`;
}

/** The session in three numbers: items done, how many of them went in THE BINS, and what the New Prices took off. */
export function totalsOf(scans: Scan[]): { done: number; bins: number; off: number } {
  let [done, bins, off] = [0, 0, 0];
  for (const scan of scans) {
    const prices = pricesOf(scan);
    if (!prices || scan.chosen?.repeat) continue; // only its label printed again
    done += 1;
    if (wentInBins(scan)) bins += 1;
    else off += Number(prices.old) - Number(prices.now);
  }
  return { done, bins, off };
}

// ── Labels ────────────────────────────────────────────────────────────────────

const tagMoney = (price: string) => `$${Number(price).toFixed(2)}`;

/** An item's price tag, from what a reprice answers. */
export function priceLabel(
  item: { sku: string; title: string; brand?: string; product_number?: string }, price: string,
): ScanLabel {
  return {
    kind: 'price',
    label: {
      qr_data: item.sku,
      text: tagMoney(price),
      product_title: item.title,
      product_brand: item.brand?.trim() || undefined,
      product_model: item.product_number?.trim() || undefined,
      include_text: true,
    },
  };
}

/** What AI choose's answer prints: the pink label for THE BINS, else the new price tag. */
export function chosenLabel(done: Chosen): ScanLabel | null {
  if (done.action === 'bins') return done.bin && { kind: 'bin', tag: done.bin.tag };
  return done.label ? { kind: 'price', label: done.label } : priceLabel(done, done.new_price);
}

/** The price tag it had before, for after an Undo. */
export function oldPriceLabel(done: Chosen): ScanLabel {
  return done.label
    ? { kind: 'price', label: { ...done.label, text: tagMoney(done.old_price) } }
    : priceLabel(done, done.old_price);
}

/** Print one label. Answers what went wrong, or ''. `anyway`: a pink one on the label printer when no pink is loaded. */
export async function printScanLabel(what: ScanLabel, anyway: boolean): Promise<string> {
  try {
    if (what.kind === 'bin') return (await printBinTag(what.tag, `Bin-${what.tag.sku}`, { anyway })) ?? '';
    const { printed, error } = await printPriceTags([what.label]);
    return printed === 1 ? '' : error || 'The price tag did not print.';
  } catch (err) {
    return printErrorMessage(err);
  }
}

/** All it needs is the pink label: Print again becomes Print anyway. */
export const needsPink = (scan: Scan) => scan.unprinted && scan.note === LOAD_PINK;
export const printWords = (scan: Scan) => (needsPink(scan) ? 'Print anyway' : 'Print again');
