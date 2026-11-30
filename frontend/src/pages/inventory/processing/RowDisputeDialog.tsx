/**
 * Dispute a manifest row straight from the Processing queue (Dash Update #100, Bill 2026-11-11: "Dispute is
 * unit/manifest ROW based. NOT Product or Item ... It does not make sense to create a product and check in just to
 * dispute that it did not come"). Pick what is wrong and how many units; nothing else is made. The units leave what
 * is left to process and count in the truck's dispute numbers (header, Close the truck, the B-Stock list). Undo puts
 * them back. Every reason but "did not come" needs a photo (Dash Update #101); the photos go to the B-Stock dispute
 * page beside the line. Server: `services/row_disputes.py`.
 */
import { useEffect, useState } from 'react';
import {
  Alert, Box, Button, Chip, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle, InputAdornment,
  Stack, TextField, ToggleButton, ToggleButtonGroup, Typography, useMediaQuery, useTheme,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  createRowDispute, getRowDisputes, rowDisputesKey, undoRowDispute, type RowDisputeDTO,
} from '../../../api/rowDisputes.api';
import { AddPhoto } from '../../../components/photos/AddPhoto';
import { PickedPhotos } from '../../../components/photos/PickedPhotos';
import { blobToPhotoFile, markPhotosUsed, shrinkPhoto } from '../../../components/photos/photoFile';
import { truckPalletsKey } from '../../../hooks/useTruckPallets';
import { truckPlanKey, truckSummaryKey } from '../../../hooks/useTruckPlan';
import { apiErrorMessage } from '../../../utils/apiError';
import {
  disputeRetail, initialItemDisputeForm, initialRowDisputeForm, needsPhotos, NOT_DISPUTED_REASONS, PARTIAL_REASONS, rowDisputePayload, rowDisputePhotos,
  rowDisputeProblems, type RowDisputeForm,
} from './rowDispute';

