/**
 * Types for B-Stock buying / auction intelligence API (`apps/buying/`).
 */

export interface BuyingMarketplace {
  id: number;
  name: string;
  slug: string;
  external_id: string | null;
  /** B-Stock shows this seller only to a signed-in buyer (Costco): loaded with the handed-over login. */
  requires_login?: boolean;
}

/** Phase 5: mix source label from backend. */
export type BuyingValuationSource = 'manifest' | 'ai' | 'none';

/** Row from GET /api/buying/auctions/ */
export interface BuyingAuctionListItem {
  id: number;
  marketplace: BuyingMarketplace;
  title: string;
  current_price: string | null;
  bid_count: number | null;
  end_time: string | null;
  time_remaining_seconds: number | null;
  lot_size: number | null;
  /** Extended retail from B-Stock search (e.g. retailPrice), dollars */
  total_retail_value: string | null;
  /** Row count from manifest lines (list endpoint only). */
  manifest_row_count?: number;
  /** Where the current rows came from: B-Stock auto pull or a CSV upload; '' when none. */
  manifest_source?: '' | 'auto' | 'manual';
  /** Why the last auto pull failed; '' after a success. */
  manifest_pull_error?: string;
  /** Hybrid sort key: manifest sum or listing total (list endpoint only). */
  retail_sort?: string | null;
  /** Dollars to display in list (manifest sum when rows exist, else sweep listing). */
  total_retail_display?: string | null;
  /** Where `total_retail_display` comes from. */
  retail_source?: 'manifest' | 'listing';
  /** new | like_new | used_good | used_fair | damaged | unspecified (from condition_summary). */
  condition_group?: string;
  /** One line: why this auction ranks where it does (Need, profit, speed, condition, shipping, mix source). */
  why?: string;
  condition_summary: string;
  status: string;
  has_manifest: boolean;
  last_updated_at: string | null;
  /** Phase 5 valuation - see AuctionListSerializer */
  ai_category_estimates?: Record<string, number> | null;
  manifest_category_distribution?: Record<string, number> | null;
  estimated_revenue?: string | null;
  revenue_override?: string | null;
  fees_override?: string | null;
  shipping_override?: string | null;
  estimated_fees?: string | null;
  estimated_shipping?: string | null;
  estimated_total_cost?: string | null;
  profitability_ratio?: string | null;
  /** Expected profit after shrink minus total cost (Phase 5+). */
  est_profit?: string | null;
  /** Phase 5: buy at or under this; null without a revenue estimate. */
  price_target?: string | null;
  /** Phase 5: likely hammer price. */
  expected_close?: string | null;
  /** The buyer's own max bid; null means the price target is the max. */
  max_bid?: string | null;
  /** 1-99 taxonomy need mix; absent when not computed. */
  need_score?: number | null;
  shrinkage_override?: string | null;
  profit_target_override?: string | null;
  priority?: number | null;
  priority_override?: boolean;
  /** When set, auction is archived (hidden from default lists). */
  archived_at?: string | null;
  /** Annotated for ordering when API supports it; UI may derive from watchlist tint. */
  watchlist_sort?: boolean;
  /** True when the logged-in staff user has a thumbs-up vote on this auction. */
  my_thumbs_up?: boolean;
  /** Aggregate staff thumbs-up votes (Phase 3B). */
  thumbs_up_count?: number;
  /** Top 3 category mix for list (manifest preferred, else AI). */
  top_categories?: { name: string; pct: number }[];
  valuation_source?: BuyingValuationSource;
  has_revenue_override?: boolean;
  effective_revenue_after_shrink?: string | null;
}

/** Watchlist entry (OneToOne per auction). */
export interface BuyingWatchlistEntry {
  id: number;
  priority: string;
  status: string;
  notes: string;
  /** Seconds between automatic polls (server command); default 300. */
  poll_interval_seconds: number;
  /** ISO datetime of last successful watch poll, or null. */
  last_polled_at: string | null;
  added_at: string;
}

