import type { PaginatedResponse } from '../types/index';
import type {
  CountCheck,
  DashboardMetrics,
  DashboardSalesGoal,
  DashboardDepartmentGoal,
  DepartmentDetails,
  DepartmentDetailsKey,
  DepartmentGoalKey,
  ProcessedItemsPage,
  Register,
  Drawer,
  DeliveryAvailability,
  DeliveryChangeEvent,
  DeliveryDayDetail,
  DeliveryDaySummary,
  DeliveryJob,
  DeliveryJobItem,
  DeliveryRun,
  SaleMode,
  CardPreview,
  SuspendedSaleTab,
} from '../types/pos.types';
import api from './client';

export type { Register, Drawer, DeliveryAvailability, DeliveryJob, DeliveryRun };

export interface RevenueGoal {
  id: number;
  [key: string]: unknown;
}

export interface Cart {
  id: number;
  [key: string]: unknown;
}

// Registers CRUD
export function getRegisters(params?: Record<string, unknown>): Promise<{ data: PaginatedResponse<Register> }> {
  return api.get<PaginatedResponse<Register>>('/pos/registers/', { params });
}

export function getRegister(id: number): Promise<{ data: Register }> {
  return api.get<Register>(`/pos/registers/${id}/`);
}

export function createRegister(data: Record<string, unknown>): Promise<{ data: Register }> {
  return api.post<Register>('/pos/registers/', data);
}

export function updateRegister(id: number, data: Record<string, unknown>): Promise<{ data: Register }> {
  return api.patch<Register>(`/pos/registers/${id}/`, data);
}

export function deleteRegister(id: number): Promise<{ data: void }> {
  return api.delete(`/pos/registers/${id}/`);
}

// Revenue goals CRUD
export function getRevenueGoals(params?: Record<string, unknown>): Promise<{ data: PaginatedResponse<RevenueGoal> }> {
  return api.get<PaginatedResponse<RevenueGoal>>('/pos/revenue-goals/', { params });
}

export function getRevenueGoal(id: number): Promise<{ data: RevenueGoal }> {
  return api.get<RevenueGoal>(`/pos/revenue-goals/${id}/`);
}

export function createRevenueGoal(data: Record<string, unknown>): Promise<{ data: RevenueGoal }> {
  return api.post<RevenueGoal>('/pos/revenue-goals/', data);
}

export function updateRevenueGoal(id: number, data: Record<string, unknown>): Promise<{ data: RevenueGoal }> {
  return api.patch<RevenueGoal>(`/pos/revenue-goals/${id}/`, data);
}

export function deleteRevenueGoal(id: number): Promise<{ data: void }> {
  return api.delete(`/pos/revenue-goals/${id}/`);
}

// Drawers
export function getDrawers(params?: Record<string, unknown>): Promise<{ data: PaginatedResponse<Drawer> }> {
  return api.get<PaginatedResponse<Drawer>>('/pos/drawers/', { params });
}

export function openDrawer(data: Record<string, unknown>): Promise<{ data: Drawer }> {
  return api.post<Drawer>('/pos/drawers/', data);
}

/** The test terminal (2026-10-16): today's shared practice drawer on the training register, opened if needed. */
export function openTrainingDrawer(registerId: number): Promise<{ data: Drawer }> {
  return api.post<Drawer>('/pos/drawers/open-training/', { register: registerId });
}

export function drawerHandoff(id: number, data: Record<string, unknown>): Promise<{ data: Drawer }> {
  return api.post<Drawer>(`/pos/drawers/${id}/handoff/`, data);
}

export function drawerTakeover(id: number, data?: Record<string, unknown>): Promise<{ data: Drawer }> {
  return api.post<Drawer>(`/pos/drawers/${id}/takeover/`, data ?? {});
}

export function closeDrawer(id: number, data: Record<string, unknown>): Promise<{ data: Drawer }> {
  return api.post<Drawer>(`/pos/drawers/${id}/close/`, data);
}

export function reopenDrawer(id: number, data?: Record<string, unknown>): Promise<{ data: Drawer }> {
  return api.post<Drawer>(`/pos/drawers/${id}/reopen/`, data ?? {});
}

