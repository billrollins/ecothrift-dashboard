/** The right of the lot window: every manifest line at what it should sell for, and what similar lots closed at. */
import { useMemo, useRef, useState, type ReactNode } from 'react';
import { CircularProgress, Menu, MenuItem } from '@mui/material';
import { styled } from '@mui/material/styles';
import { useVirtualizer } from '@tanstack/react-virtual';
import { IconDelete, IconSearch, IconUpload } from '../../../icons/ecoIcons';
import type { Lot, LotDetail, LotLineRow } from '../../../types/buying.types';
import { Cross, useWidth } from './bits';
import { c, CUT, NARROW, TABULAR } from './look';
import { NONE, num, pct, usd, words } from './lots';
import { useRemoveManifest } from './useAuctions';

// ── The lines ────────────────────────────────────────────────────────────────

/** `LINE_COLS` in apps/buying/services/lot_review.py. */
const AT = { title: 0, brand: 1, qty: 2, retail: 3, category: 4, each: 5, bins: 6, total: 7, basis: 8, sold: 9 } as const;
const text = (row: LotLineRow, i: number) => String(row[i] ?? '');
const n = (row: LotLineRow, i: number) => Number(row[i]) || 0;

type Basis = '' | 'ours' | 'seller';
type LineSort = 'title' | 'retail' | 'rate' | 'each' | 'qty' | 'bins' | 'total';
export interface LineFilter { category: string; basis: Basis; text: string; sort: LineSort; dir: 1 | -1 }
export const ALL_LINES: LineFilter = { category: '', basis: '', text: '', sort: 'total', dir: -1 };

const LINE_VALUE: Record<LineSort, (row: LotLineRow) => number | string> = {
  title: (r) => text(r, AT.title).toLowerCase(),
  retail: (r) => n(r, AT.retail),
  rate: (r) => (n(r, AT.retail) ? n(r, AT.each) / n(r, AT.retail) : 0),
  each: (r) => n(r, AT.each),
  qty: (r) => n(r, AT.qty),
  bins: (r) => n(r, AT.bins),
  total: (r) => n(r, AT.total),
};

export function pickLines(rows: LotLineRow[], f: LineFilter): LotLineRow[] {
  const find = f.text.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const value = LINE_VALUE[f.sort];
  return rows
    .filter((r) => (!f.category || r[AT.category] === f.category) && (!f.basis || r[AT.basis] === f.basis)
      && find.every((w) => `${text(r, AT.title)} ${text(r, AT.brand)}`.toLowerCase().includes(w)))
    .sort((a, b) => { const x = value(a); const y = value(b); return (x < y ? -1 : x > y ? 1 : 0) * f.dir || n(b, AT.total) - n(a, AT.total); });
}

export interface LineTotals { lines: number; units: number; retail: number; total: number; bins: number }
export const addLines = (rows: LotLineRow[]): LineTotals => rows.reduce<LineTotals>((sum, r) => ({
  lines: sum.lines + 1, units: sum.units + n(r, AT.qty), retail: sum.retail + n(r, AT.qty) * n(r, AT.retail), total: sum.total + n(r, AT.total), bins: sum.bins + n(r, AT.bins),
}), { lines: 0, units: 0, retail: 0, total: 0, bins: 0 });

/** One piece's money: whole dollars, cents under ten. */
export const each = (v: number): string => (v < 10 ? v.toFixed(2) : num(v));

/** Pieces of a line that go to THE BINS; of a case of many, a part of a case. */
export const binsText = (row: LotLineRow): string => { const v = n(row, AT.bins); return !v ? '' : Number.isInteger(v) ? num(v) : v.toFixed(1); };

/** What a line's price rests on: our own sales of the item, else of its kind from this seller, else of its kind, else the seller's average. */
export function fromText(row: LotLineRow, seller: string, short: (name: string) => string): string {
  const kind = short(text(row, AT.category));
  switch (text(row, AT.basis)) {
    case 'ours': return `This item, ${num(n(row, AT.sold))} sold`;
    case 'seller category': return `${seller} ${kind}`;
    case 'category': return kind;
    default: return `${seller} average`;
  }
}