/** Canonical category mix for manifest rows (auction detail). */
export interface BuyingCategoryDistributionTop {
  canonical_category: string;
  count: number;
  pct: number;
}

export interface BuyingCategoryDistribution {
  total_rows: number;
  /** All categories (sorted by count desc); no rolled-up "Other" bucket. */
  top: BuyingCategoryDistributionTop[];
  /** Deprecated: always null; kept for API compatibility. */
  other?: { count: number; pct: number } | null;
  not_yet_categorized: { count: number; pct: number };
}

/** GET /api/buying/auctions/:id/ */
export interface BuyingAuctionDetail extends BuyingAuctionListItem {
  external_id: string;
  description: string;
  url: string;
  /** Phase 4: manifest lines matched, flagged and valued (null without manifest lines). */
  manifest_analysis?: ManifestAnalysis | null;
  /** Truck value v2 (before shrink); replaces the category-mix revenue when set. */
  analysis_revenue?: string | null;
  /** The buyer's own max bid (else the price target is the max) and notes. */
  max_bid?: string | null;
  buyer_notes?: string;
  /** Phase 6: the PO a win became. */
  purchase_order?: number | null;
  purchase_order_number?: string | null;
  outcome?: { win: boolean; hammer_price: string | null; total_cost: string | null; captured_at: string | null } | null;
  report_card?: ReportCard | null;
  /** Labor + disposal (Assumptions), fixed at any bid. */
  handling_cost?: string;
  /** Only on the POST .../won/ response: why the manifest did not carry over, if it didn't. */
  won_note?: string;
  category: string;
  /** B-Stock lotId (manifest API path segment). */
  lot_id: string | null;
  /** B-Stock listingType (e.g. SPOT, CONTRACT) */
  listing_type: string;
  starting_price: string | null;
  buy_now_price: string | null;
  /** When B-Stock's Buy Now window closes; Buy Now is live only before it. */
  buy_now_ends_at?: string | null;
  /** Last time a B-Stock search listed this lot (sweep or quick check). */
  last_listed_at?: string | null;
  manifest_row_count: number;
  /** Sum of Coalesce(qty,1)×retail_value over manifest rows (for list % column). */
  manifest_extended_retail_total?: string | null;
  /** Display name of manifest template used for current rows (from first row), if any. */
  manifest_template_name?: string | null;
  manifest_pulled_at?: string | null;
  manifest_pull_attempted_at?: string | null;
  /** Would the daily pull ever pick this auction (ignoring when it ends)? */
  manifest_pull_eligible?: boolean;
  /** B-Stock will never give this manifest (too large, or none); the pull stops trying. */
  manifest_pull_blocked?: boolean;
  /** Aggregated manifest canonical categories (top 5, Other, not yet categorized). */
  category_distribution?: BuyingCategoryDistribution;
  watchlist_entry: BuyingWatchlistEntry | null;
  first_seen_at: string | null;
  /** B-Stock's freight quote to the buyer's address (dollars), when B-Stock has one. */
  shipping_quote?: string | null;
  shipping_quote_at?: string | null;
  shipping_quote_info?: BuyingShippingQuoteInfo | null;
  /** Fee rate that scales with the bid; null when fees are a fixed override. */
  fee_rate_applied?: string | null;
  /** Shipping rate that scales with the bid; null when shipping is an override or a quote. */
  shipping_rate_applied?: string | null;
  shipping_source?: 'override' | 'quote' | 'estimate';
  /** How Priority was set: blended, Need only (no category mix), or a manual override. */
  priority_basis?: 'need_profit' | 'need_only' | 'override';
  /** 1-99 from profit / all-in cost at the current price (99 = doubles the money). */
  profit_score?: number | null;
  /** Profit's share of Priority (Admin > Assumptions). */
  priority_profit_weight?: string;
  /** 1-99: category mix x 30-day sell-through; null with no mix. */
  speed_score?: number | null;
  /** Speed's share of Priority (Admin > Assumptions; 0 = ignored). */
  priority_speed_weight?: string;
  /** How an estimate was worked out (estimate only). */
  shipping_estimate?: BuyingShippingEstimate | null;
  /** From the listing: B-Stock palletCount, else the pallets in the title. */
  pallet_count?: number | null;
  /** Where the lot ships from, e.g. "Franklin, IN". */
  origin_city?: string;
  origin_zip?: string;
  /** Truckload, LTL, or PARCEL. */
  shipment_type?: string;
}

