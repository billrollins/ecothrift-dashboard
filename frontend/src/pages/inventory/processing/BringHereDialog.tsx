/**
 * Bring here (Dash Update #252, Bill 2026-12-07): a scanned item is on another order (MISFIT or the wrong truck). Its
 * Added line comes to this order with its check-ins and items, either as an Added line or onto one of this order's
 * manifest lines. Likely lines (the item's product attached) are listed first; the search finds any other manifest line
 * of this order. One Confirm. Server: `services/bring_here.py`, the move is #240's.
 *
 * The list keeps its height whatever is in it, so nothing in the window moves while it loads or is searched.
 */
import { useEffect, useRef, useState } from 'react';
import {
  Alert, Box, Button, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, Radio,
  RadioGroup, TextField, Typography,
} from '@mui/material';
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { Link as RouterLink } from 'react-router-dom';
import { useSnackbar } from 'notistack';
import { getBringHere, type BringHereLine, type BringHereLocate, type BringHereResponse } from '../../../api/moveAddedLine.api';
import { apiErrorDetail } from '../../../hooks/useProductSearch';
import { useBringHere } from '../../../hooks/useProcessingWorkspace';
import { processingTokens } from './processingTokens';

const LINE_PX = 34;
/** Add line plus five lines; more scroll. */
const LIST_PX = 6 * LINE_PX + 2;
const ADD_LINE = 'add';

type Found = Extract<BringHereLocate, { found: true }>;

function lineLabel(l: BringHereLine): string {
  return `Line ${l.row_number} · ${l.title || 'No title'} · ${l.checked_in.toLocaleString()} of ${l.quantity.toLocaleString()} in`;
}