export const shortNames = (detail: LotDetail) => {
  const names = new Map(detail.summary?.categories.map((x) => [x.name, x.short]));
  return (name: string) => names.get(name) ?? (name || 'Mixed');
};

const Bar = styled('div')({
  display: 'flex', alignItems: 'center', gap: 6, padding: '0 14px 0 16px', height: 46, borderBottom: `1px solid ${c.line}`, fontSize: 13, color: c.mid, ...TABULAR,
  '& .sides': { display: 'flex', height: 30, borderRadius: 7, border: `1px solid ${c.line}`, overflow: 'hidden', flex: 'none', marginRight: 8 },
  '& .sides button': { border: 0, background: '#fff', padding: '0 11px', font: 'inherit', fontWeight: 600, color: c.mid, cursor: 'pointer' },
  '& .sides button + button': { borderLeft: `1px solid ${c.line}` },
  '& .sides button:hover': { background: c.hover },
  '& .sides button.on, & .sides button.on:hover': { background: '#565E58', color: '#fff' },
  '& .chips': { flex: 1, minWidth: 0, display: 'flex', flexWrap: 'wrap', gap: '6px 5px', height: 30, overflow: 'hidden' },
  '& button.chip': { height: 30, border: `1px solid ${c.line}`, borderRadius: 7, background: '#fff', padding: '0 9px', font: 'inherit', fontWeight: 500, color: 'inherit', whiteSpace: 'nowrap', cursor: 'pointer', display: 'inline-flex', gap: 6, alignItems: 'center' },
  '& button.chip b': { fontWeight: 600, color: c.ink },
  '& button.chip:hover': { background: c.hover },
  '& button.chip.on, & button.chip.on b': { background: c.greenWash, borderColor: c.greenEdge, color: c.greenDark },
  '& label': { width: 140, height: 30, border: `1px solid ${c.line}`, borderRadius: 7, display: 'flex', alignItems: 'center', gap: 6, padding: '0 4px 0 8px', color: c.soft, flex: 'none' },
  '& label:focus-within': { borderColor: c.green },
  '& input': { border: 0, outline: 0, background: 'none', font: 'inherit', color: c.ink, width: '100%', minWidth: 0 },
  '& label button': { border: 0, background: 'none', padding: 4, cursor: 'pointer', color: 'inherit' },
});

/** A wrong file: its lines come off on the second tap. */
export function RemoveManifest({ detail, className, children }: { detail: LotDetail; className: string; children: ReactNode }) {
  const [at, setAt] = useState<HTMLElement | null>(null);
  const remove = useRemoveManifest();
  return (
    <>
      <button type="button" className={className} title="Remove manifest" aria-label="Remove manifest" aria-haspopup="menu" disabled={remove.isPending} onClick={(e) => setAt(e.currentTarget)}>{children}</button>
      <Menu open={!!at} anchorEl={at} onClose={() => setAt(null)} slotProps={{ paper: { sx: { mt: 0.5 } } }}>
        <MenuItem sx={{ fontSize: 13.5, fontWeight: 600, color: c.red, gap: 1 }} onClick={() => { setAt(null); remove.mutate(detail.lot.id); }}>
          <IconDelete style={{ fontSize: 17 }} />Remove {num(detail.lines.rows.length)} line{detail.lines.rows.length === 1 ? '' : 's'}
        </MenuItem>
      </Menu>
    </>
  );
}

interface Chip { key: string; label: string; total: number; category: string; basis: Basis }

/** Where the money is: what we sold before, what only has the seller's average, then category by category. */
function chipsOf(detail: LotDetail): { all: number; chips: Chip[] } {
  const short = shortNames(detail);
  const cats = new Map<string, number>();
  const by: Record<string, number> = {};
  let all = 0;
  for (const r of detail.lines.rows) {
    const total = n(r, AT.total);
    all += total;
    cats.set(text(r, AT.category), (cats.get(text(r, AT.category)) ?? 0) + total);
    by[text(r, AT.basis)] = (by[text(r, AT.basis)] ?? 0) + total;
  }
  const basis: Chip[] = [
    { key: '#ours', label: 'This item', total: by.ours ?? 0, category: '', basis: 'ours' as const },
    { key: '#seller', label: `${detail.lot.seller} average`, total: by.seller ?? 0, category: '', basis: 'seller' as const },
  ].filter((x) => x.total >= 0.5);
  return {
    all,
    chips: [...basis, ...[...cats].sort((a, b) => b[1] - a[1]).map(([name, total]) => ({ key: name || '#mixed', label: short(name), total, category: name, basis: '' as const }))],
  };
}