/**
 * formula: distance formula (truckload or LTL) fitted on our past orders;
 * pallets: pallets x the Assumptions $ per pallet (no distance for the city yet);
 * rate: marketplace shipping rate x price (no pallet count).
 */
export interface BuyingShippingEstimate {
  basis: 'formula' | 'pallets' | 'rate';
  /** 'typical': the city is unknown, so the formula used the Assumptions typical distance. */
  distance?: 'typical';
  amount: string;
  mode?: 'truckload' | 'ltl';
  pallets?: number;
  miles?: number;
  city?: string;
  per_pallet?: string;
  /** Share the formula typically misses by; low / high are amount -/+ that share. */
  typical_error?: string;
  low?: string | null;
  high?: string | null;
  rate?: string;
}

export interface BuyingShippingQuoteInfo {
  carrier?: string;
  /** TL (truckload) or LTL. */
  mode?: string;
  trucks?: number | null;
  destination_zip?: string;
  quote_id?: string;
  quoted_at?: string;
}

/** Summary of the manifest analysis on an auction (Phase 4). */
export interface ManifestAnalysis {
  key: string;
  analyzed_at: string;
  lines: number;
  units: number;
  retail: string;
  revenue: string;
  revenue_by_category: string;
  matched_lines: number;
  /** Lines with any hazard; missing on analyses made before it was added. */
  flagged_lines?: number;
  /** Manifest retail far over the listing's: values were scaled back to the listing. */
  retail_mismatch?: { manifest_retail: string; listing_retail: string; scale: number } | null;
  /** Share of the value in the 10 best lines; missing on older analyses. */
  top_lines_value_pct?: number | null;
  match_methods: Record<string, number>;
  matched_retail_pct: number;
  product_basis_retail_pct: number;
  hazards: Record<string, { lines: number; retail_pct: number }>;
  top_lines: Array<{ row_id: number; title: string; qty: number; value: string; basis: string; hazards: string[] }>;
  high_volume: Array<{ product_id: number; title: string; units: number; sold: number; avg_days: number | null; on_hand: number }>;
}

/** POST /api/buying/auctions/:id/upload_manifest/ (multipart field `file`) */
export interface BuyingUploadManifestResponse {
  rows_saved: number;
  rows_with_fast_cat: number;
  template_source: 'existing' | 'ai_created';
  ai_mappings_created: number;
  unmapped_key_count: number;
  total_batches: number;
  manifest_template_id: number;
  template_display_name: string;
  header_signature: string;
  warnings: string[];
}

/** PATCH /api/buying/auctions/:id/valuation-inputs/ */
export interface BuyingValuationInputsPatch {
  fees_override?: string | null;
  shipping_override?: string | null;
  shrinkage_override?: string | null;
  profit_target_override?: string | null;
  revenue_override?: string | null;
  priority?: number | null;
}

/** The B-Stock login handed over from bstock.com. The token itself never comes back. */
/** Get manifest (Dash #76): the newest request on one auction and what to say now. */
export interface ManifestRequestState {
  id: number;
  status: 'requested' | 'pulling' | 'pulled' | 'failed';
  requested_at: string;
  finished_at: string | null;
  /** Why it waits (no login, paused) or why it failed; '' when there is nothing to add. */
  note: string;
  login_live: boolean;
}

export interface BstockLoginStatus {
  connected: boolean;
  expires_at: string | null;
  seconds_left: number;
  saved_at: string | null;
}

