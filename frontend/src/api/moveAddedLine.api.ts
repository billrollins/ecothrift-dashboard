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
