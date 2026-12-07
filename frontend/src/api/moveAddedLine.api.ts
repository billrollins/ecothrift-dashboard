import api from './client';
import type { ProcessingWorkspacePatchDTO } from '../types/inventory.types';

/**
 * Move an Added line, its check-ins and its items to another order (Dash Update #240).
 * Server: `apps/inventory/services/move_added_line.py`, `apps/inventory/api_move_added_line.py`.
 */

export interface MoveOrderChoice {
  id: number;
  order_number: string;
  vendor: string;
}

export interface MoveChoicesResponse {
  /** Why this line stays where it is (its order is closed); empty when it can move. */
  blocked: string;
  orders: MoveOrderChoice[];
}

export interface MoveAddedLineResponse {
  processing_row_id: number;
  /** The line and any sub rows split off it. */
  moved_processing_row_ids: number[];
  from_order: { id: number; order_number: string };
  to_order: { id: number; order_number: string };
  /** The line's number on the other order. */
  row_number: number;
  check_ins: number;
  items: number;
  /** The order it left: its new numbers. */
  workspace_patch: ProcessingWorkspacePatchDTO;
}

const url = (orderId: number, processingRowId: number) =>
  `/inventory/orders/${orderId}/processing-rows/${processingRowId}/move/`;

/** Nothing typed: the orders being processed now. Typed: any other open order by number. */
export function getMoveChoices(orderId: number, processingRowId: number, search: string, signal?: AbortSignal) {
  return api
    .get<MoveChoicesResponse>(url(orderId, processingRowId), { params: search ? { search } : {}, signal })
    .then((r) => r.data);
}

export function moveAddedLine(orderId: number, processingRowId: number, toOrderId: number) {
  return api
    .post<MoveAddedLineResponse>(url(orderId, processingRowId), { to_order_id: toOrderId })
    .then((r) => r.data);
}

// --- Bring here (#252): scan an item on the wrong order, bring its Added line to this one ---------------------------
// Server: `apps/inventory/services/bring_here.py`.

/** One of our SKUs: `ITM` + digits. The scan box asks Bring here first for these, not the order's text search. */
export const OUR_SKU = /^ITM\d+$/i;

export interface BringHereLine {
  processing_row_id: number;
  row_number: number;
  row_kind: 'manifest' | 'added';
  title: string;
  quantity: number;
  checked_in: number;
}

export type BringHereLocate =
  | { found: false; sku: string }
  | {
      found: true;
      sku: string;
      item: { id: number; title: string; price: string | null; status: string };
      order: { id: number | null; order_number: string };
      same_order: boolean;
      line: BringHereLine | null;
      /** Why its line cannot come here; empty when it can. */
      bring_blocked: string;
      /** This order's manifest lines to join: the likely ones, or the ones the search found. */
      lines: BringHereLine[];
    };

export type BringHereResponse = MoveAddedLineResponse & { joined: boolean };

const bringUrl = (orderId: number) => `/inventory/orders/${orderId}/bring-here/`;

export function getBringHere(orderId: number, sku: string, search = '', signal?: AbortSignal) {
  return api
    .get<BringHereLocate>(bringUrl(orderId), { params: search ? { sku, search } : { sku }, signal })
    .then((r) => r.data);
}

/** No line = it comes as an Added line; a manifest line = its check-ins and items join that line. */
export function bringHere(orderId: number, sku: string, joinProcessingRowId: number | null) {
  return api
    .post<BringHereResponse>(bringUrl(orderId), { sku, join_processing_row_id: joinProcessingRowId })
    .then((r) => r.data);
}
