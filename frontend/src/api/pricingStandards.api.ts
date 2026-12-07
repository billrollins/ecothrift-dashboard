/**
 * Pricing standards (Dash Update #180): commodities hold one steady price. The deep-stock step is retired (#257).
 * Server: `apps/inventory/services/pricing_standards.py`, `apps/inventory/api_pricing_standards.py`.
 */
import api from './client';

export type PriceStandard = '' | 'name_brand' | 'store_brand' | 'no';

export interface ProductStandard {
  product_id: number;
  /** What a person set ('' = not decided). */
  standard: PriceStandard;
  /** The keyword rules' guess while not decided ('' = none). Never stored. */
  suggested: '' | 'name_brand' | 'store_brand';
  label: string;
  share: number | null;
  /** The steady price for the retail given, or null. */
  price: string | null;
}

export interface Standards {
  name_share: number;
  store_share: number;
  sit_days: number;
}

export interface SatRow {
  product_id: number;
  title: string;
  brand: string;
  product_number: string;
  standard: PriceStandard;
  units: number;
  oldest_days: number;
  price_total: string;
}

export interface TruckOption {
  id: number;
  order_number: string;
  vendor: string;
  description: string;
  open_rows: number;
}

export interface TruckRow {
  id: number;
  row_number: number;
  title: string;
  brand: string;
  quantity: number;
  retail: string;
  price_now: string | null;
  price: string;
  standard: 'name_brand' | 'store_brand';
  label: string;
  source: 'product' | 'suggested';
  product_id: number | null;
  product_title: string;
  changes: boolean;
}

const BASE = '/inventory/pricing-standards';

export const getProductStandard = (productId: number, retail: string, signal?: AbortSignal) =>
  api.get<ProductStandard>(`${BASE}/product/${productId}/`, { params: retail ? { retail } : {}, signal });

export const markProductStandard = (productId: number, standard: PriceStandard, retail?: string) =>
  api.post<ProductStandard>(`${BASE}/product/${productId}/mark/`, { standard, retail });

export const getSat = () => api.get<{ results: SatRow[]; standards: Standards }>(`${BASE}/sat/`);

export const getTrucks = () => api.get<{ results: TruckOption[] }>(`${BASE}/trucks/`);

export const getTruck = (poId: number) => api.get<{ standards: Standards; rows: TruckRow[] }>(`${BASE}/truck/${poId}/`);

export const applyTruck = (poId: number, rowIds: number[]) =>
  api.post<{ priced: number; confirmed: number }>(`${BASE}/truck/${poId}/apply/`, { row_ids: rowIds });

/** "65%" from 0.65. */
export const pct = (share: number) => `${Math.round(share * 100)}%`;
