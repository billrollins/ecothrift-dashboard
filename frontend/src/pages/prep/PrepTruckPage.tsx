// Preprocessing page (Dash #242/#247, Bill 2026-12-02). /preprocessing and /preprocessing/:orderId.
// Bill 2026-12-07: the manifest work is called Preprocessing (Truck Prep is processing's truck plan).
// Top: the order picker (newest first, a status badge on each). Body: Raw = the manifest exactly as uploaded,
// read only; the columns can be dragged into another order (kept in this browser, per manifest layout).
import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useVirtualizer } from '@tanstack/react-virtual';
import { Box, ButtonBase, CircularProgress, InputBase, Popover } from '@mui/material';
import { getAge18Lines, setAge18Line } from '../../api/age18.api';
import { prepTruckApi, type FinalManifest, type FinalRow, type PrepStatus, type TruckOrder } from '../../api/prepTruck.api';
import { PageHead } from '../../components/layout/PageHead';
import { useObjectModal } from '../../components/objects/ObjectModal';

// Processing's table look (processingTokens / ProcessingQueueTable).
const T = {
  ink: '#0f172a', soft: '#475569', faint: '#8a94a6', line: '#e2e8f0', strong: '#cbd5e1', stripe: '#f8fafc', hover: '#f1f5f9',
  page: '#f4f7f5', brand: '#2e7d32', brandSoft: '#e8f5e9', head: 'linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%)',
};
const ROW_H = 26;

// Prep status filters, in the order a truck moves through them (short words).
const STATUS_ORDER: PrepStatus[] = ['no_manifest', 'ready', 'preprocessed', 'received', 'processing', 'closed'];
const STATUS_SHORT: Record<PrepStatus, string> = {
  no_manifest: 'No manifest', ready: 'Ready', preprocessed: 'Prepped', received: 'Received', processing: 'Processing', closed: 'Closed',
};

const money0 = (v: number) => `$${Math.round(v || 0).toLocaleString('en-US')}`;
const THIS_YEAR = new Date().getFullYear();
// "Nov 18", or "Dec 10 '25" when it is not this year.
const day = (iso: string | null) => {
  if (!iso) return '';
  const d = new Date(`${iso}T12:00:00`);
  const md = d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  return d.getFullYear() === THIS_YEAR ? md : `${md} '${String(d.getFullYear()).slice(2)}`;
};

const cellText = (o: TruckOrder, k: string): string => {
  switch (k) {
    case 'order_number': return o.order_number;
    case 'truck': return o.description;
    case 'lines': return o.lines ? o.lines.toLocaleString() : '';
    case 'cost': return o.cost ? money0(o.cost) : '';
    case 'retail': return o.retail ? money0(o.retail) : '';
    case 'bought': return day(o.bought);
    case 'preprocessed': return day(o.preprocessed);
    case 'received': return day(o.received);
    default: return '';
  }
};

type SortKey = 'order_number' | 'lines' | 'cost' | 'retail' | 'bought' | 'preprocessed' | 'received';
type ColKey = SortKey | 'truck';
// key, label, default width, right-aligned
const PICK_COLS: [ColKey, string, number, boolean][] = [
  ['order_number', 'Order', 170, false], ['truck', 'Truck', 380, false], ['lines', 'Lines', 64, true], ['cost', 'Cost', 86, true],
  ['retail', 'Retail', 92, true], ['bought', 'Bought', 84, true], ['preprocessed', 'Prepped', 84, true], ['received', 'Received', 84, true],
];
const WIDTH_KEY = 'prepOrderPickerWidths';

// Column widths the person dragged (kept in this browser).
const COL_MIN = 48;      // no column gets narrower than this
const TRUCK_MIN = 160;   // Truck (the column that takes what is left) never goes under this
const TRUCK_I = PICK_COLS.findIndex((c) => c[0] === 'truck');
const DEFAULT_W = PICK_COLS.map((c) => c[2]);

// Sizing (Bill 12-02, desktop): the list is one fixed width (1100 px, or the screen if smaller). Truck takes whatever
// the other columns leave. Dragging a border moves width between the two columns beside it, so the list never grows
// and never scrolls sideways; a drag stops when a column reaches its minimum. Double-click a border: fit that column
// to its contents. Widths are kept in this browser; on another screen size Truck absorbs the difference.
function usePickerWidths() {
  const [w, setW] = useState<number[]>(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(WIDTH_KEY) || 'null');
      if (Array.isArray(saved) && saved.length === PICK_COLS.length) return saved;
    } catch { /* default widths */ }
    return DEFAULT_W;
  });
  const keep = (next: number[]) => { try { localStorage.setItem(WIDTH_KEY, JSON.stringify(next)); } catch { /* ignore */ } return next; };
  // offsetWidth: layout pixels (a zoomed or scaled page would skew getBoundingClientRect).
  const truckNow = () => (document.querySelector('[data-pick-col="truck"]') as HTMLElement | null)?.offsetWidth ?? TRUCK_MIN;
  // The border on the right of column i. Left of Truck's border, Truck itself gives or takes; right of it, the next column.
  const startResize = (i: number, e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const target = i === TRUCK_I ? i + 1 : i; // Truck|Lines border: Lines changes, Truck absorbs it
    const sign = i === TRUCK_I ? -1 : 1;
    const x0 = e.clientX, w0 = w[target], t0 = truckNow();
    const onMove = (ev: MouseEvent) => {
      let next = Math.max(COL_MIN, Math.round(w0 + sign * (ev.clientX - x0)));
      if (t0 - (next - w0) < TRUCK_MIN) next = Math.max(COL_MIN, Math.round(w0 + t0 - TRUCK_MIN));
      setW((cur) => cur.map((v, k) => (k === target ? next : v)));
    };
    const onUp = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
      setW((cur) => keep(cur));
    };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
  };
  const fit = (i: number, texts: string[]) => {
    if (i === TRUCK_I) return;
    const longest = Math.max(PICK_COLS[i][1].length + 2, ...texts.map((t) => t.length));
    const want = Math.max(COL_MIN, Math.min(400, Math.round(longest * 7.2) + 26));
    const room = truckNow() - TRUCK_MIN;
    setW((cur) => keep(cur.map((v, k) => (k === i ? Math.min(want, v + room) : v))));
  };
  const reset = () => setW(keep(DEFAULT_W));
  const changed = w.some((v, k) => v !== DEFAULT_W[k]);
  return { w, startResize, fit, reset, changed };
}

