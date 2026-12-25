import type {
  BuyingNags,
  ReportCardsResponse,
  BuyingAuctionDetail,
  BuyingUploadManifestResponse,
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
  EstimateRequest,
  EstimateResponse,
  EstimateScores,
  LiveLots,
  LotDetail,
  LotMarks,
  LotNow,
  ManifestDropResult,
  DailyBuying,
} from '../types/buying.types';
import api from './client';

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

/** The Auctions page: every live lot with its max, best first. */
export async function fetchLiveLots(): Promise<LiveLots> {
  const { data } = await api.get<LiveLots>('/buying/live-lots/');
  return data;
}

/** The lot with this B-Stock listing id, on the page or not; null when Dash never saw it. */
export async function fetchLotOfListing(listing: string): Promise<number | null> {
  const { data } = await api.get<{ id: number | null }>('/buying/live-lots/', { params: { listing } });
  return data.id;
}

export async function fetchLotDetail(id: number): Promise<LotDetail> {
  const { data } = await api.get<LotDetail>(`/buying/live-lots/${id}/`);
  return data;
}

/** Has Dash read the lot's price on B-Stock now (at most once a minute), and returns what moved. */
export async function fetchLotNow(id: number): Promise<LotNow> {
  const { data } = await api.post<LotNow>(`/buying/live-lots/${id}/`);
  return data;
}

export async function patchLotMarks(id: number, marks: LotMarks): Promise<void> {
  await api.patch(`/buying/auctions/${id}/buyer/`, marks);
}

/** One manifest CSV; Dash finds its lot by the file's name and totals unless `auction` says which. */
export async function dropManifest(file: File, auction?: number): Promise<ManifestDropResult> {
  const body = new FormData();
  body.append('file', file);
  if (auction) body.append('auction', String(auction));
  const { data } = await api.post<ManifestDropResult>('/buying/manifest-drop/', body, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

/** Owner: reads B-Stock's own freight quote with his login. It has one once he opened the lot there. */
export async function postFreightQuote(id: number): Promise<void> {
  await api.post(`/buying/auctions/${id}/shipping-quote/`);
}

/** Takes the lot's manifest lines off again. */
export async function deleteLotManifest(id: number): Promise<void> {
  await api.delete(`/buying/auctions/${id}/manifest/`);
}

export async function fetchDailyBuying(): Promise<DailyBuying> {
  const { data } = await api.get<DailyBuying>('/buying/daily/');
  return data;
}

/** Run the buying round now (owner). */
export async function startDailyBuying(): Promise<DailyBuying> {
  const { data } = await api.post<DailyBuying>('/buying/daily/');
  return data;
}

/** Dash #77: how good the estimate is for one seller (the nightly fit's blind scores). */
export async function fetchEstimateScores(seller: string): Promise<EstimateScores> {
  const { data } = await api.get<EstimateScores>('/buying/estimate-scores/', { params: { seller } });
  return data;
}

/** Estimate Profit (Dash Update #73, ship 1): a pasted lot link and/or a dropped manifest CSV. */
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
