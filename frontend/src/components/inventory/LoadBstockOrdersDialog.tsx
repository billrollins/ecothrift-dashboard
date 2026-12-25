import { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Checkbox,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import { useQueryClient } from '@tanstack/react-query';
import { createBstockOrderPo, fetchBstockOrders } from '../../api/buying.api';
import type { BstockOrder, BstockOrdersPreview } from '../../types/buying.types';
import { IconClose as Close, IconOpenExternal as OpenInNew } from '../../icons/ecoIcons';
import {
  BSTOCK_LOGIN_URL,
  onBstockLogin,
  rememberBstockReturn,
} from '../../pages/routines/runners/bstockHandoff';

type ApiError = { response?: { status?: number; data?: { detail?: string; code?: string } } };

type RowState = { status: 'made' | 'skipped' | 'failed'; poId?: number | null; note?: string };

const CONDITION_LABEL: Record<string, string> = {
  new: 'New',
  like_new: 'Like new',
  good: 'Used good',
  fair: 'Used fair',
  salvage: 'Salvage',
  mixed: 'Mixed',
};

function money(v: string | null | undefined): string {
  if (v == null || v === '') return '';
  const n = Number(v);
  return Number.isFinite(n)
    ? n.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: n % 1 ? 2 : 0 })
    : v;
}

function shortDate(iso: string | null): string {
  if (!iso) return '';
  const [y, m, d] = iso.split('-').map(Number);
  return y && m && d ? `${m}/${d}` : iso;
}

