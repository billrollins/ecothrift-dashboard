/**
 * Pricing standards (Dash Update #180, owner 2026-11-16). Managers and the owner.
 *
 * - **Sat 60 days:** commodities still on the shelf after the sit days: was it a commodity?
 * - **Price a truck:** an order's lines not yet checked in that the commodity standard prices; Apply writes them.
 *
 * The Deep stock markdown step is retired (#257, Bill 12-07: nothing is ever marked down; a Price only drops through
 * ThriftBucks). Deep stock is priced at Preprocessing instead (Type x Few/Deep).
 *
 * Numbers are owner settings (Settings → Inventory). Server: `apps/inventory/services/pricing_standards.py`.
 */
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Alert, Box, Button, Checkbox, LinearProgress, MenuItem,
  Stack, Tab, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Tabs, TextField, Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { PageHeader } from '../../components/common/PageHeader';
import {
  applyTruck, getSat, getTruck, getTrucks, markProductStandard, pct, type Standards,
} from '../../api/pricingStandards.api';
import { formatCurrency } from '../../utils/format';

type TabId = 'sat' | 'truck';

const money = (v: string | null | undefined) => (v == null ? '' : formatCurrency(v));

/** The defaults (the server's SETTINGS), so the rules line is there from the first paint and nothing moves. */
const DEFAULT_STANDARDS: Standards = {
  name_share: 0.65, store_share: 0.55, sit_days: 60,
};

function rulesLine(s: Standards = DEFAULT_STANDARDS): string {
  return `Commodity ${pct(s.name_share)} name brand, ${pct(s.store_share)} store brand, never marked down`;
}

export default function PricingStandardsPage() {
  const [params, setParams] = useSearchParams();
  const tab = (params.get('tab') === 'truck' ? 'truck' : 'sat') as TabId;
  const sat = useQuery({ queryKey: ['pricing-standards', 'sat'], queryFn: async () => (await getSat()).data });
  const s = sat.data?.standards;
  return (
    <Box sx={{ maxWidth: 1400 }}>
      <PageHeader title="Pricing standards" dense subtitle={rulesLine(s)} />
      <Tabs value={tab} variant="scrollable" allowScrollButtonsMobile
        onChange={(_e, v: TabId) => setParams(v === 'sat' ? {} : { tab: v }, { replace: true })}
        sx={{ mb: 1, minHeight: 36, '& .MuiTab-root': { minHeight: 36 } }}>
        <Tab value="sat" label={`Sat ${s?.sit_days ?? 60} days`} />
        <Tab value="truck" label="Price a truck" />
      </Tabs>
      {tab === 'sat' && <SatTab />}
      {tab === 'truck' && <TruckTab />}
    </Box>
  );
}

