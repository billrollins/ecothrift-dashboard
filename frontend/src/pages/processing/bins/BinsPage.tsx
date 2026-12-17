/**
 * THE BINS (Dash Update #322, owner 2026-12-17; rulebook P10), in Retail and Processing. Retail prunes the floor into the
 * bins: scan an item, it goes in THE BINS and its pink bin label prints (print server 1.13.0, kind `bin`). Its Price never
 * changes: the register charges the day's bin price, no ThriftBucks, final sale. It leaves the website.
 *
 * This computer's choices (Bill 12-17), kept in this browser:
 * - **Print on scan**: every scan puts the item in and prints at once; scan, scan, scan without a click. The scan box
 *   takes the focus back after everything.
 * - **If a scan has a problem** (already a bin tag, marked sold, product full; Bill 12-17: "when we need to get 500 items
 *   done errors like this with no work around are horrible"): **Warn** (nothing changes), **New item** (a new SKU copied
 *   from it: same product, manifest line and order, checked in now; it goes in and prints) or **Print anyway**.
 * - **Small** (1.5 x 1) or **Big** (3 x 2) label, each with its own printer (retail has pink small and pink big printers;
 *   blue stock goes in at the start of the month for the monthly bins).
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert, Box, Button, FormControlLabel, MenuItem, Paper, Stack, Switch, Table, TableBody, TableCell, TableHead,
  TableRow, TextField, ToggleButton, ToggleButtonGroup, Typography,
} from '@mui/material';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';

import {
  addToBins, getBinItem, getBins, removeFromBins, type BinAdded, type BinDay, type BinItemInfo, type BinOnProblem,
  type BinTagData,
} from '../../../api/bins.api';
import { PageHead } from '../../../components/layout/PageHead';
import { localPrintService, type PrinterInfo } from '../../../services/localPrintService';

export const BIN_TAG_SERVER = '1.13.0';
const DAYS = ['Fri', 'Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu'];
const PINK = '#e0267d';

/** "14.00" -> "$14"; "0.30" -> "30¢"; "0.00" -> "FREE"; never ".00" (owner 12-17), as `bins.money` in Dash. */
export function binMoney(value: string): string {
  const n = Number(value);
  if (!(n > 0)) return 'FREE';
  if (n < 1) return `${Math.round(n * 100)}¢`;
  return `$${Math.round(n).toLocaleString()}`;
}

// ── This computer's choices ───────────────────────────────────────────────────

export type BinLabelSize = 'small' | 'big';
export const BIN_LABEL_SIZES: Record<BinLabelSize, { w_in: number; h_in: number; dpi: number; label: string }> = {
  small: { w_in: 1.5, h_in: 1, dpi: 203, label: 'Small' },
  big: { w_in: 3, h_in: 2, dpi: 203, label: 'Big' },
};

export interface BinPrefs {
  printOnScan: boolean;
  onProblem: BinOnProblem;
  size: BinLabelSize;
  /** Printer name per size; '' = the print server's label printer. */
  printers: Record<BinLabelSize, string>;
}

export const BIN_PREFS_KEY = 'bins_prefs';
const DEFAULT_PREFS: BinPrefs = { printOnScan: false, onProblem: 'warn', size: 'small', printers: { small: '', big: '' } };

export function readBinPrefs(): BinPrefs {
  try {
    const saved = JSON.parse(localStorage.getItem(BIN_PREFS_KEY) ?? '{}') ?? {};
    return {
      printOnScan: saved.printOnScan === true,
      onProblem: saved.onProblem === 'new' || saved.onProblem === 'anyway' ? saved.onProblem : 'warn',
      size: saved.size === 'big' ? 'big' : 'small',
      printers: { small: String(saved.printers?.small ?? ''), big: String(saved.printers?.big ?? '') },
    };
  } catch {
    return DEFAULT_PREFS;
  }
}

function writeBinPrefs(prefs: BinPrefs): void {
  try {
    localStorage.setItem(BIN_PREFS_KEY, JSON.stringify(prefs));
  } catch {
    // Storage blocked: the defaults are used next time.
  }
}

