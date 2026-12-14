import type { PaginatedResponse } from '../types/index';
import type {
  AuctionDecision,
  BuyingNags,
  ReportCardsResponse,
  WishlistResponse,
  BuyingAuctionDetail,
  BuyingCategoryGoal,
  BuyingAuctionListItem,
  BuyingAuctionListParams,
  BuyingAuctionSnapshot,
  BuyingAuctionSummaryParams,
  BuyingAuctionSummaryResponse,
  BuyingCategoryNeedResponse,
  BuyingManifestRow,
  BuyingManifestRowsParams,
  BuyingMapFastCatBatchResponse,
  BuyingMarketplace,
  BuyingPollResponse,
  BuyingUploadManifestResponse,
  BuyingSweepResponse,
  BuyingBstockTokenStatus,
  BstockLoginStatus,
  BstockOrder,
  BstockOrderCreated,
  BstockOrdersPreview,
  IntakeBids,
  IntakeLots,
  IntakeOrders,
  IntakePoResult,
  IntakeUploadRow,
  ManifestRequestState,
  ManifestPullState,
  BuyingValuationInputsPatch,
  BuyingWatchlistAuctionItem,
  BuyingWatchlistEntry,
  BuyingWatchlistParams,
  BuyingWatchlistPostBody,
  EstimateRequest,
  EstimateResponse,
  EstimateScores,
  LiveLots,
} from '../types/buying.types';
import api from './client';

export type {
  BuyingAuctionDetail,
  BuyingAuctionListItem,
  BuyingAuctionSnapshot,
  BuyingManifestRow,
  BuyingMapFastCatBatchResponse,
  BuyingMarketplace,
  BuyingPollResponse,
  BuyingUploadManifestResponse,
  BuyingSweepResponse,
  BuyingWatchlistAuctionItem,
  BuyingWatchlistEntry,
};

/** Stable React Query key: primitives only (avoid object identity churn). */
export function buyingAuctionListQueryKey(params: BuyingAuctionListParams) {
  return [
    'buying',
    'auctions',
    params.page ?? 1,
    params.page_size ?? 50,
    params.ordering ?? '',
    params.marketplace ?? '',
    params.status ?? '',
    params.has_manifest === true ? 't' : params.has_manifest === false ? 'f' : '',
    params.thumbs_up === true ? '1' : '',
    params.q?.trim() ?? '',
    params.completed === true ? '1' : '',
    params.archived === true ? '1' : '',
    params.today === true ? '1' : '',
    params.focus === true ? '1' : '',
  ] as const;
}

export function buyingWatchlistQueryKey(params: BuyingWatchlistParams) {
  return [
    'buying',
    'watchlist',
    params.page ?? 1,
    params.page_size ?? 50,
    params.ordering ?? '',
    params.marketplace ?? '',
    params.status ?? '',
    params.has_manifest === true ? 't' : params.has_manifest === false ? 'f' : '',
    params.priority ?? '',
    params.watchlist_status ?? '',
    params.thumbs_up === true ? '1' : '',
    params.q?.trim() ?? '',
    params.completed === true ? '1' : '',
    params.archived === true ? '1' : '',
    params.today === true ? '1' : '',
    params.focus === true ? '1' : '',
  ] as const;
}

function buildAuctionParams(params: BuyingAuctionListParams): Record<string, string | number | boolean> {
  const q: Record<string, string | number | boolean> = {};
  if (params.page != null) q.page = params.page;
  if (params.page_size != null) q.page_size = params.page_size;
  if (params.ordering) q.ordering = params.ordering;
  if (params.marketplace) q.marketplace = params.marketplace;
  if (params.status) q.status = params.status;
  if (params.has_manifest === true) {
    q.has_manifest = 'true';
  } else if (params.has_manifest === false) {
    q.has_manifest = 'false';
  }
  if (params.thumbs_up === true) q.thumbs_up = true;
  const qq = params.q?.trim();
  if (qq) q.q = qq;
  if (params.completed === true) q.completed = true;
  if (params.archived === true) q.archived = true;
  if (params.today === true) q.today = true;
  if (params.focus === true) q.focus = true;
  return q;
}

function buildSummaryParams(params: BuyingAuctionSummaryParams): Record<string, string | boolean> {
  const q: Record<string, string | boolean> = {};
  if (params.marketplace) q.marketplace = params.marketplace;
  if (params.status) q.status = params.status;
  if (params.has_manifest === true) {
    q.has_manifest = 'true';
  } else if (params.has_manifest === false) {
    q.has_manifest = 'false';
  }
  if (params.completed === true) q.completed = true;
  if (params.archived === true) q.archived = true;
  if (params.today === true) q.today = true;
  if (params.focus === true) q.focus = true;
  return q;
}

