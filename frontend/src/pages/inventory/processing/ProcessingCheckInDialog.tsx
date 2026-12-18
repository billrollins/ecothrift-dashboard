import {
  Box,
  Button,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  Paper,
  Stack,
  Typography,
} from '@mui/material';
import { useEffect, useMemo, useState, type ReactNode, type WheelEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { getProduct, type ProcessingCheckInPayload } from '../../../api/inventory.api';
import type {
  ItemCheckInDTO,
  ItemCondition,
  ProcessingWorkspaceItemDTO,
  ProcessingWorkspaceProductDTO,
  ProcessingWorkspaceRowDTO,
} from '../../../types/inventory.types';
import { preventWheelChangeNumber } from '../../../utils/formInputs';
import {
  CheckInDetailFieldsSection,
  CheckInFinalizeHint,
  CheckInFormActionRow,
  isValidCheckInPrice,
} from '../workbench/CheckInDetailsLayout';
import {
  normalizeProcessingCondition,
  normalizeProcessingDispatch,
  PROCESSING_ITEM_DEFAULT_CONDITION,
} from './processingItemFormOptions';
import { scaleRowAmountForProductId } from './processingManifestAccounting';
import { checkInStart, retailDiffersFromRow, type CheckInStart } from './processingCheckInDefaults';
import { formatCurrency } from '../../../utils/format';
import { NewPackSizeDialog } from './NewPackSizeDialog';
import type { NewPackResult } from '../../../api/productPacks.api';
import { Age18Toggle } from '../../../components/inventory/Age18Toggle';
import { PhotoSheetButton } from '../../../components/photoSheets/PhotoSheetButton';
import { effectiveRowQty } from './processingQueueCellText';
import { LargeCheckInConfirmDialog } from './LargeCheckInConfirmDialog';
import { isLargeCheckIn, MAX_CHECK_IN_QUANTITY } from './largeCheckIn';
import { processingTokens } from './processingTokens';
import { ProcessingCheckInEditStats, ProductSummaryCard } from './ProcessingCheckInEditStats';
import { useWorkbenchConfirmDialog } from '../workbench/useWorkbenchConfirmDialog';
import { RestorationRequestFields } from '../restorationRequest/RestorationRequestFields';
import { PriceCoach } from '../../../components/inventory/PriceCoach';
import { CommodityLine } from '../../../components/inventory/CommodityLine';
import { RecoveryHint } from '../../../components/inventory/RecoveryHint';
import {
  EMPTY_REQUEST,
  requestFromSaved,
  requestPayload,
  requestProblems,
  type RestorationRequestForm,
} from '../restorationRequest/restorationRequest';
import { IconAdd as Add, IconClose as Close, IconPrint as LocalPrintshop, IconRemove as Remove } from '../../../icons/ecoIcons';

const MAX_CHECK_IN_QTY = MAX_CHECK_IN_QUANTITY;

function parseCheckInQuantity(raw: string): number {
  return Math.max(1, Math.min(MAX_CHECK_IN_QTY, Number.parseInt(raw, 10) || 1));
}

function strDefault(value: unknown): string {
  if (value == null) return '';
  return String(value);
}

type ProductLike = ProcessingWorkspaceProductDTO | Awaited<ReturnType<typeof getProduct>>['data'];

function productSummary(product: ProductLike | null | undefined) {
  if (!product) return null;
  return {
    id: product.id,
    product_number: product.product_number,
    title: product.title,
    brand: product.brand,
    model: product.model,
  };
}

function productLabel(product: ProductLike | null | undefined): string {
  if (!product) return 'Attached product';
  const number = product.product_number || `#${product.id}`;
  return `${number} · ${product.title}`;
}

function QuantityControl({
  quantity,
  disabled,
  onChange,
  onBlur,
  onBump,
}: {
  quantity: string;
  disabled?: boolean;
  onChange: (value: string) => void;
  onBlur: () => void;
  onBump: (delta: number) => void;
}) {
  const qtyValue = quantity.trim() === '' ? 0 : parseCheckInQuantity(quantity);

  return (
    <Paper
      variant="outlined"
      sx={{
        display: 'inline-flex',
        alignItems: 'stretch',
        borderColor: processingTokens.border,
        borderRadius: 1,
        overflow: 'hidden',
        bgcolor: processingTokens.surfaceRaised,
      }}
    >
      <IconButton
        size="small"
        aria-label="Decrease quantity"
        disabled={disabled || qtyValue <= 1}
        onClick={() => onBump(-1)}
        sx={{ width: 30, borderRadius: 0, borderRight: 1, borderColor: processingTokens.border }}
      >
        <Remove sx={{ fontSize: 16 }} />
      </IconButton>
      <Box
        component="input"
        value={quantity}
        aria-label="Quantity"
        disabled={disabled}
        onChange={(event) => onChange(event.currentTarget.value.replace(/[^0-9]/g, ''))}
        onBlur={onBlur}
        onWheel={(event: WheelEvent<HTMLInputElement>) => preventWheelChangeNumber(event)}
        sx={{
          width: 56,
          border: 0,
          outline: 0,
          textAlign: 'center',
          fontSize: 18,
          fontWeight: 900,
          py: 0.45,
          fontVariantNumeric: 'tabular-nums',
          bgcolor: processingTokens.surfaceRaised,
          color: 'text.primary',
        }}
      />
      <IconButton
        size="small"
        aria-label="Increase quantity"
        disabled={disabled || qtyValue >= MAX_CHECK_IN_QTY}
        onClick={() => onBump(1)}
        sx={{ width: 30, borderRadius: 0, borderLeft: 1, borderColor: processingTokens.border }}
      >
        <Add sx={{ fontSize: 16 }} />
      </IconButton>
    </Paper>
  );
}

export interface ProcessingCheckInSeed {
  item: ProcessingWorkspaceItemDTO;
  itemCheckIn: ItemCheckInDTO | null;
}

export interface ProcessingCheckInDialogProps {
  open: boolean;
  row: ProcessingWorkspaceRowDTO;
  loading: boolean;
  /** The order being processed: its vendor feeds the recovery estimate. */
  orderId?: number | null;
  initialProductId?: number | null;
  seed?: ProcessingCheckInSeed | null;
  onClose: () => void;
  onSubmit: (payload: ProcessingCheckInPayload, options: { printLabels: boolean }) => Promise<boolean>;
  onUpdateItemCheckIn?: (
    itemCheckInId: number,
    payload: ProcessingCheckInPayload,
    options: { printLabels: boolean },
  ) => Promise<boolean>;
  /** The Processing search, the same as on the page (#97): a scan here goes to the next item. */
  searchBar?: ReactNode;
  /** One click on the red "differs from the row" line sets the manifest row's retail to this check-in's (#223). */
  onUpdateRowRetail?: (retail: string) => void | Promise<void>;
  /** "New pack size" made a linked product (#224): the parent attaches it and checks it in next. */
  onPackMade?: (result: NewPackResult) => void | Promise<void>;
  /** Values a new check-in starts from instead of the usual rule (a new pack's scaled price and retail). */
  startOverride?: { price: string; retail: string; from: 'pack' | 'page' } | null;
}

export function ProcessingCheckInDialog({
  open,
  row,
  loading,
  orderId = null,
  initialProductId = null,
  seed = null,
  onClose,
  onSubmit,
  onUpdateItemCheckIn,
  searchBar = null,
  onUpdateRowRetail,
  onPackMade,
  startOverride = null,
}: ProcessingCheckInDialogProps) {
  const [packOpen, setPackOpen] = useState(false);
  const editCheckIn = seed?.itemCheckIn && onUpdateItemCheckIn ? seed.itemCheckIn : null;
  const isEditMode = editCheckIn != null;
  const originalQty = editCheckIn?.quantity ?? 0;

  const seededProduct = editCheckIn?.product ?? null;
  const rowProduct = row.product ?? null;
  const productId = seededProduct?.id ?? initialProductId ?? rowProduct?.id ?? null;
  const productQuery = useQuery({
    queryKey: ['products', 'processing-check-in-dialog', productId],
    queryFn: async () => (await getProduct(productId!)).data,
    enabled: open && productId != null && seededProduct == null && rowProduct?.id !== productId,
  });
  const product = seededProduct ?? (rowProduct?.id === productId ? rowProduct : null) ?? productQuery.data ?? null;

  const [quantity, setQuantity] = useState('1');
  const [condition, setCondition] = useState<ItemCondition>(PROCESSING_ITEM_DEFAULT_CONDITION);
  const [dispatch, setDispatch] = useState(row.dispatch || 'on_shelf');
  const [retail, setRetail] = useState(row.unitRetail ?? '');
  const [price, setPrice] = useState(row.price ?? '');
  const [notes, setNotes] = useState('');
  const [specifications, setSpecifications] = useState<Record<string, string>>({});
  const [estimate, setEstimate] = useState<RestorationRequestForm>(EMPTY_REQUEST);
  const [volumeConfirm, setVolumeConfirm] = useState<boolean | null>(null);
  const { confirm, ConfirmDialogHost } = useWorkbenchConfirmDialog();

  const qtyValue = useMemo(() => parseCheckInQuantity(quantity), [quantity]);
  const qtyDelta = isEditMode ? qtyValue - originalQty : 0;
  const effQty = effectiveRowQty(row);
  const qtyLeftAfter = Math.max(0, effQty.remaining - qtyValue);
  const scaledRowRetail = useMemo(
    () => scaleRowAmountForProductId(row.unitRetail, productId, row.productLinks),
    [row.unitRetail, row.productLinks, productId],
  );
  const scaledRowPrice = useMemo(
    () => scaleRowAmountForProductId(row.price, productId, row.productLinks),
    [row.price, row.productLinks, productId],
  );
  const salvageLocked = condition === 'salvage';
  const busy = loading || productQuery.isFetching;
  // Every item sent to Restoration carries the request (owner, 2026-10-28). An edit of a check-in already in
  // Restoration keeps the request (or old estimate) it has, so it is only required when the check-in goes there now.
  const toRestoration = !salvageLocked && dispatch === 'restoration';
  const alreadyRestoration = isEditMode && strDefault(editCheckIn?.defaults?.dispatch) === 'restoration';
  const estimateIssues = toRestoration ? requestProblems(estimate) : [];
  const restorationIssues = [
    ...(alreadyRestoration ? [] : estimateIssues),
  ];

  // A new check-in starts from the row the first time this product is checked in on it, and from the last check-in
  // of this product on this row after that (#223). Edits start from the check-in being edited.
  const start = useMemo(
    () => checkInStart(row, productId, { retail: scaledRowRetail || '', price: scaledRowPrice || '' }),
    [row, productId, scaledRowRetail, scaledRowPrice],
  );
  const [startedFrom, setStartedFrom] = useState<CheckInStart['from'] | 'pack' | 'page'>('row');

  useEffect(() => {
    if (!open) return;
    const defaults = seed?.itemCheckIn?.defaults ?? {};
    setQuantity(editCheckIn ? String(editCheckIn.quantity) : '1');
    if (seed) {
      setCondition(normalizeProcessingCondition(seed.item.condition || seed.item.condition_label || row.condition));
      setDispatch(seed.item.dispatch || strDefault(defaults.dispatch) || row.dispatch || 'on_shelf');
      setRetail(seed.item.retail ?? (strDefault(defaults.retail) || scaledRowRetail || ''));
      setPrice(seed.item.price ?? (strDefault(defaults.price) || scaledRowPrice || ''));
    } else {
      setCondition(normalizeProcessingCondition(start.condition));
      setDispatch(normalizeProcessingDispatch(start.dispatch));
      setRetail(startOverride ? startOverride.retail : start.retail);
      setPrice(startOverride ? startOverride.price : start.price);
    }
    setStartedFrom(seed ? 'row' : startOverride ? startOverride.from : start.from);
    setNotes(strDefault(defaults.notes) || seed?.item.notes || row.manifestNotes || '');
    setSpecifications(defaults.specifications ?? {});
    setEstimate(requestFromSaved(defaults.restoration_request));
    setVolumeConfirm(null);
    // Seeded once per opening (and when a new pack takes over): a later row refresh never overwrites what was typed.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, seed, editCheckIn, productId, startOverride]);

  const isPack = Boolean(row.attachedProducts?.find((p) => p.id === productId)?.is_pack) || startOverride?.from === 'pack';
  const retailDiff = retailDiffersFromRow(row, productId, retail, { isPack });
  const [rowRetailSaving, setRowRetailSaving] = useState(false);

  useEffect(() => {
    if (salvageLocked) setDispatch('salvage');
  }, [salvageLocked]);

  function handleDispatchChange(next: string) {
    if (salvageLocked) return;
    setDispatch(normalizeProcessingDispatch(next));
  }

  function handleQuantityBlur() {
    setQuantity((prev) => String(parseCheckInQuantity(prev)));
  }

  function bumpQuantity(delta: number) {
    setQuantity(String(parseCheckInQuantity(String(Math.max(0, qtyValue || 1) + delta))));
  }

  function buildPayload(): ProcessingCheckInPayload {
    if (productId == null) {
      throw new Error('A product is required to build a Processing check-in payload.');
    }
    return {
      product_mode: 'existing',
      product_id: productId,
      quantity: qtyValue,
      condition,
      dispatch: salvageLocked ? 'salvage' : dispatch,
      retail: retail || undefined,
      price: price || undefined,
      notes,
      specifications,
      ...(toRestoration && !estimateIssues.length ? { restoration: requestPayload(estimate) } : {}),
    };
  }

  async function doSubmit(printLabels: boolean) {
    if (productId == null) return;
    const ok = await onSubmit(buildPayload(), { printLabels });
    if (ok) onClose();
  }

  async function submitEdit(printLabels: boolean) {
    if (!editCheckIn || !onUpdateItemCheckIn) return;
    if (qtyDelta > 0) {
      const ok = await confirm({
        title: 'Add items?',
        message: `Add ${qtyDelta.toLocaleString()} item${qtyDelta === 1 ? '' : 's'} to this check-in?`,
        confirmLabel: 'Add items',
        severity: 'warning',
      });
      if (!ok) return;
    } else if (qtyDelta < 0) {
      const n = -qtyDelta;
      const ok = await confirm({
        title: 'Remove items?',
        message: `Delete ${n.toLocaleString()} item${n === 1 ? '' : 's'} from this check-in? Their tags are removed from inventory.`,
        confirmLabel: 'Delete items',
        severity: 'error',
        confirmColor: 'error',
      });
      if (!ok) return;
    }
    const ok = await onUpdateItemCheckIn(editCheckIn.id, buildPayload(), { printLabels });
    if (ok) onClose();
  }

  async function submit(printLabels: boolean) {
    if (isEditMode) {
      await submitEdit(printLabels);
      return;
    }
    if (isLargeCheckIn(qtyValue)) {
      setVolumeConfirm(printLabels);
      return;
    }
    await doSubmit(printLabels);
  }

  const canSubmit = productId != null && isValidCheckInPrice(price) && !busy && restorationIssues.length === 0;

  return (
    <>
    <Dialog
      open={open}
      onClose={busy ? undefined : onClose}
      // The page puts the cursor in its search when this closes (#97), not back on the button that opened it.
      disableRestoreFocus
      fullWidth
      maxWidth="md"
      PaperProps={{
        sx: {
          width: 'min(920px, calc(100vw - 32px))',
          maxHeight: 'calc(100vh - 48px)',
          overflow: 'hidden',
          borderRadius: 3,
        },
      }}
    >
      <DialogTitle sx={{ px: 2, py: 1.15, borderBottom: 1, borderColor: processingTokens.border }}>
        <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 1 }}>
          <Box sx={{ minWidth: 0, flex: 1 }}>
            <Typography variant="h6" sx={{ fontWeight: 800, lineHeight: 1.15, fontSize: '1.05rem' }}>
              {isEditMode ? `Edit check-in #${editCheckIn.id}` : 'Check in'}
            </Typography>
            {!isEditMode ?
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.25, fontWeight: 700 }} noWrap>
                {productLabel(product)} · Row {row.rowNum}
                {startedFrom === 'last' ? ' · Started from the last check-in'
                : startedFrom === 'pack' ? ' · New pack: price and retail scaled from its base'
                : startedFrom === 'page' ? ' · Retail from the pasted page'
                : ''}
              </Typography>
            : (
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.25, fontWeight: 700 }}>
                Row {row.rowNum}
              </Typography>
            )}
          </Box>
          {!isEditMode ?
            <Stack direction="row" spacing={0.75} sx={{ display: { xs: 'none', md: 'flex' } }}>
              <Paper variant="outlined" sx={{ px: 1, py: 0.55, borderColor: processingTokens.border }}>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', fontSize: '0.6rem', fontWeight: 800, textTransform: 'uppercase' }}>
                  Left after
                </Typography>
                <Typography sx={{ fontWeight: 900, color: qtyLeftAfter === 0 ? processingTokens.accentGreen : processingTokens.accentAmber }}>
                  {qtyLeftAfter}
                </Typography>
              </Paper>
            </Stack>
          : null}
          <IconButton aria-label="Close check-in" onClick={onClose} disabled={busy} size="small">
            <Close />
          </IconButton>
        </Box>
      </DialogTitle>
      {searchBar}

      <DialogContent sx={{ px: 2, py: 1.5, bgcolor: processingTokens.cardDeckBg, overflow: 'auto' }}>
        {productId == null ?
          <Typography color="text.secondary" variant="body2">
            Attach a product to this row before checking in.
          </Typography>
        : (
          <Stack spacing={0.85}>
            {isEditMode && editCheckIn ?
              <ProcessingCheckInEditStats checkIn={editCheckIn} product={productSummary(product)} />
            : <Box sx={{ display: 'flex', alignItems: 'stretch', gap: 1 }}>
                <Box sx={{ flex: 1, minWidth: 0 }}><ProductSummaryCard product={productSummary(product)} /></Box>
                {onPackMade && product ?
                  <Button
                    variant="outlined"
                    size="small"
                    disabled={busy}
                    onClick={() => setPackOpen(true)}
                    data-testid="new-pack-size"
                    sx={{ flexShrink: 0, fontWeight: 800, whiteSpace: 'nowrap' }}
                  >
                    New pack size
                  </Button>
                : null}
              </Box>}

            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
                <Typography
                  variant="caption"
                  color="text.secondary"
                  sx={{ fontWeight: 800, letterSpacing: 0.4, textTransform: 'uppercase', fontSize: '0.58rem', whiteSpace: 'nowrap' }}
                >
                  Qty
                </Typography>
                <QuantityControl
                  quantity={quantity}
                  disabled={busy}
                  onChange={setQuantity}
                  onBlur={handleQuantityBlur}
                  onBump={bumpQuantity}
                />
              </Box>
              {isEditMode && qtyDelta !== 0 ?
                <Typography variant="caption" sx={{ color: qtyDelta > 0 ? processingTokens.accentGreen : 'error.main', fontWeight: 700, lineHeight: 1.3 }}>
                  {qtyDelta > 0 ?
                    `+${qtyDelta} on save`
                  : `${qtyDelta} on save`}
                </Typography>
              : null}
            </Box>

            {!isEditMode ? <CheckInFormActionRow left={<CheckInFinalizeHint />} /> : null}
            <CheckInDetailFieldsSection
              price={price}
              onPriceChange={setPrice}
              retail={retail}
              onRetailChange={setRetail}
              condition={condition}
              onConditionChange={(next) => {
                setCondition(normalizeProcessingCondition(next));
                if (next === 'salvage') setDispatch('salvage');
              }}
              dispatch={dispatch}
              onDispatchChange={handleDispatchChange}
              specifications={specifications}
              onSpecificationsChange={setSpecifications}
              notes={notes}
              onNotesChange={setNotes}
              specsHelperText="Supplements product catalog specs; saved on each item in this check-in."
              disabled={busy}
              highlightRequired={!isEditMode}
              belowPrice={
                <>
                  {/* #223: one short red line when this retail differs from the manifest row (not for a set, part or
                      pack), with the fix right there. The line's room is always held, so nothing moves. */}
                  <Box sx={{ gridColumn: '1 / -1', minHeight: 26, display: 'flex', alignItems: 'center', gap: 1, mt: -0.5 }}>
                    {retailDiff ?
                      <>
                        <Typography variant="caption" sx={{ color: 'error.main', fontWeight: 800 }} data-testid="retail-differs">
                          {retailDiff.rowRetail ?
                            `Retail differs from the row (${formatCurrency(retailDiff.rowRetail)}).`
                          : 'The row has no retail.'}
                        </Typography>
                        {onUpdateRowRetail ?
                          <Button
                            size="small"
                            color="error"
                            variant="outlined"
                            disabled={busy || rowRetailSaving}
                            onClick={async () => {
                              setRowRetailSaving(true);
                              try {
                                await onUpdateRowRetail(retail);
                              } finally {
                                setRowRetailSaving(false);
                              }
                            }}
                            sx={{ py: 0, minHeight: 22, fontSize: 11.5, fontWeight: 800, whiteSpace: 'nowrap' }}
                          >
                            Update the row to {formatCurrency(retail)}
                          </Button>
                        : null}
                      </>
                    : null}
                  </Box>
                  {/* Room is held for every helper from the start, so the Price box never moves when they load.
                      The commodity standard (#180) first: when it applies it is the price. Then the coach (this
                      product's own record); the rule of thumb after. */}
                  <CommodityLine productId={productId} retail={retail} price={price} onUsePrice={setPrice} disabled={busy} />
                  <PriceCoach productId={productId} price={price} orderId={orderId} />
                  <Box sx={{ gridColumn: '1 / -1', minHeight: Number.parseFloat(retail) > 0 ? { xs: 124, sm: 68 } : 0 }}>
                    <RecoveryHint retail={retail} productId={productId} orderId={orderId} condition={condition} price={price}
                      onUsePrice={setPrice} disabled={busy} name="Store-wide estimate: a rule of thumb" />
                  </Box>
                </>
              }
            />
            {toRestoration ?
              <RestorationRequestFields value={estimate} onChange={setEstimate} disabled={busy} price={price} />
            : null}
          </Stack>
        )}
      </DialogContent>

      <DialogActions sx={{ px: 2, py: 1, gap: 0.75, borderTop: 1, borderColor: processingTokens.border, flexWrap: 'wrap' }}>
        <Button onClick={onClose} disabled={busy}>
          Cancel
        </Button>
        {/* A sheet of photos and the title for a closed box (Dash Update #95); it opens on top and never holds up the check-in. */}
        <PhotoSheetButton product={productId} disabled={busy} data-testid="check-in-photo-sheet" />
        {/* 18+ (#327): the mark is on the product, so identical units get it too. */}
        <Age18Toggle productId={productId} processingRowId={row.processing_row_id} disabled={busy} />
        <Typography variant="caption" color="warning.main" sx={{ mr: 'auto', minWidth: 0 }}>
          {restorationIssues[0] ?? ''}
        </Typography>
        {isEditMode ?
          <>
            {qtyDelta > 0 ?
              <Button variant="outlined" startIcon={<LocalPrintshop />} disabled={!canSubmit} onClick={() => void submit(true)}>
                Save & print {qtyDelta} new label{qtyDelta === 1 ? '' : 's'}
              </Button>
            : null}
            <Button variant="contained" disabled={!canSubmit} onClick={() => void submit(false)}>
              Save changes
            </Button>
          </>
        : <>
            <Button variant="outlined" disabled={!canSubmit} onClick={() => void submit(false)}>
              Check in without printing
            </Button>
            <Button variant="contained" startIcon={<LocalPrintshop />} disabled={!canSubmit} onClick={() => void submit(true)}>
              Check in & print
            </Button>
          </>}
      </DialogActions>
    </Dialog>

      <LargeCheckInConfirmDialog
        open={volumeConfirm != null}
        quantity={qtyValue}
        printLabels={volumeConfirm === true}
        loading={loading}
        onCancel={() => setVolumeConfirm(null)}
        onConfirm={() => {
          const printLabels = volumeConfirm === true;
          setVolumeConfirm(null);
          void doSubmit(printLabels);
        }}
      />
      {onPackMade ?
        <NewPackSizeDialog
          open={packOpen}
          product={product ? { id: product.id, title: product.title } : null}
          basePrice={price}
          baseRetail={retail}
          onClose={() => setPackOpen(false)}
          onMade={async (result) => {
            setPackOpen(false);
            await onPackMade(result);
          }}
        />
      : null}
      {ConfirmDialogHost}
    </>
  );
}
