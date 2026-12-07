import { keepPreviousData, useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query';
import type {
  ProcessingWorkspaceDTO,
  ProcessingWorkspacePatchDTO,
  ProcessingWorkspaceRowDTO,
} from '../types/inventory.types';
import {
  buildProcessingData,
  clearProcessingData,
  getProcessingDataBuild,
  getProcessingWorkspace,
  getProcessingRowDetail,
  processingBulkDisposition,
  processingDispute,
  processingAssignSharedProduct,
  processingBreakApartRow,
  processingCollapseRows,
  processingMakeSetRow,
  processingRestartRow,
  processingUncollapseRows,
  processingPatchItem,
  processingUpdateItemCheckIn,
  processingPrintAndCheckIn,
  processingPrintMultiple,
  processingRowCheckIn,
  processingCheckInTogether,
  processingRemapItemCheckInProduct,
  processingSetRowProduct,
  processingDeleteItemCheckIn,
  undoItemCheckIn,
  type CheckInUndoPayload,
  processingRowPatch,
  processingAddItem,
  processingDeleteAddedRow,
  runProcessingDataBuildChunk,
  type ProcessingPrintAndCheckInResponse,
  type ProcessingPrintMultipleResponse,
  type ProcessingCheckInPayload,
  type ProcessingRowCheckInPayload,
  type ProcessingRowCheckInResponse,
  type ProcessingCheckInTogetherResponse,
  type ProcessingAssignSharedProductResponse,
  type ProcessingTransformResponse,
  type ProcessingRestartRowResponse,
  type BuildProcessingDataResponse,
  type ClearProcessingDataResponse,
  type PrintedItemPreview,
} from '../api/inventory.api';
import { bringHere, moveAddedLine } from '../api/moveAddedLine.api';
import { truckPalletsKey } from './useTruckPallets';
import { truckPlanKey, truckSummaryKey } from './useTruckPlan';

/** Params mirrored to ``GET …/processing-workspace`` (server filters; list is unpaginated in UI). */
export interface ProcessingWorkspaceListParams {
  limit: number;
  offset: number;
  /** Legacy single segment; keep ``all`` when using multi-select ``segments``. */
  segment: string;
  /** Comma-separated facet filters: open, partial, done, disputes, unmanifested. */
  segments?: string;
  /** Single product facet from header card */
  product_id?: number;
  search: string;
  hide_checked_in: boolean;
}

/** Request every filtered row in one response (server caps apply). */
export const PROCESSING_WORKSPACE_ALL_ROWS_LIMIT = 10_000;

/** List refreshed after mutations; avoid constant refetches on shallow navigation. */
const PROCESSING_WORKSPACE_STALE_MS = 30_000;

const PROCESSING_ROW_DETAIL_STALE_MS = 120_000;

/** Merge incremental rows + progress returned from processor mutations (current page slice only). */
export function mergeProcessingWorkspacePatch(
  prev: ProcessingWorkspaceDTO,
  patch: ProcessingWorkspacePatchDTO,
): ProcessingWorkspaceDTO {
  const rowsById = new Map<number, ProcessingWorkspaceRowDTO>(
    prev.rows.map((r) => [r.processing_row_id, r]),
  );
  for (const row of patch.rows) {
    const prior = rowsById.get(row.processing_row_id);
    if (prior) rowsById.set(row.processing_row_id, { ...prior, ...row });
  }
  return {
    ...prev,
    progress: patch.progress ?? prev.progress,
    rollups: patch.rollups ?? prev.rollups,
    manifest_qty_dispositioned_total:
      patch.manifest_qty_dispositioned_total ?? prev.manifest_qty_dispositioned_total,
    rows: [...rowsById.values()].sort((a, b) => a.rowNum - b.rowNum),
  };
}

/** A list without the lines that left the order (#240), and the order's new numbers. */
export function workspaceWithoutRows(
  prev: ProcessingWorkspaceDTO,
  goneRowIds: readonly number[],
  patch: ProcessingWorkspacePatchDTO,
): ProcessingWorkspaceDTO {
  const gone = new Set(goneRowIds);
  const rows = prev.rows.filter((r) => !gone.has(r.processing_row_id));
  const listed = prev.rows.length - rows.length;
  const less = (count: number | undefined, by: number) => (count == null ? count : Math.max(0, count - by));
  return {
    ...mergeProcessingWorkspacePatch({ ...prev, rows }, patch),
    row_count_filtered: less(prev.row_count_filtered, listed),
    row_count_search_all: less(prev.row_count_search_all, listed),
    row_count_total_po: less(prev.row_count_total_po, gone.size),
  };
}

export function useProcessingWorkspace(orderId: number | null, listParams: ProcessingWorkspaceListParams | null) {
  return useQuery({
    queryKey: ['processing-workspace', orderId, listParams],
    // A newer search cancels the one still on its way (#223), so the list never shows an older answer.
    queryFn: async ({ signal }) => {
      const p = listParams!;
      const { data } = await getProcessingWorkspace(orderId!, {
        limit: p.limit,
        offset: p.offset,
        segment: p.segment,
        segments: p.segments,
        product_id: p.product_id,
        search: p.search.trim() ? p.search.trim() : undefined,
        hide_checked_in: p.hide_checked_in,
      }, signal);
      return data;
    },
    enabled: orderId != null && listParams != null,
    staleTime: PROCESSING_WORKSPACE_STALE_MS,
    // Search is part of the key: every distinct search caches a full (up to 10k-row)
    // workspace. Keep unused variants for only 1 min instead of the default 5.
    gcTime: 60_000,
    placeholderData: keepPreviousData,
  });
}

export function useProcessingRowDetail(orderId: number | null, processingRowId: number | null) {
  return useQuery({
    queryKey: ['processing-row-detail', orderId, processingRowId],
    queryFn: async (): Promise<ProcessingWorkspaceRowDTO> => {
      const { data } = await getProcessingRowDetail(orderId!, processingRowId!);
      return data.row;
    },
    enabled: orderId != null && processingRowId != null,
    staleTime: PROCESSING_ROW_DETAIL_STALE_MS,
    gcTime: 300_000,
    retry: false,
    refetchOnWindowFocus: false,
  });
}

/** Refetch workspace list/stats and full row detail without a browser reload. */
export async function refreshProcessingDetailData(
  qc: QueryClient,
  orderId: number,
  processingRowId: number,
): Promise<void> {
  void qc.invalidateQueries({ queryKey: ['products', 'processing-row-editor'] });
  void qc.invalidateQueries({ queryKey: ['products', 'processing-check-in-dialog'] });
  await Promise.all([
    // type: 'active' - without it, refetchQueries also refires every INACTIVE cache
    // variant (one per past search/filter combo) in parallel.
    qc.refetchQueries({ queryKey: ['processing-workspace', orderId], type: 'active' }),
    qc.refetchQueries({ queryKey: ['processing-row-detail', orderId, processingRowId], type: 'active' }),
    qc.refetchQueries({ queryKey: ['products', 'processing-row-editor'], type: 'active' }),
    qc.refetchQueries({ queryKey: ['products', 'processing-check-in-dialog'], type: 'active' }),
  ]);
}

function applyWorkspacePatch(qc: ReturnType<typeof useQueryClient>, orderId: number, patch: ProcessingWorkspacePatchDTO) {
  qc.setQueriesData<ProcessingWorkspaceDTO>(
    { queryKey: ['processing-workspace', orderId] },
    (prev) => (prev ? mergeProcessingWorkspacePatch(prev, patch) : prev),
  );
}

function invalidateTouchedProcessingRowDetails(
  qc: ReturnType<typeof useQueryClient>,
  orderId: number,
  patch: ProcessingWorkspacePatchDTO,
) {
  for (const r of patch.rows) {
    void qc.invalidateQueries({
      queryKey: ['processing-row-detail', orderId, r.processing_row_id],
    });
  }
}

export function printedPreviewToLabelInputs(rows: PrintedItemPreview[]) {
  return rows.map((p) => ({
    id: p.id,
    sku: p.sku,
    price: p.price,
    product_title: p.title,
    product_brand: p.brand || undefined,
    product_number: p.product_number ?? undefined,
    tag_retail: p.tag_retail ?? undefined,
    ...(p.restoration_tag ? { restoration_tag: p.restoration_tag } : {}),
  }));
}

export function useProcessingPrintAndCheckIn(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ itemId, payload }: { itemId: number; payload: Record<string, unknown> }) => {
      const { data } = await processingPrintAndCheckIn(itemId, payload);
      return data;
    },
    onSuccess: (data: ProcessingPrintAndCheckInResponse) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useProcessingRowCheckIn(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: ProcessingRowCheckInPayload) => {
      const { data } = await processingRowCheckIn(orderId, payload);
      return data;
    },
    onSuccess: (data: ProcessingRowCheckInResponse) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useProcessingCheckInTogether(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingCheckInTogether(orderId, payload);
      return data;
    },
    onSuccess: (data: ProcessingCheckInTogetherResponse) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useProcessingAssignSharedProduct(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingAssignSharedProduct(orderId, payload);
      return data;
    },
    onSuccess: (data: ProcessingAssignSharedProductResponse) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
    },
  });
}