function buildWatchlistParams(params: BuyingWatchlistParams): Record<string, string | number | boolean> {
  const q: Record<string, string | number | boolean> = {};
  if (params.page != null) q.page = params.page;
  if (params.page_size != null) q.page_size = params.page_size;
  if (params.ordering) q.ordering = params.ordering;
  if (params.priority) q.priority = params.priority;
  if (params.watchlist_status) q.watchlist_status = params.watchlist_status;
  if (params.marketplace) q.marketplace = params.marketplace;
  if (params.status) q.status = params.status;
  if (params.has_manifest === true) {
    q.has_manifest = 'true';
  } else if (params.has_manifest === false) {
    q.has_manifest = 'false';
  }
  if (params.thumbs_up === true) q.thumbs_up = true;
  const wq = params.q?.trim();
  if (wq) q.q = wq;
  if (params.completed === true) q.completed = true;
  if (params.archived === true) q.archived = true;
  if (params.today === true) q.today = true;
  if (params.focus === true) q.focus = true;
  return q;
}

export async function fetchBuyingAuctions(
  params: BuyingAuctionListParams = {}
): Promise<PaginatedResponse<BuyingAuctionListItem>> {
  const { data } = await api.get<PaginatedResponse<BuyingAuctionListItem>>('/buying/auctions/', {
    params: buildAuctionParams(params),
  });
  return data;
}

export async function fetchBuyingWatchlist(
  params: BuyingWatchlistParams = {}
): Promise<PaginatedResponse<BuyingWatchlistAuctionItem>> {
  const { data } = await api.get<PaginatedResponse<BuyingWatchlistAuctionItem>>('/buying/watchlist/', {
    params: buildWatchlistParams(params),
  });
  return data;
}

export async function fetchBuyingAuctionSummary(
  params: BuyingAuctionSummaryParams = {}
): Promise<BuyingAuctionSummaryResponse> {
  const { data } = await api.get<BuyingAuctionSummaryResponse>('/buying/auctions/summary/', {
    params: buildSummaryParams(params),
  });
  return data;
}

/** The wish list (Phase 5); `includeOver` adds auctions whose price passed the target. */
export type WishlistRank = 'focus' | 'profit' | 'need' | 'speed' | 'ending';

export async function fetchBuyingWishlist(
  options: { includeOver?: boolean; rank?: WishlistRank; category?: string } = {},
): Promise<WishlistResponse> {
  const params: Record<string, string> = {};
  if (options.includeOver) params.include = 'over';
  if (options.rank) params.rank = options.rank;
  if (options.category) params.category = options.category;
  const { data } = await api.get<WishlistResponse>('/buying/wishlist/', { params });
  return data;
}

/** Every won truck's report card, and the valuation check (Phase 6). */
export async function fetchBuyingReportCards(): Promise<ReportCardsResponse> {
  const { data } = await api.get<ReportCardsResponse>('/buying/report-cards/');
  return data;
}

/** The buyer's nags (superusers): bid on watched lots ending soon, record ended ones. */
export async function fetchBuyingNags(): Promise<BuyingNags> {
  const { data } = await api.get<BuyingNags>('/buying/nags/');
  return data;
}

/** Phase 6: record the win; the server creates the PO and carries the manifest over. */
export async function postBuyingAuctionWon(
  id: number,
  body: { hammer_price: string; fees?: string; shipping?: string },
): Promise<BuyingAuctionDetail> {
  const { data } = await api.post<BuyingAuctionDetail>(`/buying/auctions/${id}/won/`, body);
  return data;
}

/** Phase 6: record a loss, with the closing price when known. */
export async function postBuyingAuctionLost(id: number, body: { hammer_price?: string }): Promise<BuyingAuctionDetail> {
  const { data } = await api.post<BuyingAuctionDetail>(`/buying/auctions/${id}/lost/`, body);
  return data;
}

/** The auction page's decision panel. */
export async function fetchBuyingAuctionDecision(id: number): Promise<AuctionDecision> {
  const { data } = await api.get<AuctionDecision>(`/buying/auctions/${id}/decision/`);
  return data;
}

/** The buyer's own max bid ('' clears it) and notes. */
export async function patchBuyingAuctionBuyer(
  id: number,
  body: { max_bid?: string; buyer_notes?: string },
): Promise<{ max_bid: string | null; buyer_notes: string }> {
  const { data } = await api.patch<{ max_bid: string | null; buyer_notes: string }>(`/buying/auctions/${id}/buyer/`, body);
  return data;
}