export function cashDrop(drawerId: number, data: Record<string, unknown>): Promise<{ data: unknown }> {
  return api.post(`/pos/drawers/${drawerId}/drop/`, data);
}

/** Paid in / paid out (2026-10-21): `{ amount, total, reason }`; the reason is required. */
export function moveDrawerCash(
  drawerId: number,
  kind: 'paid-in' | 'paid-out',
  data: Record<string, unknown>,
): Promise<{ data: unknown }> {
  return api.post(`/pos/drawers/${drawerId}/${kind}/`, data);
}

// Supplemental
export function getSupplemental(): Promise<{ data: unknown }> {
  return api.get('/pos/supplemental/');
}

export function auditSupplemental(data: Record<string, unknown>): Promise<{ data: unknown }> {
  return api.post('/pos/supplemental/audit/', data);
}

export function getSupplementalTransactions(): Promise<{ data: unknown[] }> {
  return api.get('/pos/supplemental/transactions/');
}

/** Create `SupplementalDrawer` for a work location when missing (Manager+). */
export function bootstrapSupplemental(data?: { location?: number }): Promise<{ data: unknown }> {
  return api.post('/pos/supplemental/bootstrap/', data ?? {});
}

// Bank transactions
export function getBankTransactions(params?: Record<string, unknown>): Promise<{ data: PaginatedResponse<unknown> }> {
  return api.get<PaginatedResponse<unknown>>('/pos/bank-transactions/', { params });
}

export function completeBankTransaction(id: number): Promise<{ data: unknown }> {
  return api.patch(`/pos/bank-transactions/${id}/complete/`);
}

// Carts
export function createCart(data: Record<string, unknown>): Promise<{ data: Cart }> {
  return api.post<Cart>('/pos/carts/', data);
}

export function getCart(id: number): Promise<{ data: Cart }> {
  return api.get<Cart>(`/pos/carts/${id}/`);
}

export function updateCart(id: number, data: Record<string, unknown>): Promise<{ data: Cart }> {
  return api.patch<Cart>(`/pos/carts/${id}/`, data);
}

export function addItemToCart(cartId: number, sku: string): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/add-item/`, { sku });
}

export function addManualLineToCart(
  cartId: number,
  // category 'drinks': never taxed (Bill, 2026-11-03). taxable false: the Pink tag window's "Taxable" switch off.
  // special_item: a one-tap special item; the server uses its own name, price and tax (owner 2026-11-27).
  body: {
    description: string;
    unit_price?: number | string;
    quantity?: number;
    category?: 'drinks';
    taxable?: boolean;
    special_item?: number;
  },
): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/add-manual-line/`, body);
}

/** A one-tap pink tag (e.g. $1.99 Flannels): sold by the piece, never tagged. */
export interface SpecialItem {
  id: number;
  name: string;
  price: string;
  taxable: boolean;
}

export function getSpecialItems(): Promise<{ data: SpecialItem[] }> {
  return api.get<SpecialItem[]>('/pos/special-items/');
}

export function addAssemblyToCart(
  cartId: number,
  body?: { quantity?: number },
): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/add-assembly/`, body ?? {});
}

export function setCartLineSale(
  cartId: number,
  lineId: number,
  sale: 'summer' | 'labor_day' | 'none',
): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/lines/${lineId}/sale/`, { sale });
}

export function syncCartSale(cartId: number): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/sync-sale/`, {});
}

export function getSaleMode(): Promise<{ data: SaleMode }> {
  return api.get<SaleMode>('/pos/sale-mode/');
}

export function setLaborDayOverride(
  override: boolean | null,
): Promise<{ data: SaleMode }> {
  return api.post<SaleMode>('/pos/sale-mode/', { override });
}

export interface GoogleReviewUsername {
  username: string;
  username_key: string;
  stars: number | null;
}

export function listGoogleReviewUsernames(params?: { q?: string }): Promise<{
  data: { results: GoogleReviewUsername[] };
}> {
  return api.get<{ results: GoogleReviewUsername[] }>('/pos/carts/google-review-usernames/', {
    params,
  });
}

export function addDiscountToCart(
  cartId: number,
  body: {
    mode?: 'amount' | 'percent';
    amount?: number | string;
    percent?: number | string;
    reason?: string;
    target_line_id?: number | null;
    /** Several items (Dash Updates #30): a percent off each, one discount line per item. */
    target_line_ids?: number[];
    google_review_username?: string;
    google_review_stars?: number;
    /** Over the discount cap: a manager's register PIN (the discount's reason is the why). */
    manager_pin?: string;
  },
): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/add-discount/`, body);
}