function SatTab() {
  const qc = useQueryClient();
  const sat = useQuery({ queryKey: ['pricing-standards', 'sat'], queryFn: async () => (await getSat()).data });
  const unmark = useMutation({
    mutationFn: async (productId: number) => (await markProductStandard(productId, 'no')).data,
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['pricing-standards'] }),
  });
  const rows = sat.data?.results;
  if (sat.isLoading) return <LinearProgress />;
  if (!rows?.length) return <Typography variant="body2" color="text.secondary">No commodity has sat {sat.data?.standards.sit_days ?? 60} days.</Typography>;
  return (
    <TableContainer sx={{ overflowX: 'auto' }}>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Product</TableCell>
            <TableCell>Marked</TableCell>
            <TableCell align="right">Units that sat</TableCell>
            <TableCell align="right">Oldest</TableCell>
            <TableCell align="right">Tags</TableCell>
            <TableCell />
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((r) => (
            <TableRow key={r.product_id}>
              <TableCell sx={{ maxWidth: 360 }}>
                <Typography variant="body2" noWrap title={r.title}>{r.title}</Typography>
                <Typography variant="caption" color="text.secondary">{[r.brand, r.product_number].filter(Boolean).join(' · ')}</Typography>
              </TableCell>
              <TableCell>{r.standard === 'store_brand' ? 'Store brand' : 'Name brand'}</TableCell>
              <TableCell align="right">{r.units}</TableCell>
              <TableCell align="right">{r.oldest_days} days</TableCell>
              <TableCell align="right">{money(r.price_total)}</TableCell>
              <TableCell align="right">
                <Button size="small" disabled={unmark.isPending} onClick={() => unmark.mutate(r.product_id)}>Not a commodity</Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

function TruckTab() {
  const qc = useQueryClient();
  const { enqueueSnackbar } = useSnackbar();
  const [poId, setPoId] = useState<number | ''>('');
  const [skip, setSkip] = useState<Set<number>>(new Set());
  const trucks = useQuery({ queryKey: ['pricing-standards', 'trucks'], queryFn: async () => (await getTrucks()).data.results });
  const truck = useQuery({
    queryKey: ['pricing-standards', 'truck', poId],
    queryFn: async () => (await getTruck(poId as number)).data,
    enabled: poId !== '',
  });
  const rows = truck.data?.rows ?? [];
  const picked = rows.filter((r) => r.changes && !skip.has(r.id));
  const apply = useMutation({
    mutationFn: async () => (await applyTruck(poId as number, picked.map((r) => r.id))).data,
    onSuccess: (d) => {
      void qc.invalidateQueries({ queryKey: ['pricing-standards', 'truck', poId] });
      setSkip(new Set());
      enqueueSnackbar(`${d.priced} line${d.priced === 1 ? '' : 's'} priced; ${d.confirmed} product${d.confirmed === 1 ? '' : 's'} marked commodity.`, { variant: 'success' });
    },
    onError: (e: { response?: { data?: { detail?: string } } }) =>
      enqueueSnackbar(e.response?.data?.detail ?? 'Nothing was priced.', { variant: 'error' }),
  });
  return (
    <>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ alignItems: { sm: 'center' }, mb: 1 }}>
        <TextField select size="small" label="Order" value={poId} sx={{ minWidth: 320 }}
          onChange={(e) => { setPoId(Number(e.target.value)); setSkip(new Set()); }}>
          {(trucks.data ?? []).map((t) => (
            <MenuItem key={t.id} value={t.id}>
              {t.order_number} · {t.vendor} · {t.open_rows} lines not checked in
            </MenuItem>
          ))}
        </TextField>
        <Box sx={{ flex: 1 }} />
        <Button size="small" variant="contained" disabled={picked.length === 0 || apply.isPending} onClick={() => apply.mutate()}>
          Price {picked.length || ''} line{picked.length === 1 ? '' : 's'}
        </Button>
      </Stack>
      {truck.isFetching && <LinearProgress />}
      {poId !== '' && truck.data && rows.length === 0 && (
        <Alert severity="info">No line on this order is a commodity, or every one is checked in.</Alert>
      )}
      {rows.length > 0 && (
        <TableContainer sx={{ overflowX: 'auto' }}>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell padding="checkbox" />
                <TableCell align="right">#</TableCell>
                <TableCell>Line</TableCell>
                <TableCell align="right">Qty</TableCell>
                <TableCell align="right">Retail</TableCell>
                <TableCell align="right">Price now</TableCell>
                <TableCell align="right">Standard</TableCell>
                <TableCell>Commodity</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {rows.map((r) => (
                <TableRow key={r.id} sx={{ opacity: r.changes ? 1 : 0.6 }}>
                  <TableCell padding="checkbox">
                    {r.changes ? (
                      <Checkbox size="small" checked={!skip.has(r.id)} inputProps={{ 'aria-label': `Price line ${r.row_number}` }}
                        onChange={() => setSkip((s) => { const n = new Set(s); if (n.has(r.id)) n.delete(r.id); else n.add(r.id); return n; })} />
                    ) : null}
                  </TableCell>
                  <TableCell align="right">{r.row_number}</TableCell>
                  <TableCell sx={{ maxWidth: 380 }}><Typography variant="body2" noWrap title={r.title}>{r.title}</Typography></TableCell>
                  <TableCell align="right">{r.quantity}</TableCell>
                  <TableCell align="right">{money(r.retail)}</TableCell>
                  <TableCell align="right">{money(r.price_now)}</TableCell>
                  <TableCell align="right" sx={{ fontWeight: 700 }}>{money(r.price)}</TableCell>
                  <TableCell>
                    {r.standard === 'store_brand' ? 'Store brand' : 'Name brand'}
                    <Typography variant="caption" color="text.secondary" component="div">
                      {r.source === 'product' ? 'marked' : 'suggested'}
                    </Typography>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </>
  );
}