export async function fetchBuyingAuction(id: number): Promise<BuyingAuctionDetail> {
  const { data } = await api.get<BuyingAuctionDetail>(`/buying/auctions/${id}/`);
  return data;
}

/** Local recompute only (no B-Stock JWT); refreshes valuation fields on the auction. */
export async function postBuyingAuctionRecomputeValuation(
  auctionId: number
): Promise<BuyingAuctionDetail> {
  const { data } = await api.post<BuyingAuctionDetail>(
    `/buying/auctions/${auctionId}/recompute_valuation/`,
    {}
  );
  return data;
}

export async function fetchBuyingManifestRows(
  auctionId: number,
  params: BuyingManifestRowsParams = {}
): Promise<PaginatedResponse<BuyingManifestRow>> {
  const q: Record<string, string | number> = {};
  if (params.page != null) q.page = params.page;
  if (params.search) q.search = params.search;
  if (params.category) q.category = params.category;
  if (params.hazard) q.hazard = params.hazard;
  if (params.matched) q.matched = params.matched;
  if (params.ordering) q.ordering = params.ordering;
  const { data } = await api.get<PaginatedResponse<BuyingManifestRow>>(
    `/buying/auctions/${auctionId}/manifest_rows/`,
    { params: q }
  );
  return data;
}

export async function postBuyingUploadManifest(
  auctionId: number,
  file: File
): Promise<BuyingUploadManifestResponse> {
  const form = new FormData();
  form.append('file', file);
  const { data } = await api.post<BuyingUploadManifestResponse>(
    `/buying/auctions/${auctionId}/upload_manifest/`,
    form,
    {
      // Default axios Content-Type: application/json breaks multipart; browser must set boundary.
      transformRequest: [
        (body, headers) => {
          if (body instanceof FormData) {
            delete headers['Content-Type'];
          }
          return body;
        },
      ],
    }
  );
  return data;
}

export async function postBuyingMapFastCatBatch(
  auctionId: number
): Promise<BuyingMapFastCatBatchResponse> {
  const { data } = await api.post<BuyingMapFastCatBatchResponse>(
    `/buying/auctions/${auctionId}/map_fast_cat_batch/`,
    {}
  );
  return data;
}

export async function deleteBuyingManifest(auctionId: number): Promise<void> {
  await api.delete(`/buying/auctions/${auctionId}/manifest/`);
}

export async function fetchBuyingSnapshots(
  auctionId: number
): Promise<PaginatedResponse<BuyingAuctionSnapshot>> {
  const { data } = await api.get<PaginatedResponse<BuyingAuctionSnapshot>>(
    `/buying/auctions/${auctionId}/snapshots/`,
    { params: { page: 1 } }
  );
  return data;
}

export async function postBuyingPoll(auctionId: number): Promise<BuyingPollResponse> {
  const { data } = await api.post<BuyingPollResponse>(`/buying/auctions/${auctionId}/poll/`);
  return data;
}

export async function postBuyingWatchlist(
  auctionId: number,
  body?: BuyingWatchlistPostBody
): Promise<BuyingWatchlistEntry> {
  const { data } = await api.post<BuyingWatchlistEntry>(
    `/buying/auctions/${auctionId}/watchlist/`,
    body ?? {}
  );
  return data;
}

export async function deleteBuyingWatchlist(auctionId: number): Promise<void> {
  await api.delete(`/buying/auctions/${auctionId}/watchlist/`);
}

export async function fetchBuyingMarketplaces(): Promise<BuyingMarketplace[]> {
  const { data } = await api.get<PaginatedResponse<BuyingMarketplace> | BuyingMarketplace[]>(
    '/buying/marketplaces/'
  );
  if (Array.isArray(data)) return data;
  return data.results;
}

/**
 * Triggers discovery (search API) + lightweight recompute. Does not require B-Stock JWT on the server
 * when enrich_detail is false. AI estimate is not run (server default); use query params only if you add them here.
 */
export async function postBuyingSweep(marketplaceSlug?: string | null): Promise<BuyingSweepResponse> {
  const params: Record<string, string> = {};
  if (marketplaceSlug) params.marketplace = marketplaceSlug;
  const { data } = await api.post<BuyingSweepResponse>('/buying/sweep/', null, {
    params,
  });
  return data;
}

export async function fetchBuyingCategoryNeed(): Promise<BuyingCategoryNeedResponse> {
  const { data } = await api.get<BuyingCategoryNeedResponse>('/buying/category-need/');
  return data;
}