const money = (n: number) => `$${n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const USED_WHERE = 'Dispute';

function DisputeLine({ d, onUndo, busy }: { d: RowDisputeDTO; onUndo: () => void; busy: boolean }) {
  const undone = Boolean(d.undone_at);
  const when = d.at ? new Date(d.at).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '';
  return (
    <Stack direction="row" spacing={1} alignItems="center" sx={{ py: 0.75, borderTop: 1, borderColor: 'divider', opacity: undone ? 0.55 : 1 }}>
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <Typography variant="body2" sx={{ fontWeight: 700, textDecoration: undone ? 'line-through' : 'none' }}>
          {d.item_id != null ? (d.item_sku || 'Item') : d.units} · {d.reason_label}{PARTIAL_REASONS.includes(d.reason) ? ` · ${d.pct_lost}% of value lost` : ''}
        </Typography>
        <Typography variant="caption" color="text.secondary" component="div" noWrap title={d.note || undefined}>
          {[d.by, when, d.note].filter(Boolean).join(' · ')}
          {undone ? ` · Undone${d.undone_by ? ` by ${d.undone_by}` : ''}` : ''}
        </Typography>
        {d.photos?.length > 0 && (
          <Stack direction="row" spacing={0.5} sx={{ mt: 0.5 }}>
            {d.photos.map((p, i) => (
              <Box
                key={p.id}
                component="a"
                href={p.url ?? undefined}
                target="_blank"
                rel="noopener"
                aria-label={`Dispute photo ${i + 1}`}
                sx={{ display: 'block', width: 44, height: 44, borderRadius: 1, overflow: 'hidden', bgcolor: '#1f2937', flex: 'none' }}
              >
                {p.thumb_url && (
                  <Box component="img" src={p.thumb_url} alt={`Dispute photo ${i + 1}`} sx={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
                )}
              </Box>
            ))}
          </Stack>
        )}
      </Box>
      {!undone && <Button size="small" onClick={onUndo} disabled={busy}>Undo</Button>}
    </Stack>
  );
}

export function RowDisputeDialog({
  open,
  orderId,
  processingRowId,
  items,
  onClose,
}: {
  open: boolean;
  orderId: number;
  processingRowId: number | null;
  /**
   * Checked-in items to dispute instead of units (Dash Update #102: Prior check-ins' "Mark as disputed" opens this same
   * window, so there is one dispute record). One item per dispute; they came, so "Did not come" is not offered.
   */
  items?: Array<{ id: number; sku: string }>;
  onClose: () => void;
}) {
  const itemMode = Boolean(items?.length);
  const theme = useTheme();
  const phone = useMediaQuery(theme.breakpoints.down('sm'));
  const qc = useQueryClient();
  const enabled = open && processingRowId != null;
  const data = useQuery({
    queryKey: rowDisputesKey(orderId, processingRowId ?? 0),
    queryFn: () => getRowDisputes(orderId, processingRowId as number),
    enabled,
  });
  const [form, setForm] = useState<RowDisputeForm>(() => initialRowDisputeForm(0));
  const [tried, setTried] = useState(false);
  const remaining = data.data?.row.remaining ?? 0;

  // A fresh form each time the window opens on a row (and once its numbers arrive).
  const loadedFor = data.data ? `${processingRowId}:${data.dataUpdatedAt}` : '';
  const [formFor, setFormFor] = useState('');
  useEffect(() => {
    if (!open) {
      setFormFor('');
      setTried(false);
      return;
    }
    if (data.data && !formFor) {
      const taken = new Set(data.data.disputes.filter((d) => d.item_id != null && !d.undone_at).map((d) => d.item_id));
      const first = items?.find((it) => !taken.has(it.id));
      setForm(itemMode
        ? initialItemDisputeForm(first?.id ?? items![0].id, data.data.default_pct_lost)
        : initialRowDisputeForm(data.data.row.remaining, data.data.default_pct_lost));
      setFormFor(loadedFor);
    }
  }, [open, data.data, formFor, loadedFor, itemMode, items]);

  const refreshAll = () => {
    void qc.invalidateQueries({ queryKey: ['processing-workspace', orderId] });
    void qc.invalidateQueries({ queryKey: ['processing-row-detail', orderId] });
    void qc.invalidateQueries({ queryKey: truckSummaryKey(orderId) });
    void qc.invalidateQueries({ queryKey: truckPlanKey(orderId) });
    void qc.invalidateQueries({ queryKey: truckPalletsKey(orderId) });
  };
  const save = useMutation({
    mutationFn: async () => {
      // A phone photo can be 8 MB; shrink it first so the dispute saves quickly on the store Wi-Fi.
      const photos = await Promise.all(rowDisputePhotos(form).map(async (f) => blobToPhotoFile(await shrinkPhoto(f), f.name)));
      return createRowDispute(orderId, rowDisputePayload(processingRowId as number, form), photos);
    },
    onSuccess: (res) => {
      // Only now are drawer photos really used.
      void markPhotosUsed(rowDisputePhotos(form), USED_WHERE);
      qc.setQueryData(rowDisputesKey(orderId, processingRowId as number), res);
      refreshAll();
      onClose();
    },
  });
  const undo = useMutation({
    mutationFn: (id: number) => undoRowDispute(orderId, id),
    onSuccess: (res) => {
      qc.setQueryData(rowDisputesKey(orderId, processingRowId as number), res);
      setForm((f) => ({ ...f, units: String(res.row.remaining) }));
      refreshAll();
    },
  });

  const busy = save.isPending || undo.isPending;
  const disputedItemIds = new Set(
    (data.data?.disputes ?? []).filter((d) => d.item_id != null && !d.undone_at).map((d) => d.item_id as number),
  );
  const openItems = (items ?? []).filter((it) => !disputedItemIds.has(it.id));
  const canDispute = itemMode ? openItems.length > 0 : remaining > 0;
  const pickedItem = itemMode ? openItems.find((it) => it.id === form.itemId) ?? null : null;
  const problems = data.data
    ? [...(itemMode && !pickedItem ? ['Pick which item.'] : []), ...rowDisputeProblems(form, remaining)]
    : [];
  const reasons = (data.data?.reasons ?? []).filter((r) => (itemMode ? r.value !== 'did_not_come' : !NOT_DISPUTED_REASONS.includes(r.value)));
  const notDisputed = form.reason !== '' && NOT_DISPUTED_REASONS.includes(form.reason);
  const bstock = reasons.find((r) => r.value === form.reason)?.bstock;
  const partial = form.reason !== '' && PARTIAL_REASONS.includes(form.reason);
  const photosWanted = needsPhotos(form.reason);
  const photosMax = data.data?.photos_max ?? 6;
  const atStake = disputeRetail(form, data.data?.row.unit_retail ?? null);
  const set = (patch: Partial<RowDisputeForm>) => setForm((f) => ({ ...f, ...patch }));
  const submit = () => {
    setTried(true);
    if (!problems.length) save.mutate();
  };
  const row = data.data?.row;

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} fullScreen={phone} fullWidth maxWidth="sm" aria-labelledby="row-dispute-title">
      <DialogTitle id="row-dispute-title" sx={{ pb: 0.5 }}>
        Dispute row {row?.row_number ?? ''}
        <Typography variant="body2" color="text.secondary" noWrap title={row?.title}>{row?.title ?? ' '}</Typography>
      </DialogTitle>
      <DialogContent>
        {data.isLoading && <Box sx={{ py: 4, textAlign: 'center' }}><CircularProgress size={24} /></Box>}
        {data.isError && <Alert severity="error">{apiErrorMessage(data.error, 'Could not load this row.')}</Alert>}
        {row && (
          <Stack spacing={2} sx={{ pt: 1 }}>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              <Chip size="small" label={`${row.quantity} on the manifest`} />
              <Chip size="small" color={remaining ? 'default' : 'success'} variant="outlined" label={`${remaining} left to process`} />
              {row.disputed > 0 && <Chip size="small" color="warning" variant="outlined" label={`${row.disputed} disputed`} />}
            </Stack>

            {canDispute ? (
              <>
                {itemMode && (
                  <Box>
                    <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>Which item</Typography>
                    <ToggleButtonGroup
                      exclusive
                      value={form.itemId ?? null}
                      onChange={(_, v) => v != null && set({ itemId: v })}
                      size="small"
                      aria-label="Which item"
                      sx={{ display: 'flex', flexWrap: 'wrap', mt: 0.5, '& .MuiToggleButton-root': { textTransform: 'none' } }}
                    >
                      {openItems.map((it) => <ToggleButton key={it.id} value={it.id}>{it.sku || `Item ${it.id}`}</ToggleButton>)}
                    </ToggleButtonGroup>
                  </Box>
                )}
                <Box>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>What happened</Typography>
                  <ToggleButtonGroup
                    exclusive
                    value={form.reason}
                    onChange={(_, v) => v && set({ reason: v })}
                    size="small"
                    sx={{ display: 'flex', flexWrap: 'wrap', mt: 0.5, '& .MuiToggleButton-root': { flex: '1 1 auto', textTransform: 'none' } }}
                  >
                    {reasons.map((r) => <ToggleButton key={r.value} value={r.value}>{r.label}</ToggleButton>)}
                  </ToggleButtonGroup>
                  <Typography data-testid="row-dispute-bstock" variant="body2" sx={{ mt: 0.75 }}>
                    B-Stock sees: <b>{bstock === '' ? 'nothing, not disputed' : bstock || '-'}</b>
                  </Typography>
                </Box>
                <Stack direction="row" spacing={1.5}>
                  {!itemMode && (
                    <TextField
                      label="How many units"
                      value={form.units}
                      onChange={(e) => set({ units: e.target.value })}
                      size="small"
                      inputProps={{ inputMode: 'numeric', 'aria-label': 'How many units' }}
                      helperText={`Up to ${remaining}`}
                      sx={{ width: 150 }}
                    />
                  )}
                  {partial && (
                    <TextField
                      label="Value lost"
                      value={form.pctLost}
                      onChange={(e) => set({ pctLost: e.target.value })}
                      size="small"
                      inputProps={{ inputMode: 'numeric', 'aria-label': 'Value lost' }}
                      InputProps={{ endAdornment: <InputAdornment position="end">%</InputAdornment> }}
                      helperText="Of each unit's value"
                      sx={{ width: 150 }}
                    />
                  )}
                </Stack>
                {photosWanted && (
                  <Box data-testid="row-dispute-photos">
                    <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 1 }}>
                      <AddPhoto
                        multiple
                        max={photosMax - form.photos.length}
                        disabled={busy || form.photos.length >= photosMax}
                        size="small"
                        usedWhere={USED_WHERE}
                        usedOn="save"
                        fileInputTestId="row-dispute-photo"
                        onPhotos={(picked) => setForm((f) => ({ ...f, photos: [...f.photos, ...picked].slice(0, photosMax) }))}
                      />
                      <Typography
                        variant="caption"
                        color={tried && form.photos.length === 0 ? 'warning.main' : 'text.secondary'}
                        sx={{ fontWeight: form.photos.length ? 400 : 700 }}
                      >
                        {form.photos.length
                          ? `${form.photos.length} of up to ${photosMax}. They go to B-Stock with this line.`
                          : 'A photo is needed: show the problem (and the label, if you can).'}
                      </Typography>
                    </Stack>
                    <PickedPhotos
                      photos={form.photos}
                      disabled={busy}
                      onRemove={(index) => setForm((f) => ({ ...f, photos: f.photos.filter((_, i) => i !== index) }))}
                      onChange={(index, file) => setForm((f) => ({ ...f, photos: f.photos.map((old, i) => (i === index ? file : old)) }))}
                    />
                  </Box>
                )}
                <TextField
                  label="Note"
                  placeholder="Optional: what you saw, which pallet"
                  value={form.note}
                  onChange={(e) => set({ note: e.target.value })}
                  size="small"
                  multiline
                  minRows={2}
                />
                <Typography variant="caption" color="text.secondary">
                  {notDisputed
                    ? 'Kept on this truck for us. It does not count in the dispute.'
                    : itemMode
                    ? 'The item stays as it is. Its problem counts in the truck\'s dispute (the header, Close the truck and the B-Stock list). Undo takes it back off.'
                    : 'No product or check-in is made. The units come off what is left to process and count in the truck\'s dispute (the header, Close the truck and the B-Stock list). Undo puts them back.'}
                  {atStake != null ? ` About ${money(atStake)} of manifest retail.` : ''}
                </Typography>
              </>
            ) : (
              <Alert severity="info">
                {itemMode
                  ? 'Every item in this check-in is already disputed. To change one, undo it below.'
                  : 'Nothing is left to process on this row. To change a dispute, undo it below; to dispute items already checked in, use Mark as disputed on the check-in.'}
              </Alert>
            )}

            {tried && problems.length > 0 && <Alert severity="warning">{problems[0]}</Alert>}
            {save.isError && <Alert severity="error">{apiErrorMessage(save.error, 'The dispute was not saved.')}</Alert>}
            {undo.isError && <Alert severity="error">{apiErrorMessage(undo.error, 'Undo did not work.')}</Alert>}

            {data.data && data.data.disputes.length > 0 && (
              <Box>
                <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>Disputes on this row</Typography>
                {data.data.disputes.map((d) => (
                  <DisputeLine key={d.id} d={d} busy={busy} onUndo={() => undo.mutate(d.id)} />
                ))}
              </Box>
            )}
          </Stack>
        )}
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose} disabled={busy}>{canDispute ? 'Cancel' : 'Close'}</Button>
        {canDispute && (
          <Button variant="contained" color="warning" onClick={submit} disabled={busy || !row}
            startIcon={save.isPending ? <CircularProgress size={14} color="inherit" /> : undefined}>
            {notDisputed
              ? `Mark ${pickedItem?.sku || 'item'}`
              : itemMode
              ? `Dispute ${pickedItem?.sku || 'item'}`
              : `Dispute ${form.units.trim() || ''} unit${form.units.trim() === '1' ? '' : 's'}`}
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
}
