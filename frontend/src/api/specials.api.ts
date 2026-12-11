import api from './client';

/** What the print server's `white_elephant` tag draws (print server 1.12.0). */
export interface SpecialTagData {
  band: string;
  type: string;
  price: string;
  qr: string;
  cheeky: boolean;
}

/** One type and price of a deal: WE-K10 = Kids $10. */
export interface SpecialRow {
  id: number;
  code: string;
  name: string;
  price: string;
  type: string;
  cheeky: boolean;
  order: string;
  tag: SpecialTagData;
}

export interface SpecialDeal {
  name: string;
  rows: SpecialRow[];
}

/** An item wrapped as a gift (Convert). */
export interface WrappedGiftDTO {
  sku: string;
  title: string;
  status: string;
  special_id: number;
  special: string;
  old_price: string;
  at: string;
  by: string;
  tag: SpecialTagData;
}

export interface SpecialItemDTO {
  sku: string;
  title: string;
  price: string;
  retail: string | null;
  status: string;
  wrapped_as: string | null;
}

export const getSpecials = () =>
  api.get<{ deals: SpecialDeal[]; gifts: WrappedGiftDTO[] }>('/pos/specials/').then((r) => r.data);
export const getSpecialItem = (code: string) =>
  api.get<SpecialItemDTO>('/pos/specials/item/', { params: { code } }).then((r) => r.data);
export const convertToSpecial = (sku: string, specialId: number) =>
  api.post<WrappedGiftDTO>('/pos/specials/convert/', { sku, special_id: specialId }).then((r) => r.data);
export const unwrapSpecial = (sku: string) =>
  api.post<{ sku: string; price: string }>('/pos/specials/unwrap/', { sku }).then((r) => r.data);
