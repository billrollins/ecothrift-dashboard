import api from './client';

export type BStockDisputeStatus = 'draft' | 'filed' | 'refunded' | 'partial' | 'denied' | 'unresolved';

export const BSTOCK_DISPUTE_STATUSES: { value: BStockDisputeStatus; label: string }[] = [
  { value: 'draft', label: 'Draft' },
  { value: 'filed', label: 'Filed' },
  { value: 'refunded', label: 'Refunded' },
  { value: 'partial', label: 'Partly refunded' },
  { value: 'denied', label: 'Denied' },
  { value: 'unresolved', label: 'Closed unresolved' },
];

export interface BStockDisputeActivityDTO {
  outside_views: number;
  outside_by_kind: Record<string, number>;
  outside_visitors: number;
  last_outside_at: string | null;
  recent: { kind: string; label: string; detail: string; staff: boolean; at: string }[];
}

export type BStockIssueKey = 'missing' | 'listed' | 'broken' | 'disputed';

/** One disputed line. On a draft, the ones taken off stay in the list, marked. */
export interface BStockDisputeLineDTO {
  manifest_row_id: number;
  issue_key: BStockIssueKey;
  row_number: number;
  title: string;
  condition: string;
  issue: string;
  units: number;
  unit_retail: string | null;
  total_retail: string | null;
  disputed_pct: number | null;
  disputed_value: string | null;
  pallet_id: string;
  lpn: string;
  photos: number;
  removed: boolean;
}

export interface BStockDisputeTotalsDTO {
  manifest_units: number;
  manifest_retail: string | null;
  price_paid: string | null;
  /** The first share never paid back (5). */
  first_pct: number;
  claimed_units: number;
  /** Disputed retail: the sum of the lines' Disputed values. */
  claimed_retail: string | null;
  claimed_pct: number | null;
  dispute_value: string | null;
  /** The sum in plain numbers: "$2,802.00 x (32.6% - 5%) = $773.85". */
  dispute_sum: string;
}

export interface BStockDisputeDTO {
  id: number;
  status: BStockDisputeStatus;
  status_label: string;
  bstock_dispute_id: string;
  note: string;
  url: string;
  suggested_note: string;
  refund_expected: string | null;
  refund_received: string | null;
  filed_at: string | null;
  closed_at: string | null;
  created_at: string;
  frozen: boolean;
  totals: BStockDisputeTotalsDTO;
  line_count: number;
  lines: BStockDisputeLineDTO[];
  activity: BStockDisputeActivityDTO;
}

export interface BStockManifestColumnDTO {
  label: string;
  kind: 'yn' | 'pct' | 'money' | 'num' | 'text';
  width: number;
  filter?: boolean;
}

/** The one table: Disputed, Disputed %, Disputed value, Dispute type, Line, then the seller's columns. */
export interface BStockManifestDTO {
  columns: BStockManifestColumnDTO[];
  rows: (string | number | null)[][];
}

export interface BStockPhotoGroupDTO {
  title: string;
  anchor: string;
  photos: { kind: string; id: number; label: string; caption: string; thumb_url: string | null; url: string | null }[];
}

export interface BStockHappenedDTO {
  row_number: number;
  words: string;
  processing_row_id: number | null;
  /** Units not checked in yet. */
  left: boolean;
  items: { id: number; sku: string }[];
}

export interface BStockDisputeDetailDTO extends BStockDisputeDTO {
  order: { order_number: string; vendor: string; description: string; delivered_date: string | null };
  manifest: BStockManifestDTO;
  photo_groups: BStockPhotoGroupDTO[];
  /** Staff only: what really happened per manifest line, and what the mark window needs. */
  happened: BStockHappenedDTO[];
}

export interface BStockDisputePatch {
  status?: BStockDisputeStatus;
  bstock_dispute_id?: string;
  note?: string;
  refund_received?: string | null;
}

export function getBStockDisputes(orderId: number): Promise<{ data: { disputes: BStockDisputeDTO[] } }> {
  return api.get<{ disputes: BStockDisputeDTO[] }>(`/inventory/orders/${orderId}/bstock-disputes/`);
}

export function startBStockDispute(orderId: number): Promise<{ data: { disputes: BStockDisputeDTO[] } }> {
  return api.post<{ disputes: BStockDisputeDTO[] }>(`/inventory/orders/${orderId}/bstock-disputes/`, {});
}

export function getBStockDispute(orderId: number, disputeId: number): Promise<{ data: BStockDisputeDetailDTO }> {
  return api.get<BStockDisputeDetailDTO>(`/inventory/orders/${orderId}/bstock-disputes/${disputeId}/`);
}

/** Take a line off a draft dispute, or put it back. Nothing in Processing changes. */
export function setBStockDisputeLine(
  orderId: number,
  disputeId: number,
  body: { manifest_row_id: number; issue: BStockIssueKey | 'all'; removed: boolean },
): Promise<{ data: BStockDisputeDTO }> {
  return api.post<BStockDisputeDTO>(`/inventory/orders/${orderId}/bstock-disputes/${disputeId}/lines/`, body);
}

export function updateBStockDispute(
  orderId: number,
  disputeId: number,
  body: BStockDisputePatch,
): Promise<{ data: BStockDisputeDTO }> {
  return api.patch<BStockDisputeDTO>(`/inventory/orders/${orderId}/bstock-disputes/${disputeId}/`, body);
}
