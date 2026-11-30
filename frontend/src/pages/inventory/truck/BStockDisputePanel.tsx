import { Link as RouterLink } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Box, Button, Chip, Paper, Typography } from '@mui/material';
import { useSnackbar } from 'notistack';
import { getBStockDisputes, startBStockDispute } from '../../../api/bstockDisputes.api';
import { formatCurrency } from '../../../utils/format';
import { unitsText } from './truckFinalizeDisplay';

function errDetail(err: unknown, fallback: string): string {
  return (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || fallback;
}

/** The truck's B-Stock disputes: what each is worth, and the way into it. */
export function BStockDisputePanel({ orderId }: { orderId: number }) {
  const { enqueueSnackbar } = useSnackbar();
  const qc = useQueryClient();
  const key = ['bstock-disputes', orderId] as const;
  const { data } = useQuery({
    queryKey: key,
    queryFn: async () => (await getBStockDisputes(orderId)).data.disputes,
  });
  const start = useMutation({
    mutationFn: async () => (await startBStockDispute(orderId)).data.disputes,
    onSuccess: (rows) => qc.setQueryData(key, rows),
    onError: (err) => enqueueSnackbar(errDetail(err, 'Could not start the dispute.'), { variant: 'error' }),
  });

  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 800, flex: 1 }}>
          B-Stock dispute
        </Typography>
        <Button variant="outlined" disabled={start.isPending} onClick={() => start.mutate()}>
          {data && data.length > 0 ? 'Start another' : 'Start dispute'}
        </Button>
      </Box>
      {(data ?? []).map((d) => (
        <Box key={d.id} sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 1.5, py: 0.75 }}>
          <Chip label={d.status_label} color={d.status === 'refunded' ? 'success' : d.status === 'draft' ? 'default' : 'primary'} />
          <Typography sx={{ flex: 1, minWidth: 260 }}>
            {unitsText(d.totals.claimed_units)} units · {formatCurrency(d.totals.claimed_retail)} disputed retail · <b>{formatCurrency(d.refund_expected)}</b>
          </Typography>
          <Button variant="contained" component={RouterLink} to={`/inventory/orders/${orderId}/dispute/${d.id}`}>
            Open the dispute
          </Button>
        </Box>
      ))}
    </Paper>
  );
}
