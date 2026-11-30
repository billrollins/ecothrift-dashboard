import { useEffect, useRef, useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Alert, Box, Button, MenuItem, Paper, TextField, Typography } from '@mui/material';
import { useSnackbar } from 'notistack';
import {
  BSTOCK_DISPUTE_STATUSES,
  updateBStockDispute,
  type BStockDisputeDetailDTO,
  type BStockDisputePatch,
  type BStockDisputeStatus,
} from '../../../api/bstockDisputes.api';
import { ConfirmDialog } from '../../../components/common/ConfirmDialog';
import { formatCurrency } from '../../../utils/format';
import { activityText, detailKey } from './bstockDisputeDisplay';

function errDetail(err: unknown, fallback: string): string {
  return (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || fallback;
}

/** The link and note for B-Stock, the status, and what B-Stock answered. Filing freezes the lines. */
export function BStockDisputeFiling({ orderId, dispute }: { orderId: number; dispute: BStockDisputeDetailDTO }) {
  const { enqueueSnackbar } = useSnackbar();
  const qc = useQueryClient();
  const [bid, setBid] = useState(dispute.bstock_dispute_id);
  const [note, setNote] = useState(dispute.note || dispute.suggested_note);
  const [refund, setRefund] = useState(dispute.refund_received ?? '');
  const [confirmStatus, setConfirmStatus] = useState<BStockDisputeStatus | null>(null);

  useEffect(() => {
    setBid(dispute.bstock_dispute_id);
    setRefund(dispute.refund_received ?? '');
  }, [dispute.bstock_dispute_id, dispute.refund_received]);

  // The suggested note follows the lines kept; a note somebody is writing is left alone.
  const shown = dispute.note || dispute.suggested_note;
  const lastShown = useRef(shown);
  useEffect(() => {
    const was = lastShown.current;
    lastShown.current = shown;
    setNote((now) => (now === was ? shown : now));
  }, [shown]);

  const save = useMutation({
    mutationFn: async (body: BStockDisputePatch) => (await updateBStockDispute(orderId, dispute.id, body)).data,
    onSuccess: (fresh) => {
      qc.setQueryData<BStockDisputeDetailDTO>(detailKey(orderId, dispute.id), (d) => (d ? { ...d, ...fresh } : d));
      for (const queryKey of [['bstock-dispute', orderId], ['bstock-disputes', orderId], ['truck-finalize', orderId], ['truck-close', orderId]]) {
        void qc.invalidateQueries({ queryKey });
      }
      setConfirmStatus(null);
      enqueueSnackbar('Saved.', { variant: 'success' });
    },
    onError: (err) => enqueueSnackbar(errDetail(err, 'Could not save.'), { variant: 'error' }),
  });

  const copy = (text: string, what: string) => {
    void navigator.clipboard?.writeText(text).then(
      () => enqueueSnackbar(`${what} copied.`, { variant: 'success' }),
      () => enqueueSnackbar(`Could not copy the ${what.toLowerCase()}.`, { variant: 'warning' }),
    );
  };

  const dirty =
    bid !== dispute.bstock_dispute_id || note !== (dispute.note || '') || refund !== (dispute.refund_received ?? '');

  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
      <Box sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 1, mb: 1.5 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 800, flex: 1 }}>File it on B-Stock</Typography>
        <TextField
          select
          size="small"
          label="Status"
          value={dispute.status}
          onChange={(e) => setConfirmStatus(e.target.value as BStockDisputeStatus)}
          sx={{ width: { xs: '100%', sm: 180 } }}
        >
          {BSTOCK_DISPUTE_STATUSES.map((s) => (
            <MenuItem key={s.value} value={s.value}>
              {s.label}
            </MenuItem>
          ))}
        </TextField>
      </Box>

      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, alignItems: 'center', mb: 1.5 }}>
        <TextField size="small" label="Link for B-Stock" value={dispute.url} InputProps={{ readOnly: true }} sx={{ flex: 1, minWidth: { xs: '100%', sm: 280 } }} />
        <Button onClick={() => copy(dispute.url, 'Link')}>Copy link</Button>
      </Box>

      <TextField
        label="Note for B-Stock (their Additional information box)"
        value={note}
        onChange={(e) => setNote(e.target.value)}
        multiline
        minRows={2}
        fullWidth
        size="small"
        sx={{ mb: 1 }}
      />
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, alignItems: 'center', mb: 1 }}>
        <Button size="small" onClick={() => copy(note, 'Note')}>
          Copy note
        </Button>
        <Button size="small" onClick={() => setNote(dispute.suggested_note)}>
          Use suggested note
        </Button>
        <Box sx={{ flex: 1 }} />
        <TextField size="small" label="B-Stock dispute ID" value={bid} onChange={(e) => setBid(e.target.value)} sx={{ width: { xs: '100%', sm: 190 } }} />
        <TextField size="small" label="Refund received $" value={refund} onChange={(e) => setRefund(e.target.value.trim())} sx={{ width: { xs: 'calc(100% - 88px)', sm: 150 } }} />
        <Button
          variant="contained"
          disabled={!dirty || save.isPending}
          onClick={() => save.mutate({ bstock_dispute_id: bid, note, refund_received: refund === '' ? null : refund })}
        >
          Save
        </Button>
      </Box>

      <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
        Dispute value {formatCurrency(dispute.refund_expected)}
        {dispute.filed_at ? ` · filed ${new Date(dispute.filed_at).toLocaleDateString()}` : ''}
        {dispute.closed_at ? ` · closed ${new Date(dispute.closed_at).toLocaleDateString()}` : ''}
      </Typography>
      <Alert severity={dispute.activity.outside_views > 0 ? 'success' : 'info'} sx={{ mt: 1 }}>
        {activityText(dispute.activity)}
      </Alert>

      <ConfirmDialog
        open={confirmStatus != null}
        title={confirmStatus === 'filed' && dispute.status === 'draft' ? 'File this dispute?' : 'Change the status?'}
        message={
          confirmStatus === 'draft'
            ? 'Back to draft: the lines go live again (for a new manifest from B-Stock or a fix on our side).'
            : dispute.status === 'draft'
              ? `This freezes the ${dispute.line_count} lines and totals on B-Stock's page as they are now.`
              : `Set the status to ${BSTOCK_DISPUTE_STATUSES.find((s) => s.value === confirmStatus)?.label ?? ''}.`
        }
        confirmLabel="Yes"
        severity="info"
        loading={save.isPending}
        onConfirm={() => confirmStatus && save.mutate({ status: confirmStatus })}
        onCancel={() => setConfirmStatus(null)}
      />
    </Paper>
  );
}