export function addDeliveryToCart(
  cartId: number,
  body: {
    tier: '5mi' | '10mi';
    customer_name: string;
    phone: string;
    address: string;
    items_delivered: string;
    availability_id?: number | null;
    schedule_later?: boolean;
    notes?: string;
    is_apt?: boolean;
    unit?: string;
    item_count?: number;
    cart_line_ids?: number[];
    replace_line_id?: number;
    distance_miles?: string | number;
    distance_mode?: string;
    lat?: number;
    lon?: number;
    display_name?: string;
  },
): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/add-delivery/`, body);
}

export interface DeliveryAddressSuggestion {
  display_name: string;
  address_line: string;
  city: string;
  state: string;
  postcode: string;
  lat: number;
  lon: number;
  store_label: string;
  distance_miles: string;
  distance_mode?: 'driving' | 'straight_line';
  tier: '5mi' | '10mi' | null;
  fee: string | null;
  too_far: boolean;
}

export function suggestDeliveryAddresses(
  q: string,
): Promise<{ data: { results: DeliveryAddressSuggestion[]; detail?: string } }> {
  return api.get('/pos/delivery/address-suggest/', { params: { q } });
}

export function getDeliveryAvailabilities(
  params?: Record<string, unknown>,
): Promise<{ data: DeliveryAvailability[] }> {
  return api.get<DeliveryAvailability[]>('/pos/delivery-availabilities/', { params });
}

export function getDeliveryDays(
  params?: Record<string, unknown>,
): Promise<{ data: PaginatedResponse<DeliveryDaySummary> }> {
  return api.get<PaginatedResponse<DeliveryDaySummary>>('/pos/delivery-days/', { params });
}

export function getDeliveryDay(id: number): Promise<{ data: DeliveryDayDetail }> {
  return api.get<DeliveryDayDetail>(`/pos/delivery-days/${id}/`);
}

export function createDeliveryDay(
  data: Record<string, unknown>,
): Promise<{ data: DeliveryDayDetail }> {
  return api.post<DeliveryDayDetail>('/pos/delivery-days/', data);
}

export function updateDeliveryDay(
  id: number,
  data: Record<string, unknown>,
): Promise<{ data: DeliveryDayDetail }> {
  return api.patch<DeliveryDayDetail>(`/pos/delivery-days/${id}/`, data);
}

export function archiveDeliveryDay(id: number, reason = ''): Promise<void> {
  return api.delete(`/pos/delivery-days/${id}/`, { data: { reason } });
}

export function searchDeliveries(
  params?: Record<string, unknown>,
): Promise<{ data: PaginatedResponse<DeliveryJob> }> {
  return api.get<PaginatedResponse<DeliveryJob>>('/pos/deliveries/', { params });
}

export function getDelivery(id: number): Promise<{ data: DeliveryJob }> {
  return api.get<DeliveryJob>(`/pos/deliveries/${id}/`);
}

/** Server-rendered static route map PNG (the Maps key stays on the server). */
export function getDeliveryDayRouteMap(dayId: number): Promise<{ data: Blob }> {
  return api.get<Blob>(`/pos/delivery-days/${dayId}/route-map/`, {
    responseType: 'blob',
  });
}

export function getDeliveryDayHistory(
  dayId: number,
): Promise<{ data: { results: DeliveryChangeEvent[] } }> {
  return api.get<{ results: DeliveryChangeEvent[] }>(`/pos/delivery-days/${dayId}/history/`);
}

export function getDeliveryHistory(
  jobId: number,
): Promise<{ data: { results: DeliveryChangeEvent[] } }> {
  return api.get<{ results: DeliveryChangeEvent[] }>(`/pos/deliveries/${jobId}/history/`);
}

export function createDelivery(data: Record<string, unknown>): Promise<{ data: DeliveryJob }> {
  return api.post<DeliveryJob>('/pos/deliveries/', data);
}

export function updateDelivery(
  id: number,
  data: Record<string, unknown>,
): Promise<{ data: DeliveryJob }> {
  return api.patch<DeliveryJob>(`/pos/deliveries/${id}/`, data);
}

export function archiveDelivery(id: number, reason = ''): Promise<void> {
  return api.delete(`/pos/deliveries/${id}/`, { data: { reason } });
}

export function restoreDelivery(
  id: number,
  reason = '',
): Promise<{ data: DeliveryJob }> {
  return api.post<DeliveryJob>(`/pos/deliveries/${id}/restore/`, { reason });
}

export function assignDeliveryDay(
  id: number,
  dayId: number,
  reason = '',
): Promise<{ data: DeliveryJob }> {
  return api.post<DeliveryJob>(`/pos/deliveries/${id}/assign-day/`, { day: dayId, reason });
}

export function getDeliveryDayRun(dayId: number): Promise<{ data: DeliveryRun }> {
  return api.get<DeliveryRun>(`/pos/delivery-days/${dayId}/run/`);
}

export function startDeliveryDayRun(dayId: number): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-days/${dayId}/start-run/`, {});
}

