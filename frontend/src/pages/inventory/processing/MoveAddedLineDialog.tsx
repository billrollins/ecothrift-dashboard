/**
 * Move an Added line to another order, with its check-ins and items (Dash Update #240, Bill 2026-11-30: "Allow my
 * processors to move a added manifest line and its associated checkins to a diff order"). Pick the order: first the ones
 * being processed now (a check-in in the last 7 days, newest first); the search finds any other open order by number.
 * One Confirm. Server: `services/move_added_line.py`.
 *
 * The list keeps its height whatever is in it, so nothing in the window moves while it loads or is searched.
 */
import { useEffect, useRef, useState } from 'react';
import {
  Alert, Box, Button, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, Radio,
  RadioGroup, TextField, Typography,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { getMoveChoices, type MoveAddedLineResponse } from '../../../api/moveAddedLine.api';
import { apiErrorDetail } from '../../../hooks/useProductSearch';
import { useMoveAddedLine } from '../../../hooks/useProcessingWorkspace';
import type { ProcessingWorkspaceRowDTO } from '../../../types/inventory.types';
import { queueTitleText } from './processingQueueCellText';
import { processingTokens } from './processingTokens';

const LINE_PX = 34;
/** Five orders; more scroll. */
const LIST_PX = 5 * LINE_PX + 2;

export function MoveAddedLineDialog({ orderId, row, onClose, onMoved }: {
  orderId: number;
  /** The Added line to move; null = closed. */
  row: ProcessingWorkspaceRowDTO | null;
  onClose: () => void;
  onMoved: (result: MoveAddedLineResponse) => void;
}) {
  const { enqueueSnackbar } = useSnackbar();
  const move = useMoveAddedLine(orderId);
  const [search, setSearch] = useState('');
  const [wanted, setWanted] = useState('');
  const [pickedId, setPickedId] = useState<number | null>(null);
  const open = row != null;
  // The line stays written while the window fades out.
  const last = useRef(row);
  if (row) last.current = row;
  const line = last.current;
  const lineId = line?.processing_row_id ?? null;

  // A fresh window each time it opens.
  useEffect(() => {
    if (!open) return;
    setSearch('');
    setWanted('');
    setPickedId(null);
  }, [open, lineId]);
  useEffect(() => {
    const t = window.setTimeout(() => setWanted(search.trim()), 200);
    return () => window.clearTimeout(t);
  }, [search]);

  const choices = useQuery({
    queryKey: ['move-added-line', orderId, lineId, wanted],
    queryFn: ({ signal }) => getMoveChoices(orderId, lineId as number, wanted, signal),
    enabled: open && lineId != null,
    staleTime: 0,
    gcTime: 0,
    // While a search is on its way the list stays; another line's list never shows here.
    placeholderData: (prev, prevQuery) => (prevQuery?.queryKey[2] === lineId ? prev : undefined),
  });
  const orders = choices.data?.orders ?? [];
  // Only what is on screen can be confirmed: a pick the search took off the list is no pick.
  const picked = orders.find((o) => o.id === pickedId) ?? null;
  const problem = choices.isError ? apiErrorDetail(choices.error, 'Could not load the orders.') : choices.data?.blocked || '';
  const busy = move.isPending;

  async function confirm() {
    if (!open || lineId == null || !picked || busy) return;
    try {
      onMoved(await move.mutateAsync({ processingRowId: lineId, toOrderId: picked.id }));
    } catch (err) {
      enqueueSnackbar(apiErrorDetail(err, 'Could not move the line.'), { variant: 'error' });
    }
  }

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} maxWidth="xs" fullWidth disableRestoreFocus>
      <DialogTitle sx={{ fontWeight: 900, pb: 0.5 }}>Move to another order</DialogTitle>
      <DialogContent>
        <Typography variant="body2" color="text.secondary" noWrap sx={{ mb: 1.25 }}>
          {line ? `Row ${line.rowNum} · ${queueTitleText(line)} · ${(line.qtyDispositioned ?? 0).toLocaleString()} checked in` : ''}
        </Typography>
        <TextField
          size="small"
          fullWidth
          autoFocus
          label="Order number"
          value={search}
          disabled={busy}
          onChange={(e) => setSearch(e.target.value)}
          slotProps={{ htmlInput: { autoComplete: 'off', spellCheck: false } }}
        />
        <Typography variant="caption" component="div" sx={{ mt: 1, mb: 0.25, fontWeight: 800, color: processingTokens.textMute }}>
          {wanted ? 'Open orders' : 'Being processed now'}
        </Typography>
        <Box
          data-testid="move-orders"
          sx={{ height: LIST_PX, overflowY: 'auto', border: 1, borderColor: processingTokens.border, borderRadius: 1 }}
        >
          {problem ?
            <Alert severity="warning" sx={{ borderRadius: 0 }}>{problem}</Alert>
          : choices.isPending ?
            <Box sx={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <CircularProgress size={22} />
            </Box>
          : !orders.length ?
            <Typography variant="body2" color="text.secondary" sx={{ p: 1.25 }}>
              {wanted ? 'No other open order has that number.' : 'No other order has check-ins in the last 7 days.'}
            </Typography>
          : <RadioGroup
              aria-label="Order"
              value={picked ? String(picked.id) : ''}
              onChange={(e) => setPickedId(Number(e.target.value))}
            >
              {orders.map((o) => (
                <FormControlLabel
                  key={o.id}
                  value={String(o.id)}
                  disabled={busy}
                  control={<Radio size="small" sx={{ p: 0.75 }} />}
                  label={
                    <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 1, minWidth: 0 }}>
                      <Typography component="span" noWrap sx={{ flexShrink: 0, fontFamily: processingTokens.monoFontFamily, fontSize: '0.8125rem', fontWeight: 800 }}>
                        {o.order_number}
                      </Typography>
                      <Typography component="span" noWrap sx={{ minWidth: 0, fontSize: '0.8125rem', color: 'text.secondary' }}>
                        {o.vendor}
                      </Typography>
                    </Box>
                  }
                  slotProps={{ typography: { noWrap: true, sx: { minWidth: 0 } } }}
                  sx={{
                    mx: 0,
                    px: 0.5,
                    height: LINE_PX,
                    minWidth: 0,
                    bgcolor: picked?.id === o.id ? processingTokens.rowSelected : 'transparent',
                    '&:hover': { bgcolor: picked?.id === o.id ? processingTokens.rowSelected : processingTokens.rowHover },
                  }}
                />
              ))}
            </RadioGroup>
          }
        </Box>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose} disabled={busy}>Cancel</Button>
        <Button variant="contained" disabled={!picked || busy} onClick={() => void confirm()}>Confirm</Button>
      </DialogActions>
    </Dialog>
  );
}