/** One B-Stock order that is not a PO yet (Load B-Stock orders, Dash #269). Money as strings. */
export interface BstockOrder {
  order_number: string;
  lot_id: string;
  lot_label: string;
  seller: string;
  storefront_id: string;
  title: string;
  ordered_date: string | null;
  paid_date: string | null;
  bid: string;
  fees: string;
  shipping: string;
  total: string;
  retail: string | null;
  pallets: number | null;
  condition: string;
  vendor_code: string;
  vendor_name: string;
  /** Its lot is not known: B-Stock did not return the order's details. */
  lot_unread?: boolean;
}

export interface BstockOrdersPreview {
  orders: BstockOrder[];
  already_pos: number;
  more: number;
  /** '' or why older orders are not in the list. */
  unread?: string;
}

export interface BstockOrderCreated {
  order_number: string;
  po_id: number | null;
  skipped: boolean;
  manifest_note: string;
}

export type ManifestPullStatus = 'queued' | 'running' | 'done' | 'failed' | 'stopped';

export interface ManifestPullJob {
  id: number;
  status: ManifestPullStatus;
  total: number;
  done: number;
  ok: number;
  error: string;
  created_at: string;
  finished_at: string | null;
  /** Live but silent: its runner died; Pull resumes it. */
  stalled: boolean;
  results: Array<{
    auction_id: number;
    title: string;
    ok: boolean;
    /** Nothing attempted: the auction no longer needed a pull when its turn came. */
    skipped?: boolean;
    /** B-Stock will never give this manifest (too large, or none); not retried. */
    blocked?: boolean;
    rows: number;
    unmapped_keys?: number;
    error: string;
  }>;
}

export interface ManifestPullState {
  job: ManifestPullJob | null;
  login: BstockLoginStatus;
  /** Auctions that would be pulled if you started now. */
  shortlist_count: number;
  /** Auctions in the window with no manifest that are waiting out a failed attempt. */
  waiting_retry_count: number;
}

/** Phase 6: predicted (at the win) vs actual (the PO's items so far). */
export interface ReportCard {
  purchase_order_id: number;
  order_number: string;
  po_status: string;
  predicted: { revenue: string | null; profit: string | null; days_to_sell: number | null; units: number | null };
  actual: {
    items: number;
    sold: number;
    on_shelf: number;
    revenue: string;
    shelf_value: string;
    profit_so_far: string;
    avg_days_to_sell: number | null;
    sell_through_pct: number | null;
  };
  revenue_vs_predicted_pct: number | null;
  cost: string;
}

/** One won truck on the Report cards page. */
export interface ReportCardRow {
  auction_id: number;
  title: string;
  marketplace: string;
  ordered_date: string | null;
  age_days: number | null;
  hammer_price: string | null;
  /** judged: old enough and sold enough to count in the valuation check. */
  stage: 'judged' | 'selling' | 'not_selling_yet';
  card: ReportCard;
}

/** GET /api/buying/report-cards/ */
export interface ReportCardsResponse {
  results: ReportCardRow[];
  calibration: {
    trucks: number;
    median_ratio: number | null;
    /** The multiplier valuation uses now (null: 1.0, not enough trucks yet). */
    applied: string | null;
    min_trucks: number;
    min_age_days: number;
    min_sold_pct: number;
  };
  last_90_days: { won: number; lost: number };
}

/** A lot in the buyer's nags. */
export interface BuyingNagLot {
  id: number;
  title: string;
  marketplace: string;
  end_time: string | null;
  current_price: number | null;
}