const HEAD_SX = { fontWeight: 700, color: '#475569', fontSize: 12, py: 0.75, whiteSpace: 'nowrap' } as const;
const CELL_SX = { fontSize: 13, py: 0.75 } as const;
const NUM_SX = { ...CELL_SX, textAlign: 'right', fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' } as const;

/**
 * Superuser (Dash #269): Bill's won B-Stock orders that are not POs yet, read with the login he
 * handed over (1 call on B-Stock), and Create POs for the ticked ones (1 manifest call each).
 * One fixed-size window: loading, no login, the list and the results all share it.
 */
export default function LoadBstockOrdersDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [loading, setLoading] = useState(false);
  const [preview, setPreview] = useState<BstockOrdersPreview | null>(null);
  const [error, setError] = useState<{ code: string; detail: string } | null>(null);
  const [ticked, setTicked] = useState<Set<string>>(new Set());
  const [results, setResults] = useState<Record<string, RowState>>({});
  const [working, setWorking] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    setResults({});
    try {
      const data = await fetchBstockOrders();
      setPreview(data);
      setTicked(new Set(data.orders.map((o) => o.order_number)));
    } catch (e) {
      const err = e as ApiError;
      setPreview(null);
      setError({
        code: err.response?.data?.code ?? 'error',
        detail: err.response?.data?.detail ?? 'Could not read your B-Stock orders.',
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open) void load();
  }, [open, load]);

  // A login sent from B-Stock while this window waits: read the orders again by itself.
  useEffect(() => {
    if (!open || error?.code !== 'no_login') return undefined;
    return onBstockLogin(() => void load());
  }, [open, error?.code, load]);

  const orders = preview?.orders ?? [];
  const pending = orders.filter((o) => ticked.has(o.order_number) && !results[o.order_number]);
  const done = Object.keys(results).length > 0 && pending.length === 0;

  const toggle = (n: string) =>
    setTicked((prev) => {
      const next = new Set(prev);
      if (next.has(n)) next.delete(n);
      else next.add(n);
      return next;
    });

  const createAll = async () => {
    for (const order of pending) {
      setWorking(order.order_number);
      try {
        const r = await createBstockOrderPo(order);
        setResults((prev) => ({
          ...prev,
          [order.order_number]: { status: r.skipped ? 'skipped' : 'made', poId: r.po_id, note: r.manifest_note },
        }));
      } catch (e) {
        const err = e as ApiError;
        setResults((prev) => ({
          ...prev,
          [order.order_number]: { status: 'failed', note: err.response?.data?.detail ?? 'Could not make this PO.' },
        }));
        if (err.response?.data?.code === 'no_login' || err.response?.data?.code === 'paused') break;
      }
    }
    setWorking(null);
    void queryClient.invalidateQueries({ queryKey: ['purchaseOrders'] });
    void queryClient.invalidateQueries({ queryKey: ['purchaseOrderSummary'] });
  };

  const sendLogin = () => {
    rememberBstockReturn(`${window.location.pathname}${window.location.search}`);
    window.open(BSTOCK_LOGIN_URL, '_blank', 'noopener');
  };

  const status = (o: BstockOrder) => {
    const r = results[o.order_number];
    if (working === o.order_number) return <CircularProgress size={14} />;
    if (!r) return null;
    if (r.status === 'failed') return <Typography sx={{ fontSize: 12, color: '#b91c1c' }}>{r.note}</Typography>;
    const head = r.status === 'skipped' ? 'Already a PO' : 'PO made';
    return (
      <Box>
        {r.poId ? (
          <Box
            component="a"
            href={`/inventory/orders/${r.poId}`}
            sx={{ fontSize: 12, fontWeight: 700, color: '#15803d', textDecoration: 'none' }}
          >
            {head}
          </Box>
        ) : (
          <Typography sx={{ fontSize: 12, fontWeight: 700, color: '#15803d' }}>{head}</Typography>
        )}
        {r.note ? <Typography sx={{ fontSize: 12, color: '#b45309' }}>{r.note}</Typography> : null}
      </Box>
    );
  };

  return (
    <Dialog
      open={open}
      onClose={working ? undefined : onClose}
      maxWidth="lg"
      fullWidth
      PaperProps={{ sx: { height: 'min(640px, calc(100vh - 64px))', borderRadius: 2 } }}
    >
      <DialogTitle sx={{ display: 'flex', alignItems: 'center', gap: 1, py: 1.5, pr: 1 }}>
        <Typography component="span" sx={{ fontWeight: 700, fontSize: 18, flex: 1 }}>
          B-Stock orders
        </Typography>
        <IconButton aria-label="Close" onClick={onClose} disabled={!!working} size="small">
          <Close />
        </IconButton>
      </DialogTitle>
      <DialogContent dividers sx={{ p: 0, display: 'flex', flexDirection: 'column' }}>
        {loading ? (
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 1.5 }}>
            <CircularProgress size={20} />
            <Typography color="text.secondary">Reading your B-Stock orders</Typography>
          </Box>
        ) : error ? (
          <Box sx={{ p: 2 }}>
            <Alert
              severity={error.code === 'no_login' ? 'info' : 'error'}
              action={
                error.code === 'no_login' ? (
                  <Button color="inherit" size="small" endIcon={<OpenInNew />} onClick={sendLogin}>
                    Open B-Stock
                  </Button>
                ) : undefined
              }
            >
              {error.code === 'no_login'
                ? 'No fresh B-Stock login. Open B-Stock, tap Send to Eco-Thrift, and this list loads by itself.'
                : error.detail}
            </Alert>
          </Box>
        ) : orders.length === 0 ? (
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Typography color="text.secondary">{preview?.unread ? 'No new orders found.' : 'Every B-Stock order is already a PO.'}</Typography>
          </Box>
        ) : (
          <Box sx={{ flex: 1, overflow: 'auto' }}>
            <Table size="small" stickyHeader>
              <TableHead>
                <TableRow>
                  <TableCell padding="checkbox" sx={HEAD_SX} />
                  <TableCell sx={HEAD_SX}>Order</TableCell>
                  <TableCell sx={HEAD_SX}>Vendor</TableCell>
                  <TableCell sx={HEAD_SX}>Lot</TableCell>
                  <TableCell sx={HEAD_SX}>Ordered</TableCell>
                  <TableCell sx={{ ...HEAD_SX, textAlign: 'right' }}>Bid</TableCell>
                  <TableCell sx={{ ...HEAD_SX, textAlign: 'right' }}>Fees</TableCell>
                  <TableCell sx={{ ...HEAD_SX, textAlign: 'right' }}>Shipping</TableCell>
                  <TableCell sx={{ ...HEAD_SX, textAlign: 'right' }}>Total</TableCell>
                  <TableCell sx={{ ...HEAD_SX, textAlign: 'right' }}>Retail</TableCell>
                  <TableCell sx={{ ...HEAD_SX, width: 180 }} />
                </TableRow>
              </TableHead>
              <TableBody>
                {orders.map((o) => (
                  <TableRow key={o.order_number} hover>
                    <TableCell padding="checkbox">
                      <Checkbox
                        size="small"
                        checked={ticked.has(o.order_number)}
                        disabled={!!results[o.order_number] || !!working}
                        onChange={() => toggle(o.order_number)}
                        inputProps={{ 'aria-label': `Make PO ${o.order_number}` }}
                      />
                    </TableCell>
                    <TableCell sx={{ ...CELL_SX, fontWeight: 600, whiteSpace: 'nowrap' }}>{o.order_number}</TableCell>
                    <TableCell sx={CELL_SX}>{o.vendor_name || o.seller}</TableCell>
                    <TableCell sx={{ ...CELL_SX, maxWidth: 320 }}>
                      <Typography noWrap title={o.title} sx={{ fontSize: 13 }}>
                        {o.title}
                      </Typography>
                      <Typography sx={{ fontSize: 12, color: '#64748b' }}>
                        {[o.lot_label, o.pallets ? `${o.pallets} pallet${o.pallets === 1 ? '' : 's'}` : '', CONDITION_LABEL[o.condition] ?? '']
                          .filter(Boolean)
                          .join(' · ')}
                      </Typography>
                    </TableCell>
                    <TableCell sx={{ ...CELL_SX, whiteSpace: 'nowrap' }}>{shortDate(o.ordered_date)}</TableCell>
                    <TableCell sx={NUM_SX}>{money(o.bid)}</TableCell>
                    <TableCell sx={NUM_SX}>{money(o.fees)}</TableCell>
                    <TableCell sx={NUM_SX}>{money(o.shipping)}</TableCell>
                    <TableCell sx={{ ...NUM_SX, fontWeight: 700 }}>{money(o.total)}</TableCell>
                    <TableCell sx={NUM_SX}>{money(o.retail)}</TableCell>
                    <TableCell sx={CELL_SX}>{status(o)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        )}
      </DialogContent>
      <DialogActions sx={{ px: 2, py: 1.25, gap: 1 }}>
        <Typography sx={{ flex: 1, fontSize: 13, color: '#64748b' }}>
          {preview && !error
            ? [
                preview.already_pos ? `${preview.already_pos} already POs` : '',
                preview.more ? `${preview.more} more next load` : '',
                preview.unread ?? '',
              ]
                .filter(Boolean)
                .join(' · ')
            : ''}
        </Typography>
        <Button onClick={() => void load()} disabled={loading || !!working} sx={{ textTransform: 'none' }}>
          Load again
        </Button>
        <Button
          variant="contained"
          disabled={loading || !!working || !!error || pending.length === 0}
          onClick={() => void createAll()}
          sx={{ textTransform: 'none', fontWeight: 600, bgcolor: '#1e293b', '&:hover': { bgcolor: '#334155' }, minWidth: 140 }}
        >
          {done ? 'Done' : `Create ${pending.length} PO${pending.length === 1 ? '' : 's'}`}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