/** PATCH a manager goal for one category; returns the re-scored need payload (Admin). */
export async function patchBuyingCategoryGoal(
  category: string,
  goal: BuyingCategoryGoal
): Promise<BuyingCategoryNeedResponse> {
  const { data } = await api.patch<BuyingCategoryNeedResponse>('/buying/category-need/goal/', { category, goal });
  return data;
}

export async function postBuyingThumbsUp(
  auctionId: number
): Promise<{ my_thumbs_up: boolean; thumbs_up_count: number }> {
  const { data } = await api.post<{ my_thumbs_up: boolean; thumbs_up_count: number }>(
    `/buying/auctions/${auctionId}/thumbs-up/`
  );
  return data;
}

export async function deleteBuyingThumbsUp(
  auctionId: number
): Promise<{ my_thumbs_up: boolean; thumbs_up_count: number }> {
  const { data } = await api.delete<{ my_thumbs_up: boolean; thumbs_up_count: number }>(
    `/buying/auctions/${auctionId}/thumbs-up/`
  );
  return data;
}

export async function patchBuyingValuationInputs(
  auctionId: number,
  body: BuyingValuationInputsPatch
): Promise<BuyingAuctionDetail> {
  const { data } = await api.patch<BuyingAuctionDetail>(
    `/buying/auctions/${auctionId}/valuation-inputs/`,
    body
  );
  return data;
}

/** Read B-Stock's shipping quote with the owner's handed-over login (superuser). */
export async function postBuyingShippingQuote(auctionId: number): Promise<BuyingAuctionDetail> {
  const { data } = await api.post<BuyingAuctionDetail>(`/buying/auctions/${auctionId}/shipping-quote/`, {});
  return data;
}

/** POST: set archived_at (hide from default lists). DELETE: clear archived_at. */
export async function postBuyingAuctionArchive(auctionId: number): Promise<BuyingAuctionDetail> {
  const { data } = await api.post<BuyingAuctionDetail>(`/buying/auctions/${auctionId}/archive/`, {});
  return data;
}

export async function deleteBuyingAuctionArchive(auctionId: number): Promise<BuyingAuctionDetail> {
  const { data } = await api.delete<BuyingAuctionDetail>(`/buying/auctions/${auctionId}/archive/`);
  return data;
}

export async function fetchBuyingBstockTokenStatus(): Promise<BuyingBstockTokenStatus> {
  const { data } = await api.get<BuyingBstockTokenStatus>('/buying/bstock_token_status/');
  return data;
}

/** Superuser: store the B-Stock login the bookmarklet handed over. */
/** Superuser: this lot's newest Get manifest request (null when never asked). */
export async function fetchManifestRequest(auctionId: number): Promise<ManifestRequestState | null> {
  const { data } = await api.get<{ request: ManifestRequestState | null }>(
    `/buying/auctions/${auctionId}/manifest-request/`,
  );
  return data.request;
}

/** Superuser: Get manifest (also Retry). 400 carries the reason a lot can never be pulled. */
export async function postManifestRequest(auctionId: number): Promise<ManifestRequestState | null> {
  const { data } = await api.post<{ request: ManifestRequestState | null }>(
    `/buying/auctions/${auctionId}/manifest-request/`,
    {},
  );
  return data.request;
}

export async function postBstockLogin(token: string): Promise<BstockLoginStatus> {
  const { data } = await api.post<BstockLoginStatus>('/buying/bstock-login/', { token });
  return data;
}

/** Superuser: latest (or a given) manifest pull job, login status, and shortlist size. */
export async function fetchManifestPull(jobId?: number | null): Promise<ManifestPullState> {
  const { data } = await api.get<ManifestPullState>('/buying/manifest-pulls/', {
    params: jobId ? { job: jobId } : undefined,
  });
  return data;
}

/** Superuser: start a shortlist pull, resume one that died, or get the one already running. */
export async function postManifestPull(): Promise<ManifestPullState> {
  const { data } = await api.post<ManifestPullState>('/buying/manifest-pulls/', {});
  return data;
}

/** Superuser: stop the live pull. */
export async function stopManifestPull(): Promise<ManifestPullState> {
  const { data } = await api.delete<ManifestPullState>('/buying/manifest-pulls/');
  return data;
}

/** Superuser: the B-Stock orders that are not POs yet (1 call on B-Stock with the handed-over login). */
export async function fetchBstockOrders(): Promise<BstockOrdersPreview> {
  const { data } = await api.get<BstockOrdersPreview>('/buying/bstock-orders/');
  return data;
}

/** Superuser: one previewed B-Stock order becomes a PO with its manifest. */
export async function createBstockOrderPo(order: BstockOrder): Promise<BstockOrderCreated> {
  const { data } = await api.post<BstockOrderCreated>('/buying/bstock-orders/', { order });
  return data;
}