export function recordDeliveryStopContactAttempt(
  stopId: number,
  data: { channel: string; action: string; note?: string },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/contact-attempt/`, data);
}

export function setDeliveryStopDisposition(
  stopId: number,
  data: { disposition: string; note?: string },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/disposition/`, data);
}

export function excludeDeliveryStopUnconfirmed(
  stopId: number,
  data: { reason?: string; clear?: boolean },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/exclude-unconfirmed/`, data);
}

export type ScanMismatchFound = {
  source: 'run_item' | 'inventory' | 'unknown' | string;
  sku: string;
  description: string;
  stop_item_id?: number | null;
  stop_id?: number | null;
  customer_name?: string;
  inventory_item_id?: number | null;
};

export type ScanMismatchPayload = {
  detail: string;
  code: 'SCAN_MISMATCH';
  scanned_code: string;
  expected_sku: string;
  expected_description: string;
  found: ScanMismatchFound;
};

export function scanDeliveryStopItem(
  itemId: number,
  data: {
    scanned_code?: string;
    sku?: string;
    client_scan_id?: string;
    /** Driver confirms the scanned code is the correct ID for this line. */
    allow_mismatch?: boolean;
  },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stop-items/${itemId}/scan/`, data);
}

export function skipDeliveryStopItemVerification(
  itemId: number,
  data: { reason: string },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stop-items/${itemId}/skip/`, data);
}

export function setDeliveryStopItemLoaded(
  itemId: number,
  loaded = true,
  reason = '',
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stop-items/${itemId}/load/`, {
    loaded,
    ...(reason ? { reason } : {}),
  });
}

export function setDeliveryStopItemPhotoException(
  itemId: number,
  data: { reason: string },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stop-items/${itemId}/photo-exception/`, data);
}

export function closeDeliveryRunTruck(runId: number): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${runId}/close-truck/`, {});
}

export function reopenDeliveryRunTruck(
  runId: number,
  data?: { reason?: string },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${runId}/reopen-truck/`, data ?? {});
}

export function setDeliveryRunDepartureOverride(
  runId: number,
  data: { reason: string },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${runId}/departure-override/`, data);
}

export function addDeliveryItem(
  id: number,
  data: { description: string; quantity?: number; sku?: string; reason?: string },
): Promise<{ data: DeliveryJobItem }> {
  return api.post<DeliveryJobItem>(`/pos/deliveries/${id}/items/`, data);
}

export function removeDeliveryItem(
  id: number,
  itemId: number,
  reason = '',
): Promise<{ data: DeliveryJobItem }> {
  return api.post<DeliveryJobItem>(`/pos/deliveries/${id}/items/${itemId}/remove/`, { reason });
}

export function setDeliveryRunPhase(id: number, phase: string): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${id}/phase/`, { phase });
}

export function beginDeliveryRoute(id: number): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${id}/begin-route/`);
}