function LineBar({ detail, filter, onFilter }: { detail: LotDetail; filter: LineFilter; onFilter: (f: LineFilter) => void }) {
  const [ref, width] = useWidth();
  const [at, setAt] = useState<HTMLElement | null>(null);
  const { all, chips } = useMemo(() => chipsOf(detail), [detail]);
  const isOn = (x: Chip) => (x.basis ? filter.basis === x.basis : !filter.basis && filter.category === x.category && !!x.category);
  // As many as fit (7.2 px a letter, 31 of padding), the rest under "+n"; one picked there takes the last place.
  const fit = (list: Chip[]) => {
    let left = width - (`All${num(all)}`.length * 7.2 + 31);
    const out: Chip[] = [];
    for (const x of list) {
      left -= `${x.label}${num(x.total)}`.length * 7.2 + 31;
      if (left < 0) break;
      out.push(x);
    }
    return out;
  };
  let shown = fit(chips);
  const picked = chips.find(isOn);
  if (picked && !shown.includes(picked)) shown = [...fit([picked, ...chips]).filter((x) => x !== picked), picked];
  const pick = (x: Pick<Chip, 'category' | 'basis'>) => onFilter({ ...filter, category: x.category, basis: x.basis });
  return (
    <>
      <div className="chips" ref={ref}>
        <button type="button" className={`chip${filter.category || filter.basis ? '' : ' on'}`} onClick={() => pick({ category: '', basis: '' })}>All<b>{num(all)}</b></button>
        {shown.map((x) => <button key={x.key} type="button" className={`chip${isOn(x) ? ' on' : ''}`} aria-pressed={isOn(x)} onClick={() => pick(x)}>{x.label}<b>{num(x.total)}</b></button>)}
      </div>
      <button type="button" className="chip" style={{ visibility: chips.length > shown.length ? 'visible' : 'hidden', minWidth: 48, justifyContent: 'center' }} aria-haspopup="menu" onClick={(e) => setAt(e.currentTarget)}>
        +{chips.length - shown.length}
      </button>
      <Menu open={!!at} anchorEl={at} onClose={() => setAt(null)} slotProps={{ paper: { sx: { mt: 0.5, maxHeight: 460, '& .MuiMenuItem-root': { fontSize: 13, minHeight: 30, gap: 4, justifyContent: 'space-between', ...TABULAR } } } }}>
        {chips.map((x) => (
          <MenuItem key={x.key} selected={isOn(x)} onClick={() => { setAt(null); pick(x); }}>{x.label}<b style={{ fontWeight: 600 }}>{num(x.total)}</b></MenuItem>
        ))}
      </Menu>
      <label>
        <IconSearch style={{ fontSize: 16 }} />
        <input value={filter.text} placeholder="Search" aria-label="Search lines" onChange={(e) => onFilter({ ...filter, text: e.target.value })} />
        {filter.text && <button type="button" aria-label="Clear the search" onClick={() => onFilter({ ...filter, text: '' })}><Cross size={11} /></button>}
      </label>
      <RemoveManifest detail={detail} className="chip"><IconDelete style={{ fontSize: 17 }} /></RemoveManifest>
    </>
  );
}

const ROW = 27;

