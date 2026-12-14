import { useEffect, useState } from 'react';
import {
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogContent,
  DialogTitle,
  IconButton,
  Link as MuiLink,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from '@mui/material';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Link as RouterLink } from 'react-router-dom';
import { applyIntakeOrder, createIntakeOrderPo, fetchIntakeOrders, fetchIntakeUploads } from '../../api/buying.api';
import { PageHead } from '../../components/layout/PageHead';
import { IconClose as Close } from '../../icons/ecoIcons';
import type { IntakeOrderRow, IntakeOrders, IntakePoResult, IntakeUploadRow } from '../../types/buying.types';

type ApiError = { response?: { data?: { detail?: string } } };
type View = 'new' | 'older' | 'updates' | 'files';
type Done = { ok: boolean; text: string; note?: string; poId?: number | null };

const HEAD_SX = { fontWeight: 700, color: '#475569', fontSize: 12, py: 0.75, whiteSpace: 'nowrap', bgcolor: '#f8fafc' } as const;
const CELL_SX = { fontSize: 13, py: 0.75, verticalAlign: 'top' } as const;
const NUM_SX = { ...CELL_SX, textAlign: 'right', fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' } as const;
const SUB_SX = { fontSize: 12, color: '#64748b' } as const;
const ACTION_W = 124;

function money(v: string | null | undefined): string {
  if (v == null || v === '') return '';
  const n = Number(v);
  return Number.isFinite(n)
    ? n.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: n % 1 ? 2 : 0 })
    : '';
}

function shortDate(iso: string | null | undefined): string {
  if (!iso) return '';
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  return y && m && d ? `${m}/${d}/${String(y).slice(2)}` : '';
}