export function optimizeDeliveryRun(
  id: number,
  optimize = true,
  baseRevision?: number,
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${id}/optimize/`, {
    optimize,
    ...(baseRevision != null ? { base_revision: baseRevision } : {}),
  });
}

export function reorderDeliveryRun(
  id: number,
  stop_ids: number[],
  baseRevision?: number,
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${id}/reorder/`, {
    stop_ids,
    ...(baseRevision != null ? { base_revision: baseRevision } : {}),
  });
}

export interface DeliveryRouteInsertPreview {
  stop_id: number;
  proposed_position: number;
  neighbors: {
    before: { id: number; name: string } | null;
    after: { id: number; name: string } | null;
  };
  added_drive_seconds: number | null;
  added_service_seconds: number;
  provisional_eta: string | null;
  provider_status: string;
  route_revision: number;
  stop: {
    id: number;
    job_id: number;
    customer_name: string;
    phone: string;
    address: string;
    contact_disposition: string;
    excluded_unconfirmed: boolean;
    state: string;
    position: number;
  };
  etas_available?: boolean;
  total_drive_seconds?: number | null;
  baseline_drive_seconds?: number | null;
}

export function previewDeliveryRouteInsert(
  id: number,
  stopId: number,
  baseRevision?: number,
): Promise<{ data: DeliveryRouteInsertPreview }> {
  return api.post<DeliveryRouteInsertPreview>(`/pos/delivery-runs/${id}/preview-insert/`, {
    stop_id: stopId,
    ...(baseRevision != null ? { base_revision: baseRevision } : {}),
  });
}

export function commitDeliveryRouteInsert(
  id: number,
  stopId: number,
  options?: { baseRevision?: number; position?: number },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${id}/commit-insert/`, {
    stop_id: stopId,
    ...(options?.baseRevision != null ? { base_revision: options.baseRevision } : {}),
    ...(options?.position != null ? { position: options.position } : {}),
  });
}

export function finishDeliveryRun(
  id: number,
  data?: { force?: boolean; reason?: string },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${id}/finish/`, data || {});
}

export function uploadDeliveryAttachment(
  runId: number,
  form: FormData,
  onProgress?: (fraction: number) => void,
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${runId}/attachments/`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: onProgress
      ? (event) => {
          // `total` is absent on some mobile browsers; leave the bar indeterminate then.
          if (!event.total) return;
          onProgress(Math.min(1, event.loaded / event.total));
        }
      : undefined,
  });
}

export function markDeliveryStopLoaded(
  stopId: number,
  loaded = true,
  reason = '',
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/load/`, {
    loaded,
    ...(reason ? { reason } : {}),
  });
}

export function holdDeliveryStop(stopId: number, reason?: string): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/hold/`, { reason: reason || '' });
}

export function releaseDeliveryStop(stopId: number): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/release/`);
}

export function completeDeliveryStop(
  stopId: number,
  data?: { override?: boolean; override_reason?: string },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/complete/`, data || {});
}

export function markDeliveryStopContactPresent(
  stopId: number,
  present = true,
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/contact-present/`, { present });
}

export function markDeliveryStopDelivered(
  stopId: number,
  delivered = true,
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/delivered/`, { delivered });
}

export function markDeliveryRunReturnedToStore(id: number): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-runs/${id}/return-store/`);
}

export function reconcileDeliveryStopReturn(
  stopId: number,
  data: {
    unloaded?: boolean;
    items_stored?: boolean;
    issue_code?: string;
    issue_notes?: string;
    reconcile?: boolean;
  },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/return-reconcile/`, data);
}

export function reportDeliveryStopIssue(
  stopId: number,
  data: { issue_code: string; note: string; hold?: boolean },
): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/report-issue/`, data);
}

export function rescheduleDeliveryJob(
  jobId: number,
  data: { availability_id: number; notes?: string },
): Promise<{ data: { job: DeliveryJob; run?: DeliveryRun } }> {
  return api.post(`/pos/delivery-jobs/${jobId}/reschedule/`, data);
}

