/**
 * THE BINS (Dash Update #322, owner 2026-12-17; rulebook P10), in Retail and Processing. Retail prunes the floor into the
 * bins: scan an item, it goes in THE BINS and its pink bin label prints (print server 1.14.0, kind `bin`). Its Price never
 * changes: the register charges the day's bin price, no ThriftBucks, final sale. It leaves the website.
 *
 * This computer's choices (Bill 12-17), kept in this browser:
 * - **Print on scan**: every scan puts the item in and prints at once; scan, scan, scan without a click. The scan box
 *   takes the focus back after everything.
 * - **If a scan has a problem** (already a bin tag, marked sold, product full; Bill 12-17: "when we need to get 500 items
 *   done errors like this with no work around are horrible"): **Warn** (nothing changes), **New item** (a new SKU copied
 *   from it: same product, manifest line and order, checked in now; it goes in and prints) or **Print anyway**.
 *
 * A label prints on the printer with the pink label (its card in the Printing window); the top bar shows that printer and
 * opens the window. No pink label here: it says what to load, and Print anyway uses the label printer.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert, Box, Button, FormControlLabel, Paper, Stack, Switch, Table, TableBody, TableCell, TableHead,
  TableRow, TextField, ToggleButton, ToggleButtonGroup, Typography,
} from '@mui/material';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';

import {
  addToBins, getBinItem, getBins, removeFromBins, type BinAdded, type BinDay, type BinItemInfo, type BinOnProblem,
  type BinTagData,
} from '../../../api/bins.api';
import { PageHead } from '../../../components/layout/PageHead';
import { PrintingDialog } from '../../../components/printing/PrintingDialog';
import { IconPrint as Print } from '../../../icons/ecoIcons';
import { LOAD_PINK, printBinTag } from '../../../printing/binTag';
import { usePrintPrefs } from '../../../printing/usePrintPrefs';
import { cardFor, labelWords } from '../../../printing/workspace';
import { usePrinterCards } from '../../../components/printing/useWorkspace';
import { formatCurrency } from '../../../utils/format';
import { BinGuidelines } from './BinGuidelines';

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

export interface BinPrefs {
  printOnScan: boolean;
  onProblem: BinOnProblem;
}

export const BIN_PREFS_KEY = 'bins_prefs';
const DEFAULT_PREFS: BinPrefs = { printOnScan: false, onProblem: 'warn' };

export function readBinPrefs(): BinPrefs {
  try {
    const saved = JSON.parse(localStorage.getItem(BIN_PREFS_KEY) ?? '{}') ?? {};
    return {
      printOnScan: saved.printOnScan === true,
      onProblem: saved.onProblem === 'new' || saved.onProblem === 'anyway' ? saved.onProblem : 'warn',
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

/** A text box, or an open menu or dialog: somewhere typing belongs (a switch or a button is not). */
function takesTyping(el: Element | null): boolean {
  if (!el || el === document.body) return false;
  if (el.tagName === 'TEXTAREA' || el.tagName === 'SELECT') return true;
  if (el.tagName === 'INPUT') return !['checkbox', 'radio', 'button', 'submit'].includes((el as HTMLInputElement).type);
  return Boolean(el.closest('[role="listbox"], [role="dialog"], [role="menu"], .MuiModal-root'));
}