/** GET /api/buying/nags/ (the buyer; empty for everyone else). */
export interface BuyingNags {
  /** His lots ending within the hour, still at or under the max. Red in the last 15 minutes. `rough`: our max is a guess from the title. */
  ending: Array<
    BuyingNagLot & { minutes_left: number; max_bid: number | null; max_is_buyer: boolean; room: number | null; rough: boolean; tone: 'red' | 'amber' }
  >;
  /** New Buy Now lots on the shortlist, until he passes on or watches them. */
  buy_now: Array<BuyingNagLot & { max_bid: number | null; profit: number | null; rough: boolean }>;
  /** His lots that ended in the last 7 days with no result recorded yet. */
  unrecorded: BuyingNagLot[];
  count: number;
  tone: 'red' | 'amber' | 'none';
}

/** Estimate Profit, ship 1 (Dash Update #73): POST /buying/estimate-profit/. */
export type Band = { low: number; likely: number; high: number };

export interface EstimateLot {
  id: number;
  title: string;
  url: string;
  marketplace: string;
  status: string;
  listing_type: string;
  end_time: string | null;
  current_price: number | null;
  bid_count: number | null;
  pallet_count: number | null;
  has_manifest: boolean;
  last_updated_at: string | null;
}

export interface EstimateCategory {
  seller_category: string;
  retail: number;
  units: number;
  share: number;
  likely: number;
  missing_pieces_retail: number;
  basis: string;
  evidence: string;
  rates: [number, number, number];
  rule: string;
}

export interface EstimateSeason {
  rule: string;
  retail: number;
  lines: number;
  rates: [number, number, number];
}

export interface EstimateUnsupported {
  supported: false;
  not_found?: boolean;
  seller?: string;
  message: string;
  lot?: EstimateLot;
}

export interface EstimateResult {
  supported: true;
  seller: string;
  lot: EstimateLot | null;
  method: 'manifest' | 'whole_truck';
  manifest_source: string;
  retail: { used: number; source: 'manifest' | 'B-Stock'; manifest: number | null; bstock: number | null };
  brings_in: Band;
  brings_in_pct: Band;
  price: number | null;
  price_basis: string;
  fee_rate: number;
  fee: number | null;
  freight: {
    used: number | null;
    basis: 'typed' | 'formula' | 'none';
    reason: string;
    formula: { amount: number; low: number; high: number; mode: string; pallets: number; miles: number; city: string } | null;
  };
  landed: number | null;
  landed_pct: number | null;
  profit: Band | null;
  multiple: { low: number | null; likely: number | null; high: number | null } | null;
  bid_up_to: { landed_pct: number; landed: number; bid: number; freight_included: boolean }[];
  tags: string[];
  notes: string[];
  retail_doubt: boolean;
  close_date: string;
  close_basis: string;
  lead_days: number;
  shelf_date: string;
  whole_truck_rates: [number, number, number];
  seller_slug: string;
  seller_average: number;
  seller_sold_items: number;
  fill_in_share: number | null;
  missing_pieces_share: number | null;
  missing_pieces_effect: number | null;
  seasons: EstimateSeason[];
  categories: EstimateCategory[];
  lines: number;
  miss_line: string;
  horizon: string;
  /** Dash #77: 'recovery' = 90-day recovery rates from the nightly fit; 'sold' = the #73 sold-items rates. */
  rates_source?: 'recovery' | 'sold';
  fit_id?: number | null;
  your_number: number | null;
}

export type EstimateResponse = EstimateResult | EstimateUnsupported;

export interface EstimateRequest {
  link?: string;
  file?: File | null;
  seller?: string;
  price?: string;
  freight?: string;
  close_date?: string;
}

/** Dash #77: one scored truck in the nightly fit (blind: predicted from a fit without it). */
export interface TruckScore {
  po: number;
  predicted: number;
  whole_predicted: number;
  actual: number;
  retail: number;
  miss: number;
  whole_miss: number;
  fill_in_share: number;
  ordered: string;
  first_sale: string;
  age_days: number;
  zero_retail_rows: number;
  unlinked_sold: number;
}

export interface RecoveryRateRow {
  low: number;
  likely: number;
  high: number;
  retail: number;
  trucks: number;
  band: string;
}

