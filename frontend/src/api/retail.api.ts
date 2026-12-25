import api from './client';
import type { BinItemInfo, BinTagData } from './bins.api';

/**
 * Retail's Needs attention list and Quick reprice > AI choose (12-24; `apps/retail`).
 *
 * An item needs attention once its ThriftBucks reach 10%: 30 days at one Price without selling. It then goes to THE
 * BINS or gets a New Price, which starts its ThriftBucks over at 5%.
 */

/** The two things to do with an item that needs attention. */
export type RetailAction = 'bins' | 'price';

/** What to do with a product at a Price, and why. The AI's, or the plain rule's when the AI had no answer. */
export interface RetailPick {
  action: RetailAction;
  /** The New Price it would get, also when the pick is THE BINS; null when no lower Price is possible. */
  new_price: string | null;
  /** At most 8 words: "24 here, 1 sold in 90 days". */
  why: string;
  source: 'ai' | 'rule';
}

/** What the print server needs for one price tag (`printPriceTags`). */
export interface PriceLabel {
  qr_data: string;
  text: string;
  product_title: string;
  product_brand: string;
  product_model: string;
  include_text: boolean;
  retail_text?: string;
}

// ── Needs attention ───────────────────────────────────────────────────────────

/** One product at one Price. */
export interface AttentionRow {
  /** "<product id>:<price>" */
  key: string;
  product_id: number;
  title: string;
  brand: string;
  category: string;
  photo: string | null;
  price: string;
  retail: string | null;
  /** Units that need attention. */
  units: number;
  /** Every unit on the shelf at this Price (what New Price changes); same as `units` or more. */
  units_all: number;
  /** The longest any of them has been at this Price. */
  days: number;
  /** Units of the product sold in the last 90 days. */
  sold_90: number;
  /** Units of the product in THE BINS now, and how many more fit. 18+ products: 0 fit. */
  in_bins: number;
  bins_room: number;
  age_18: boolean;
  pick: RetailPick | null;
}

export type AttentionSort = 'money' | 'units' | 'price' | 'days';

export interface AttentionList {
  /** The whole store, whatever the filters. */
  totals: { units: number; products: number; money: string; done_today: number };
  /** Every category with something in it, most units first (whole store). */
  categories: { name: string; units: number; rows: number }[];
  /** Rows by pick (after `q` and `category`, before `pick`). */
  picks: { bins: number; price: number };
  /** Rows after the filters. */
  count: number;
  /** The first of `rows` in that list, from 0; the last page when more was asked for than there is. */
  start: number;
  rows: AttentionRow[];
}

export interface AttentionQuery {
  q?: string;
  category?: string;
  pick?: RetailAction | '';
  sort?: AttentionSort;
  start?: number;
}

export const getAttention = (params: AttentionQuery) =>
  api.get<AttentionList>('/retail/attention/', { params }).then((r) => r.data);

/** For the menu badge. */
export const getAttentionCount = () =>
  api.get<{ units: number; products: number }>('/retail/attention/count/').then((r) => r.data);

export interface AttentionDone {
  action: RetailAction;
  /** Units changed. */
  done: number;
  old_price: string;
  new_price: string | null;
  /** For undo. */
  item_ids: number[];
  /** New price tags to print (New Price), one per unit. */
  labels: PriceLabel[];
  /** Pink labels to print (THE BINS), one per unit. */
  bin_tags: BinTagData[];
}

/**
 * Do one row. `price`: every unit on the shelf at that Price gets `new_price` (else the pick's). `bins`: every one of
 * them goes in, only when they all fit (else code `BINS_ROOM`, with `room`: how many more do). `GONE`: someone already did this row.
 */
export const actOnAttention = (body: { product_id: number; price: string; action: RetailAction; new_price?: string }) =>
  api.post<AttentionDone>('/retail/attention/act/', body).then((r) => r.data);

/** Put a row back: the old Price and its ThriftBucks, or out of THE BINS. */
export const undoAttention = (body: { action: RetailAction; item_ids: number[]; old_price: string }) =>
  api.post<{ undone: number; skipped: number }>('/retail/attention/undo/', body).then((r) => r.data);

// ── AI choose (one scanned item) ──────────────────────────────────────────────

export interface Chosen {
  /** For Undo (`undoAttention`). */
  item_id: number;
  sku: string;
  title: string;
  brand: string;
  retail: string | null;
  /** What was done. */
  action: RetailAction;
  /** Nothing was done now: its new Price from here, made earlier, still stands. Its label prints again. */
  repeat: boolean;
  why: string;
  /** Who decided: the AI, the plain rule, or the person (`to`, or a switch). */
  source: 'ai' | 'rule' | 'person';
  old_price: string;
  /** The Price now (the old one when it went in THE BINS). */
  new_price: string;
  /** It was on the Needs attention list. */
  flagged: boolean;
  /** Days at the old Price. */
  days: number | null;
  /** Other units of the product at the old Price still on the shelf. */
  more: number;
  /** To print: the new price tag (New Price) or the pink label (THE BINS). */
  label: PriceLabel | null;
  bin: BinItemInfo | null;
  /** The other choice, ready to switch to; null when it is not possible, and why. */
  other: { action: RetailAction; new_price: string | null } | null;
  other_blocked: string;
}

/** Choose for one item and do it. No `to`: the AI chooses. */
export const chooseForItem = (body: { sku: string; to?: RetailAction; new_price?: string }) =>
  api.post<Chosen>('/retail/choose/', body, { timeout: 20_000 }).then((r) => r.data);

/** The other choice for an item just done. */
export const switchChoice = (body: { sku: string; to: RetailAction; new_price?: string }) =>
  api.post<Chosen>('/retail/choose/switch/', body).then((r) => r.data);
