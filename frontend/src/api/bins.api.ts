import api from './client';

/** What the print server's `bin` tag draws (print server 1.14.0): 2.25 x 1.25 or 1.5 x 1, pink stock. */
export interface BinTagData {
  title: string;
  retail: string;
  band: string;
  /** Fri to Thu: [day, non-member, member], e.g. ["Fri", "$14", "$13"]. */
  days: [string, string, string][];
  qr: string;
  sku: string;
}

export interface BinDay {
  day: string;
  member: string;
  non_member: string;
}

/** What Dash can tell about the bin guidelines (owner 12-18; guidelines, never blockers): `bins.guide` in Dash. */
export interface BinGuide {
  /** new, like_new, very_good, good, fair, salvage or unknown. */
  condition: string;
  /** Unsold units of the item's product (the count the cap uses). */
  units: number;
  /** Why it counts as high dollar: its Price, its Retail, or '' when it does not. */
  high: 'price' | 'retail' | '';
}

/** The scanned item: its week of bin prices and whether it is in THE BINS. */
export interface BinItemInfo {
  sku: string;
  title: string;
  price: string;
  retail: string | null;
  status: string;
  in_bins: boolean;
  week: BinDay[];
  tag: BinTagData;
  product_in_bins: number;
  product_most: number;
  guide?: BinGuide;
  /** 18+ (#327): the converter stops before the label; one tap overrides. */
  age_18?: boolean;
}

export interface BinRow {
  sku: string;
  title: string;
  status: string;
  price: string;
  today_member: string;
  today_non_member: string;
  at: string;
  by: string;
  tag: BinTagData;
}

export const getBins = () =>
  api.get<{ day: string; week_start: string; count: number; rows: BinRow[] }>('/pos/bins/').then((r) => r.data);
export const getBinItem = (code: string) =>
  api.get<BinItemInfo>('/pos/bins/item/', { params: { code } }).then((r) => r.data);
/** What to do when a scan has a problem (already in THE BINS, marked sold, product full): refuse, a new item, or anyway. */
export type BinOnProblem = 'warn' | 'new' | 'anyway';
export type BinAdded = BinItemInfo & { how: 'added' | 'new' | 'anyway'; scanned: string };
/** `allow18`: the one-tap override for an 18+ item (refused with code AGE_18 without it). */
export const addToBins = (sku: string, onProblem: BinOnProblem = 'warn', allow18 = false) =>
  api.post<BinAdded>('/pos/bins/add/', { sku, on_problem: onProblem, ...(allow18 ? { allow_18: true } : {}) })
    .then((r) => r.data);
export const removeFromBins = (sku: string) =>
  api.post<{ sku: string }>('/pos/bins/remove/', { sku }).then((r) => r.data);