const Lines = styled('div')({
  flex: 1, display: 'flex', flexDirection: 'column', overflow: 'auto', minHeight: 0, fontSize: 13, color: c.ink, ...TABULAR,
  '& .head, & .foot': { flex: 'none' },
  '& .rows': { flex: '1 0 auto', position: 'relative' },
  '& .head, & .line, & .foot': {
    display: 'grid', gridTemplateColumns: 'minmax(0,1fr) 186px 74px 74px 76px 52px 80px 84px', alignItems: 'center', textAlign: 'right', padding: '0 12px 0 9px',
    [NARROW]: { gridTemplateColumns: 'minmax(0,1fr) 152px 64px 68px 70px 44px 74px 70px' },
  },
  '&.like .head, &.like .line': { gridTemplateColumns: '92px minmax(0,1fr) 66px 86px 86px 80px 90px' },
  '& .head > *, & .line > *, & .foot > *': { padding: '0 7px', ...CUT },
  '& .head': { position: 'sticky', top: 0, zIndex: 2, height: 30, background: c.head, borderBottom: `1px solid ${c.line}`, fontSize: 12, fontWeight: 600, color: c.mid },
  '& .head button': { font: 'inherit', color: 'inherit', textAlign: 'right', border: 0, background: 'none', height: 29, cursor: 'pointer' },
  '& .head button.l': { textAlign: 'left' },
  '& .head button:hover': { color: c.greenDark },
  '& .head button.by': { color: c.ink, fontWeight: 700 },
  '& .l': { textAlign: 'left' },
  '& .line': { height: ROW, borderBottom: `1px solid ${c.hair}` },
  '& .rows .line': { position: 'absolute', left: 0, right: 0 },
  '& .line:hover': { background: c.hover },
  '& .line .name': { fontWeight: 500 },
  '& .line .from': { color: c.mid },
  '& .line .from.ours': { color: c.greenDark, fontWeight: 600 },
  '& .line .soft, & .line .from.seller': { color: c.soft },
  '& .line .total': { fontWeight: 700 },
  '& .line .won': { fontWeight: 700, color: c.greenDark },
  '& .foot': { position: 'sticky', bottom: 0, zIndex: 2, height: 38, borderTop: '1px solid #BFC6C0', fontWeight: 700, background: '#fff' },
  '& .empty': { position: 'absolute', inset: '60px 0 auto', textAlign: 'center', color: c.soft },
});

