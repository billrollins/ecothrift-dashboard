import { useState } from 'react';
import { useIsMutating, useMutation, useQueryClient } from '@tanstack/react-query';
import { Box, Button, Dialog, IconButton, Link, Paper, Typography } from '@mui/material';
import { useSnackbar } from 'notistack';
import { RowDisputeDialog } from '../processing/RowDisputeDialog';
import { setBStockDisputeLine, type BStockDisputeDetailDTO } from '../../../api/bstockDisputes.api';
import { IconClose as Close } from '../../../icons/ecoIcons';
import { formatCurrency } from '../../../utils/format';
import { bstockViewPath, detailKey, withRow } from './bstockDisputeDisplay';
import { BStockDisputeTable } from './BStockDisputeTable';
import type { DisputeRow } from './disputeTable';
import { unitsText } from './truckFinalizeDisplay';

/**
 * Edit a dispute (Dash Update #238): B-Stock's own page (summary, manifest, photos) plus one button per disputed line.
 * A removed line greys out in its place; nothing on the screen moves.
 */
export function BStockDisputeEditor({ orderId, dispute }: { orderId: number; dispute: BStockDisputeDetailDTO }) {
  const { enqueueSnackbar } = useSnackbar();
  const qc = useQueryClient();
  const [seeing, setSeeing] = useState(false);
  const [marking, setMarking] = useState<number | null>(null);
  const key = detailKey(orderId, dispute.id);
  const mutationKey = ['bstock-dispute-line', orderId] as const;
  const pending = useIsMutating({ mutationKey });

  const put = (fn: (d: BStockDisputeDetailDTO) => BStockDisputeDetailDTO) =>
    qc.setQueryData<BStockDisputeDetailDTO>(key, (d) => (d ? fn(d) : d));

  const move = useMutation({
    mutationKey,
    // One after another, so quick clicks land in the order they were made.
    scope: { id: `bstock-dispute-${dispute.id}` },
    mutationFn: async ({ row, removed }: { row: DisputeRow; removed: boolean }) =>
      (await setBStockDisputeLine(orderId, dispute.id, { manifest_row_id: row.manifestRowId as number, issue: 'all', removed })).data,
    onMutate: async ({ row, removed }) => {
      await qc.cancelQueries({ queryKey: key });
      put((d) => withRow(d, row.line, removed));
    },
    onError: (err, { row, removed }) => {
      put((d) => withRow(d, row.line, !removed));
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(detail || 'Could not change the line.', { variant: 'error' });
    },
    onSettled: (fresh) => {
      // Only the last of a run of clicks takes the server's copy, so a line clicked meanwhile does not flip back.
      if (qc.isMutating({ mutationKey }) > 1) return;
      if (fresh) put((d) => ({ ...d, ...fresh }));
      for (const queryKey of [['bstock-disputes', orderId], ['truck-finalize', orderId], ['truck-close', orderId], ['order-card', orderId]]) {
        void qc.invalidateQueries({ queryKey });
      }
    },
  });

  const t = dispute.totals;
  const mark = marking == null ? null : dispute.happened.find((h) => h.row_number === marking) ?? null;

  return (
    <Box aria-busy={pending > 0}>
      <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 800, flex: 1 }}>Summary</Typography>
          <Button variant="contained" onClick={() => setSeeing(true)}>B-Stock view</Button>
        </Box>
        <Box sx={{ display: 'grid', gap: 1.5, alignItems: 'start', gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', md: 'repeat(5, minmax(0, 1fr)) minmax(0, 2.2fr)' } }}>
          <Fact label="Price paid" value={formatCurrency(t.price_paid)} />
          <Fact label="Manifest retail" value={formatCurrency(t.manifest_retail)} sub={`${unitsText(t.manifest_units)} units`} />
          <Fact label="Disputed units" value={unitsText(t.claimed_units)} id="units" />
          <Fact label="Disputed retail" value={formatCurrency(t.claimed_retail)} id="retail" />
          <Fact label="Disputed %" value={t.claimed_pct == null ? '-' : `${t.claimed_pct.toFixed(1)}%`} id="pct" />
          <Fact label="Dispute value" value={formatCurrency(t.dispute_value)} sub={t.dispute_sum || '-'} id="value" strong />
        </Box>
      </Paper>

      <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 800, mb: 1 }}>Manifest</Typography>
        <BStockDisputeTable
          manifest={dispute.manifest} lines={dispute.lines} happened={dispute.happened} editable={!dispute.frozen}
          onMove={(row, removed) => move.mutate({ row, removed })}
          onMark={setMarking}
        />
      </Paper>

      <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 800, mb: 1 }}>Photos</Typography>
        {dispute.photo_groups.map((g, n) => (
          <Box key={`${n}-${g.title}`} sx={{ mb: 2 }}>
            <Typography sx={{ fontSize: 13, fontWeight: 700, mb: 0.5 }}>{g.title}</Typography>
            <Box sx={{ display: 'grid', gap: 1, gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))' }}>
              {g.photos.map((p) => (
                <Link key={`${p.kind}-${p.id}`} href={p.url ?? undefined} target="_blank" rel="noopener" underline="hover" sx={{ fontSize: 12, color: 'text.secondary' }}>
                  <Box component="img" src={p.thumb_url ?? ''} alt={p.caption} loading="lazy" sx={{ display: 'block', width: '100%', aspectRatio: '4 / 3', objectFit: 'cover', borderRadius: 1, border: 1, borderColor: 'divider', bgcolor: 'grey.100' }} />
                  {p.label}
                </Link>
              ))}
            </Box>
          </Box>
        ))}
        {dispute.photo_groups.length === 0 ? <Typography variant="body2" color="text.secondary">No photos on file.</Typography> : null}
      </Paper>

      {/* One record: the same window as Processing. Its reasons map to what B-Stock sees. */}
      <RowDisputeDialog
        open={mark != null && mark.processing_row_id != null}
        orderId={orderId}
        processingRowId={mark?.processing_row_id ?? null}
        items={mark && !mark.left && mark.items.length > 0 ? mark.items : undefined}
        onClose={() => {
          setMarking(null);
          for (const queryKey of [key, ['bstock-disputes', orderId], ['truck-finalize', orderId], ['truck-close', orderId]]) {
            void qc.invalidateQueries({ queryKey });
          }
        }}
      />

      {/* The very page B-Stock opens, full screen, nothing around it but the X. */}
      <Dialog fullScreen open={seeing} onClose={() => setSeeing(false)}>
        <Box component="iframe" title="B-Stock view" src={bstockViewPath(dispute.url)} sx={{ border: 0, width: '100%', height: '100%' }} />
        <IconButton
          aria-label="Close B-Stock view" onClick={() => setSeeing(false)}
          sx={{ position: 'fixed', top: 12, right: 28, bgcolor: 'background.paper', border: 1, borderColor: 'divider', boxShadow: 2, '&:hover': { bgcolor: 'grey.200' } }}
        >
          <Close />
        </IconButton>
      </Dialog>
    </Box>
  );
}

function Fact({ label, value, sub, strong, id }: { label: string; value: string; sub?: string; strong?: boolean; id?: string }) {
  return (
    <Box data-testid={id ? `dispute-${id}` : undefined} sx={{ minWidth: 0, minHeight: 64 }}>
      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', fontWeight: 800, textTransform: 'uppercase', fontSize: '0.62rem' }}>
        {label}
      </Typography>
      <Typography sx={{ fontSize: strong ? 22 : 18, lineHeight: 1.2, fontWeight: strong ? 900 : 700, fontVariantNumeric: 'tabular-nums', color: strong ? 'success.main' : undefined }}>
        {value}
      </Typography>
      {sub ? <Typography noWrap sx={{ fontSize: 13, color: 'text.secondary', fontVariantNumeric: 'tabular-nums' }}>{sub}</Typography> : null}
    </Box>
  );
}