export function useProcessingCollapseRows(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingCollapseRows(orderId, payload);
      return data;
    },
    onSuccess: (data) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
    },
  });
}

export function useProcessingUncollapseRows(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingUncollapseRows(orderId, payload);
      return data;
    },
    onSuccess: (data) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
    },
  });
}

/** P9 transforms - Break apart / Make set create or rewrite rows, so refetch the list. */
function applyTransformResult(
  qc: ReturnType<typeof useQueryClient>,
  orderId: number,
  data: ProcessingTransformResponse,
) {
  applyWorkspacePatch(qc, orderId, data.workspace_patch);
  const rowId = data.row?.processing_row_id;
  if (rowId != null) {
    qc.setQueryData(['processing-row-detail', orderId, rowId], data.row);
  }
  invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
  qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
  qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
}

export function useProcessingBreakApartRow(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingBreakApartRow(orderId, payload);
      return data;
    },
    onSuccess: (data) => applyTransformResult(qc, orderId, data),
  });
}

export function useProcessingMakeSetRow(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingMakeSetRow(orderId, payload);
      return data;
    },
    onSuccess: (data) => applyTransformResult(qc, orderId, data),
  });
}

export function useProcessingRestartRow(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { processing_row_id: number; confirm?: boolean }) => {
      const { data } = await processingRestartRow(orderId, payload);
      return data;
    },
    onSuccess: (data: ProcessingRestartRowResponse) => {
      if (!data.restarted) return; // confirm-preview: no cache changes
      if (data.workspace_patch) {
        applyWorkspacePatch(qc, orderId, data.workspace_patch);
        invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      }
      for (const deletedId of data.deleted_processing_row_ids ?? []) {
        qc.removeQueries({ queryKey: ['processing-row-detail', orderId, deletedId] });
      }
      // Sub rows were deleted - the merge-only patch can't remove them from the list.
      qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useRemapItemCheckInProduct(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ itemCheckInId, payload }: { itemCheckInId: number; payload: Record<string, unknown> }) => {
      const { data } = await processingRemapItemCheckInProduct(orderId, itemCheckInId, payload);
      return data;
    },
    onSuccess: (data) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      const rowId = data.row?.processing_row_id;
      if (rowId != null) {
        qc.setQueryData(['processing-row-detail', orderId, rowId], data.row);
      }
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