/** Print one bin label at this computer's size, on that size's printer. Answers the error, or null. */
export async function printBinTag(tag: BinTagData, docName: string, prefs: BinPrefs): Promise<string | null> {
  const { w_in, h_in, dpi } = BIN_LABEL_SIZES[prefs.size];
  const printer = prefs.printers[prefs.size];
  try {
    const res = await localPrintService.printTags({
      tags: [{ kind: 'bin' as const, data: tag as unknown as Record<string, unknown>, doc_name: docName }],
      w_in, h_in, dpi,
      ...(printer ? { printer_name: printer } : {}),
    });
    if (res && res.success === false) {
      const why = [res.message, res.error].filter(Boolean).join(': ');
      return why.includes('Unknown tag kind') ? `Update the print server to ${BIN_TAG_SERVER} or later.` : why;
    }
    return null;
  } catch (err) {
    const why = err instanceof Error ? err.message : String(err);
    return `${why} (bin labels need print server ${BIN_TAG_SERVER}).`;
  }
}

/** A text box, or an open menu or dialog: somewhere typing belongs (a switch or a button is not). */
function takesTyping(el: Element | null): boolean {
  if (!el || el === document.body) return false;
  if (el.tagName === 'TEXTAREA' || el.tagName === 'SELECT') return true;
  if (el.tagName === 'INPUT') return !['checkbox', 'radio', 'button', 'submit'].includes((el as HTMLInputElement).type);
  return Boolean(el.closest('[role="listbox"], [role="dialog"], [role="menu"]'));
}