export function updateDeliveryStopNotes(stopId: number, notes: string): Promise<{ data: DeliveryRun }> {
  return api.post<DeliveryRun>(`/pos/delivery-stops/${stopId}/notes/`, { notes });
}

export function appendDeliveryJobAddress(
  jobId: number,
  data: { address: string; is_apt?: boolean; unit?: string; reason?: string },
): Promise<{ data: DeliveryRun | { ok: boolean; job_id: number } }> {
  return api.post(`/pos/delivery-jobs/${jobId}/append-address/`, data);
}

export function updateDeliveryJob(
  id: number,
  data: {
    status?: string;
    notes?: string;
    availability?: number;
    availability_id?: number;
    customer_name?: string;
    phone?: string;
  },
): Promise<{ data: DeliveryJob }> {
  return api.patch<DeliveryJob>(`/pos/delivery-jobs/${id}/`, data);
}

export function addResaleCopyToCart(
  cartId: number,
  body: { source_item_id: number } | { sku: string },
): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/add-resale-copy/`, body);
}

export function updateCartLine(
  cartId: number,
  lineId: number,
  data: Record<string, unknown>,
): Promise<{ data: Cart }> {
  return api.patch<Cart>(`/pos/carts/${cartId}/lines/${lineId}/`, data);
}

export function removeCartLine(cartId: number, lineId: number): Promise<{ data: unknown }> {
  return api.delete(`/pos/carts/${cartId}/lines/${lineId}/`);
}

/** 18+ (#327): the cashier looked at the customer's ID. One tap, once per sale; the sale comes back. */
export function confirmIdChecked(cartId: number): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/id-checked/`, {});
}

export function completeCart(cartId: number, data: Record<string, unknown>): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/complete/`, data);
}

export function getCartCardPreview(
  cartId: number,
  params?: { card_amount?: string | number; payment_method?: string },
): Promise<{ data: CardPreview }> {
  return api.get<CardPreview>(`/pos/carts/${cartId}/card-preview/`, { params });
}

/** The register's Open drawer button (2026-10-21): logged on the server first (who, when, why), then the register
 * kicks the drawer. `cart` when it is for a sale whose receipt did not print. */
export function logOpenDrawer(drawerId: number, body: { cart?: number; reason?: string } = {}): Promise<{ data: { id: number } }> {
  return api.post(`/pos/drawers/${drawerId}/open-drawer/`, body);
}

/** Cover (2026-10-22): the person stepping in types their own register PIN and takes the drawer on (`accept`, Cash
 * Drops #70); answers the drawer with its `cover`. */
export function coverDrawer(drawerId: number, pin: string): Promise<{ data: Drawer }> {
  return api.post<Drawer>(`/pos/drawers/${drawerId}/cover/`, { pin, accept: true });
}

/** What happened while someone covered (Cash Drops #70): shown to the cashier on Back, before they accept the drawer. */
export interface CoverReport {
  cover: number;
  covered_by: string;
  started_at: string;
  ended_at: string;
  sales: { at: string; receipt: string; total: string; cash: string; change: string }[];
  drops: { at: string; total: string; reason: string }[];
  movements: { at: string; kind: 'paid_in' | 'paid_out'; total: string; reason: string }[];
  /** Net by bill and coin: what to count. */
  changed: Record<string, number>;
}

/** The cashier accepts the drawer back after a cover (logged once). */
export function acceptCover(drawerId: number, cover: number): Promise<{ data: { accepted_at: string; by: string } }> {
  return api.post(`/pos/drawers/${drawerId}/cover-accept/`, { cover });
}

/** Back: the drawer's own cashier types their PIN and the cover ends. */
export function endDrawerCover(drawerId: number, pin: string): Promise<{ data: Drawer }> {
  return api.post<Drawer>(`/pos/drawers/${drawerId}/cover-back/`, { pin });
}

/** The spot check after a cover (Retail 4 step 4): the server picks which bills and coins from the cover. */
export function spotCheck(drawerId: number, cover: number, count: Record<string, number>): Promise<{ data: { count_check: CountCheck } }> {
  return api.post(`/pos/drawers/${drawerId}/spot-check/`, { cover, count });
}

/** A tax-exempt sale to a non-profit (2026-10-21): `org` and `number`, or a `photo` of the certificate; `off` undoes it. */
export function setTaxExempt(
  cartId: number,
  input: { org: string; number: string; photo: File | null } | { off: true },
): Promise<{ data: Cart }> {
  if ('off' in input) return api.post<Cart>(`/pos/carts/${cartId}/tax-exempt/`, { off: true });
  if (input.photo) {
    const form = new FormData();
    form.append('org', input.org);
    form.append('number', input.number);
    form.append('photo', input.photo);
    return api.post<Cart>(`/pos/carts/${cartId}/tax-exempt/`, form);
  }
  return api.post<Cart>(`/pos/carts/${cartId}/tax-exempt/`, { org: input.org, number: input.number });
}

/** A reprint is logged (who, when) and numbered: the answer says which copy this is. */
export function logReprint(cartId: number): Promise<{ data: { copy_number: number } }> {
  return api.post(`/pos/carts/${cartId}/reprint/`, {});
}

/** The register tells Dash a receipt did not print, with the print server's reason. */
export function logPrintFailed(cartId: number, error: string): Promise<unknown> {
  return api.post(`/pos/carts/${cartId}/print-failed/`, { error: error.slice(0, 300) });
}

/** A void needs a manager's register PIN and a reason (2026-10-21); without them the server asks for them. */
export function voidCart(
  cartId: number,
  body: { manager_pin?: string; override_reason?: string } = {},
): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/void/`, body);
}