function LineList({ detail, filter, onFilter }: { detail: LotDetail; filter: LineFilter; onFilter: (f: LineFilter) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const { lot, lines } = detail;
  const rows = useMemo(() => pickLines(lines.rows, filter), [lines.rows, filter]);
  const sum = useMemo(() => addLines(rows), [rows]);
  const short = useMemo(() => shortNames(detail), [detail]);
  const rv = useVirtualizer({ count: rows.length, getScrollElement: () => box.current, estimateSize: () => ROW, overscan: 14, initialRect: { width: 900, height: 600 } });
  const head = (key: LineSort, label: ReactNode, left = false) => (
    <button
      type="button" className={`${left ? 'l' : ''}${filter.sort === key ? ' by' : ''}`}
      onClick={() => { onFilter({ ...filter, sort: key, dir: filter.sort === key ? (-filter.dir as 1 | -1) : key === 'title' ? 1 : -1 }); box.current?.scrollTo({ top: 0 }); }}
    >
      {label}
    </button>
  );
  return (
    <Lines ref={box}>
      <div className="head">
        {head('title', 'Item', true)}<span className="l">Priced from</span>{head('retail', 'Retail')}{head('rate', 'Of retail')}{head('each', 'Sells for')}{head('qty', 'Qty')}{head('bins', 'THE BINS')}{head('total', 'Total')}
      </div>
      <div className="rows" style={{ height: rv.getTotalSize() }}>
        {rv.getVirtualItems().map((v) => {
          const r = rows[v.index];
          const from = fromText(r, lot.seller, short);
          return (
            <div key={v.key} className="line" style={{ transform: `translateY(${v.start}px)` }}>
              <span className="l name" title={[text(r, AT.title), text(r, AT.brand), short(text(r, AT.category))].filter(Boolean).join('\n')}>{text(r, AT.title)}</span>
              <span className={`l from ${text(r, AT.basis)}`} title={from}>{from}</span>
              <span>{each(n(r, AT.retail))}</span>
              <span className="soft">{n(r, AT.retail) ? pct(n(r, AT.each) / n(r, AT.retail)) : NONE}</span>
              <span>{each(n(r, AT.each))}</span>
              <span>{num(n(r, AT.qty))}</span>
              <span>{binsText(r)}</span>
              <span className="total">{num(n(r, AT.total))}</span>
            </div>
          );
        })}
        {!rows.length && <div className="empty">No lines</div>}
      </div>
      <div className="foot">
        <span className="l">{num(sum.lines)} line{sum.lines === 1 ? '' : 's'}</span><span />
        <span>{num(sum.retail)}</span><span>{sum.retail ? pct(sum.total / sum.retail) : ''}</span><span /><span>{num(sum.units)}</span><span>{sum.bins ? num(sum.bins) : ''}</span><span>{num(sum.total)}</span>
      </div>
    </Lines>
  );
}

// ── Similar lots ─────────────────────────────────────────────────────────────

const day = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' });
/** These run from 0.1% to 20%, so to the tenth. */
const tenths = (share: number) => `${(share * 100).toFixed(1)}%`;

/** The closed lots behind the likely close and the win chance; the last column is their share of retail on this lot. */
function SimilarList({ detail, top }: { detail: LotDetail; top: number | null }) {
  const { retail } = detail.lot;
  return (
    <Lines className="like">
      <div className="head"><span className="l">Closed</span><span className="l">Similar lot</span><span>Pallets</span><span>Retail</span><span>Closed at</span><span>Of retail</span><span>This lot</span></div>
      {detail.similar.map((x) => {
        const here = retail ? x.share * retail : null;
        return (
          <div key={x.id} className="line">
            <span className="l">{day.format(new Date(x.ended))}</span>
            <span className="l name" title={x.title}>{words({ short_title: x.title })}</span>
            <span className="soft">{x.pallets ?? ''}</span><span>{usd(x.retail)}</span><span>{usd(x.share * x.retail, true)}</span><span>{tenths(x.share)}</span>
            <span className={top != null && here != null && here <= top ? 'won' : ''}>{usd(here, true)}</span>
          </div>
        );
      })}
    </Lines>
  );
}

// ── No manifest ──────────────────────────────────────────────────────────────

const Guess = styled('div')({
  fontSize: 13, color: c.ink, ...TABULAR,
  '& table': { width: '100%', tableLayout: 'fixed', borderCollapse: 'separate', borderSpacing: 0 },
  '& th': { height: 30, background: c.head, borderBottom: `1px solid ${c.line}`, fontSize: 12, fontWeight: 600, color: c.mid, textAlign: 'right', padding: '0 7px' },
  '& td': { height: 28, borderBottom: `1px solid ${c.hair}`, textAlign: 'right', padding: '0 7px', color: c.soft },
  '& th:first-of-type, & td:first-of-type': { textAlign: 'left', paddingLeft: 16, color: c.ink },
  '& th:last-of-type, & td:last-of-type': { paddingRight: 19 },
  '& tfoot td': { fontWeight: 700, borderTop: '1px solid #BFC6C0', borderBottom: `1px solid ${c.line}`, height: 32 },
  '& .bar': { height: 8, borderRadius: 4, background: c.track, overflow: 'hidden' },
  '& .bar i': { display: 'block', height: '100%', borderRadius: 4, background: '#B9C0BA' },
});

/** What the title says is in it, with "Other" for the rest, so the table adds up to the row's numbers. */
export function guessRows(lot: Lot) {
  const cats = lot.categories;
  const share = cats.reduce((a, x) => a + x.share, 0);
  if (lot.sells_for == null || share >= 0.995) return cats;
  const units = Math.max(0, (lot.units ?? 0) - cats.reduce((a, x) => a + x.units, 0));
  return [...cats, { name: 'Other', short: 'Other', share: 1 - share, units, sells: lot.sells_for - cats.reduce((a, x) => a + x.sells, 0) }];
}

export function GuessTable({ lot }: { lot: Lot }) {
  const retail = lot.retail ?? 0;
  return (
    <Guess>
      <table className="eco-no-stack">
        <colgroup><col /><col style={{ width: 130 }} /><col style={{ width: 62 }} /><col style={{ width: 72 }} /><col style={{ width: 86 }} /><col style={{ width: 80 }} /><col style={{ width: 102 }} /></colgroup>
        <thead><tr><th>Category</th><th /><th>Share</th><th>Units</th><th>Retail</th><th>Of retail</th><th>Sells for</th></tr></thead>
        <tbody>
          {guessRows(lot).map((x) => (
            <tr key={x.name}>
              <td>{x.name}</td><td><div className="bar"><i style={{ width: `${x.share * 100}%` }} /></div></td><td>{pct(x.share)}</td><td>{x.units ? num(x.units) : NONE}</td>
              <td>{retail ? num(retail * x.share) : NONE}</td><td>{retail && x.share ? pct(x.sells / (retail * x.share), true) : NONE}</td><td>{num(lot.sells_for == null ? null : x.sells, true)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <td>From the title</td><td /><td>100%</td><td>{num(lot.units)}</td><td>{num(lot.retail)}</td><td>{retail && lot.sells_for ? pct(lot.sells_for / retail, true) : NONE}</td><td>{num(lot.sells_for, true)}</td>
          </tr>
        </tfoot>
      </table>
    </Guess>
  );
}

const Drop = styled('div')({
  flex: 'none', height: 90, padding: '12px 16px', borderBottom: `1px solid ${c.line}`, '&.tall': { flex: 1, borderBottom: 0, maxHeight: 420 },
  '& button, & .wait': {
    width: '100%', height: '100%', borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, font: 'inherit', fontSize: 15, fontWeight: 600,
  },
  '& button': { border: '1.5px dashed #A9BDAA', background: '#F9FBF9', color: c.greenDark, cursor: 'pointer' },
  '& button:hover': { background: c.greenWash },
  '& .wait': { color: c.soft, fontWeight: 500 },
});

/** The place the manifest goes. Nothing on a lot that closed and is not his. */
export function DropManifest({ detail, onFiles, tall = false }: { detail: LotDetail; onFiles: (files: File[]) => void; tall?: boolean }) {
  const { lot, live, pricing } = detail;
  const file = useRef<HTMLInputElement>(null);
  if (pricing) return <Drop className={tall ? 'tall' : ''}><div className="wait"><CircularProgress size={18} color="inherit" />Pricing the lines</div></Drop>;
  if (!live && lot.result !== 'won' && !lot.po) return null;
  return (
    <Drop className={tall ? 'tall' : ''}>
      <button type="button" onClick={() => file.current?.click()}><IconUpload style={{ fontSize: 22 }} />Drop the manifest</button>
      <input ref={file} type="file" accept=".csv,text/csv" hidden onChange={(e) => { onFiles([...(e.target.files ?? [])]); e.target.value = ''; }} />
    </Drop>
  );
}

// ── The right side ───────────────────────────────────────────────────────────

const Side = styled('section')({ display: 'flex', flexDirection: 'column', minWidth: 0, minHeight: 0 });

export function Proof({ detail, top, onFiles }: { detail: LotDetail; top: number | null; onFiles: (files: File[]) => void }) {
  const [filter, setFilter] = useState<LineFilter>(ALL_LINES);
  const [tab, setTab] = useState<'lines' | 'similar'>('lines');
  if (!detail.summary) {
    return (
      <Side>
        <GuessTable lot={detail.lot} />
        <DropManifest detail={detail} onFiles={onFiles} tall={!detail.similar.length} />
        {detail.similar.length > 0 && <SimilarList detail={detail} top={top} />}
      </Side>
    );
  }
  return (
    <Side>
      <Bar>
        {detail.similar.length > 0 && (
          <div className="sides" role="tablist">
            <button type="button" role="tab" aria-selected={tab === 'lines'} className={tab === 'lines' ? 'on' : ''} onClick={() => setTab('lines')}>Lines</button>
            <button type="button" role="tab" aria-selected={tab === 'similar'} className={tab === 'similar' ? 'on' : ''} onClick={() => setTab('similar')}>Similar lots</button>
          </div>
        )}
        {tab === 'lines' && <LineBar detail={detail} filter={filter} onFilter={setFilter} />}
      </Bar>
      {tab === 'lines' ? <LineList detail={detail} filter={filter} onFilter={setFilter} /> : <SimilarList detail={detail} top={top} />}
    </Side>
  );
}