const errorText = (err: unknown, fallback: string) =>
  (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? fallback;
const errorCode = (err: unknown) => (err as { response?: { data?: { code?: string } } })?.response?.data?.code ?? '';

// ── Scanning ──────────────────────────────────────────────────────────────────

// `stopped`: an 18+ item (#327). Nothing went in and nothing printed; the row's button is the one-tap override.
type ScanState = 'working' | 'printed' | 'added' | 'error' | 'stopped';
interface ScanRow {
  id: number;
  code: string;
  title: string;
  state: ScanState;
  note: string;
}

const STATE_WORDS: Record<ScanState, string> = {
  working: '…', printed: 'In + printed', added: 'In, no label', error: 'Not added', stopped: '18+ stopped',
};
const STATE_COLOR: Record<ScanState, string> = {
  working: 'text.secondary', printed: 'success.main', added: 'warning.main', error: 'error.main', stopped: 'error.main',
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

function AddPanel({ today, prefs, covered, onItem }: {
  today: string; prefs: BinPrefs; covered: boolean; onItem: (item: BinItemInfo | null) => void;
}) {
  const qc = useQueryClient();
  const scanRef = useRef<HTMLInputElement>(null);
  const [code, setCode] = useState('');
  const [item, setItemState] = useState<BinItemInfo | null>(null);
  // The page shows the bin guidelines for the item on screen (BinGuidelines).
  const setItem = (next: BinItemInfo | null) => {
    setItemState(next);
    onItem(next);
  };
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
  // The Printing window closed: the next scan goes in the box (after the window gives the focus back to its button).
  useEffect(() => {
    if (covered) return undefined;
    const timer = window.setTimeout(() => scanRef.current?.focus(), 300);
    return () => window.clearTimeout(timer);
  }, [covered]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.altKey || e.metaKey || takesTyping(document.activeElement) || !scanRef.current
        || document.querySelector('.MuiDialog-root')) return; // a window is open over the page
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

  /** Put it in and print, in scan order, on the row `id`. An 18+ item stops here (nothing in, nothing printed) unless
   * `allow18` (the row's one-tap override). */
  const putInAndPrint = (id: number, raw: string, asScanned: BinPrefs, allow18 = false) => {
    queue.current = queue.current.then(async () => {
      try {
        const done = await addToBins(raw, asScanned.onProblem, allow18);
        setItem(done);
        qc.invalidateQueries({ queryKey: ['bins'] });
        const printError = await printBinTag(done.tag, `Bin-${done.sku}`, { anyway: asScanned.onProblem === 'anyway' });
        setRow(id, { title: done.title || done.sku, state: printError ? 'added' : 'printed',
          note: [howNote(done), allow18 ? '18+ override' : '', printError].filter(Boolean).join(' · ') });
      } catch (err: unknown) {
        if (errorCode(err) === 'AGE_18') {
          setRow(id, { state: 'stopped', note: '' });
          try {
            const info = await getBinItem(raw); // the item on screen, with its 18+ guideline lit
            setItem(info);
            setRow(id, { title: info.title || info.sku });
          } catch { /* the row still says 18+ stopped */ }
          return;
        }
        setRow(id, { state: 'error', note: errorText(err, 'No item with that tag.') });
      }
    });
  };

  /** Print on scan: put it in and print, one after another in scan order; the box is free for the next scan at once. */
  const scanAndPrint = (raw: string) => {
    const id = nextId.current++;
    const asScanned = prefsRef.current; // the choices at the moment of the scan, even if changed while it waits
    setRows((prev) => [{ id, code: raw, title: '', state: 'working' as ScanState, note: '' }, ...prev].slice(0, RECENT));
    putInAndPrint(id, raw, asScanned);
  };

  /** The one-tap override on a stopped 18+ row: it goes in and its label prints. */
  const override18 = (r: ScanRow) => {
    setRow(r.id, { state: 'working' });
    putInAndPrint(r.id, r.code, prefsRef.current, true);
    refocus();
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
        ? { ...item, how: 'anyway', scanned: item.sku } : await addToBins(item.sku, prefs.onProblem, stop18);
      const printError = await printBinTag(done.tag, `Bin-${done.sku}`, { anyway: prefs.onProblem === 'anyway' });
      setRows((prev) => [{ id, code: done.sku, title: done.title || done.sku, state: (printError ? 'added' : 'printed') as ScanState,
        note: [howNote(done), stop18 ? '18+ override' : '', printError].filter(Boolean).join(' · ') }, ...prev].slice(0, RECENT));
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
  // 18+ (#327): the usual button is not offered; the red one is the override (one tap, recorded).
  const stop18 = item != null && !!item.age_18 && !(item.in_bins && prefs.onProblem !== 'new');
  const words = stop18 && !(problem && prefs.onProblem === 'warn' && !item?.in_bins) ? '18+ item: put in anyway + print'
    : !problem ? 'Put in THE BINS + print label'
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
            {/* "In THE BINS" sits at the end of the title line and never shortens: on the grey line a four-digit Price
                and Retail pushed it out of view. The title shortens instead. */}
            <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 1 }}>
              <Typography fontWeight={700} noWrap sx={{ flex: 1, minWidth: 0 }}>{item.title || item.sku}</Typography>
              {item.in_bins ? (
                <Typography variant="body2" fontWeight={800} noWrap data-testid="bins-in-mark" sx={{ flexShrink: 0, color: PINK }}>
                  In THE BINS
                </Typography>
              ) : null}
            </Box>
            <Typography variant="body2" color="text.secondary" noWrap>
              {item.sku} · Price {formatCurrency(item.price)} · Retail {item.retail ? formatCurrency(item.retail) : 'none (2 x Price)'}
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
          data-testid="bins-add" color={stop18 ? 'error' : 'primary'}
          sx={{ height: 42, ...(stop18 ? {} : { bgcolor: PINK, '&:hover': { bgcolor: '#b81d66' } }) }}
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
            {r.state === 'stopped' ? (
              // The row keeps its height; the tap is recorded on the item.
              <Button size="small" color="error" variant="outlined" onClick={() => override18(r)} data-testid={`bins-override-${r.id}`}
                sx={{ height: 22, py: 0, minWidth: 0, whiteSpace: 'nowrap', textTransform: 'none', fontWeight: 700 }}>
                Put in anyway
              </Button>
            ) : null}
          </Stack>
        ))}
      </Box>
    </Paper>
  );
}