const errorText = (err: unknown, fallback: string) =>
  (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? fallback;

// ── Scanning ──────────────────────────────────────────────────────────────────

type ScanState = 'working' | 'printed' | 'added' | 'error';
interface ScanRow {
  id: number;
  code: string;
  title: string;
  state: ScanState;
  note: string;
}

const STATE_WORDS: Record<ScanState, string> = {
  working: '…', printed: 'In + printed', added: 'In, no label', error: 'Not added',
};
const STATE_COLOR: Record<ScanState, string> = {
  working: 'text.secondary', printed: 'success.main', added: 'warning.main', error: 'error.main',
};

/** The line under a scan that went in: a new item names the tag it replaces; "anyway" says why it printed again. */
function howNote(done: BinAdded): string {
  if (done.how === 'new') return `new item ${done.sku} for ${done.scanned}`;
  if (done.how === 'anyway') return 'printed anyway';
  return '';
}
const RECENT = 8;

function WeekTable({ week, today }: { week: BinDay[] | null; today: string }) {
  return (
    <Table size="small">
      <TableHead>
        <TableRow>
          <TableCell />
          <TableCell align="right">Non-member</TableCell>
          <TableCell align="right" sx={{ fontWeight: 800 }}>Thrift+</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {DAYS.map((d, i) => {
          const row = week?.[i];
          const on = d === today;
          return (
            <TableRow key={d} sx={on ? { bgcolor: 'rgba(224, 38, 125, 0.12)' } : undefined}>
              <TableCell sx={{ fontWeight: on ? 800 : 400 }}>{d}{on ? ' (today)' : ''}</TableCell>
              <TableCell align="right">{row ? binMoney(row.non_member) : '—'}</TableCell>
              <TableCell align="right" sx={{ fontWeight: 800 }}>{row ? binMoney(row.member) : '—'}</TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}

function AddPanel({ today, prefs }: { today: string; prefs: BinPrefs }) {
  const qc = useQueryClient();
  const scanRef = useRef<HTMLInputElement>(null);
  const [code, setCode] = useState('');
  const [item, setItem] = useState<BinItemInfo | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [rows, setRows] = useState<ScanRow[]>([]);
  const queue = useRef<Promise<void>>(Promise.resolve());
  const nextId = useRef(1);
  const prefsRef = useRef(prefs);
  prefsRef.current = prefs;

  const refocus = useCallback(() => {
    window.setTimeout(() => scanRef.current?.focus(), 0);
  }, []);

  // The scan box keeps the focus: whenever it loses it to anything but another text box or an open menu (a switch, a
  // button, the page), it takes it back, and a key typed anywhere else on the page lands in it.
  const onBlur = () => {
    window.setTimeout(() => {
      if (!takesTyping(document.activeElement)) scanRef.current?.focus();
    }, 150);
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.altKey || e.metaKey || takesTyping(document.activeElement) || !scanRef.current) return;
      if (e.key.length === 1) {
        e.preventDefault();
        scanRef.current.focus();
        setCode((c) => c + e.key);
      } else if (e.key === 'Enter') {
        scanRef.current.focus();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const setRow = (id: number, change: Partial<ScanRow>) =>
    setRows((prev) => prev.map((r) => (r.id === id ? { ...r, ...change } : r)));

  /** Print on scan: put it in and print, one after another in scan order; the box is free for the next scan at once. */
  const scanAndPrint = (raw: string) => {
    const id = nextId.current++;
    const asScanned = prefsRef.current; // the choices at the moment of the scan, even if changed while it waits
    setRows((prev) => [{ id, code: raw, title: '', state: 'working' as ScanState, note: '' }, ...prev].slice(0, RECENT));
    queue.current = queue.current.then(async () => {
      try {
        const done = await addToBins(raw, asScanned.onProblem);
        setItem(done);
        qc.invalidateQueries({ queryKey: ['bins'] });
        const printError = await printBinTag(done.tag, `Bin-${done.sku}`, asScanned);
        setRow(id, { title: done.title || done.sku, state: printError ? 'added' : 'printed',
          note: [howNote(done), printError].filter(Boolean).join(' · ') });
      } catch (err: unknown) {
        setRow(id, { state: 'error', note: errorText(err, 'No item with that tag.') });
      }
    });
  };

  const look = async (raw: string) => {
    setError('');
    try {
      setItem(await getBinItem(raw));
    } catch (err: unknown) {
      setItem(null);
      setError(errorText(err, 'No item with that tag.'));
    }
    refocus();
  };

  const onEnter = () => {
    const raw = code.trim();
    if (!raw) return;
    setCode('');
    if (prefs.printOnScan) scanAndPrint(raw);
    else void look(raw);
  };

  const add = async () => {
    if (!item) return;
    setBusy(true);
    const id = nextId.current++;
    try {
      // A label again for an item already in (Warn): no change, just the label.
      const done: BinAdded = item.in_bins && prefs.onProblem === 'warn'
        ? { ...item, how: 'anyway', scanned: item.sku } : await addToBins(item.sku, prefs.onProblem);
      const printError = await printBinTag(done.tag, `Bin-${done.sku}`, prefs);
      setRows((prev) => [{ id, code: done.sku, title: done.title || done.sku, state: (printError ? 'added' : 'printed') as ScanState,
        note: [howNote(done), printError].filter(Boolean).join(' · ') }, ...prev].slice(0, RECENT));
      setItem(null);
      qc.invalidateQueries({ queryKey: ['bins'] });
    } catch (err: unknown) {
      setError(errorText(err, 'Could not put it in THE BINS.'));
    } finally {
      setBusy(false);
      refocus();
    }
  };

  const full = item != null && !item.in_bins && item.product_in_bins >= item.product_most;
  const problem = item != null && (item.in_bins || item.status === 'sold' || full);
  const words = !problem ? 'Put in THE BINS + print label'
    : prefs.onProblem === 'new' && !full ? 'Make a new item + print label'
      : prefs.onProblem === 'warn' && !item?.in_bins ? (full ? 'THE BINS are full for this product' : 'Marked sold: not added')
        : 'Print bin label again';
  return (
    <Paper variant="outlined" sx={{ p: 2, width: 420, minWidth: 420, flexShrink: 0 }}>
      <Typography variant="h6" fontWeight={800}>Put in THE BINS</Typography>
      <Stack direction="row" spacing={1} sx={{ mt: 1.5 }}>
        <TextField
          inputRef={scanRef} autoFocus fullWidth size="small" value={code} onBlur={onBlur}
          placeholder={prefs.printOnScan ? 'Scan, scan, scan: each one prints' : "Scan the item's tag"}
          onChange={(e) => setCode(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') onEnter(); }}
        />
        <Button variant="outlined" onClick={onEnter}>Find</Button>
      </Stack>
      {/* Fixed height: the item, an error or nothing never moves what is below. */}
      <Box sx={{ height: 52, mt: 1.5 }}>
        {error ? <Alert severity="error" sx={{ py: 0 }}>{error}</Alert> : item ? (
          <Box>
            <Typography fontWeight={700} noWrap>{item.title || item.sku}</Typography>
            <Typography variant="body2" color="text.secondary" noWrap>
              {item.sku} · Price ${item.price} · Retail {item.retail ? `$${item.retail}` : 'none (2 x Price)'}
              {item.in_bins ? ' · in THE BINS' : ''}
            </Typography>
          </Box>
        ) : <Typography color="text.secondary">Scan an item to see its week.</Typography>}
      </Box>
      <WeekTable week={item?.week ?? null} today={today} />
      <Box sx={{ height: 22, mt: 0.5 }}>
        {item && !item.in_bins ? (
          <Typography variant="caption" color={full ? 'error' : 'text.secondary'}>
            This product in THE BINS: {item.product_in_bins} of {item.product_most} at most
          </Typography>
        ) : null}
      </Box>
      {/* Same height either way: turning Print on scan on or off never moves the list below. */}
      {prefs.printOnScan ? (
        <Box sx={{ height: 42, borderRadius: 1, bgcolor: 'rgba(224, 38, 125, 0.12)', display: 'flex', alignItems: 'center',
          justifyContent: 'center' }}>
          <Typography fontWeight={700} sx={{ color: PINK }}>Print on scan: each scan goes in and prints</Typography>
        </Box>
      ) : (
        <Button
          fullWidth variant="contained" size="large" disabled={!item || busy || (problem && prefs.onProblem === 'warn' && !item?.in_bins)} onClick={add}
          sx={{ height: 42, bgcolor: PINK, '&:hover': { bgcolor: '#b81d66' } }}
        >
          {words}
        </Button>
      )}
      <Box sx={{ mt: 1.5, height: 8 * 26 + 4, overflow: 'hidden' }}>
        {rows.map((r) => (
          <Stack key={r.id} direction="row" spacing={1} alignItems="center" sx={{ height: 26 }}>
            <Typography variant="body2" noWrap sx={{ flex: 1, minWidth: 0 }} title={r.note}>
              {r.title || r.code}{r.note ? ` · ${r.note}` : ''}
            </Typography>
            <Typography variant="body2" fontWeight={700} sx={{ color: STATE_COLOR[r.state], whiteSpace: 'nowrap' }}>
              {STATE_WORDS[r.state]}
            </Typography>
          </Stack>
        ))}
      </Box>
    </Paper>
  );
}

function PrinterPick({ prefs, onChange }: { prefs: BinPrefs; onChange: (p: BinPrefs) => void }) {
  const { data: printers = [] } = useQuery<PrinterInfo[]>({
    queryKey: ['local-printers'], queryFn: () => localPrintService.listPrinters(), retry: false, staleTime: 60_000,
  });
  const value = prefs.printers[prefs.size];
  const known = !value || printers.some((p) => p.name === value);
  return (
    <TextField
      select size="small" value={known ? value : ''} sx={{ width: 200 }} SelectProps={{ displayEmpty: true }}
      inputProps={{ 'aria-label': `Printer for ${BIN_LABEL_SIZES[prefs.size].label} labels` }}
      onChange={(e) => onChange({ ...prefs, printers: { ...prefs.printers, [prefs.size]: e.target.value } })}
    >
      <MenuItem value="">Label printer</MenuItem>
      {printers.map((p) => <MenuItem key={p.name} value={p.name}>{p.name}</MenuItem>)}
    </TextField>
  );
}

export default function BinsPage() {
  const { enqueueSnackbar } = useSnackbar();
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ['bins'], queryFn: getBins });
  const rows = data?.rows ?? [];
  const [prefs, setPrefsState] = useState<BinPrefs>(readBinPrefs);
  const setPrefs = (next: BinPrefs) => {
    setPrefsState(next);
    writeBinPrefs(next);
  };

  const takeOut = async (sku: string) => {
    try {
      await removeFromBins(sku);
      enqueueSnackbar(`${sku} is out of THE BINS; it rings at its Price again`, { variant: 'success' });
      qc.invalidateQueries({ queryKey: ['bins'] });
    } catch (err: unknown) {
      enqueueSnackbar(errorText(err, `Could not take ${sku} out`), { variant: 'error' });
    }
  };
  const reprint = async (tag: BinTagData, sku: string) => {
    const error = await printBinTag(tag, `Bin-${sku}`, prefs);
    enqueueSnackbar(error ?? `Label for ${sku} sent`, { variant: error ? 'error' : 'success' });
  };

  return (
    <Box sx={{ p: 2 }}>
      <PageHead>
        <Stack direction="row" spacing={2} alignItems="center" sx={{ flexWrap: 'nowrap' }}>
          <Typography fontWeight={700} noWrap>Today: {data?.day ?? '…'}</Typography>
          <FormControlLabel
            sx={{ mr: 0, whiteSpace: 'nowrap' }}
            control={<Switch checked={prefs.printOnScan} onChange={(e) => setPrefs({ ...prefs, printOnScan: e.target.checked })} />}
            label="Print on scan"
          />
          <ToggleButtonGroup
            exclusive size="small" value={prefs.onProblem} aria-label="If a scan has a problem"
            onChange={(_, v: BinOnProblem | null) => { if (v) setPrefs({ ...prefs, onProblem: v }); }}
          >
            <ToggleButton value="warn" sx={{ whiteSpace: 'nowrap' }} title="Already in, sold or full: say why, add nothing">Warn</ToggleButton>
            <ToggleButton value="new" sx={{ whiteSpace: 'nowrap' }} title="A new item number from the same manifest line and order, checked in now">New item</ToggleButton>
            <ToggleButton value="anyway" sx={{ whiteSpace: 'nowrap' }} title="Put this item in (or keep it in) and print its label">Print anyway</ToggleButton>
          </ToggleButtonGroup>
          <ToggleButtonGroup
            exclusive size="small" value={prefs.size}
            onChange={(_, v: BinLabelSize | null) => { if (v) setPrefs({ ...prefs, size: v }); }}
          >
            <ToggleButton value="small" sx={{ whiteSpace: 'nowrap' }} title="1.5 x 1 label">{BIN_LABEL_SIZES.small.label}</ToggleButton>
            <ToggleButton value="big" sx={{ whiteSpace: 'nowrap' }} title="3 x 2 label">{BIN_LABEL_SIZES.big.label}</ToggleButton>
          </ToggleButtonGroup>
          <PrinterPick prefs={prefs} onChange={setPrefs} />
        </Stack>
      </PageHead>
      <Stack direction="row" spacing={2} alignItems="stretch">
        <AddPanel today={data?.day ?? ''} prefs={prefs} />
        <Paper variant="outlined" sx={{ p: 2, flex: 1, minWidth: 0 }}>
          <Typography variant="h6" fontWeight={800}>In THE BINS ({data?.count ?? 0})</Typography>
          <Box sx={{ height: 640, overflow: 'auto', mt: 1 }}>
            <Table size="small" stickyHeader>
              <TableHead>
                <TableRow>
                  <TableCell>Item</TableCell>
                  <TableCell align="right">Price</TableCell>
                  <TableCell align="right">Today non-member</TableCell>
                  <TableCell align="right">Today Thrift+</TableCell>
                  <TableCell>By</TableCell>
                  <TableCell align="right" />
                </TableRow>
              </TableHead>
              <TableBody>
                {rows.map((r) => (
                  <TableRow key={r.sku}>
                    <TableCell>
                      <Typography variant="body2" fontWeight={700} noWrap sx={{ maxWidth: 360 }}>{r.title || r.sku}</Typography>
                      <Typography variant="caption" color="text.secondary">{r.sku}{r.status === 'sold' ? ' · sold' : ''}</Typography>
                    </TableCell>
                    <TableCell align="right">${r.price}</TableCell>
                    <TableCell align="right">{binMoney(r.today_non_member)}</TableCell>
                    <TableCell align="right" sx={{ fontWeight: 800 }}>{binMoney(r.today_member)}</TableCell>
                    <TableCell>{r.by}</TableCell>
                    <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
                      <Button size="small" onClick={() => reprint(r.tag, r.sku)}>Reprint</Button>
                      {r.status !== 'sold' ? <Button size="small" color="inherit" onClick={() => takeOut(r.sku)}>Take out</Button> : null}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        </Paper>
      </Stack>
    </Box>
  );
}