/** Superuser: forget the handed-over B-Stock login. */
export async function deleteBstockLogin(): Promise<BstockLoginStatus> {
  const { data } = await api.delete<BstockLoginStatus>('/buying/bstock-login/');
  return data;
}

/** JWT: merge B-Stock auction state and run lightweight valuation. */
export async function postBuyingAuctionRefreshFromBstock(auctionId: number): Promise<BuyingAuctionDetail> {
  const { data } = await api.post<BuyingAuctionDetail>(
    `/buying/auctions/${auctionId}/refresh_from_bstock/`,
    {}
  );
  return data;
}

/** JWT: poll all due watchlist rows (same as ``run_watch_poll``). */
export async function postBuyingWatchlistUpdateNow(): Promise<Record<string, unknown>> {
  const { data } = await api.post<Record<string, unknown>>('/buying/watchlist/update_now/', {});
  return data;
}

/** Estimate Profit (Dash Update #73, ship 1): a pasted lot link and/or a dropped manifest CSV. */
/** The rebuilt auction list: every live lot with its estimate, bid-up-to and room. */
export async function fetchLiveLots(fresh = false): Promise<LiveLots> {
  const { data } = await api.get<LiveLots>('/buying/live-lots/', { params: fresh ? { fresh: 1 } : undefined });
  return data;
}

/** Dash #77: how good the estimate is for one seller (the nightly fit's blind scores). */
export async function fetchEstimateScores(seller: string): Promise<EstimateScores> {
  const { data } = await api.get<EstimateScores>('/buying/estimate-scores/', { params: { seller } });
  return data;
}

export async function postEstimateProfit(req: EstimateRequest): Promise<EstimateResponse> {
  const form = new FormData();
  if (req.link) form.append('link', req.link);
  if (req.file) form.append('file', req.file);
  if (req.seller) form.append('seller', req.seller);
  if (req.price) form.append('price', req.price);
  if (req.freight) form.append('freight', req.freight);
  if (req.close_date) form.append('close_date', req.close_date);
  const { data } = await api.post<EstimateResponse>('/buying/estimate-profit/', form, {
    // Default axios Content-Type: application/json breaks multipart; the browser sets the boundary.
    transformRequest: [
      (body, headers) => {
        if (body instanceof FormData) delete headers['Content-Type'];
        return body;
      },
    ],
  });
  return data;
}

/** Grok intake (Dash #321): B-Stock's orders as Grok Bot sent them, against Dash's POs. */
export async function fetchIntakeOrders(): Promise<IntakeOrders> {
  const { data } = await api.get<IntakeOrders>('/buying/intake/orders/');
  return data;
}

/** Grok intake: every file Grok Bot sent, newest first. */
export async function fetchIntakeUploads(): Promise<IntakeUploadRow[]> {
  const { data } = await api.get<{ uploads: IntakeUploadRow[] }>('/buying/intake/uploads/');
  return data.uploads;
}

/** Grok intake: the live lots of sellers only a signed-in buyer sees, as Grok Bot last read them. */
export async function fetchIntakeLots(): Promise<IntakeLots> {
  const { data } = await api.get<IntakeLots>('/buying/intake/lots/');
  return data;
}

/** Grok intake: B-Stock's bids as Grok Bot read them. */
export async function fetchIntakeBids(): Promise<IntakeBids> {
  const { data } = await api.get<IntakeBids>('/buying/intake/bids/');
  return data;
}

/** Owner: a held lot manifest whose layout Dash did not know is loaded; the loader works the layout out. */
export async function learnIntakeLayout(uploadId: number): Promise<{ status: string; counts: Record<string, number>; detail?: string }> {
  const { data } = await api.post<{ status: string; counts: Record<string, number>; detail?: string }>(
    `/buying/intake/uploads/${uploadId}/learn-layout/`,
  );
  return data;
}

/** Owner: one order Grok sent becomes a PO with its held manifest (no B-Stock call). */
export async function createIntakeOrderPo(orderNumber: string): Promise<IntakePoResult> {
  const { data } = await api.post<IntakePoResult>(`/buying/intake/orders/${encodeURIComponent(orderNumber)}/create-po/`);
  return data;
}

/** Owner: the listed date, status and manifest changes go onto the PO. */
export async function applyIntakeOrder(orderNumber: string): Promise<IntakePoResult> {
  const { data } = await api.post<IntakePoResult>(`/buying/intake/orders/${encodeURIComponent(orderNumber)}/apply/`);
  return data;
}
