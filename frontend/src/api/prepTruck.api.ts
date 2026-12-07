// Prep page (Dash #242/#247): the order picker and the Raw view. Backend: apps/prep_steps/services/truck.py.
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

const base = '/prep-steps';

export const prepTruckApi = {
  orders: (include?: number | null) =>
    api.get<{ orders: TruckOrder[]; recent: number }>(`${base}/truck-orders/`, { params: include ? { include } : {} }).then((r) => r.data),
  raw: (orderId: number) => api.get<RawManifest>(`${base}/orders/${orderId}/raw/`).then((r) => r.data),
  standard: (orderId: number, map: Record<string, string> = {}) =>
    api.get<StandardManifest>(`${base}/orders/${orderId}/standard/`, { params: Object.keys(map).length ? { map: JSON.stringify(map) } : {} }).then((r) => r.data),
};
