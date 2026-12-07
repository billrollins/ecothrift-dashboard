// Preprocessing page (Dash #242/#247): the order picker, Raw, Standard and Final. Backend: apps/prep_steps/services/truck.py.
import api from './client';

export type PrepStatus = 'no_manifest' | 'ready' | 'preprocessed' | 'received' | 'processing' | 'closed';

export interface TruckOrder {
  id: number;
  order_number: string;
  vendor: string;
  description: string;
  lines: number;
  retail: number;
  cost: number;
  created_at: string | null;
  status: PrepStatus;
  status_label: string;
  old_way: boolean;
  bought: string | null;
  preprocessed: string | null;
  received: string | null;
}

export interface RawManifest {
  order_id: number;
  filename: string;
  uploaded_at: string | null;
  headers: string[];
  rows: { row: number; values: string[] }[];
  has_file: boolean;
}

export interface StandardManifest {
  order_id: number;
  headers: string[];
  keys: string[];
  sources: string[];
  fields: string[];
  seller_headers: string[];
  rows: { row: number; values: string[]; marks: Record<string, { rule: string; why: string; was: string }> }[];
  has_file: boolean;
}

export type FinalMark = { rule: string; why: string; was: string; by?: 'person' | 'ai' | 'rule' | '' };
export interface FinalRow { row: number; line: number; values: string[]; marks: Record<string, FinalMark> }

export interface FinalManifest {
  order_id: number;
  headers: string[];
  keys: string[];
  editable: string[];
  started: boolean;
  rows: FinalRow[];
  run_id?: number;
  step?: string;
  sent?: boolean;
  sent_at?: string | null;
  categories?: Record<string, string[]>;
  totals?: { retail: number; price: number; priced: number; lines: number };
}

const base = '/prep-steps';

export const prepTruckApi = {
  orders: (include?: number | null) =>
    api.get<{ orders: TruckOrder[]; recent: number }>(`${base}/truck-orders/`, { params: include ? { include } : {} }).then((r) => r.data),
  raw: (orderId: number) => api.get<RawManifest>(`${base}/orders/${orderId}/raw/`).then((r) => r.data),
  final: (orderId: number, map: Record<string, string> = {}) =>
    api.get<FinalManifest>(`${base}/orders/${orderId}/final/`, { params: Object.keys(map).length ? { map: JSON.stringify(map) } : {} }).then((r) => r.data),
  startFinal: (orderId: number, map: Record<string, string> = {}) =>
    api.post<FinalManifest>(`${base}/orders/${orderId}/final/start/`, { map }).then((r) => r.data),
  editFinal: (orderId: number, row: number, key: string, value: string, map: Record<string, string> = {}) =>
    api.post<{ row: FinalRow; action_id: number }>(`${base}/orders/${orderId}/final/edit/`, { row, key, value, map }).then((r) => r.data),
  undo: (actionId: number) => api.post(`${base}/actions/${actionId}/undo/`, {}).then((r) => r.data),
  standard: (orderId: number, map: Record<string, string> = {}) =>
    api.get<StandardManifest>(`${base}/orders/${orderId}/standard/`, { params: Object.keys(map).length ? { map: JSON.stringify(map) } : {} }).then((r) => r.data),
};