function when(iso: string | null | undefined): string {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleString('en-US', { month: 'numeric', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}

function size(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  if (bytes >= 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${bytes} B`;
}

const MANIFEST_LABEL: Record<IntakeOrderRow['manifest'], string> = { on_po: 'On the PO', held: 'Held', wanted: 'Not sent' };
const MANIFEST_COLOR: Record<IntakeOrderRow['manifest'], string> = { on_po: '#15803d', held: '#15803d', wanted: '#b45309' };

const KIND_LABEL: Record<string, string> = { orders: 'Orders', order_manifest: 'Manifest' };
const STATUS: Record<IntakeUploadRow['status'], { label: string; color: 'success' | 'warning' | 'error' | 'default' }> = {
  received: { label: 'Received', color: 'default' },
  loaded: { label: 'Loaded', color: 'success' },
  partly: { label: 'Partly loaded', color: 'warning' },
  rejected: { label: 'Rejected', color: 'error' },
  duplicate: { label: 'Same file again', color: 'default' },
  skipped: { label: 'Not needed', color: 'default' },
};

function Ban({ label, value, tone }: { label: string; value: string; tone?: string }) {
  return (
    <Paper variant="outlined" sx={{ px: 2, py: 1, minWidth: 150, height: 68, borderRadius: 2 }}>
      <Typography sx={{ fontSize: 12, fontWeight: 700, color: '#64748b', lineHeight: 1.4 }}>{label}</Typography>
      <Typography sx={{ fontSize: 24, fontWeight: 800, lineHeight: 1.3, color: tone ?? '#0f172a', fontVariantNumeric: 'tabular-nums' }}>
        {value}
      </Typography>
    </Paper>
  );
}

function shipment(o: IntakeOrderRow): string {
  return [
    o.shipment_status,
    o.carrier,
    o.delivery_date ? `arrives ${shortDate(o.delivery_date)}` : '',
  ].filter(Boolean).join(' · ');
}

function payment(o: IntakeOrderRow): string {
  if (o.paid) return `Paid ${shortDate(o.payment_date)}`.trim();
  if (o.payment_due) return `Pay by ${shortDate(o.payment_due)}`;
  return o.paid === false ? 'Not paid' : '';
}

function OrdersTable({
  rows, updates, canWrite, busy, done, onAct, empty,
}: {
  rows: IntakeOrderRow[];
  updates: boolean;
  canWrite: boolean;
  busy: string | null;
  done: Record<string, Done>;
  onAct: (o: IntakeOrderRow) => void;
  empty: string;
}) {
  if (rows.length === 0) {
    return (
      <Box sx={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <Typography color="text.secondary">{empty}</Typography>
      </Box>
    );
  }
  return (
    <Table size="small" stickyHeader sx={{ tableLayout: 'fixed', minWidth: 1080 }}>
      <TableHead>
        <TableRow>
          <TableCell sx={{ ...HEAD_SX, width: 140 }}>Order</TableCell>
          <TableCell sx={HEAD_SX}>Lot</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 76 }}>Ordered</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 76, textAlign: 'right' }}>Bid</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 70, textAlign: 'right' }}>Fees</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 84, textAlign: 'right' }}>Shipping</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 88, textAlign: 'right' }}>Total</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 88 }}>Manifest</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 240 }}>{updates ? 'B-Stock says' : 'Payment and shipping'}</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: ACTION_W }} />
        </TableRow>
      </TableHead>
      <TableBody>
        {rows.map((o) => {
          const result = done[o.order_number];
          const canAct = updates ? o.changes.length > 0 : true;
          return (
            <TableRow key={o.order_number} hover>
              <TableCell sx={{ ...CELL_SX, whiteSpace: 'nowrap' }}>
                {o.po_id ? (
                  <MuiLink component={RouterLink} to={`/inventory/orders/${o.po_id}`} underline="hover" sx={{ fontWeight: 600 }}>
                    {o.order_number}
                  </MuiLink>
                ) : (
                  <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{o.order_number}</Typography>
                )}
                <Typography sx={SUB_SX}>{o.seller}</Typography>
              </TableCell>
              <TableCell sx={CELL_SX}>
                <Typography noWrap title={o.title} sx={{ fontSize: 13 }}>{o.title}</Typography>
                <Typography noWrap sx={SUB_SX}>
                  {[
                    o.units ? `${o.units.toLocaleString()} units` : '',
                    o.pallets ? `${o.pallets} pallet${o.pallets === 1 ? '' : 's'}` : '',
                    o.retail ? `${money(o.retail)} retail` : '',
                  ].filter(Boolean).join(' · ')}
                </Typography>
              </TableCell>
              <TableCell sx={{ ...CELL_SX, whiteSpace: 'nowrap' }}>{shortDate(o.ordered_date)}</TableCell>
              <TableCell sx={NUM_SX}>{money(o.bid)}</TableCell>
              <TableCell sx={NUM_SX}>{money(o.fee)}</TableCell>
              <TableCell sx={NUM_SX}>{money(o.shipping)}</TableCell>
              <TableCell sx={{ ...NUM_SX, fontWeight: 700 }}>{money(o.total)}</TableCell>
              <TableCell sx={{ ...CELL_SX, whiteSpace: 'nowrap' }}>
                <Typography sx={{ fontSize: 13, fontWeight: 600, color: MANIFEST_COLOR[o.manifest] }}>
                  {MANIFEST_LABEL[o.manifest]}
                </Typography>
                {o.manifest === 'held' && o.manifest_rows ? (
                  <Typography sx={SUB_SX}>{o.manifest_rows.toLocaleString()} lines</Typography>
                ) : null}
              </TableCell>
              <TableCell sx={CELL_SX}>
                {updates ? (
                  <>
                    {o.changes.map((c) => (
                      <Typography key={c.field} sx={{ fontSize: 13 }}>
                        {c.label}: {c.field === 'status' || c.field === 'manifest' ? c.to : shortDate(c.to)}
                      </Typography>
                    ))}
                    {o.differs.map((d) => (
                      <Typography key={d.label} sx={{ fontSize: 12, color: '#b91c1c' }}>
                        {d.label}: B-Stock {money(d.bstock)}, Dash {money(d.dash)}
                      </Typography>
                    ))}
                  </>
                ) : (
                  <>
                    <Typography sx={{ fontSize: 13 }}>{payment(o)}</Typography>
                    <Typography noWrap title={shipment(o)} sx={SUB_SX}>{shipment(o)}</Typography>
                  </>
                )}
              </TableCell>
              <TableCell sx={CELL_SX}>
                {busy === o.order_number ? (
                  <CircularProgress size={16} />
                ) : result ? (
                  <Box>
                    {result.poId ? (
                      <MuiLink
                        component={RouterLink}
                        to={`/inventory/orders/${result.poId}`}
                        underline="hover"
                        sx={{ fontSize: 12, fontWeight: 700, color: result.ok ? '#15803d' : '#b91c1c' }}
                      >
                        {result.text}
                      </MuiLink>
                    ) : (
                      <Typography noWrap title={result.text} sx={{ fontSize: 12, fontWeight: 700, color: result.ok ? '#15803d' : '#b91c1c' }}>
                        {result.text}
                      </Typography>
                    )}
                    {result.note ? (
                      <Typography noWrap title={result.note} sx={{ fontSize: 12, color: '#b45309' }}>{result.note}</Typography>
                    ) : null}
                  </Box>
                ) : canWrite && canAct ? (
                  <Button
                    size="small"
                    variant="outlined"
                    disabled={!!busy}
                    onClick={() => onAct(o)}
                    sx={{ textTransform: 'none', fontWeight: 600, borderColor: '#cbd5e1', color: '#1e293b', py: 0.25, px: 1, whiteSpace: 'nowrap' }}
                  >
                    {updates ? 'Update PO' : 'Create PO'}
                  </Button>
                ) : null}
              </TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}

function loadedText(u: IntakeUploadRow): string {
  const c = u.counts ?? {};
  if (u.kind === 'order_manifest') return c.lines ? `${c.lines.toLocaleString()} lines` : '';
  return [
    c.new ? `${c.new} new` : '',
    c.changed ? `${c.changed} changed` : '',
    c.same ? `${c.same} same` : '',
  ].filter(Boolean).join(' · ');
}

function FilesTable({ rows, onWhy }: { rows: IntakeUploadRow[]; onWhy: (u: IntakeUploadRow) => void }) {
  if (rows.length === 0) {
    return (
      <Box sx={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <Typography color="text.secondary">Grok Bot has not sent a file yet.</Typography>
      </Box>
    );
  }
  return (
    <Table size="small" stickyHeader sx={{ tableLayout: 'fixed', minWidth: 1080 }}>
      <TableHead>
        <TableRow>
          <TableCell sx={{ ...HEAD_SX, width: 124 }}>When</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 104 }}>Who</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 84 }}>Kind</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 156 }}>For</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 76, textAlign: 'right' }}>Size</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 142 }}>Result</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 104 }}>Loaded</TableCell>
          <TableCell sx={{ ...HEAD_SX, width: 64, textAlign: 'right' }}>Failed</TableCell>
          <TableCell sx={HEAD_SX}>Why</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {rows.map((u) => {
          const status = STATUS[u.status] ?? STATUS.received;
          const failed = u.kind === 'orders' ? (u.counts?.rejected ?? 0) : u.status === 'rejected' ? 1 : 0;
          const first = u.errors[0];
          return (
            <TableRow key={u.id} hover>
              <TableCell sx={{ ...CELL_SX, whiteSpace: 'nowrap' }}>{when(u.received_at)}</TableCell>
              <TableCell sx={{ ...CELL_SX, whiteSpace: 'nowrap' }}>{u.sent_by}</TableCell>
              <TableCell sx={{ ...CELL_SX, whiteSpace: 'nowrap' }}>{KIND_LABEL[u.kind] ?? u.kind}</TableCell>
              <TableCell sx={CELL_SX}>
                <Typography noWrap sx={{ fontSize: 13 }}>{u.subject || u.filename}</Typography>
                {u.subject && u.filename ? <Typography noWrap sx={SUB_SX}>{u.filename}</Typography> : null}
              </TableCell>
              <TableCell sx={NUM_SX}>{size(u.size)}</TableCell>
              <TableCell sx={CELL_SX}>
                <Chip size="small" label={status.label} color={status.color} variant={status.color === 'default' ? 'outlined' : 'filled'} />
              </TableCell>
              <TableCell sx={{ ...CELL_SX, whiteSpace: 'nowrap' }}>{loadedText(u)}</TableCell>
              <TableCell sx={{ ...NUM_SX, color: failed ? '#b91c1c' : undefined, fontWeight: failed ? 700 : 400 }}>
                {failed || ''}
              </TableCell>
              <TableCell sx={CELL_SX}>
                {first ? (
                  <Typography noWrap title={first.reason} sx={{ fontSize: 13 }}>
                    {first.record ? `${first.record}: ` : ''}{first.reason}
                  </Typography>
                ) : null}
                {u.errors.length > 1 || (first && first.reason.length > 70) ? (
                  <MuiLink component="button" type="button" underline="hover" onClick={() => onWhy(u)} sx={{ fontSize: 12 }}>
                    {u.errors.length > 1 ? `All ${u.errors.length} reasons` : 'Read it all'}
                  </MuiLink>
                ) : null}
              </TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}

/**
 * Buying > Grok Bot (Dash #321): what Grok Bot sent from the owner's B-Stock account. Orders it
 * found against Dash's POs (a PO is made or changed only on the owner's click), and every file:
 * when, who, what loaded, what failed and why. Every staff login sees it; only the two buttons
 * are the owner's, as Load B-Stock orders is.
 */
export default function GrokIntakePage() {
  const queryClient = useQueryClient();
  const [view, setView] = useState<View>('new');
  const [busy, setBusy] = useState<string | null>(null);
  const [done, setDone] = useState<Record<string, Done>>({});
  const [why, setWhy] = useState<IntakeUploadRow | null>(null);

  const orders = useQuery({ queryKey: ['buying', 'intake', 'orders'], queryFn: fetchIntakeOrders, refetchInterval: 30_000 });
  const uploads = useQuery({ queryKey: ['buying', 'intake', 'uploads'], queryFn: fetchIntakeUploads, refetchInterval: 30_000 });
  // Counts stay live. The rows on screen are the ones read when the view was picked, so a file
  // arriving (or a PO just made) never moves the rows under the pointer; picking a view reads again.
  const [shown, setShown] = useState<{ orders?: IntakeOrders; uploads?: IntakeUploadRow[] }>({});
  useEffect(() => {
    setShown((prev) => ({ orders: prev.orders ?? orders.data, uploads: prev.uploads ?? uploads.data }));
  }, [orders.data, uploads.data]);
  const live: IntakeOrders | undefined = orders.data;
  const data: IntakeOrders | undefined = shown.orders;
  const counts = live?.counts;
  const updates = view === 'updates';

  const act = async (o: IntakeOrderRow) => {
    setBusy(o.order_number);
    try {
      const r: IntakePoResult = updates ? await applyIntakeOrder(o.order_number) : await createIntakeOrderPo(o.order_number);
      const head = updates ? 'PO updated' : r.skipped ? 'Already a PO' : 'PO made';
      setDone((prev) => ({
        ...prev,
        [o.order_number]: { ok: true, text: head, note: r.manifest_note, poId: r.po_id },
      }));
    } catch (e) {
      const err = e as ApiError;
      setDone((prev) => ({
        ...prev,
        [o.order_number]: { ok: false, text: err.response?.data?.detail ?? 'That did not work.' },
      }));
    } finally {
      setBusy(null);
      void queryClient.invalidateQueries({ queryKey: ['purchaseOrders'] });
      void queryClient.invalidateQueries({ queryKey: ['purchaseOrderSummary'] });
      void orders.refetch();
    }
  };

  // Picking a view (the open one too) reads the rows again; a row keeps its place and its result until then.
  const pick = async (next: View) => {
    setView(next);
    const [o, u] = await Promise.all([orders.refetch(), uploads.refetch()]);
    setDone({});
    setShown({ orders: o.data, uploads: u.data });
  };

  const n = (value: number | undefined) => (value == null ? '-' : value.toLocaleString());
  const rows = view === 'new' ? data?.new : view === 'older' ? data?.older : data?.updates;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, height: 'calc(100vh - 112px)', minHeight: 420 }}>
      <PageHead>
        <ToggleButtonGroup size="small" exclusive value={view} onChange={(_, next: View | null) => void pick(next ?? view)} aria-label="View">
          <ToggleButton value="new" sx={{ textTransform: 'none', px: 1.5 }}>New {n(live?.new.length)}</ToggleButton>
          <ToggleButton value="older" sx={{ textTransform: 'none', px: 1.5 }}>Older {n(live?.older.length)}</ToggleButton>
          <ToggleButton value="updates" sx={{ textTransform: 'none', px: 1.5 }}>Updates {n(live?.updates.length)}</ToggleButton>
          <ToggleButton value="files" sx={{ textTransform: 'none', px: 1.5 }}>Files {n(uploads.data?.length)}</ToggleButton>
        </ToggleButtonGroup>
      </PageHead>
      <Box sx={{ display: 'flex', gap: 1.5, flexWrap: 'wrap' }}>
        <Ban label="On B-Stock" value={n(counts?.on_bstock)} />
        <Ban label="In Dash" value={n(counts?.in_dash)} />
        <Ban label="Not in Dash" value={n(counts?.not_in_dash)} tone={counts?.not_in_dash ? '#b45309' : undefined} />
        <Ban label="In Dash only" value={n(counts?.dash_only)} />
        <Ban label="Last file" value={counts ? when(counts.last_file_at) || 'None' : '-'} />
      </Box>
      <Paper variant="outlined" sx={{ flex: 1, minHeight: 0, overflow: 'auto', borderRadius: 2 }}>
        {view === 'files' ? (
          shown.uploads ? <FilesTable rows={shown.uploads} onWhy={setWhy} /> : null
        ) : data ? (
          <OrdersTable
            rows={rows ?? []}
            updates={updates}
            canWrite={data.can_write}
            busy={busy}
            done={done}
            onAct={(o) => void act(o)}
            empty={
              counts?.on_bstock
                ? view === 'new'
                  ? 'Every order from the last 60 days is a PO.'
                  : view === 'older'
                    ? 'No older order is missing from Dash.'
                    : 'Nothing to update.'
                : 'Grok Bot has not sent any orders yet.'
            }
          />
        ) : null}
      </Paper>
      <Dialog open={!!why} onClose={() => setWhy(null)} maxWidth="sm" fullWidth PaperProps={{ sx: { height: 480, borderRadius: 2 } }}>
        <DialogTitle sx={{ display: 'flex', alignItems: 'center', py: 1.5, pr: 1 }}>
          <Typography component="span" sx={{ fontWeight: 700, fontSize: 18, flex: 1 }}>
            Why {why ? when(why.received_at) : ''}
          </Typography>
          <IconButton aria-label="Close" onClick={() => setWhy(null)} size="small"><Close /></IconButton>
        </DialogTitle>
        <DialogContent dividers sx={{ p: 0 }}>
          <Table size="small">
            <TableBody>
              {(why?.errors ?? []).map((e, i) => (
                // eslint-disable-next-line react/no-array-index-key
                <TableRow key={i}>
                  <TableCell sx={{ ...CELL_SX, fontWeight: 600, whiteSpace: 'nowrap' }}>{e.record}</TableCell>
                  <TableCell sx={CELL_SX}>{e.reason}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </DialogContent>
      </Dialog>
    </Box>
  );
}