export interface SellerFit {
  status: 'ok' | 'not_yet';
  scored_trucks: number;
  young_trucks: number;
  rates?: { whole: RecoveryRateRow; categories: Record<string, RecoveryRateRow> };
  scores?: TruckScore[];
  summary?: {
    trucks: number;
    median_miss: number;
    whole_median_miss: number;
    worst_miss: number;
    within_4: number;
    mean_signed: number;
    thin: boolean;
  };
  categories?: Record<string, { retail: number; actual: number; trucks: number }>;
  previous?: { fit_id: number; fitted_at: string; trucks: number; median_miss_then: number; median_miss_now: number } | null;
}

export interface EstimateScores {
  seller: string;
  fit_id: number | null;
  fitted_at: string | null;
  fit: SellerFit | null;
  forward: { po: number; estimated_at: string; predicted_rate: number; actual_rate: number; miss: number }[];
  /** Dash #78: the latest monthly miss review (Opus 5.5 medium; advice only) and when the next one comes. */
  review?: {
    review: {
      created_at: string;
      model: string;
      effort: string;
      text: string;
      proposals: { seller: string; category: string; rate_now: number; proposed: number; why: string; trucks?: number[] }[];
    } | null;
    next: string;
  };
}

// ── Auctions (rebuilt 2026-12-24): GET /buying/live-lots/ and one lot's window ──

/** bid: at or under the max. stretch: between max and stretch. check: no manifest, rough numbers. over, pass, no_math. */
export type LotVerdict = 'bid' | 'stretch' | 'check' | 'over' | 'pass' | 'no_math';
export type LotManifest = 'yes' | 'none' | 'requested' | 'pulling' | 'pulled' | 'failed';
export type LotResult = 'won' | 'lost' | '';

export interface LotFlag {
  tag: string;
  text: string;
  /** 'info' is shown in the window only. */
  tone: 'good' | 'info' | 'warn' | 'bad';
}

export interface LotCategory {
  name: string;
  short: string;
  /** Share of retail, 0 to 1. */
  share: number;
  units: number;
  sells: number;
}

/** One lot on the Auctions page. Money in dollars; null = not known. */
export interface Lot {
  id: number;
  seller: string;
  seller_slug: string;
  title: string;
  short_title: string;
  units: number | null;
  url: string;
  pallets: number | null;
  truckload: boolean;
  city: string;
  /** B-Stock's own for the whole lot ("Used Good"); salvage is a flag. */
  condition: string;
  ends: string | null;
  /** B-Stock said so, or the end is ten minutes behind us. A late bid moves the end, so past it a lot of his is still open. */
  closed: boolean;
  /** B-Stock pulled it: nobody won. */
  cancelled: boolean;
  /** When Dash last read the price. */
  seen: string | null;
  retail: number | null;
  /** The bid now, the Buy Now price inside its window, or `next_bid` when that is newer or all Dash knows. */
  price: number | null;
  /** The least B-Stock takes next, when we asked since the price last moved. */
  next_bid: number | null;
  buy_now: boolean;
  buy_now_ends: string | null;
  bids: number;
  manifest: LotManifest;
  /** Dash can download this manifest itself (with a live B-Stock login). */
  can_pull: boolean;
  passed: boolean;
  /** Watched, or with his max. */
  mine: boolean;
  my_max: number | null;
  notes: string;
  result: LotResult;
  po: { id: number; number: string } | null;
  /** Priced from the title, not from a manifest. */
  rough: boolean;
  sells_for: number | null;
  categories: LotCategory[];
  brings: number | null;
  /** Of `brings`: what sells at its price. `moves` = its share of every unit at its price; the rest goes through THE BINS. */
  at_price: number | null;
  moves: number | null;
  weeks: number | null;
  freight: number | null;
  freight_basis: 'yours' | 'quote' | 'estimate' | '';
  max: number | null;
  stretch: number | null;
  max_landed_pct: number | null;
  likely: { low: number; mid: number; high: number; win: number | null } | null;
  /** All in, at the likely close (never over the max). */
  landed: number | null;
  profit: number | null;
  /** The same at his max (ours, until he sets one). */
  top_landed: number | null;
  top_profit: number | null;
  size: 'fits' | 'big' | 'small' | '';
  score: number;
  /** On today's shortlist. */
  short: boolean;
  verdict: LotVerdict;
  flags: LotFlag[];
  reviewed_at: string | null;
}