function OrderPicker({ orders, recent, current, onPick }: { orders: TruckOrder[]; recent: number; current: TruckOrder | null; onPick: (id: number) => void }) {
  const navigate = useNavigate();
  const anchor = useRef<HTMLButtonElement | null>(null);
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState('');
  const [only, setOnly] = useState<PrepStatus | ''>('');
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({ key: 'bought', dir: -1 });
  const { w, startResize, fit, reset: resetWidths, changed: widthsChanged } = usePickerWidths();
  // Truck takes the width that is left, so the list never scrolls sideways; the other columns keep their widths.
  const grid = w.map((v, i) => (i === TRUCK_I ? `minmax(${TRUCK_MIN}px, 1fr)` : `${v}px`)).join(' ');
  const searched = useMemo(() => {
    const s = q.trim().toLowerCase();
    return s ? orders.filter((o) => `${o.id} ${o.order_number} ${o.vendor} ${o.description}`.toLowerCase().includes(s)) : orders;
  }, [orders, q]);
  const shown = useMemo(() => {
    const list = only ? searched.filter((o) => o.status === only) : searched.slice();
    const v = (o: TruckOrder) => o[sort.key] ?? '';
    // Newest first by default; an order with no date sorts after the dated ones, then by id.
    return list.sort((a, b) => {
      const x = v(a), y = v(b);
      if (x === y) return b.id - a.id;
      if (x === '') return 1;
      if (y === '') return -1;
      return (x > y ? 1 : -1) * sort.dir;
    });
  }, [searched, only, sort]);
  const counts = useMemo(() => {
    const c: Partial<Record<PrepStatus, number>> = {};
    searched.forEach((o) => { c[o.status] = (c[o.status] || 0) + 1; });
    return c;
  }, [searched]);
  return (
    <>
      <ButtonBase
        ref={anchor}
        onClick={() => setOpen(true)}
        title="Pick another order"
        sx={{ display: 'flex', alignItems: 'center', gap: 1, minWidth: 200, justifyContent: 'space-between', border: `1px solid ${open ? T.brand : T.line}`,
          borderRadius: 1.5, px: 1.25, py: 0.6, bgcolor: '#fff', textAlign: 'left', '&:hover': { borderColor: T.strong } }}
      >
        <Box sx={{ fontWeight: 800, fontSize: 14, color: current ? T.ink : T.soft, whiteSpace: 'nowrap' }}>{current ? current.order_number : 'Pick an order'}</Box>
        <Box component="span" sx={{ color: T.faint, fontSize: 11, flexShrink: 0 }}>▼</Box>
      </ButtonBase>
      <Popover
        open={open}
        anchorEl={anchor.current}
        onClose={() => setOpen(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'left' }}
        slotProps={{ paper: { sx: { mt: 0.5, width: 1100, maxWidth: '96vw', height: 560, display: 'flex', flexDirection: 'column', overflowX: 'hidden' } } }}
      >
        <Box sx={{ p: 1, borderBottom: `1px solid ${T.line}`, display: 'flex', gap: 0.75, alignItems: 'center', flexWrap: 'wrap' }}>
          <InputBase autoFocus placeholder="Search order #, vendor, truck…" value={q} onChange={(e) => setQ(e.target.value)}
            sx={{ fontSize: 13, px: 1, py: 0.25, border: `1px solid ${T.line}`, borderRadius: 1, width: 260, mr: 0.5 }} />
          {([''] as (PrepStatus | '')[]).concat(STATUS_ORDER).map((key) => {
            const n = key ? counts[key] || 0 : searched.length;
            if (key && !n) return null;
            const on = only === key;
            return (
              <ButtonBase key={key || 'all'} onClick={() => setOnly(key)}
                sx={{ fontSize: 12, px: 1, py: 0.25, borderRadius: 99, border: `1px solid ${on ? T.brand : T.line}`, bgcolor: on ? T.brandSoft : '#fff', color: on ? '#1b5e20' : T.soft, gap: 0.5, fontWeight: on ? 700 : 500 }}>
                {key ? STATUS_SHORT[key] : 'All'} <Box component="span" sx={{ color: on ? '#1b5e20' : T.faint, fontVariantNumeric: 'tabular-nums' }}>{n}</Box>
              </ButtonBase>
            );
          })}
        </Box>
        <Box sx={{ flex: 1, overflowY: 'auto', overflowX: 'hidden' }}>
          <Box sx={{ width: '100%' }}>
            <Box sx={{ position: 'sticky', top: 0, zIndex: 1, display: 'grid', gridTemplateColumns: grid, alignItems: 'center', height: 28, px: 1,
              background: T.head, borderBottom: `2px solid ${T.strong}`, fontSize: 9.5, letterSpacing: '.06em', textTransform: 'uppercase', color: T.soft }}>
              {PICK_COLS.map(([k, label, , right], i) => {
                const sortable = k !== 'truck';
                const on = sortable && sort.key === k;
                return (
                  <Box key={k} data-pick-col={k} onClick={sortable ? () => setSort((s) => ({ key: k as SortKey, dir: s.key === k ? ((-s.dir) as 1 | -1) : -1 })) : undefined}
                    sx={{ position: 'relative', height: '100%', display: 'flex', alignItems: 'center', justifyContent: right ? 'flex-end' : 'flex-start', px: 0.75,
                      cursor: sortable ? 'pointer' : 'default', color: on ? T.ink : undefined, fontWeight: on ? 800 : 700, whiteSpace: 'nowrap' }}>
                    {label}{on ? (sort.dir < 0 ? ' ▼' : ' ▲') : ''}
                    {i < PICK_COLS.length - 1 && <Box onMouseDown={(e) => startResize(i, e)} onClick={(e) => e.stopPropagation()}
                      onDoubleClick={(e) => { e.stopPropagation(); fit(i, shown.map((o) => cellText(o, k))); }} title="Drag to resize · double-click to fit"
                      sx={{ position: 'absolute', right: -4, top: 0, bottom: 0, width: 9, zIndex: 1, cursor: 'col-resize',
                        '&::after': { content: '""', position: 'absolute', left: 4, top: 6, bottom: 6, width: '1px', bgcolor: T.strong }, '&:hover::after': { bgcolor: T.brand, width: '2px' } }} />}
                  </Box>
                );
              })}
            </Box>
            {shown.map((o, i) => (
              <ButtonBase
                key={o.id}
                onClick={() => { setOpen(false); onPick(o.id); }}
                sx={{
                  width: '100%', display: 'grid', gridTemplateColumns: grid, alignItems: 'center', height: 28, px: 1,
                  fontSize: 12, textAlign: 'left', bgcolor: current?.id === o.id ? T.brandSoft : i % 2 ? T.stripe : '#fff', '&:hover': { bgcolor: T.hover },
                  '& > *': { px: 0.75, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }, '& .n': { textAlign: 'right', fontVariantNumeric: 'tabular-nums' },
                  '& .d': { textAlign: 'right', color: T.soft },
                }}
              >
                <Box sx={{ fontWeight: 700 }} title={`#${o.id} · ${o.vendor} · ${STATUS_SHORT[o.status]}`}>{o.order_number}</Box>
                <Box sx={{ color: T.soft }} title={o.description}>{o.description}</Box>
                <Box className="n">{o.lines ? o.lines.toLocaleString() : ''}</Box>
                <Box className="n">{o.cost ? money0(o.cost) : ''}</Box>
                <Box className="n">{o.retail ? money0(o.retail) : ''}</Box>
                <Box className="d">{day(o.bought)}</Box>
                <Box className="d">{day(o.preprocessed)}</Box>
                <Box className="d">{day(o.received)}</Box>
              </ButtonBase>
            ))}
            {!shown.length && <Box sx={{ p: 3, color: T.soft }}>No orders match.</Box>}
            <Box sx={{ px: 1.75, py: 1, fontSize: 12, color: T.soft, borderTop: `1px solid ${T.line}` }}>
              {widthsChanged && <><ButtonBase onClick={resetWidths} sx={{ fontSize: 12, color: T.soft, textDecoration: 'underline' }}>Reset column widths</ButtonBase>{' · '}</>}
              The newest {recent} orders. Older ones:{' '}
              <ButtonBase onClick={() => { setOpen(false); navigate('/inventory/orders'); }} sx={{ fontSize: 12, color: T.brand, fontWeight: 700, textDecoration: 'underline' }}>Orders page</ButtonBase>
            </Box>
          </Box>
        </Box>
      </Popover>
    </>
  );
}