/** The sales set aside on a drawer (the bookmark tabs). `cashier` narrows it for the shared test terminal. */
export function getSuspendedCarts(drawer: number, cashier?: number): Promise<{ data: { results: SuspendedSaleTab[] } }> {
  return api.get<{ results: SuspendedSaleTab[] }>('/pos/carts/suspended/', {
    params: { drawer, ...(cashier != null ? { cashier } : {}) },
  });
}

/** Set the open sale aside; its items stay held. */
export function suspendCart(cartId: number): Promise<{ data: SuspendedSaleTab }> {
  return api.post<SuspendedSaleTab>(`/pos/carts/${cartId}/suspend/`);
}

/** Bring a set-aside sale back. `current` (the sale on screen) is set aside in its place. Answers the fresh cart. */
export function resumeCart(cartId: number, current?: number | null): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/resume/`, current ? { current } : {});
}

/** Delete a set-aside sale (any cashier). It is voided; its items were never sold. */
export function deleteSuspendedCart(cartId: number): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/delete-suspended/`);
}

export function setCartCardType(
  cartId: number,
  card_type: 'credit' | 'debit',
): Promise<{ data: Cart }> {
  return api.post<Cart>(`/pos/carts/${cartId}/card-type/`, { card_type });
}

export function getCarts(params?: Record<string, unknown>): Promise<{ data: PaginatedResponse<Cart> }> {
  return api.get<PaginatedResponse<Cart>>('/pos/carts/', { params });
}

/** How sales are counted (owner 10-20): see `.ai/extended/pos-system.md`, "Sales numbers". Money strings. */
export interface SalesNumbers {
  item_sales: string;
  /** Negative: Thrift+ 3-day returns, counted on the return day. */
  returns: string;
  net_item_sales: string;
  thriftplus_revenue: string;
  thriftplus_revenue_instant: string;
  /** Negative: the return share of an instant sale's Thrift+ revenue, on the return day. */
  thriftplus_revenue_returned: string;
  thriftplus_revenue_expired: string;
  /** Tax on sales less tax refunded on returns. */
  tax: string;
  tax_collected: string;
  tax_refunded: string;
  fees_customers_paid: string;
  fees_card_surcharge: string;
  fees_delivery: string;
  fees_we_pay: string;
  fees_we_pay_percent: string;
  debit_charged: string;
  card_type_not_set: string;
  paid_with: {
    cash: string;
    card: string;
    card_debit: string;
    card_credit: string;
    card_type_not_set: string;
    payroll: string;
    thriftplus_credit: string;
    earlier_thriftbucks: string;
  };
  thriftbucks_owed_new: string;
  subtotal?: string;
  thriftbucks_earned?: string;
  instant_off?: string;
  cash_and_card?: string;
  sales_count: number;
  reconciles: { money_in: string; accounted_for: string; difference: string };
}

