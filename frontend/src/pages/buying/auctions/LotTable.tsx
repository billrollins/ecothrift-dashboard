/** The list on a computer: Shortlist, All and Buy now (one line a lot, by closing time), and Mine (two lines, with room left to bid). */
import { type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { CircularProgress } from '@mui/material';
import { styled } from '@mui/material/styles';
import { allowAlarm } from '../../../hooks/useBuyingAlarm';
import type { Lot } from '../../../types/buying.types';
import { Back, canBid, copyBid, Cross, maxLook, notesOf, Out, Room, Star, titleOf, useWidth, WonLost } from './bits';
import { c, CUT, TABULAR } from './look';
import { clockOf, dayOf, PriceAge } from './LotMoney';
import {
  about, age, chance, closes, endsAt, firstDir, inside, isOver, isTruck, lagsBehind, leftText, msLeft, NONE, phaseOf, short, sizeOf, stateOf, topBid, topIsRough,
  usd, words, type Sort, type SortKey, type View,
} from './lots';
import { useNow, type Mark } from './useAuctions';

interface Props {
  view: View;
  lots: Lot[];
  /** Mine only: his lots that closed in the last week. */
  ended: Lot[];
  sort: Sort;
  onSort: (sort: Sort) => void;
  onOpen: (id: number) => void;
  onMark: Mark;
  linkOf: (id: number) => { to: string; state: unknown };
  lastOpen: number | null;
  now: number;
  /** When prices were read (`readAt`). */
  read: string | null;
  loading: boolean;
  failed: boolean;
}

const Card = styled('div')({
  background: '#fff', border: `1px solid ${c.line}`, borderRadius: 10, overflow: 'auto', scrollbarGutter: 'stable', maxHeight: '100%', minHeight: 0,
  fontSize: 13, color: c.ink, ...TABULAR,
  '& table': { borderCollapse: 'separate', borderSpacing: 0, width: '100%', tableLayout: 'fixed' },
  '& th': {
    position: 'sticky', top: 0, zIndex: 3, height: 32, padding: '0 8px', background: c.head, borderBottom: `1px solid ${c.line}`,
    fontSize: 12, fontWeight: 600, color: c.mid, textAlign: 'right', whiteSpace: 'nowrap',
  },
  '& th button': { position: 'relative', font: 'inherit', color: 'inherit', background: 'none', border: 0, padding: 0, cursor: 'pointer', height: 30 },
  '& th button:hover': { color: c.greenDark },
  '& th.by button': { color: c.ink, fontWeight: 700 },
  // Beside the words, not in their width: the header never moves when he sorts.
  '& th button svg': { position: 'absolute', top: 12, right: '100%', marginRight: 4 },
  '& th.l button svg': { right: 'auto', left: '100%', marginRight: 0, marginLeft: 4 },
  // The whole shortlist on one screen, whatever the screen; never by how many rows there are.
  '& td': {
    height: 'clamp(25px, calc((100vh - 124px) / 26), 34px)', padding: '0 8px', borderBottom: `1px solid ${c.hair}`, textAlign: 'right', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
  },
  '& .l': { textAlign: 'left' },
  '& th:first-of-type, & td:first-of-type': { paddingLeft: 14 },
  '& tbody tr': { cursor: 'pointer' },
  '& tbody tr:hover td': { background: c.hover },
  '& tbody tr.was td': { background: c.open },
  '& tbody tr.was td:first-of-type': { boxShadow: `inset 3px 0 0 ${c.green}` },
  '& tbody tr.passed td, & tbody tr.over td': { color: c.soft },
  '& tbody tr.passed .lot a': { color: c.soft, fontWeight: 400, textDecoration: 'line-through' },
  '& tbody tr.over .lot a': { color: c.soft, fontWeight: 400 },
  '& tbody tr.day td': { borderTop: '2px solid #C6CCC5' },
  '& tr.rule, & tr.sum': { cursor: 'default' },
  '& tbody tr.rule td, & tbody tr.rule:hover td, & tbody tr.sum td, & tbody tr.sum:hover td': { background: c.head, height: 36, fontWeight: 700 },
  '& tbody tr.none, & tbody tr.none:hover': { cursor: 'default' },
  '& tbody tr.none td, & tbody tr.none:hover td': { height: 180, textAlign: 'center', color: c.soft, background: '#fff', fontSize: 14, borderBottom: 0 },

  '& .when': { display: 'flex', justifyContent: 'space-between', gap: 6 },
  '& .when span': { color: c.soft, fontWeight: 600 },
  '& .when b': { fontWeight: 500, marginLeft: 'auto' },
  '& .when.today b': { fontWeight: 700 },
  '& .when.soon b': { fontWeight: 700, color: c.red, background: c.redWash, borderRadius: 5, padding: '1px 6px', margin: '0 -6px 0 auto' },
  '& .when.over b': { color: c.soft },
  '& .lot': { display: 'flex', gap: 8, minWidth: 0, alignItems: 'center' },
  '& .lot a': { color: c.ink, textDecoration: 'none', fontWeight: 500, flex: '0 1 auto', minWidth: 0, ...CUT },
  '& .lot a:focus-visible': { outline: `2px solid ${c.green}`, outlineOffset: -2 },
  // Its categories, only where there is room for a word or two.
  '& .lot span': { color: c.soft, flex: '1 1 0', minWidth: 0, containerType: 'inline-size' },
  '& .lot i': { display: 'block', fontStyle: 'normal', ...CUT },
  '@container (max-width: 74px)': { '& .lot i': { display: 'none' } },
  '& .own': { color: c.blue, fontWeight: 500, flex: '0 1 auto', maxWidth: '45%', ...CUT },
  '& .tag': { fontWeight: 600, fontSize: 12, flex: 'none' },
  '& .soft': { color: c.soft },
  '& .red': { color: c.red, fontWeight: 600 },
  '& .max': { display: 'inline-block', verticalAlign: 'middle', lineHeight: '21px', minWidth: 76, borderRadius: 6, padding: '0 8px', margin: '0 -2px 0 0', fontWeight: 500, color: c.soft },
  '& .max.firm': { background: c.green, color: '#fff', fontWeight: 700 },
  '& .max.his': { background: c.blue, color: '#fff', fontWeight: 700 },
  // The price went past it: nothing to do here.
  '& .max.firm.past, & .max.his.past': { background: 'none', color: c.mid },
  '& tr.passed .max.firm, & tr.passed .max.his': { background: 'none', color: c.soft, fontWeight: 500 },
  '& .bar': { display: 'grid', gridTemplateColumns: '1fr 46px', alignItems: 'center', gap: 8 },
  '& .bar i': { height: 9, borderRadius: 2, background: c.greenBar, minWidth: 2 },
  '& .bar i.rough': { background: c.grayBar },
  '& .acts': { display: 'flex', justifyContent: 'flex-end', gap: 1 },
  '& .acts > *': {
    width: 25, height: 24, border: 0, borderRadius: 6, background: 'none', padding: 0, display: 'grid', placeItems: 'center', cursor: 'pointer', color: 'transparent',
  },
  '& tr:hover .acts > *, & .acts > *:focus-visible': { color: c.soft },
  '& .acts > *:hover': { background: '#E3E9E2', color: c.ink },
  '& .acts > .on, & tr:hover .acts > .on': { color: '#C98A12' },
  '& .acts > .back, & tr:hover .acts > .back': { color: c.mid },

  // A short list: no place kept for a scroll bar it does not have.
  '&.mine': { scrollbarGutter: 'auto' },
  '&.mine td': { height: 52 },
  '&.mine .two': { lineHeight: 1.3 },
  '&.mine .two > b': { display: 'block', fontSize: 15.5, fontWeight: 700, ...CUT },
  '&.mine .two > small, &.mine .two > span': { display: 'block', fontSize: 12, color: c.soft, ...CUT },
  '&.mine .two > .late': { color: c.amber, fontWeight: 600 },
  '&.mine .two.soon > b': { color: c.red },
  '&.mine .lot': { display: 'block', lineHeight: 1.35 },
  '&.mine .lot a': { display: 'block', fontSize: 14, fontWeight: 600 },
  '&.mine .lot div': { display: 'flex', gap: 10, fontSize: 12.5, color: c.soft },
  '&.mine .go': {
    display: 'inline-flex', alignItems: 'center', justifyContent: 'flex-end', gap: 7, width: 108, height: 34, padding: '0 10px', borderRadius: 8, textDecoration: 'none',
    fontSize: 16, fontWeight: 700, border: `1px solid ${c.line}`, color: c.mid, background: '#fff',
  },
  '&.mine .go.firm': { background: c.green, borderColor: c.green, color: '#fff' },
  '&.mine .go.his': { background: c.blue, borderColor: c.blue, color: '#fff' },
  '&.mine .go.past': { background: '#fff', borderColor: c.line, color: c.mid },
  '&.mine .go:hover': { filter: 'brightness(0.94)' },
  '&.mine .big': { fontSize: 15, fontWeight: 600 },
});

const Arrow = ({ dir }: { dir: 1 | -1 }) => (
  <svg width="8" height="6" viewBox="0 0 8 6" aria-hidden><path d={dir === 1 ? 'M0 5.5L4 .5l4 5z' : 'M0 .5L4 5.5l4-5z'} fill="currentColor" /></svg>
);

interface Column {
  key: SortKey | '';
  label: string;
  width?: number;
  left?: boolean;
  /** Shown from this width of the list. */
  from?: number;
  cell: (lot: Lot, before?: Lot) => ReactNode;
}

/** From these widths the list has room for more: retail and the chance; what it sells for and the profit bars; then the likely close and what it lands at. */
const SOME = 860;
const ROOMY = 1100;
const WIDE = 1420;

const isPast = (lot: Lot, now: number): boolean => phaseOf(lot, now) === 'closed';

const NOTHING: Record<View, string> = {
  best: 'No lots', all: 'No lots', buy_now: 'No Buy now lots', mine: 'No lots watched',
};

/** Mine: the clock, in seconds for the last ten minutes. */
function Left({ lot }: { lot: Lot }) {
  const now = useNow(1000);
  return <div className={`two${msLeft(lot.ends, now) < 60 * 60_000 ? ' soon' : ''}`}><b>{leftText(lot, now, 10 * 60_000, true)}</b><small>{endsAt(lot.ends, now)}</small></div>;
}

export default function LotTable(props: Props) {
  const { view, lots, ended, sort, onSort, onOpen, onMark, linkOf, lastOpen, now, read, loading, failed } = props;
  const [ref, width] = useWidth();
  const mine = view === 'mine';
  const roomy = width >= ROOMY;
  const byDay = sort.key === 'ends';
  const topProfit = Math.max(1, ...lots.map((lot) => (lot.passed || isOver(lot) ? 0 : lot.profit ?? 0)));

  const stop = (e: React.MouseEvent) => e.stopPropagation();
  const acts = (lot: Lot) => (
    <div className="acts" onClick={stop}>
      {!mine && canBid(lot) && !isPast(lot, now)
        ? <a href={lot.url} target="_blank" rel="noopener noreferrer" aria-label={`Bid ${usd(topBid(lot))} on B-Stock`} title={`B-Stock (copies ${usd(topBid(lot))})`} onClick={() => copyBid(topBid(lot))}><Out size={13} /></a>
        : !mine && <span />}
      <button
        type="button" className={lot.mine ? 'on' : ''} aria-pressed={lot.mine} aria-label={lot.mine ? 'Stop watching' : 'Watch'} title={lot.my_max != null ? 'Has your max' : 'Watch'}
        onClick={() => { allowAlarm(); onMark(lot, { watch: !lot.mine }); }}
      >
        <Star on={lot.mine} />
      </button>
      <button
        type="button" className={lot.passed ? 'back' : ''} aria-label={lot.passed ? 'Bring back' : 'Pass'} title={lot.passed ? 'Bring back' : 'Pass'}
        onClick={() => onMark(lot, { passed: !lot.passed })}
      >
        {lot.passed ? <Back /> : <Cross />}
      </button>
    </div>
  );
  const link = (lot: Lot) => <Link {...linkOf(lot.id)} title={lot.title} onClick={stop}>{words(lot)}</Link>;
  const tag = (lot: Lot) => {
    const [first, ...more] = notesOf(lot, now, read);
    return first && <b className="tag" style={{ color: first.color }} title={titleOf([first, ...more])}>{first.tag}{more.length > 0 && ` +${more.length}`}</b>;
  };
  const maxClass = (lot: Lot) => `${maxLook(lot)}${isOver(lot) ? ' past' : ''}`;

  const list: Column[] = [
    {
      key: 'ends', label: 'Closes', width: 126, cell: (lot, before) => {
        const at = closes(lot.ends, now);
        // The day once, on its first lot; on every row when another column sorts.
        const again = byDay && before && closes(before.ends, now).day === at.day;
        const phase = phaseOf(lot, now);
        const left = leftText(lot, now);
        const tone = { open: at.tone, checking: 'soon', closed: 'over' }[phase];
        return <div className={`when ${tone}`} title={`${left}, ${endsAt(lot.ends, now)}`}><span>{again ? '' : at.day}</span><b>{phase === 'open' ? at.time : left}</b></div>;
      },
    },
    { key: 'seller', label: 'Seller', width: 98, left: true, cell: (lot) => lot.seller },
    { key: 'size', label: 'Pallets', width: 58, left: true, from: ROOMY, cell: (lot) => <span className="soft">{isTruck(lot) ? 'Truck' : lot.pallets ?? ''}</span> },
    { key: '', label: 'From', width: 46, left: true, from: WIDE, cell: (lot) => <span className="soft">{stateOf(lot)}</span> },
    {
      key: 'lot', label: 'Lot', left: true, cell: (lot) => (
        <div className="lot">{link(lot)}<span><i>{inside(lot)}</i></span>{lot.notes && <b className="own" title={lot.notes}>{lot.notes}</b>}{tag(lot)}</div>
      ),
    },
    { key: 'retail', label: 'Retail', width: 62, from: SOME, cell: (lot) => <span className="soft">{lot.retail == null ? NONE : `$${short(lot.retail)}`}</span> },
    { key: 'sells', label: 'Sells for', width: 78, from: ROOMY, cell: (lot) => <span className={lot.rough ? 'soft' : ''}>{usd(lot.sells_for, lot.rough)}</span> },
    {
      key: 'price', label: 'Price', width: 72, cell: (lot) => (
        <span className={isOver(lot) ? 'red' : lagsBehind(lot, read) ? 'soft' : ''} title={`${lot.bids} bid${lot.bids === 1 ? '' : 's'}, read ${age(lot.seen, now)}`}>{usd(lot.price)}</span>
      ),
    },
    { key: '', label: 'Likely', width: 72, from: WIDE, cell: (lot) => <span className="soft">{usd(lot.likely?.mid)}</span> },
    { key: 'max', label: 'Max', width: 94, cell: (lot) => <span className={`max ${maxClass(lot)}`}>{usd(topBid(lot), topIsRough(lot))}</span> },
    { key: 'win', label: 'Win', width: 58, from: SOME, cell: (lot) => <span className={lot.rough ? 'soft' : ''}>{chance(lot.likely?.win, lot.rough)}</span> },
    { key: '', label: 'Lands', width: 76, from: WIDE, cell: (lot) => <span className="soft">{about(lot.landed, lot.rough)}</span> },
    {
      key: 'profit', label: 'Profit', width: roomy ? 126 : 70, cell: (lot) => {
        const value = isOver(lot) ? null : lot.profit;
        const profit = <span className={(value ?? 0) < 0 ? 'red' : lot.rough ? 'soft' : ''}>{about(value, lot.rough)}</span>;
        if (!roomy) return profit;
        const share = Math.min(1, Math.max(0, value ?? 0) / topProfit);
        return <div className="bar">{profit}<i className={lot.rough ? 'rough' : ''} style={{ width: `${share * 100}%`, visibility: share > 0 && !lot.passed ? 'visible' : 'hidden' }} /></div>;
      },
    },
    { key: '', label: '', width: 92, cell: acts },
  ];

  const where = (lot: Lot) => [lot.seller, sizeOf(lot), stateOf(lot)].filter(Boolean).join(' · ');
  const his: Column[] = [
    { key: 'ends', label: 'Closes', width: 118, left: true, cell: (lot) => (isPast(lot, now) ? <div className="two"><b>Closed</b><small>{endsAt(lot.ends, now)}</small></div> : <Left lot={lot} />) },
    {
      key: 'lot', label: 'Lot', left: true, cell: (lot) => (
        <div className="lot">{link(lot)}<div>{where(lot)}{lot.notes && <b className="own" title={lot.notes}>{lot.notes}</b>}{(!isPast(lot, now) || lot.po) && tag(lot)}</div></div>
      ),
    },
    { key: 'price', label: 'Price', width: 140, cell: (lot) => <div className="two"><b className={isOver(lot) ? 'red' : ''}>{usd(lot.price)}</b><PriceAge lot={lot} now={now} /></div> },
    {
      key: '', label: 'Likely', width: 176, left: true, cell: (lot) => {
        const off = lot.price != null && isOver(lot) ? lot.price - (topBid(lot) as number) : null;
        return (
          <div className="two">
            <Room lot={lot} />
            <small style={{ marginTop: 5 }}>{off != null ? <b className="red">Over by {usd(off)}</b> : lot.likely ? `Likely ${usd(lot.likely.mid)}` : ''}</small>
          </div>
        );
      },
    },
    {
      key: 'max', label: 'Max', width: 128, cell: (lot) => (
        <a
          className={`go ${maxClass(lot)}`} href={lot.url} target="_blank" rel="noopener noreferrer" title={topIsRough(lot) || !topBid(lot) ? 'B-Stock' : `B-Stock (copies ${usd(topBid(lot))})`}
          onClick={(e) => { stop(e); allowAlarm(); copyBid(topIsRough(lot) ? null : topBid(lot)); }}
        >
          {usd(topBid(lot), topIsRough(lot))}<Out />
        </a>
      ),
    },
    { key: 'win', label: 'Win', width: 64, cell: (lot) => <span className="big">{chance(lot.likely?.win, topIsRough(lot))}</span> },
    { key: '', label: 'Lands', width: 82, cell: (lot) => usd(lot.top_landed, topIsRough(lot)) },
    {
      key: 'top_profit', label: 'Profit', width: 82, cell: (lot) => {
        const value = isOver(lot) ? null : lot.top_profit;
        return <span className={(value ?? 0) < 0 ? 'red' : ''}>{usd(value, lot.rough)}</span>;
      },
    },
    { key: '', label: '', width: 68, cell: acts },
  ];

  const columns = (mine ? his : list).filter((x) => !x.from || width >= x.from);
  // What he spends and makes if every lot still under his max is his. A lot with no freight has no cost to add.
  const open = mine ? lots.filter((lot) => lot.mine && lot.top_landed != null && !isPast(lot, now) && !isOver(lot)) : [];
  const total = (pick: (lot: Lot) => number | null, rough: (lot: Lot) => boolean) => usd(open.reduce((sum, lot) => sum + (pick(lot) ?? 0), 0), open.some(rough));
  const rowClass = (lot: Lot, before?: Lot) => [
    lot.id === lastOpen ? 'was' : '', lot.passed ? 'passed' : '', isPast(lot, now) ? 'over' : '',
    !mine && byDay && before && closes(before.ends, now).day !== closes(lot.ends, now).day ? 'day' : '',
  ].filter(Boolean).join(' ');

  return (
    <Card ref={ref} className={mine ? 'mine' : ''}>
      <table>
        <colgroup>{columns.map((x, i) => <col key={i} style={x.width ? { width: x.width } : undefined} />)}</colgroup>
        <thead>
          <tr>
            {columns.map((x, i) => (
              <th key={i} className={`${x.left ? 'l' : ''}${x.key && sort.key === x.key ? ' by' : ''}`} aria-sort={x.key && sort.key === x.key ? (sort.dir === 1 ? 'ascending' : 'descending') : undefined}>
                {x.key ? (
                  <button type="button" onClick={() => onSort({ key: x.key as SortKey, dir: sort.key === x.key ? (-sort.dir as 1 | -1) : firstDir(x.key as SortKey) })}>
                    {x.label}{sort.key === x.key && <Arrow dir={sort.dir} />}
                  </button>
                ) : x.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {lots.map((lot, i) => (
            <tr key={lot.id} className={rowClass(lot, lots[i - 1])} onClick={() => onOpen(lot.id)}>
              {columns.map((x, j) => <td key={j} className={x.left ? 'l' : ''}>{x.cell(lot, lots[i - 1])}</td>)}
            </tr>
          ))}
          {!lots.length && !(mine && ended.length) && (
            <tr className="none"><td colSpan={columns.length} style={loading ? { height: 640 } : undefined}>{failed ? 'The lots did not load' : loading ? <CircularProgress size={26} color="inherit" /> : NOTHING[view]}</td></tr>
          )}
          {open.length > 1 && (
            <tr className="sum">
              <td className="l" colSpan={4}>All {open.length} won</td>
              <td style={{ paddingRight: 32 }}>{total(topBid, topIsRough)}</td><td />
              <td>{total((lot) => lot.top_landed, topIsRough)}</td>
              <td>{total((lot) => lot.top_profit, (lot) => lot.rough)}</td>
              <td />
            </tr>
          )}
          {mine && ended.length > 0 && <tr className="rule"><td className="l" colSpan={columns.length}>Closed</td></tr>}
          {mine && ended.map((lot) => (
            <tr key={lot.id} className={lot.id === lastOpen ? 'was' : ''} onClick={() => onOpen(lot.id)}>
              <td className="l"><div className="two"><b>{dayOf(lot.ends, now)}</b><small>{clockOf(lot.ends, now)}</small></div></td>
              {his.slice(1, 4).map((x, j) => <td key={j} className={x.left ? 'l' : ''}>{x.cell(lot)}</td>)}
              <td className="big" style={{ paddingRight: 32, color: lot.my_max != null ? c.blue : c.soft }}>{usd(topBid(lot), topIsRough(lot))}</td>
              <td className="l" colSpan={columns.length - 5}><WonLost lot={lot} onPick={(result) => onMark(lot, { result })} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}