export interface CategoryFact {
  name: string;
  short: string;
  lots: number;
  /** What we sell of it a week, and how many weeks are on the shelf. */
  week: number;
  weeks: number | null;
}

export interface LiveLots {
  generated_at: string;
  last_listed_at: string | null;
  /** Best first. */
  lots: Lot[];
  /** His lots that ended in the last 7 days, newest first. */
  ended: Lot[];
  /** Lots B-Stock sold or withdrew before their end. */
  gone?: number[];
  contract_count: number;
  categories: CategoryFact[];
}

/** One manifest line, in the order of `LotDetail.lines.cols`. */
export type LotLineRow = (string | number | null)[];

export interface LotSummary {
  retail: number;
  sells_for: number;
  units: number;
  lines: number;
  products: number;
  categories: LotCategory[];
  /** Products with more than 10 units: units 11 and up are priced for THE BINS. */
  deep: { title: string; qty: number; ext: number; to_bins: number }[];
  deep_share: number;
  top_share: number;
  top_title: string;
  ours_share: number;
  /** Of the value: priced at the seller's average. */
  averaged_share: number;
  skip_share: number;
  seasons: Record<string, number>;
  zero_lines: number;
  wrong_manifest: boolean;
}

/** POST /buying/live-lots/:id/: the price is read from B-Stock first; only what moves with it comes back. */
export type LotNow = Pick<LotDetail, 'lot' | 'money' | 'pricing' | 'odds' | 'live'>;

/** GET /buying/live-lots/:id/. */
export interface LotDetail {
  lot: Lot;
  money: {
    fee_rate: number;
    card_rate: number;
    landed: number | null;
    max: number | null;
    stretch: number | null;
    landed_at_max: number | null;
    landed_at_stretch: number | null;
  };
  summary: LotSummary | null;
  lines: { cols: string[]; rows: LotLineRow[] };
  /** The manifest is being priced right now. */
  pricing: boolean;
  /** What the 30 most similar lots closed at, scaled to this lot, low to high. */
  closes: number[];
  /** The lots of `closes`, newest first: `share` is what each closed at over its own retail. */
  similar: { id: number; ended: string; title: string; pallets: number | null; retail: number; share: number }[];
  /** [likely close, weight]: a bid wins with the weight at or under it. */
  odds: [number, number][];
  live: boolean;
}

/** What he marks on a lot: PATCH /buying/auctions/:id/buyer/. */
export interface LotMarks {
  max_bid?: string | number | null;
  freight?: string | number | null;
  buyer_notes?: string;
  watch?: boolean;
  passed?: boolean;
  result?: LotResult;
}

/** POST /buying/manifest-drop/: one manifest file. */
export interface ManifestDropResult {
  status: 'ok' | 'choose' | 'none';
  lot: ManifestDropLot | null;
  lines: number;
  retail: number;
  choices: ManifestDropLot[];
  detail: string;
}

export interface ManifestDropLot {
  id: number;
  seller: string;
  short_title: string;
  retail: number | null;
  ends: string | null;
}

export type BuyingStepName = 'orders' | 'prep' | 'manifests' | 'lots';

export interface BuyingStep {
  name: BuyingStepName;
  status: 'ok' | 'needs_login' | 'failed';
  text: string;
  notes: string[];
  /** The POs it made, or preprocessed. */
  orders?: { id: number; order_number: string }[];
  /** No login this time: this is what the last round that had one did, then. */
  at?: string;
}

