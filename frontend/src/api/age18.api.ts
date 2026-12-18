import api from './client';

/** 18+ items (Dash Update #327): the mark staff set in Preprocessing and Processing. It follows the product. */

export const getAge18 = (p: { productId?: number | null; processingRowId?: number | null }) =>
  api.get<{ age_18: boolean }>('/inventory/age18/', {
    params: { product_id: p.productId ?? undefined, processing_row_id: p.processingRowId ?? undefined },
  }).then((r) => r.data);

export const setAge18 = (p: { productId: number; processingRowId?: number | null; on: boolean }) =>
  api.post<{ age_18: boolean }>('/inventory/age18/', {
    product_id: p.productId, on: p.on, ...(p.processingRowId != null ? { processing_row_id: p.processingRowId } : {}),
  }).then((r) => r.data);

/** The row numbers of an order's 18+ manifest lines (Preprocessing). */
export const getAge18Lines = (order: number) =>
  api.get<{ rows: number[] }>('/inventory/age18/lines/', { params: { order } }).then((r) => r.data);

export const setAge18Line = (order: number, row: number, on: boolean) =>
  api.post<{ rows: number[] }>('/inventory/age18/lines/', { order, row, on }).then((r) => r.data);