// The open order's facts, one line; a click opens the order's own window (the universal Order modal).
function OrderDetails({ order }: { order: TruckOrder }) {
  const { openObject } = useObjectModal();
  const fact = (label: string, value: string) => (value ? (
    <Box component="span" sx={{ whiteSpace: 'nowrap' }}><Box component="span" sx={{ color: T.faint, fontSize: 10.5, textTransform: 'uppercase', letterSpacing: '.05em', mr: 0.5 }}>{label}</Box>{value}</Box>
  ) : null);
  return (
    <ButtonBase onClick={() => openObject({ type: 'order', id: order.id })} title="Open the order"
      sx={{ display: 'flex', alignItems: 'baseline', gap: 1.75, minWidth: 0, px: 1, py: 0.5, borderRadius: 1.5, textAlign: 'left', fontSize: 13, color: T.ink,
        '&:hover': { bgcolor: T.hover }, '&:hover .ttl': { textDecoration: 'underline' } }}>
      <Box className="ttl" sx={{ fontWeight: 600, minWidth: 0, maxWidth: 520, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{order.vendor} · {order.description}</Box>
      {fact('Lines', order.lines ? order.lines.toLocaleString() : '')}
      {fact('Cost', order.cost ? money0(order.cost) : '')}
      {fact('Retail', order.retail ? money0(order.retail) : '')}
      {fact('Bought', day(order.bought))}
      {fact('Prepped', day(order.preprocessed))}
      {fact('Received', day(order.received))}
    </ButtonBase>
  );
}

// The person's column layout for a table layout (same headers = same layout), kept in this browser:
// the order they dragged, the fields they hid and the widths they dragged.
type ColLayout = { order: number[]; hidden: number[]; widths: Record<number, number>; showEmpty?: number[] };
function useColumnLayout(headers: string[], prefix: string) {
  const key = `${prefix}:${headers.join('|')}`;
  const fresh = (): ColLayout => ({ order: headers.map((_h, i) => i), hidden: [], widths: {} });
  const [lay, setLay] = useState<ColLayout>(fresh);
  useEffect(() => {
    let saved: ColLayout | null = null;
    try { saved = JSON.parse(localStorage.getItem(key) || 'null'); } catch { saved = null; }
    const ok = !!saved && Array.isArray(saved.order) && saved.order.length === headers.length && headers.every((_h, i) => saved!.order.includes(i));
    setLay(ok ? { order: saved!.order, hidden: saved!.hidden || [], widths: saved!.widths || {}, showEmpty: saved!.showEmpty || [] } : fresh());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  const save = (next: ColLayout) => { try { localStorage.setItem(key, JSON.stringify(next)); } catch { /* applies for this visit */ } return next; };
  const move = (from: number, to: number) => setLay((cur) => {
    const order = cur.order.filter((x) => x !== from);
    order.splice(order.indexOf(to) + (cur.order.indexOf(from) < cur.order.indexOf(to) ? 1 : 0), 0, from);
    return save({ ...cur, order });
  });
  const toggle = (c: number) => setLay((cur) => save({ ...cur, hidden: cur.hidden.includes(c) ? cur.hidden.filter((x) => x !== c) : [...cur.hidden, c] }));
  const toggleEmpty = (c: number) => setLay((cur) => { const on = cur.showEmpty || []; return save({ ...cur, showEmpty: on.includes(c) ? on.filter((x) => x !== c) : [...on, c] }); });
  const showAll = () => setLay((cur) => save({ ...cur, hidden: [] }));
  const setWidth = (c: number, w: number, keep: boolean) => setLay((cur) => { const next = { ...cur, widths: { ...cur.widths, [c]: w } }; return keep ? save(next) : next; });
  const reset = () => { try { localStorage.removeItem(key); } catch { /* ignore */ } setLay(fresh()); };
  const changed = lay.hidden.length > 0 || (lay.showEmpty || []).length > 0 || Object.keys(lay.widths).length > 0 || lay.order.some((x, i) => x !== i);
  return { lay, move, toggle, toggleEmpty, showAll, setWidth, reset, changed };
}

type Layer = 'raw' | 'standard' | 'final';
// The three ways to see a truck (Bill 2026-12-02).
const LAYERS: [Layer, string, string][] = [
  ['raw', 'Raw', 'The manifest exactly as uploaded: its own columns, names and values. Read only.'],
  ['standard', 'Standard', "Our columns: the seller's columns mapped into ours, plus our rules. No AI."],
  ['final', 'Final', 'Standard plus every change by a person or the AI.'],
];

type Mark = { rule: string; why: string; was: string; by?: 'person' | 'ai' | 'rule' | '' };
// Final's cell editing: the columns a person may change, the category list, and the save (an error message or null).
type CellEdit = { keys: string[]; categories: Record<string, string[]>; save: (row: number, key: string, value: string) => Promise<string | null> };
// Shading of a changed cell: a person, the AI, a rule (rules only when asked).
const MARK_BG: Record<string, string> = { person: 'rgba(237,108,2,.14)', ai: 'rgba(25,118,210,.11)', rule: 'rgba(46,125,50,.08)' };
type GridRow = { row: number; values: string[]; marks?: Record<string, Mark> };
type GridData = { headers: string[]; keys?: string[]; sources?: string[]; rows: GridRow[] };
type SortSpec = { layer: Layer; col: number; dir: 1 | -1 } | null;
// 18+ (#327): the manifest lines marked 18+, and the tick that marks one. The mark follows the product.
type Age18 = { rows: Set<number>; toggle: (row: number, on: boolean) => void };
const AGE_W = 40;

// One table for every layer. It stays mounted when the layer changes and gets the same rows in the same order,
// so switching Raw / Standard keeps every row where it was. Sorting is only a view; it keeps the row order of the
// layer it was made in until another sort is picked.
// `ours` (Standard): our own fixed columns, so a column with nothing in it is left out until a person shows it, and
// the columns are squeezed to fit the window (the title keeps the most room) instead of scrolling sideways.
function GridTable({ layer, data, order, sort, onSort, menuExtra, cellMarks, ours, empty, edit, age18 }: {
  layer: Layer; data: GridData; order: number[]; sort: SortSpec; onSort: (s: SortSpec) => void;
  menuExtra?: (col: number, close: () => void) => React.ReactNode; cellMarks: boolean; ours?: boolean; empty?: boolean[]; edit?: CellEdit;
  age18?: Age18;
}) {
  const ageW = age18 ? AGE_W : 0;
  // The cell open for a change (Final): double-click opens it; Enter or leaving it saves, Esc puts it back.
  const [editing, setEditing] = useState<{ row: number; c: number } | null>(null);
  const headers = data.headers;
  const byRow = useMemo(() => new Map(data.rows.map((r) => [r.row, r])), [data]);
  const rows = useMemo(() => order.map((n) => byRow.get(n)).filter(Boolean) as GridRow[], [order, byRow]);
  const { lay, move, toggle, toggleEmpty, showAll, setWidth, reset, changed } = useColumnLayout(headers, `prepGrid:${layer}`);
  const [drag, setDrag] = useState<number | null>(null);
  const [over, setOver] = useState<number | null>(null);
  // The field menu: right-click a header (opens at the pointer): that field's actions, every field to show or hide, Reset view.
  const [menu, setMenu] = useState<{ x: number; y: number; col?: number } | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const rv = useVirtualizer({ count: rows.length, getScrollElement: () => scrollRef.current, estimateSize: () => ROW_H, overscan: 16 });
  // Default widths from the longest value in the first rows (capped), so nothing wastes space.
  // Our columns are measured in the table's own type instead (exact, so no column holds room it does not use).
  const auto = useMemo(() => {
    const ctx = ours ? document.createElement('canvas').getContext('2d') : null;
    if (ctx) ctx.font = `${0.72 * parseFloat(getComputedStyle(document.documentElement).fontSize || '16')}px ${getComputedStyle(document.body).fontFamily}`;
    return headers.map((h, c) => {
      if (ctx) {
        let w = ctx.measureText(h).width * 1.15 + 12;  // the header is bold and may carry a sort arrow
        for (const r of data.rows.slice(0, 300)) w = Math.max(w, ctx.measureText(String(r.values[c] ?? '')).width);
        return Math.min(360, Math.max(48, Math.ceil(w) + 20));
      }
      let n = h.length;
      for (const r of data.rows.slice(0, 300)) n = Math.max(n, String(r.values[c] ?? '').length);
      return Math.min(360, Math.max(56, Math.round(n * 7.4) + 22));
    });
  }, [headers, data, ours]);
  const isEmpty = (c: number) => !!ours && !!empty?.[c];
  const shown = (c: number) => !lay.hidden.includes(c) && (!isEmpty(c) || (lay.showEmpty || []).includes(c));
  const cols = lay.order.filter(shown);
  // The room the table has (without its scrollbar), to fit our columns into.
  const [room, setRoom] = useState(0);
  useEffect(() => {
    const el = scrollRef.current;
    if (!el || !ours) return undefined;
    const measure = () => setRoom(el.clientWidth);
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, [ours]);
  const fitted = useMemo(() => {
    if (!ours || !room) return auto;
    const free = cols.filter((c) => lay.widths[c] == null);
    const space = room - 56 - ageW - cols.filter((c) => lay.widths[c] != null).reduce((a, c) => a + lay.widths[c], 0);
    if (free.reduce((a, c) => a + auto[c], 0) <= space) return auto;
    const share = (c: number) => (data.keys?.[c] === 'title' ? 2.6 : 1);
    let lo = 64, hi = 360;  // the widest a column may be: the largest cap that still fits
    for (let i = 0; i < 16; i += 1) {
      const mid = (lo + hi) / 2;
      if (free.reduce((a, c) => a + Math.min(auto[c], mid * share(c)), 0) > space) hi = mid; else lo = mid;
    }
    return auto.map((w, c) => (free.includes(c) ? Math.min(w, Math.floor(lo * share(c))) : w));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ours, room, auto, lay, data.keys, empty, ageW]);
  const width = (c: number) => lay.widths[c] ?? fitted[c];
  const startResize = (c: number, e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const x0 = e.clientX, w0 = width(c);
    let last = w0;
    const onMove = (ev: MouseEvent) => { last = Math.max(40, Math.round(w0 + ev.clientX - x0)); setWidth(c, last, false); };
    const onUp = () => { window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp); setWidth(c, last, true); };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
  };
  const mine = sort && sort.layer === layer ? sort : null;
  // Click a header: A to Z, then Z to A, then back to the file's order.
  const clickSort = (c: number) => onSort(!mine || mine.col !== c ? { layer, col: c, dir: 1 } : mine.dir === 1 ? { layer, col: c, dir: -1 } : null);
  const grid = `56px ${age18 ? `${AGE_W}px ` : ''}${cols.map((c) => `${width(c)}px`).join(' ')}`;
  const total = 56 + ageW + cols.reduce((a, c) => a + width(c), 0);
  const tip = (c: number) => {
    const src = data.sources?.[c];
    return `${headers[c]}${src ? ` ← ${src}` : data.sources ? ' ← a rule' : ''} · click: sort · right-click: field menu · drag: move · edge: size`;
  };
  return (
    <Box sx={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
      <Box ref={scrollRef} sx={{ flex: 1, minHeight: 0, overflow: 'auto', bgcolor: '#fff' }}>
        <Box sx={{ width: total, minWidth: '100%' }}>
          <Box sx={{ position: 'sticky', top: 0, zIndex: 2, display: 'grid', gridTemplateColumns: grid, height: 28, alignItems: 'center',
            background: T.head, borderBottom: `2px solid ${T.strong}`, fontSize: 11, fontWeight: 700, color: T.soft }}>
            <Box onContextMenu={(e) => { e.preventDefault(); setMenu({ x: e.clientX, y: e.clientY }); }} title="Right-click: field menu" sx={{ px: 1, textAlign: 'right' }}>Row</Box>
            {age18 && <Box title="18+ item: the register asks for ID" sx={{ textAlign: 'center' }}>18+</Box>}
            {cols.map((c) => (
              <Box
                key={c}
                draggable
                onDragStart={() => setDrag(c)}
                onDragOver={(e) => { e.preventDefault(); setOver(c); }}
                onDragLeave={() => setOver((o) => (o === c ? null : o))}
                onDrop={(e) => { e.preventDefault(); if (drag != null && drag !== c) move(drag, c); setDrag(null); setOver(null); }}
                onDragEnd={() => { setDrag(null); setOver(null); }}
                onClick={() => clickSort(c)}
                onContextMenu={(e) => { e.preventDefault(); setMenu({ x: e.clientX, y: e.clientY, col: c }); }}
                title={tip(c)}
                sx={{ position: 'relative', px: 1, height: '100%', display: 'flex', alignItems: 'center', cursor: 'pointer', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
                  borderLeft: over === c && drag !== c ? `2px solid ${T.brand}` : '2px solid transparent', opacity: drag === c ? 0.4 : 1, '&:hover': { color: T.ink } }}
              >
                <Box component="span" sx={{ overflow: 'hidden', textOverflow: 'ellipsis', color: mine?.col === c ? T.ink : undefined, fontWeight: mine?.col === c ? 800 : 700 }}>{headers[c]}</Box>
                {mine?.col === c && <Box component="span" sx={{ ml: 0.5, fontSize: 9, color: T.ink, flexShrink: 0 }}>{mine.dir > 0 ? '▲' : '▼'}</Box>}
                <Box onMouseDown={(e) => startResize(c, e)} onClick={(e) => e.stopPropagation()} onDoubleClick={(e) => { e.stopPropagation(); setWidth(c, auto[c], true); }}
                  title="Drag to resize · double-click to fit" draggable={false} onDragStart={(e) => { e.preventDefault(); e.stopPropagation(); }}
                  sx={{ position: 'absolute', right: 0, top: 4, bottom: 4, width: 7, cursor: 'col-resize', borderRight: `1px solid ${T.strong}`, '&:hover': { borderRightColor: T.brand, borderRightWidth: 2 } }} />
              </Box>
            ))}
          </Box>
          <Box sx={{ height: rv.getTotalSize(), position: 'relative' }}>
            {rv.getVirtualItems().map((vi) => {
              const r = rows[vi.index];
              return (
                <Box key={vi.key} sx={{ position: 'absolute', top: vi.start, left: 0, right: 0, height: ROW_H, display: 'grid', gridTemplateColumns: grid, alignItems: 'center',
                  fontSize: '0.72rem', color: T.ink, borderBottom: `1px solid ${T.line}`,
                  bgcolor: age18?.rows.has(r.row) ? 'rgba(211,47,47,.10)' : vi.index % 2 ? T.stripe : '#fff', '&:hover': { bgcolor: age18?.rows.has(r.row) ? 'rgba(211,47,47,.16)' : T.hover } }}>
                  <Box sx={{ px: 1, textAlign: 'right', color: T.faint, fontVariantNumeric: 'tabular-nums' }}>{r.row}</Box>
                  {age18 && (
                    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
                      <input type="checkbox" aria-label={`Row ${r.row} is 18+`} data-testid={`age18-row-${r.row}`} checked={age18.rows.has(r.row)}
                        onChange={(e) => age18.toggle(r.row, e.target.checked)} style={{ width: 15, height: 15, margin: 0, cursor: 'pointer', accentColor: '#d32f2f' }} />
                    </Box>
                  )}
                  {cols.map((c) => {
                    const v = String(r.values[c] ?? '');
                    const key = data.keys?.[c] || '';
                    const m = key ? r.marks?.[key] : undefined;
                    const canEdit = !!edit && edit.keys.includes(key);
                    const t = (m ? `${v}\n— ${m.rule}${m.why ? `: ${m.why}` : ''}${m.was ? `\n— Standard: ${m.was}` : ''}` : v) + (canEdit ? '\n(double-click to change)' : '');
                    const by = m?.by || 'rule';
                    const shade = m && (by !== 'rule' || cellMarks) ? MARK_BG[by] : undefined;
                    if (edit && editing && editing.row === r.row && editing.c === c) {
                      const catAt = data.keys?.indexOf('category') ?? -1;
                      return (
                        <CellEditor key={c} field={key} value={v} categories={edit.categories} category={catAt >= 0 ? String(r.values[catAt] ?? '') : ''}
                          onDone={(next) => { setEditing(null); if (next !== null && next !== v) void edit.save(r.row, key, next); }} />
                      );
                    }
                    return (
                      <Box key={c} title={t} onDoubleClick={canEdit ? () => setEditing({ row: r.row, c }) : undefined}
                        sx={{ px: 1, height: '100%', display: 'flex', alignItems: 'center', minWidth: 0, bgcolor: shade, cursor: canEdit ? 'text' : undefined }}>
                        <Box component="span" sx={{ whiteSpace: 'pre', overflow: 'hidden', textOverflow: 'ellipsis' }}>{v}</Box>
                      </Box>
                    );
                  })}
                </Box>
              );
            })}
          </Box>
        </Box>
      </Box>
      <Popover open={!!menu} onClose={() => setMenu(null)} anchorReference="anchorPosition" anchorPosition={{ top: menu?.y ?? 0, left: menu?.x ?? 0 }}
        onContextMenu={(e) => e.preventDefault()}
        slotProps={{ paper: { sx: { mt: 0.5, width: 300, maxHeight: 600, display: 'flex', flexDirection: 'column' } } }}>
        {menu?.col != null && (() => {
          const c = menu.col;
          const item = (label: string, act: () => void, on = false) => (
            <ButtonBase onClick={() => { act(); setMenu(null); }}
              sx={{ width: '100%', justifyContent: 'flex-start', px: 1.5, py: 0.6, fontSize: 13, color: T.ink, fontWeight: on ? 700 : 400, '&:hover': { bgcolor: T.hover } }}>{label}</ButtonBase>
          );
          return (
            <Box sx={{ borderBottom: `1px solid ${T.line}`, py: 0.5 }}>
              <Box sx={{ px: 1.5, py: 0.5, fontSize: 12, fontWeight: 800, color: T.ink, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {headers[c]}{data.sources ? <Box component="span" sx={{ fontWeight: 500, color: T.soft }}> ← {data.sources[c] || 'a rule'}</Box> : null}
              </Box>
              {item('Sort A to Z (smallest first)', () => onSort({ layer, col: c, dir: 1 }), mine?.col === c && mine.dir === 1)}
              {item('Sort Z to A (largest first)', () => onSort({ layer, col: c, dir: -1 }), mine?.col === c && mine.dir === -1)}
              {sort && item("Back to the file's order", () => onSort(null))}
              {cols.length > 1 && item('Hide this field', () => { if (mine?.col === c) onSort(null); toggle(c); })}
              {item('Fit width to contents', () => setWidth(c, auto[c], true))}
              {menuExtra?.(c, () => setMenu(null))}
            </Box>
          );
        })()}
        <Box sx={{ px: 1.5, py: 1, fontSize: 11, fontWeight: 700, color: T.soft, textTransform: 'uppercase', letterSpacing: '.06em', borderBottom: `1px solid ${T.line}` }}>
          Fields · {cols.length} of {headers.length} shown
        </Box>
        <Box sx={{ flex: 1, overflow: 'auto', py: 0.5 }}>
          {lay.order.map((c) => {
            const on = shown(c);
            return (
              <ButtonBase key={c} onClick={() => (isEmpty(c) && !lay.hidden.includes(c) ? toggleEmpty(c) : toggle(c))}
                sx={{ width: '100%', justifyContent: 'flex-start', gap: 1, px: 1.5, py: 0.5, fontSize: 13, color: on ? T.ink : T.faint, '&:hover': { bgcolor: T.hover } }}>
                <Box component="span" sx={{ width: 16, height: 16, borderRadius: 0.5, border: `1.5px solid ${on ? T.brand : T.strong}`, bgcolor: on ? T.brand : '#fff',
                  color: '#fff', fontSize: 11, lineHeight: '13px', textAlign: 'center', flexShrink: 0 }}>{on ? '✓' : ''}</Box>
                <Box component="span" sx={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{headers[c]}{isEmpty(c) ? ' (empty in this file)' : ''}</Box>
              </ButtonBase>
            );
          })}
        </Box>
        <Box sx={{ display: 'flex', gap: 1, p: 1, borderTop: `1px solid ${T.line}` }}>
          <ButtonBase onClick={showAll} disabled={!lay.hidden.length} sx={{ fontSize: 12, px: 1, py: 0.5, border: `1px solid ${T.line}`, borderRadius: 1, color: lay.hidden.length ? T.ink : T.faint }}>Show all</ButtonBase>
          <ButtonBase onClick={() => { onSort(null); reset(); setMenu(null); }} disabled={!changed && !sort} sx={{ fontSize: 12, px: 1, py: 0.5, border: `1px solid ${changed || sort ? T.brand : T.line}`, borderRadius: 1, color: changed || sort ? '#1b5e20' : T.faint, fontWeight: 600 }}>
            Reset view
          </ButtonBase>
        </Box>
      </Popover>
    </Box>
  );
}

// One cell open for a change: a box to type in, or the list for Category and Subcategory.
function CellEditor({ field, value, categories, category, onDone }: {
  field: string; value: string; categories: Record<string, string[]>; category: string; onDone: (next: string | null) => void;
}) {
  const [text, setText] = useState(value);
  const done = useRef(false);
  const finish = (next: string | null) => { if (!done.current) { done.current = true; onDone(next); } };
  const box = { width: '100%', height: '100%', fontSize: '0.72rem', border: `2px solid ${T.brand}`, bgcolor: '#fff', px: 0.75 };
  if (field === 'category' || field === 'subcategory') {
    const opts = field === 'category' ? Object.keys(categories) : ['', ...(categories[category] || [])];
    return (
      <Box component="select" autoFocus value={value} onChange={(e: React.ChangeEvent<HTMLSelectElement>) => finish(e.target.value)}
        onBlur={() => finish(null)} onKeyDown={(e: React.KeyboardEvent) => { if (e.key === 'Escape') finish(null); }} sx={box}>
        {!opts.includes(value) && <option value={value}>{value || '(none)'}</option>}
        {opts.map((o) => <option key={o || 'none'} value={o}>{o || '(none)'}</option>)}
      </Box>
    );
  }
  return (
    <InputBase autoFocus value={text} onChange={(e) => setText(e.target.value)} onFocus={(e) => e.target.select()}
      onBlur={() => finish(text)} onKeyDown={(e) => { if (e.key === 'Enter') finish(text); if (e.key === 'Escape') finish(null); }}
      inputProps={{ 'aria-label': `Change ${field}` }} sx={box} />
  );
}

// Sorting is only a view: numbers (with $ or commas) sort as numbers, words as words, blanks last.
function sortRows(rows: GridRow[], col: number, dir: 1 | -1): number[] {
  const num = (v: string) => { const t = v.replace(/[$,\s]/g, ''); return t !== '' && !Number.isNaN(Number(t)) ? Number(t) : null; };
  return rows.slice().sort((a, b) => {
    const x = String(a.values[col] ?? ''), y = String(b.values[col] ?? '');
    if (!x.trim() || !y.trim()) return x.trim() ? -1 : y.trim() ? 1 : a.row - b.row;
    const nx = num(x), ny = num(y);
    const c = nx != null && ny != null ? nx - ny : x.localeCompare(y, undefined, { sensitivity: 'base', numeric: true });
    return (c || a.row - b.row) * (c ? dir : 1);
  }).map((r) => r.row);
}

const MAP_KEY = (orderId: number) => `prepStandardMap:${orderId}`;

export default function PrepTruckPage() {
  const { orderId } = useParams();
  const navigate = useNavigate();
  const id = orderId ? Number(orderId) : null;
  const ordersQ = useQuery({ queryKey: ['prepTruck', 'orders', id], queryFn: () => prepTruckApi.orders(id), staleTime: 30_000, placeholderData: (prev) => prev });
  const orders = ordersQ.data?.orders || [];
  const current = orders.find((o) => o.id === id) || null;
  // A mapping the person tried (field -> seller column), kept per order in this browser until they put it back.
  const [map, setMap] = useState<Record<string, string>>({});
  useEffect(() => {
    if (!id) return;
    try { setMap(JSON.parse(localStorage.getItem(MAP_KEY(id)) || '{}') || {}); } catch { setMap({}); }
  }, [id]);
  const saveMap = (next: Record<string, string>) => {
    setMap(next);
    if (id) { try { localStorage.setItem(MAP_KEY(id), JSON.stringify(next)); } catch { /* applies for this visit */ } }
  };
  const rawQ = useQuery({ queryKey: ['prepTruck', 'raw', id], queryFn: () => prepTruckApi.raw(id as number), enabled: !!id, staleTime: 60_000 });
  const stdQ = useQuery({ queryKey: ['prepTruck', 'standard', id, map], queryFn: () => prepTruckApi.standard(id as number, map), enabled: !!id, staleTime: 60_000, placeholderData: (prev) => prev });
  const finQ = useQuery({ queryKey: ['prepTruck', 'final', id, map], queryFn: () => prepTruckApi.final(id as number, map), enabled: !!id, staleTime: 30_000, placeholderData: (prev) => prev });
  const raw = rawQ.data;
  const std = stdQ.data;
  const fin = finQ.data;
  const qc = useQueryClient();
  // 18+ (#327): tick a line in any layer. Kept by order and row, so it lasts through Final, Send and check-in.
  const age18Q = useQuery({ queryKey: ['age18-lines', id], queryFn: () => getAge18Lines(id as number), enabled: !!id, staleTime: 30_000 });
  const age18 = useMemo<Age18 | undefined>(() => (id ? {
    rows: new Set(age18Q.data?.rows ?? []),
    toggle: (row, on) => {
      const key = ['age18-lines', id];
      const before = qc.getQueryData<{ rows: number[] }>(key);
      const now = new Set(before?.rows ?? []);
      if (on) now.add(row); else now.delete(row);
      qc.setQueryData(key, { rows: [...now] });  // shown at once; the server's answer replaces it
      setAge18Line(id, row, on).then((saved) => qc.setQueryData(key, saved)).catch(() => qc.setQueryData(key, before));
    },
  } : undefined), [id, age18Q.data, qc]);
  const [finMsg, setFinMsg] = useState('');
  const [undoStack, setUndoStack] = useState<number[]>([]);
  const [starting, setStarting] = useState(false);
  useEffect(() => { setFinMsg(''); setUndoStack([]); }, [id]);
  const errText = (e: unknown) => (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail || 'That did not save.';
  const startFinal = async () => {
    if (!id) return;
    setStarting(true);
    setFinMsg('');
    try { qc.setQueryData(['prepTruck', 'final', id, map], await prepTruckApi.startFinal(id, map)); } catch (e) { setFinMsg(errText(e)); }
    setStarting(false);
  };
  const saveCell = async (row: number, key: string, value: string): Promise<string | null> => {
    if (!id) return null;
    try {
      const res = await prepTruckApi.editFinal(id, row, key, value, map);
      qc.setQueryData<FinalManifest>(['prepTruck', 'final', id, map], (old) => old && { ...old, rows: old.rows.map((r: FinalRow) => (r.row === row ? res.row : r)) });
      setUndoStack((st) => [...st, res.action_id]);
      setFinMsg('');
      return null;
    } catch (e) { const m = errText(e); setFinMsg(m); return m; }
  };
  const undoLast = async () => {
    const last = undoStack[undoStack.length - 1];
    if (!last) return;
    try { await prepTruckApi.undo(last); setUndoStack((st) => st.slice(0, -1)); setFinMsg(''); await finQ.refetch(); } catch (e) { setFinMsg(errText(e)); }
  };
  const finEdit: CellEdit | undefined = fin?.started && !fin.sent ? { keys: fin.editable, categories: fin.categories || {}, save: saveCell } : undefined;
  const finCounts = useMemo(() => {
    const n = { person: 0, ai: 0 };
    for (const r of fin?.rows || []) for (const m of Object.values(r.marks || {})) { if (m.by === 'person') n.person += 1; else if (m.by === 'ai') n.ai += 1; }
    return n;
  }, [fin]);
  const [layer, setLayer] = useState<Layer>('raw');
  const [query, setQuery] = useState('');
  const [sort, setSort] = useState<SortSpec>(null);
  const [cellMarks, setCellMarks] = useState(false);
  useEffect(() => { setSort(null); setQuery(''); }, [id]);
  // The rows shown, the same on every layer: search looks in Raw and Standard; the order comes from the sorted layer.
  const order = useMemo(() => {
    if (!raw) return [];
    const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const stdText = new Map((std?.rows || []).map((r) => [r.row, r.values.join(' ').toLowerCase()]));
    const hit = (r: GridRow) => {
      if (!words.length) return true;
      const text = `${r.values.join(' ').toLowerCase()} ${stdText.get(r.row) || ''}`;
      return words.every((w) => text.includes(w));
    };
    const found = raw.rows.filter(hit);
    if (!sort) return found.map((r) => r.row);
    const keep = new Set(found.map((r) => r.row));
    const layerRows = sort.layer === 'standard' ? std?.rows : sort.layer === 'final' ? fin?.rows : undefined;
    const src = layerRows ? layerRows.filter((r) => keep.has(r.row)) : found;
    return sortRows(src, sort.col, sort.dir);
  }, [raw, std, fin, query, sort]);
  const data: GridData | null = layer === 'raw' ? raw || null : layer === 'standard' ? std || null : fin?.started ? fin : null;
  const stdEmpty = useMemo(() => (std ? std.headers.map((_h, c) => std.rows.every((r) => !String(r.values[c] ?? '').trim())) : []), [std]);
  const finEmpty = useMemo(() => (fin?.started ? fin.headers.map((_h, c) => fin.rows.every((r) => !String(r.values[c] ?? '').trim())) : []), [fin]);
  const emptyNames = std ? std.headers.filter((_h, c) => stdEmpty[c]) : [];
  const changedCells = useMemo(() => (std ? std.rows.reduce((a, r) => a + Object.keys(r.marks || {}).length, 0) : 0), [std]);
  const mapped = Object.keys(map).length;
  // Standard's own header actions: take a field from another seller column, and show the cells a rule changed.
  const stdMenu = (c: number, close: () => void) => {
    if (!std) return null;
    const field = std.fields[c];
    return (
      <Box sx={{ borderTop: `1px solid ${T.line}`, mt: 0.5, pt: 0.5 }}>
        <ButtonBase onClick={() => { setCellMarks((v) => !v); close(); }}
          sx={{ width: '100%', justifyContent: 'flex-start', px: 1.5, py: 0.6, fontSize: 13, color: T.ink, '&:hover': { bgcolor: T.hover } }}>
          {cellMarks ? 'Hide' : 'Shade'} the cells a rule changed
        </ButtonBase>
        {field && (
          <>
            <Box sx={{ px: 1.5, pt: 0.75, pb: 0.25, fontSize: 10.5, fontWeight: 700, color: T.soft, textTransform: 'uppercase', letterSpacing: '.06em' }}>Take {std.headers[c]} from</Box>
            <Box sx={{ maxHeight: 180, overflow: 'auto' }}>
              {[''].concat(std.seller_headers).map((h) => {
                const on = (std.sources[c] || '') === h;
                return (
                  <ButtonBase key={h || 'none'} onClick={() => { saveMap({ ...map, [field]: h }); close(); }}
                    sx={{ width: '100%', justifyContent: 'flex-start', px: 1.5, py: 0.4, fontSize: 12.5, color: on ? '#1b5e20' : T.ink, fontWeight: on ? 700 : 400, '&:hover': { bgcolor: T.hover } }}>
                    {on ? '● ' : ''}{h || '(no column)'}
                  </ButtonBase>
                );
              })}
            </Box>
            {map[field] !== undefined && (
              <ButtonBase onClick={() => { const next = { ...map }; delete next[field]; saveMap(next); close(); }}
                sx={{ width: '100%', justifyContent: 'flex-start', px: 1.5, py: 0.6, fontSize: 13, color: T.brand, fontWeight: 600, '&:hover': { bgcolor: T.hover } }}>
                Back to the column found by name
              </ButtonBase>
            )}
          </>
        )}
      </Box>
    );
  };
  const loading = layer === 'raw' ? rawQ.isLoading : layer === 'standard' ? stdQ.isLoading : finQ.isLoading;
  const money = (n: number) => `$${Math.round(n).toLocaleString()}`;
  const inProcessing = current?.status === 'processing' || current?.status === 'closed';
  return (
    <Box sx={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', bgcolor: T.page }}>
      <PageHead>
        <OrderPicker orders={orders} recent={ordersQ.data?.recent || 50} current={current} onPick={(n) => navigate(`/preprocessing/${n}`)} />
        {ordersQ.isLoading && <CircularProgress size={16} />}
        {current && <OrderDetails order={current} />}
      </PageHead>
      {id && (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, px: 2, py: 0.75, bgcolor: '#fff', borderBottom: `1px solid ${T.line}` }}>
          <Box role="group" aria-label="Show" sx={{ display: 'inline-flex', border: `1px solid ${T.line}`, borderRadius: 1.5, overflow: 'hidden' }}>
            {LAYERS.map(([k, label, hint], i) => (
              <ButtonBase key={k} onClick={() => setLayer(k)} title={hint}
                sx={{ px: 1.5, py: 0.5, fontSize: 13, fontWeight: layer === k ? 700 : 500, color: layer === k ? '#1b5e20' : T.soft, bgcolor: layer === k ? T.brandSoft : '#fff',
                  borderLeft: i ? `1px solid ${T.line}` : 'none' }}>
                {label}
              </ButtonBase>
            ))}
          </Box>
          <InputBase placeholder="Search every column…" value={query} onChange={(e) => setQuery(e.target.value)}
            sx={{ fontSize: 13, px: 1, py: 0.25, border: `1px solid ${T.line}`, borderRadius: 1, width: 300 }} />
          {layer === 'final' && fin?.started && fin.totals && (
            <Box sx={{ fontSize: 12, color: T.soft, whiteSpace: 'nowrap', display: 'flex', gap: 1.25, alignItems: 'center' }}>
              <span><b style={{ color: T.ink, fontSize: 13 }}>{money(fin.totals.price)}</b> Price · {money(fin.totals.retail)} retail · <b style={{ color: T.ink }}>{fin.totals.retail ? Math.round((100 * fin.totals.price) / fin.totals.retail) : 0}%</b></span>
              <span>· {fin.totals.lines - fin.totals.priced ? `${(fin.totals.lines - fin.totals.priced).toLocaleString()} rows with no Price · ` : ''}<span style={{ background: MARK_BG.person, padding: '0 4px' }}>{finCounts.person.toLocaleString()} by a person</span> <span style={{ background: MARK_BG.ai, padding: '0 4px' }}>{finCounts.ai.toLocaleString()} by the AI</span></span>
              <span>· {fin.sent ? `in Processing since ${String(fin.sent_at || '').slice(0, 10)}: read only` : 'double-click a cell to change it'}</span>
              {undoStack.length > 0 && !fin.sent && <ButtonBase onClick={undoLast} sx={{ fontSize: 12, color: T.brand, fontWeight: 600, textDecoration: 'underline' }}>Undo last change{undoStack.length > 1 ? ` (${undoStack.length})` : ''}</ButtonBase>}
            </Box>
          )}
          {layer === 'final' && finMsg && <Box sx={{ fontSize: 12, color: '#b3261e', whiteSpace: 'nowrap' }}>{finMsg}</Box>}
          {raw && layer !== 'final' && (
            <Box sx={{ fontSize: 12, color: T.soft, whiteSpace: 'nowrap' }} title={raw.filename}>
              {query.trim() ? <><b style={{ color: T.ink }}>{order.length.toLocaleString()}</b> of </> : null}{raw.rows.length.toLocaleString()} rows ·{' '}
              {layer === 'raw' ? `${raw.headers.length} columns · exactly as uploaded, read only`
                : `${std ? std.headers.length : '-'} columns${emptyNames.length ? ` (empty: ${emptyNames.join(', ')})` : ''} · mapping and rules, no AI · ${changedCells.toLocaleString()} cells changed by a rule${mapped ? ` · ${mapped} field${mapped > 1 ? 's' : ''} mapped by you` : ''}`}
            </Box>
          )}
        </Box>
      )}
      {!id ? <Box sx={{ p: 4, color: T.soft }}>Pick an order to see its manifest.</Box>
        : layer === 'final' && fin && !fin.started ? (
          <Box sx={{ p: 4, color: T.soft, maxWidth: 640, lineHeight: 1.6 }}>
            <Box sx={{ fontWeight: 700, color: T.ink, mb: 0.5 }}>Final is not started on this truck</Box>
            {inProcessing ? 'This truck is already in Processing: its prices are changed there.' : (
              <>
                <Box sx={{ mb: 1.5 }}>Start makes Final from Standard, with retail and Price by the truck rule. Then change any cell.</Box>
                <ButtonBase onClick={startFinal} disabled={starting || !raw?.rows.length}
                  sx={{ px: 2, py: 0.75, borderRadius: 1.5, bgcolor: T.brand, color: '#fff', fontWeight: 700, fontSize: 13, opacity: starting ? 0.6 : 1 }}>
                  {starting ? 'Starting…' : 'Start Final'}
                </ButtonBase>
                {finMsg && <Box sx={{ mt: 1, color: '#b3261e' }}>{finMsg}</Box>}
              </>
            )}
          </Box>
        ) : loading ? <Box sx={{ p: 4 }}><CircularProgress size={22} /></Box>
          : (layer === 'raw' ? rawQ.isError : layer === 'standard' ? stdQ.isError : finQ.isError) ? <Box sx={{ p: 4, color: '#b3261e' }}>The manifest could not load.</Box>
            : !raw?.rows.length ? <Box sx={{ p: 4, color: T.soft }}>{raw?.has_file ? 'The manifest file is uploaded but its lines have not been read yet.' : 'No manifest uploaded on this order.'}</Box>
              : !order.length ? <Box sx={{ p: 4, color: T.soft }}>No rows match the search.</Box>
                : data && <GridTable layer={layer} data={data} order={order} sort={sort} onSort={setSort} cellMarks={cellMarks}
                  menuExtra={layer === 'standard' ? stdMenu : undefined} ours={layer !== 'raw'} empty={layer === 'standard' ? stdEmpty : layer === 'final' ? finEmpty : undefined}
                  edit={layer === 'final' ? finEdit : undefined} age18={age18} />}
    </Box>
  );
}