/** GET /buying/daily/: the newest buying round and the B-Stock login. */
export interface DailyBuying {
  run: {
    id: number;
    trigger: 'daily' | 'login' | 'button';
    started_at: string;
    finished_at: string | null;
    running: boolean;
    steps: BuyingStep[];
  } | null;
  login: BstockLoginStatus;
  /** Switched off in Settings: only Run now does a round. */
  off: boolean;
  /** Why Dash is not reading B-Stock: switched off in Settings, or B-Stock refused a call. Not sent by a server older than the page (a deploy). */
  calls?: { off: boolean; paused_until: string | null };
}

// ── Grok intake (Dash #321): Grok Bot's B-Stock files and what they hold ──

export type IntakeManifestState = 'on_po' | 'held' | 'wanted';

export interface IntakeOrderChange {
  field: string;
  label: string;
  from: string;
  to: string;
}

export interface IntakeOrderRow {
  order_number: string;
  seller: string;
  vendor_code: string;
  title: string;
  units: number | null;
  pallets: number | null;
  retail: string | null;
  bid: string | null;
  fee: string | null;
  shipping: string | null;
  total: string | null;
  ordered_date: string | null;
  paid: boolean | null;
  payment_date: string | null;
  payment_due: string | null;
  shipment_status: string;
  carrier: string;
  shipped_date: string | null;
  delivery_date: string | null;
  cancelled: boolean;
  manifest: IntakeManifestState;
  manifest_rows: number | null;
  seen_at: string | null;
  po_id: number | null;
  po_status: string;
  changes: IntakeOrderChange[];
  differs: Array<{ label: string; bstock: string; dash: string }>;
}

export interface IntakeOrders {
  counts: {
    on_bstock: number;
    in_dash: number;
    not_in_dash: number;
    cancelled: number;
    dash_only: number;
    last_file_at: string | null;
  };
  new: IntakeOrderRow[];
  older: IntakeOrderRow[];
  updates: IntakeOrderRow[];
  dash_only: string[];
  can_write: boolean;
}

export interface IntakeUploadRow {
  id: number;
  kind: 'orders' | 'order_manifest' | string;
  received_at: string;
  sent_by: string;
  via: string;
  subject: string;
  filename: string;
  size: number;
  status: 'received' | 'loaded' | 'partly' | 'rejected' | 'duplicate' | 'skipped' | 'held';
  counts: Record<string, number>;
  errors: Array<{ record: string; reason: string }>;
}

export interface IntakePoResult {
  order_number: string;
  po_id: number | null;
  skipped?: boolean;
  applied?: IntakeOrderChange[];
  manifest_note: string;
}

/** Grok intake: one live lot of a seller only a signed-in buyer sees (Costco), as last read. */
export interface IntakeLotRow {
  auction_id: number;
  listing_id: string;
  seller: string;
  title: string;
  units: number | null;
  pallets: number | null;
  retail: string | null;
  current_bid: string | null;
  buy_now_price: string | null;
  /** The shipping figure B-Stock shows on the listing, as Grok read it. Shown only: never the lot's freight. */
  shown_shipping: string | null;
  ends_at: string | null;
  /** The end time is Grok's own, marked approximate (Dash has read none itself). */
  ends_approx: boolean;
  manifest: boolean;
}

export interface IntakeLots {
  counts: { live: number; with_manifest: number; shipping_shown: number; ending_24h: number; last_file_at: string | null };
  lots: IntakeLotRow[];
}

/** Grok intake: one bid as B-Stock's bids page shows it, with the Dash lot or PO when the listing id matches. */
export interface IntakeBidRow {
  id: number;
  listing_id: string;
  seller: string;
  title: string;
  max_bid: string | null;
  winning_bid: string | null;
  result: 'won' | 'lost' | 'open' | '';
  close_date: string | null;
  auction_id: number | null;
  dash_max: string | null;
  po_id: number | null;
  po_number: string;
}

export interface IntakeBids {
  counts: { bids: number; won: number; lost: number; win_rate: number | null; last_file_at: string | null };
  bids: IntakeBidRow[];
}