function applyRowProductMutationResult(
  qc: ReturnType<typeof useQueryClient>,
  orderId: number,
  data: { row?: ProcessingWorkspaceRowDTO; workspace_patch: ProcessingWorkspacePatchDTO },
) {
  applyWorkspacePatch(qc, orderId, data.workspace_patch);
  const rowId = data.row?.processing_row_id;
  if (rowId != null) {
    qc.setQueryData(['processing-row-detail', orderId, rowId], data.row);
  }
  invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
  qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
  qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
  qc.invalidateQueries({ queryKey: ['items'] });
}

export function useProcessingSetRowProduct(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingSetRowProduct(orderId, payload);
      return data;
    },
    onSuccess: (data) => applyRowProductMutationResult(qc, orderId, data),
  });
}

export function useProcessingUpdateItemCheckIn(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({
      itemCheckInId,
      payload,
    }: {
      itemCheckInId: number;
      payload: Partial<ProcessingCheckInPayload>;
    }) => {
      const { data } = await processingUpdateItemCheckIn(orderId, itemCheckInId, payload);
      return data;
    },
    onSuccess: (data) => applyRowProductMutationResult(qc, orderId, data),
  });
}

export function useProcessingDeleteItemCheckIn(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (itemCheckInId: number) => {
      const { data } = await processingDeleteItemCheckIn(orderId, itemCheckInId);
      return data;
    },
    onSuccess: (data) => applyRowProductMutationResult(qc, orderId, data),
  });
}