export default function BinsPage() {
  const { enqueueSnackbar } = useSnackbar();
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ['bins'], queryFn: getBins });
  const rows = data?.rows ?? [];
  const [prefs, setPrefsState] = useState<BinPrefs>(readBinPrefs);
  const { prefs: print } = usePrintPrefs();
  const [printing, setPrinting] = useState(false);
  const [scanned, setScanned] = useState<BinItemInfo | null>(null);
  const cards = usePrinterCards();
  const pink = cards && cardFor('weekly_bins', cards);
  const noPink = !!cards && !pink;
  const where = pink ? `${labelWords(pink)} · #${pink.number} ${pink.brand}`
    : noPink ? LOAD_PINK : `${print.binSize.replace('x', ' x ')} · ${print.binPrinter || 'label printer'}`;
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
    const error = await printBinTag(tag, `Bin-${sku}`, { anyway: prefs.onProblem === 'anyway' });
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
          <Button variant="outlined" color={noPink ? 'error' : 'inherit'} size="small" onClick={() => setPrinting(true)}
            startIcon={<Print fontSize="small" />} sx={{ textTransform: 'none', maxWidth: 280, minWidth: 0 }}
            title="The pink printer and the label in it">
            <Box component="span" sx={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {where}
            </Box>
          </Button>
        </Stack>
      </PageHead>
      <PrintingDialog open={printing} onClose={() => setPrinting(false)} />
      <BinGuidelines item={scanned} />
      <Stack direction="row" spacing={2} alignItems="stretch">
        <AddPanel today={data?.day ?? ''} prefs={prefs} covered={printing} onItem={setScanned} />
        <Paper variant="outlined" sx={{ p: 2, flex: 1, minWidth: 0 }}>
          <Typography variant="h6" fontWeight={800}>In THE BINS ({data?.count ?? 0})</Typography>
          {/* Never a sideways scroll (owner: one-row headers, nothing cut off): the money and button columns have a set
              width and the Item column takes the rest, so Reprint and Take out are in view at 1440 and at 1280 wide.
              Who put it in is on the grey line under the title. */}
          <Box sx={{ height: 640, overflowY: 'auto', overflowX: 'hidden', mt: 1 }}>
            <Table size="small" stickyHeader data-testid="bins-list"
              sx={{ tableLayout: 'fixed', width: '100%', '& th, & td': { px: 1, whiteSpace: 'nowrap' } }}>
              <TableHead>
                <TableRow>
                  <TableCell>Item</TableCell>
                  <TableCell align="right" sx={{ width: 80 }}>Price</TableCell>
                  <TableCell align="right" sx={{ width: 60 }} title="Today's bin price, non-member">Today</TableCell>
                  <TableCell align="right" sx={{ width: 66 }} title="Today's bin price, Thrift+ member">Thrift+</TableCell>
                  <TableCell sx={{ width: 140 }} />
                </TableRow>
              </TableHead>
              <TableBody>
                {rows.map((r) => (
                  <TableRow key={r.sku}>
                    <TableCell>
                      <Typography variant="body2" fontWeight={700} noWrap title={r.title || r.sku}>{r.title || r.sku}</Typography>
                      <Typography variant="caption" color="text.secondary" noWrap component="div">
                        {r.sku}{r.status === 'sold' ? ' · sold' : ''}{r.by ? ` · ${r.by}` : ''}
                      </Typography>
                    </TableCell>
                    <TableCell align="right">{formatCurrency(r.price)}</TableCell>
                    <TableCell align="right">{binMoney(r.today_non_member)}</TableCell>
                    <TableCell align="right" sx={{ fontWeight: 800 }}>{binMoney(r.today_member)}</TableCell>
                    <TableCell align="right">
                      <Button size="small" sx={{ minWidth: 0, px: 0.75 }} onClick={() => reprint(r.tag, r.sku)}>Reprint</Button>
                      {r.status !== 'sold' ? (
                        <Button size="small" color="inherit" sx={{ minWidth: 0, px: 0.75 }} onClick={() => takeOut(r.sku)}>Take out</Button>
                      ) : null}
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