export interface CartSummary {
  count: number;
  total: string;
  average: string;
  voided_count: number;
  thrift_count: number;
  by_method: Record<string, string>;
  sales_numbers: SalesNumbers;
}

/** Totals for the Transactions page: same filters as getCarts, money from completed sales only. */
export function getCartSummary(params?: Record<string, unknown>) {
  return api.get<CartSummary>('/pos/carts/summary/', { params });
}

// Dashboard
export function getDashboardMetrics(params?: {
  weeks?: number;
}): Promise<{ data: DashboardMetrics }> {
  return api.get<DashboardMetrics>('/pos/dashboard/metrics/', { params });
}

export function upsertDashboardSalesGoal(data: {
  amount: string;
  description: string;
}): Promise<{ data: DashboardSalesGoal }> {
  return api.post<DashboardSalesGoal>('/pos/dashboard/sales-goal/', data);
}

export function upsertDashboardDepartmentGoal(data: {
  department: DepartmentGoalKey;
  value: string;
  description: string;
  schedule?: {
    weekdays: number[];
  };
}): Promise<{ data: DashboardDepartmentGoal }> {
  return api.post<DashboardDepartmentGoal>('/pos/dashboard/department-goals/', data);
}

export function getDashboardAlerts(): Promise<{ data: unknown[] }> {
  return api.get('/pos/dashboard/alerts/');
}

/** What is behind a department card's number for a period (dates YYYY-MM-DD). */
export function getDashboardDepartmentDetails(params: {
  department: DepartmentDetailsKey;
  start: string;
  end: string;
}): Promise<{ data: DepartmentDetails }> {
  return api.get<DepartmentDetails>('/pos/dashboard/department-details/', { params });
}

/** The items one person put on the floor in a period; `user` is an id or 'none' (nobody recorded). */
export function getDashboardProcessedItems(params: {
  user: string;
  start: string;
  end: string;
  page?: number;
}): Promise<{ data: ProcessedItemsPage }> {
  return api.get<ProcessedItemsPage>('/pos/dashboard/processed-items/', { params });
}

// ── Staff purchases (owner, 2026-10-07): payroll deduction ─────────

export interface StaffPurchaseSettings {
  payroll_deduction: boolean;
  /** Everything bought by payroll deduction in one pay period stays at or under this % of the last paycheck. */
  payroll_max_percent: number;
}

export interface PayrollEligibility {
  eligible: boolean;
  reason: string;
  percent: number;
  employee: { id: number; name: string } | null;
  last_paycheck: { start: string | null; end: string | null; hours: string; gross: string };
  deduct_from: { start: string; end: string };
  limit: string;
  used: string;
  available: string;
}

export interface PayrollDeductionList {
  start: string;
  end: string;
  previous_start: string;
  next_start: string;
  total: string;
  people: {
    employee: { id: number; name: string };
    total: string;
    sales: { cart: number; receipt: string; at: string; amount: string; cashier: string }[];
    entered: { amount: string; at: string; by: string; matches: boolean } | null;
  }[];
}

export function getStaffPurchaseSettings() {
  return api.get<StaffPurchaseSettings>('/pos/staff-purchases/settings/');
}
export function saveStaffPurchaseSettings(data: Partial<StaffPurchaseSettings>) {
  return api.put<StaffPurchaseSettings>('/pos/staff-purchases/settings/', data);
}
export function getPayrollPeople() {
  return api.get<{ id: number; name: string }[]>('/pos/staff-purchases/people/');
}
export function getPayrollEligibility(employee: number, amount?: number) {
  return api.get<PayrollEligibility>('/pos/staff-purchases/eligibility/', { params: { employee, amount } });
}
export function getPayrollDeductions(day?: string) {
  return api.get<PayrollDeductionList>('/pos/staff-purchases/deductions/', { params: day ? { day } : {} });
}
export function markPayrollEntered(employee: number, periodStart: string) {
  return api.post<PayrollDeductionList>('/pos/staff-purchases/deductions/mark/', { employee, period_start: periodStart });
}