/** Undo check-in (move it all or delete it). Takes the order per call: the Restoration queue spans orders. */
export function useUndoItemCheckIn() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (vars: { orderId: number; itemCheckInId: number; payload: CheckInUndoPayload }) => {
      const { data } = await undoItemCheckIn(vars.orderId, vars.itemCheckInId, vars.payload);
      return data;
    },
    onSuccess: (data, vars) => {
      applyRowProductMutationResult(qc, vars.orderId, { ...data, row: data.row ?? undefined });
      qc.invalidateQueries({ queryKey: ['tars-bench-jobs'] });
      qc.invalidateQueries({ queryKey: ['item-check-ins'] });
    },
  });
}

export function useProcessingAddItem(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingAddItem(orderId, payload);
      return data;
    },
    onSuccess: (data) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      const rowId = data.row?.processing_row_id;
      if (rowId != null) {
        qc.setQueryData(['processing-row-detail', orderId, rowId], data.row);
      }
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useProcessingDeleteAddedRow(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (processingRowId: number) => {
      const { data } = await processingDeleteAddedRow(orderId, processingRowId);
      return data;
    },
    onSuccess: (data) => {
      for (const deletedId of data.deleted_processing_row_ids ?? [data.processing_row_id]) {
        qc.removeQueries({ queryKey: ['processing-row-detail', orderId, deletedId] });
      }
      qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
    },
  });
}

/**
 * Move an Added line to another order (#240): off this order's lists at once; both orders' numbers load again. The page
 * drops the line's own loaded screen once it has closed it (dropped while open, it would be loaded again).
 */
export function useMoveAddedLine(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ processingRowId, toOrderId }: { processingRowId: number; toOrderId: number }) =>
      moveAddedLine(orderId, processingRowId, toOrderId),
    onSuccess: (data) => {
      const gone = data.moved_processing_row_ids;
      qc.setQueriesData<ProcessingWorkspaceDTO>(
        { queryKey: ['processing-workspace', orderId] },
        (prev) => (prev ? workspaceWithoutRows(prev, gone, data.workspace_patch) : prev),
      );
      for (const rowId of gone) qc.removeQueries({ queryKey: ['processing-row-detail', data.to_order.id, rowId] });
      for (const id of [orderId, data.to_order.id]) {
        qc.invalidateQueries({ queryKey: ['processing-workspace', id] });
        qc.invalidateQueries({ queryKey: truckPalletsKey(id) });
        qc.invalidateQueries({ queryKey: truckSummaryKey(id) });
        qc.invalidateQueries({ queryKey: truckPlanKey(id) });
        qc.invalidateQueries({ queryKey: ['purchaseOrders', id] });
      }
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['items'] });
      qc.invalidateQueries({ queryKey: ['item-check-ins'] });
      qc.invalidateQueries({ queryKey: ['tars-bench-jobs'] });
    },
    // Refused (someone moved it first): the list shows what is so now.
    onError: () => {
      qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
    },
  });
}