export function BringHereDialog({ orderId, orderNumber, located, onClose, onBrought }: {
  orderId: number;
  orderNumber: string;
  /** The scanned item, found on another order; null = closed. */
  located: Found | null;
  onClose: () => void;
  onBrought: (result: BringHereResponse) => void;
}) {
  const { enqueueSnackbar } = useSnackbar();
  const bring = useBringHere(orderId);
  const [search, setSearch] = useState('');
  const [wanted, setWanted] = useState('');
  const [picked, setPicked] = useState<string>(ADD_LINE);
  const open = located != null;
  // The item stays written while the window fades out.
  const last = useRef(located);
  if (located) last.current = located;
  const found = last.current;
  const sku = found?.sku ?? '';

  useEffect(() => {
    if (!open) return;
    setSearch('');
    setWanted('');
    setPicked(ADD_LINE);
  }, [open, sku]);
  useEffect(() => {
    const t = window.setTimeout(() => setWanted(search.trim()), 200);
    return () => window.clearTimeout(t);
  }, [search]);

  const blocked = found?.bring_blocked ?? '';
  // Nothing typed: the likely lines came with the scan. Typed: this order's manifest lines with those words.
  const searched = useQuery({
    queryKey: ['bring-here-lines', orderId, sku, wanted],
    queryFn: ({ signal }) => getBringHere(orderId, sku, wanted, signal),
    enabled: open && !blocked && wanted !== '',
    staleTime: 0,
    gcTime: 0,
    placeholderData: keepPreviousData,
  });
  const lines: BringHereLine[] =
    wanted === '' ? found?.lines ?? []
    : searched.data && searched.data.found ? searched.data.lines
    : [];
  // Only what is on screen can be confirmed: a pick the search took off the list falls back to Add line.
  const pickedLine = lines.find((l) => String(l.processing_row_id) === picked) ?? null;
  const choice = pickedLine ? String(pickedLine.processing_row_id) : ADD_LINE;
  const busy = bring.isPending;
  const where = found?.line
    ? `${found.order.order_number}, line ${found.line.row_number}${found.line.row_kind === 'added' ? ' (Added)' : ''}`
    : found?.order.order_number ?? '';

  async function confirm() {
    if (!open || blocked || busy) return;
    try {
      onBrought(await bring.mutateAsync({ sku, joinProcessingRowId: pickedLine?.processing_row_id ?? null }));
    } catch (err) {
      enqueueSnackbar(apiErrorDetail(err, 'Could not bring it here.'), { variant: 'error' });
    }
  }

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} maxWidth="sm" fullWidth disableRestoreFocus>
      <DialogTitle sx={{ fontWeight: 900, pb: 0.5 }}>Bring here</DialogTitle>
      <DialogContent>
        <Typography variant="body2" noWrap sx={{ fontWeight: 800 }}>
          {found ? `${found.sku} · ${found.item.title || 'No title'}${found.item.price ? ` · Price $${found.item.price}` : ''}` : ''}
        </Typography>
        <Typography variant="body2" color="text.secondary" noWrap sx={{ mb: 1.25 }}>
          {found?.line
            ? `On ${where} · ${found.line.checked_in.toLocaleString()} checked in on that line, all come along`
            : `On ${where}`}
        </Typography>
        {blocked ?
          <Alert severity="warning">{blocked}</Alert>
        : <>
            <TextField
              size="small"
              fullWidth
              autoFocus
              label={`Find a manifest line on ${orderNumber}`}
              value={search}
              disabled={busy}
              onChange={(e) => setSearch(e.target.value)}
              slotProps={{ htmlInput: { autoComplete: 'off', spellCheck: false } }}
            />
            <Typography variant="caption" component="div" sx={{ mt: 1, mb: 0.25, fontWeight: 800, color: processingTokens.textMute }}>
              {wanted ? 'Manifest lines found' : 'Likely manifest lines'}
            </Typography>
            <Box
              data-testid="bring-here-lines"
              sx={{ height: LIST_PX, overflowY: 'auto', border: 1, borderColor: processingTokens.border, borderRadius: 1 }}
            >
              <RadioGroup aria-label="Where it goes" value={choice} onChange={(e) => setPicked(e.target.value)}>
                {[
                  { value: ADD_LINE, text: `Add line (a new line at the end of ${orderNumber})` },
                  ...lines.map((l) => ({ value: String(l.processing_row_id), text: lineLabel(l) })),
                ].map((o) => (
                  <FormControlLabel
                    key={o.value}
                    value={o.value}
                    disabled={busy}
                    control={<Radio size="small" sx={{ p: 0.75 }} />}
                    label={o.text}
                    slotProps={{ typography: { noWrap: true, sx: { minWidth: 0, fontSize: '0.8125rem' } } }}
                    sx={{
                      mx: 0,
                      px: 0.5,
                      height: LINE_PX,
                      minWidth: 0,
                      bgcolor: choice === o.value ? processingTokens.rowSelected : 'transparent',
                      '&:hover': { bgcolor: choice === o.value ? processingTokens.rowSelected : processingTokens.rowHover },
                    }}
                  />
                ))}
              </RadioGroup>
              {wanted && searched.isFetching && !lines.length ?
                <Box sx={{ display: 'flex', justifyContent: 'center', py: 1 }}><CircularProgress size={18} /></Box>
              : !lines.length ?
                <Typography variant="body2" color="text.secondary" sx={{ px: 1.25, py: 0.75 }}>
                  {wanted ? 'No manifest line here has those words.' : 'No manifest line here has this product. Search above, or Add line.'}
                </Typography>
              : null}
            </Box>
          </>
        }
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        {found?.line && found.order.id != null ?
          <Button
            component={RouterLink}
            to={`/inventory/processing/${found.order.id}?row=${found.line.processing_row_id}`}
            disabled={busy}
            sx={{ mr: 'auto' }}
          >
            Open it there
          </Button>
        : null}
        <Button onClick={onClose} disabled={busy}>Cancel</Button>
        {blocked ? null : (
          <Button variant="contained" onClick={() => void confirm()} disabled={busy}>
            Bring here
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
}