/** Bring here (#252): the scanned item's Added line comes to this order; both orders' numbers load again. */
export function useBringHere(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ sku, joinProcessingRowId }: { sku: string; joinProcessingRowId: number | null }) =>
      bringHere(orderId, sku, joinProcessingRowId),
    onSuccess: (data) => {
      for (const id of [orderId, data.from_order.id]) {
        qc.invalidateQueries({ queryKey: ['processing-workspace', id] });
        qc.invalidateQueries({ queryKey: truckPalletsKey(id) });
        qc.invalidateQueries({ queryKey: truckSummaryKey(id) });
        qc.invalidateQueries({ queryKey: truckPlanKey(id) });
        qc.invalidateQueries({ queryKey: ['purchaseOrders', id] });
      }
      qc.invalidateQueries({ queryKey: ['processing-row-detail', orderId, data.processing_row_id] });
      for (const rowId of data.moved_processing_row_ids) {
        qc.removeQueries({ queryKey: ['processing-row-detail', data.from_order.id, rowId] });
      }
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['items'] });
      qc.invalidateQueries({ queryKey: ['item-check-ins'] });
      qc.invalidateQueries({ queryKey: ['tars-bench-jobs'] });
    },
  });
}

export function useProcessingRowPatch(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingRowPatch(orderId, payload);
      return data;
    },
    onSuccess: (data) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      const rowId = data.row?.processing_row_id;
      if (rowId != null) {
        qc.setQueryData(['processing-row-detail', orderId, rowId], data.row);
      }
    },
  });
}

export function useProcessingPrintMultiple(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingPrintMultiple(orderId, payload);
      return data;
    },
    onSuccess: (data: ProcessingPrintMultipleResponse) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useProcessingDispute(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingDispute(orderId, payload);
      return data.workspace_patch;
    },
    onSuccess: (patch) => {
      applyWorkspacePatch(qc, orderId, patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useProcessingBulkDisposition(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await processingBulkDisposition(orderId, payload);
      return data.workspace_patch;
    },
    onSuccess: (patch) => {
      applyWorkspacePatch(qc, orderId, patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, patch);
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useProcessingPatchItem(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ itemId, payload }: { itemId: number; payload: Record<string, unknown> }) => {
      const { data } = await processingPatchItem(itemId, payload);
      return data;
    },
    onSuccess: (data) => {
      applyWorkspacePatch(qc, orderId, data.workspace_patch);
      invalidateTouchedProcessingRowDetails(qc, orderId, data.workspace_patch);
      qc.invalidateQueries({ queryKey: ['items'] });
    },
  });
}

export function useProcessingDataBuildStatus(orderId: number | null, enabled: boolean) {
  return useQuery({
    queryKey: ['processing-data-build', orderId],
    queryFn: async (): Promise<BuildProcessingDataResponse> => {
      const { data } = await getProcessingDataBuild(orderId!);
      return data;
    },
    enabled: orderId != null && orderId > 0 && enabled,
    staleTime: 0,
    refetchInterval: (q) => {
      const row = q.state.data;
      if (!row) return false;
      if (row.status === 'none' || row.done || row.blocked) return false;
      return 1800;
    },
  });
}

export function useClearProcessingData(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (): Promise<ClearProcessingDataResponse> => {
      const { data } = await clearProcessingData(orderId);
      return data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
      qc.invalidateQueries({ queryKey: ['processing-row-detail', orderId] });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['items'] });
      qc.invalidateQueries({ queryKey: ['batchGroups'] });
      qc.invalidateQueries({ queryKey: ['processing-data-build', orderId] });
    },
  });
}

export function useBuildProcessingData(orderId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (opts: { reset?: boolean } = {}) => {
      const reset = Boolean(opts.reset);
      let { data } = await buildProcessingData(orderId, { reset });
      let guard = 0;
      while (!data.done && !data.blocked && guard < 10_000) {
        ({ data } = await runProcessingDataBuildChunk(orderId));
        guard += 1;
      }
      if (!data.done && !data.blocked) {
        throw new Error(`Processing-data build stalled after ${guard} chunk requests.`);
      }
      return data;
    },
    onSuccess: (_data: BuildProcessingDataResponse) => {
      qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
      qc.invalidateQueries({ queryKey: ['processing-row-detail', orderId] });
      qc.invalidateQueries({ queryKey: ['purchaseOrders', orderId] });
      qc.invalidateQueries({ queryKey: ['purchaseOrders'], refetchType: 'none' });
      qc.invalidateQueries({ queryKey: ['items'] });
      qc.invalidateQueries({ queryKey: ['batchGroups'] });
      qc.invalidateQueries({ queryKey: ['processing-data-build', orderId] });
    },
  });
}
