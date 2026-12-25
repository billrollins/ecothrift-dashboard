/** The Auctions page on a phone: its own layout, for the last minutes. The clock, the price, his number, one button. */
import { useMemo, useState } from 'react';
import { CircularProgress, Dialog, Popover } from '@mui/material';
import { styled } from '@mui/material/styles';
import { IconBack } from '../../../icons/ecoIcons';
import type { DailyBuying, LiveLots, Lot, LotDetail } from '../../../types/buying.types';
import { allowAlarm } from '../../../hooks/useBuyingAlarm';
import { Back, Cross, maxLook, notesOf, NoteTag, Out, Room, Star, titleOf, WonLost } from './bits';
import { c, CUT, TABULAR } from './look';
import { bidOf, clockOf, Closes, dayOf, Foot, Go, MaxInput, Money, Note, Picks, PriceAge, ReceiptTable, useSetMax } from './LotMoney';
import { addLines, ALL_LINES, binsText, DropManifest, each, fromText, guessRows, pickLines, RemoveManifest, shortNames } from './LotProof';
import {
  about, chance, closes, endsAt, isOver, leftText, msLeft, num, pct, phaseOf, priceName, receipt, sizeOf, SOONEST, topBid, topIsRough, usd, VIEW_LABEL, viewsOf, words,
  type Filters, type Sort, type View,
} from './lots';
import { BstockFeed, feedState, Search } from './TopBar';
import { useAwake, useGetManifest, useLot, useNow, type Mark } from './useAuctions';

// ── The list ─────────────────────────────────────────────────────────────────

const Page = styled('div')({
  flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', background: '#fff', fontSize: 14, color: c.ink, ...TABULAR,
  '& .find-row': { display: 'grid', gridTemplateColumns: '1fr 82px auto', gap: 8, padding: '8px 12px', borderBottom: `1px solid ${c.line}` },
  '& .find': { height: 42, border: `1px solid ${c.line}`, borderRadius: 10, display: 'flex', alignItems: 'center', gap: 8, padding: '0 6px 0 11px', color: c.soft },
  // 16 px, or iPhones zoom the page when he taps the box.
  '& .find input': { border: 0, outline: 0, background: 'none', font: 'inherit', fontSize: 16, color: c.ink, width: '100%', minWidth: 0 },
  '& .find button': { border: 0, background: 'none', width: 34, height: 40, display: 'grid', placeItems: 'center', color: 'inherit' },
  '& .feed': { height: 42, border: `1px solid ${c.line}`, borderRadius: 10, background: '#fff', font: 'inherit', fontWeight: 600, padding: '0 12px', display: 'flex', alignItems: 'center', gap: 7, color: c.mid },
  '& .feed.sort': { padding: '0 9px 0 11px', justifyContent: 'space-between', gap: 4 },
  '& .feed i': { width: 9, height: 9, borderRadius: 5, background: c.grayBar },
  '& .feed i.live': { background: c.green },
  '& .feed i.late': { background: '#D9921A' },
  '& .rows': { flex: 1, minHeight: 0, overflowY: 'auto', overscrollBehavior: 'contain' },
  '& .rule': { height: 30, display: 'flex', alignItems: 'center', padding: '0 16px', background: '#E9EEF5', borderBottom: `1px solid ${c.line}`, fontWeight: 700, fontSize: 13 },
  '& .rule.past': { background: '#ECEEEB' },
  // The same places in every row, so prices, tracks and maxes read down the screen.
  '& .row': {
    display: 'grid', gridTemplateColumns: '78px 58px minmax(0,1fr) 88px', gridTemplateRows: '22px 34px', columnGap: 10, alignItems: 'center', width: '100%', height: 84, padding: '10px 14px 12px 16px', border: 0,
    borderBottom: `1px solid ${c.hair}`, background: '#fff', font: 'inherit', color: 'inherit', textAlign: 'left',
  },
  '& .row .left': { fontSize: 18, fontWeight: 700, whiteSpace: 'nowrap' },
  '& .row .left.word': { fontSize: 16 },
  '& .row.soon .left': { color: c.red },
  '& .row .what': { gridColumn: '2 / -1', ...CUT },
  '& .row .what b': { fontWeight: 700, marginRight: 7 },
  '& .row small': { fontSize: 12.5, color: c.soft, ...CUT },
  '& .row small.firm': { color: c.greenDark, fontWeight: 600 },
  '& .row .price': { fontSize: 15.5, fontWeight: 700 },
  '& .row .max': { fontSize: 16, fontWeight: 700, borderRadius: 7, height: 32, padding: '0 8px', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', color: c.soft },
  '& .row .max.firm': { background: c.green, color: '#fff' },
  '& .row .max.his': { background: c.blue, color: '#fff' },
  '& .row .max.rough': { fontWeight: 600 },
  '& .row .max.past': { background: 'none', color: c.mid },
  '& .row.passed .what': { color: c.soft, textDecoration: 'line-through' },
  '& .row.passed .max': { background: 'none', color: c.soft },
  '& .row .said': { gridColumn: '3 / -1', justifySelf: 'end' },
  '& .red': { color: `${c.red} !important` },
  '& .none': { padding: '64px 0', textAlign: 'center', color: c.soft },
  '& .views': { display: 'grid', gridAutoFlow: 'column', gridAutoColumns: '1fr', borderTop: `1px solid ${c.line}`, background: '#fff', paddingBottom: 'env(safe-area-inset-bottom)' },
  '& .views button': { height: 58, border: 0, background: 'none', font: 'inherit', fontSize: 13, fontWeight: 600, color: c.mid, position: 'relative' },
  '& .views b': { display: 'block', fontSize: 17, lineHeight: '20px' },
  '& .views .on': { color: c.greenDark },
  '& .views .on::before': { content: '""', position: 'absolute', top: -1, left: 16, right: 16, height: 3, borderRadius: '0 0 3px 3px', background: c.green },
});

interface ListProps {
  data: LiveLots | undefined;
  daily: DailyBuying | undefined;
  lots: Lot[];
  ended: Lot[];
  filters: Filters;
  counts: Record<View, number>;
  onFilters: (next: Partial<Filters>) => void;
  sort: Sort;
  onSort: (next: Sort) => void;
  onOpen: (id: number) => void;
  onMark: Mark;
  onFiles: (files: File[]) => void;
  onRun: () => void;
  isOwner: boolean;
  now: number;
  /** When prices were read (`readAt`). */
  read: string | null;
  failed: boolean;
}

const maxClass = (lot: Lot): string => `max ${maxLook(lot)}${isOver(lot) ? ' past' : ''}`;

/** `profit`: at the likely close, or at his max among his own lots, as the computer's list has it. */
function Row({ lot, profit, onOpen, now, read }: { lot: Lot; profit: number | null; onOpen: (id: number) => void; now: number; read: string | null }) {
  const phase = phaseOf(lot, now);
  const left = isOver(lot) ? null : profit;
  const [note] = notesOf(lot, now, read);
  return (
    <button type="button" className={`row${phase !== 'closed' && msLeft(lot.ends, now) < 60 * 60_000 ? ' soon' : ''}${lot.passed ? ' passed' : ''}`} onClick={() => onOpen(lot.id)}>
      <span className={`left${phase === 'open' ? '' : ' word'}`}>{leftText(lot, now, 10 * 60_000)}</span>
      <span className="what"><b>{lot.seller}</b>{lot.notes ? <span style={{ color: c.blue }}>{lot.notes} · </span> : note && <span style={{ color: note.color }}>{note.tag} · </span>}{words(lot)}</span>
      <small className={(left ?? 0) < 0 ? 'red' : lot.rough ? '' : 'firm'}>{left == null ? '' : `${left > 0 && !lot.rough ? '+' : ''}${about(left, lot.rough)}`}</small>
      <span className={`price${isOver(lot) ? ' red' : ''}`}>{usd(lot.price)}</span>
      <Room lot={lot} />
      <span className={maxClass(lot)}>{usd(topBid(lot), topIsRough(lot))}</span>
    </button>
  );
}

export function PhoneList({ data, daily, lots, ended, filters, counts, onFilters, sort, onSort, onOpen, onMark, onFiles, onRun, isOwner, now: slow, read, failed }: ListProps) {
  const [feed, setFeed] = useState<HTMLElement | null>(null);
  const soon = lots.some((lot) => phaseOf(lot, slow) !== 'closed' && msLeft(lot.ends, slow) < 11 * 60_000);
  const now = useNow(soon ? 1000 : 15_000);
  const state = feedState(data, daily, now);
  const mine = filters.view === 'mine';
  const day = (lot: Lot) => closes(lot.ends, now).day;
  const byEnd = sort.key === 'ends';
  return (
    <Page>
      <div className="find-row">
        <Search text={filters.text} onText={(text) => onFilters({ text })} />
        <button type="button" className="feed sort" aria-label={byEnd ? 'Sorted by end' : 'Sorted by profit'} onClick={() => onSort(byEnd ? { key: mine ? 'top_profit' : 'profit', dir: -1 } : SOONEST)}>
          {byEnd ? 'Ends' : 'Profit'}<UpDown />
        </button>
        <button type="button" className="feed" aria-haspopup="dialog" onClick={(e) => setFeed(e.currentTarget)}><i className={state.tone} />B-Stock</button>
      </div>
      <div className="rows">
        {lots.map((lot, i) => (
          <div key={lot.id}>
            {byEnd && (i === 0 || day(lots[i - 1]) !== day(lot)) && <div className="rule">{day(lot)}</div>}
            <Row lot={lot} profit={mine ? lot.top_profit : lot.profit} onOpen={onOpen} now={now} read={read} />
          </div>
        ))}
        {!lots.length && !(mine && ended.length) && <div className="none">{data ? (filters.view === 'buy_now' ? 'No Buy now lots' : mine ? 'No lots watched' : 'No lots') : failed ? 'The lots did not load' : <CircularProgress size={24} color="inherit" />}</div>}
        {mine && ended.length > 0 && <div className="rule past">Closed</div>}
        {mine && ended.map((lot) => (
          <div key={lot.id} className="row" role="button" tabIndex={0} onClick={() => onOpen(lot.id)} onKeyDown={(e) => { if (e.key === 'Enter') onOpen(lot.id); }}>
            <span className="left">{dayOf(lot.ends, now)}</span>
            <span className="what"><b>{lot.seller}</b>{words(lot)}</span>
            <small>{clockOf(lot.ends, now)}</small>
            <span className={`price${isOver(lot) ? ' red' : ''}`}>{usd(lot.price)}</span>
            <span className="said"><WonLost lot={lot} onPick={(result) => onMark(lot, { result })} /></span>
          </div>
        ))}
      </div>
      <div className="views" role="tablist" aria-label="Lots">
        {viewsOf(filters.view, counts.buy_now).map((view) => (
          <button key={view} type="button" role="tab" aria-selected={filters.view === view} className={filters.view === view ? 'on' : ''} onClick={() => onFilters({ view })}>
            <b>{data ? counts[view] : NBSP}</b>{VIEW_LABEL[view]}
          </button>
        ))}
      </div>
      {/* It hangs from its button, so a note that comes makes it longer and moves nothing under his thumb. */}
      <Popover
        open={!!feed} anchorEl={feed} onClose={() => setFeed(null)} marginThreshold={8}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }} transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        slotProps={{ paper: { sx: { mt: 0.75, borderRadius: '12px', width: 460, maxWidth: 'calc(100% - 16px)', maxHeight: 'calc(100dvh - 130px)', '& > div': { width: '100%' } } } }}
      >
        <BstockFeed data={data} daily={daily} onFiles={(files) => { setFeed(null); onFiles(files); }} onRun={onRun} isOwner={isOwner} now={now} />
      </Popover>
    </Page>
  );
}

const NBSP = '\u00a0';

const UpDown = () => (
  <svg width="10" height="14" viewBox="0 0 10 14" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d="M2 5l3-3 3 3M2 9l3 3 3-3" /></svg>
);

// ── One lot ──────────────────────────────────────────────────────────────────

const Screen = styled('div')({
  height: '100%', display: 'grid', gridTemplateRows: '54px minmax(0,1fr) auto', background: '#fff', color: c.ink, fontSize: 14, ...TABULAR,
  '& .top': { display: 'grid', gridTemplateColumns: '46px minmax(0,1fr) 46px 46px', alignItems: 'center', borderBottom: `1px solid ${c.line}`, paddingRight: 4 },
  '& .top button': { width: 46, height: 52, border: 0, background: 'none', display: 'grid', placeItems: 'center', color: c.mid },
  '& .top b, & .top small': { display: 'block', ...CUT },
  '& .top b': { fontSize: 15, lineHeight: '19px' },
  '& .top small': { fontSize: 13, color: c.soft, lineHeight: '17px' },
  '& .top .on': { color: '#C98A12' },
  '& .scroll': { overflowY: 'auto', overscrollBehavior: 'contain' },
  '& .clock': { height: 112, background: '#E9EEF5', display: 'grid', alignContent: 'center', justifyItems: 'center', gap: 2 },
  '& .clock b': { fontSize: 58, lineHeight: '62px', fontWeight: 800, letterSpacing: '-0.03em' },
  '& .clock span': { fontSize: 14.5, fontWeight: 600 },
  '& .clock.soon': { background: c.redWash, color: c.red },
  '& .clock.last': { background: c.red, color: '#fff' },
  '& .clock.over': { background: '#E8EAE7' },
  '& .deal': { padding: '10px 16px 14px' },
  '& .pair': { display: 'grid', gridTemplateColumns: 'minmax(0,1fr) minmax(0,1.3fr)', gap: 14 },
  '& .pair > div > span, & .pair .late': { display: 'block', fontSize: 13, lineHeight: '18px', color: c.soft, ...CUT },
  '& .pair .late': { color: c.amber, fontWeight: 600 },
  '& .pair > div > b': { display: 'block', fontSize: 28, lineHeight: '52px', fontWeight: 800, letterSpacing: '-0.02em' },
  '& .num': { height: 52, border: `2px solid ${c.line}`, borderRadius: 10, display: 'flex', alignItems: 'center', padding: '0 12px' },
  '& .num input': { width: '100%', minWidth: 0, border: 0, outline: 0, background: 'none', font: 'inherit', fontSize: 28, fontWeight: 800, letterSpacing: '-0.02em', color: 'inherit', padding: 0, opacity: 1 },
  '& .num.firm': { background: c.green, borderColor: c.green, color: '#fff' },
  '& .num.his': { background: c.blue, borderColor: c.blue, color: '#fff' },
  '& .num.try': { borderColor: c.ink },
  '& .num.rough': { color: c.soft },
  '& .deal .picks': { height: 46, margin: '4px 0 0' },
  '& .deal .picks button': { height: 38, fontSize: 14.5, borderRadius: 9 },
  '& .track': { margin: '8px 0 0' },
  '& .tiles': { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', borderTop: `1px solid ${c.line}`, borderBottom: `1px solid ${c.line}`, marginTop: 14 },
  '& .tiles > div': { padding: '8px 0 9px 14px', borderLeft: `1px solid ${c.line}` },
  '& .tiles > div:first-of-type': { borderLeft: 0, paddingLeft: 0 },
  '& .tiles b': { display: 'block', fontSize: 18.5, lineHeight: '24px', fontWeight: 700 },
  '& .tiles span': { fontSize: 13, color: c.soft },
  '& .tiles .guess': { fontSize: 18.5, color: c.soft },
  '& .deal .note input': { width: '100%', height: 46, border: `1px solid ${c.line}`, borderRadius: 10, padding: '0 12px', font: 'inherit', fontSize: 16, color: c.blue, outline: 0, marginTop: 14 },
  '& .deal .note input::placeholder': { color: '#6B726C', opacity: 1 },
  '& .deal .flags': { height: 'auto', minHeight: 20, marginTop: 8, fontSize: 13.5, whiteSpace: 'normal' },
  '& .deal td': { height: 28, fontSize: 14.5 },
  '& .deal td input': { fontSize: 16, width: 84, height: 26 },
  '& .deal .strip': { marginTop: 14 },
  '& .lines': { borderTop: `8px solid ${c.ground}`, padding: '12px 16px 16px' },
  '& .lines h2': { fontSize: 14.5, margin: '0 0 4px', display: 'flex', justifyContent: 'space-between' },
  '& .ln': { display: 'grid', gridTemplateColumns: 'minmax(0,1fr) auto', gap: 12, alignItems: 'center', minHeight: 50, borderBottom: `1px solid ${c.hair}` },
  '& .ln b, & .ln small': { display: 'block', ...CUT },
  '& .ln b': { fontWeight: 600 },
  '& .ln small': { fontSize: 13, color: c.soft },
  '& .ln em': { fontStyle: 'normal', fontWeight: 700, textAlign: 'right' },
  '& .more': { width: '100%', height: 46, marginTop: 10, border: `1px solid ${c.line}`, borderRadius: 10, background: '#fff', font: 'inherit', fontWeight: 600, color: c.greenDark },
  '& .more.off': { border: 0, color: c.mid, marginTop: 4 },
  '& .bottom': { borderTop: `1px solid ${c.line}`, padding: '0 14px calc(12px + env(safe-area-inset-bottom))', background: '#fff' },
  '& .next': { width: '100%', height: 46, border: 0, background: 'none', font: 'inherit', display: 'grid', gridTemplateColumns: 'auto minmax(0,1fr) auto 12px', gap: 9, alignItems: 'center', padding: '0 2px', textAlign: 'left', color: c.ink },
  '& .next b': { fontWeight: 700, whiteSpace: 'nowrap' },
  '& .next span': { ...CUT },
  '& .bottom .go': { height: 54, margin: 0, fontSize: 17 },
  '& .bottom .big': { height: 54 },
  '& .bottom .first': { paddingTop: 12 },
});

const PAGE = 60;

function PhoneLines({ detail }: { detail: LotDetail }) {
  const [shown, setShown] = useState(PAGE);
  const rows = useMemo(() => pickLines(detail.lines.rows, ALL_LINES), [detail.lines.rows]);
  const sum = useMemo(() => addLines(rows), [rows]);
  const short = useMemo(() => shortNames(detail), [detail]);
  return (
    <div className="lines">
      <h2>{num(sum.lines)} lines<span>{usd(sum.total)}</span></h2>
      {rows.slice(0, shown).map((r, i) => {
        const bins = binsText(r);
        return (
          <div key={i} className="ln">
            <span style={{ minWidth: 0 }}><b>{String(r[0] ?? '')}</b><small>{num(Number(r[2]))} × {each(Number(r[5]) || 0)} · {fromText(r, detail.lot.seller, short)}{bins ? ` · ${bins} THE BINS` : ''}</small></span>
            <em>{num(Number(r[7]))}</em>
          </div>
        );
      })}
      {rows.length > shown && <button type="button" className="more" onClick={() => setShown((x) => x + PAGE * 3)}>More lines</button>}
      <RemoveManifest detail={detail} className="more off">Remove manifest</RemoveManifest>
    </div>
  );
}

/** The title's guess on a phone: a line a category. */
function PhoneGuess({ lot }: { lot: Lot }) {
  return (
    <div className="lines">
      <h2>From the title<span style={{ color: c.soft }}>{usd(lot.sells_for, true)}</span></h2>
      {guessRows(lot).map((x) => (
        <div key={x.name} className="ln" style={{ gridTemplateColumns: 'minmax(0,1fr) 52px 64px', minHeight: 40 }}>
          <b>{x.name}</b><span style={{ textAlign: 'right', color: c.soft }}>{pct(x.share)}</span><em style={{ fontWeight: 500, color: c.soft }}>{num(lot.sells_for == null ? null : x.sells, true)}</em>
        </div>
      ))}
    </div>
  );
}

/** The time left, filling the top of the screen; red for ten minutes, solid red for the last one and until B-Stock says closed. */
function Clock({ lot }: { lot: Lot }) {
  const now = useNow(1000);
  const left = msLeft(lot.ends, now);
  const phase = phaseOf(lot, now, true);
  useAwake(phase !== 'closed' && left < 15 * 60_000);
  const tone = phase === 'closed' ? ' over' : left < 60_000 ? ' last' : left < 10 * 60_000 ? ' soon' : '';
  return <div className={`clock${tone}`}><b>{leftText(lot, now, 60 * 60_000, true)}</b><span>{endsAt(lot.ends, now)}</span></div>;
}

function Deal({ detail, typed, onTyped, onMark, canQuote }: {
  detail: LotDetail; typed: string | null; onTyped: (text: string | null) => void; onMark: Mark; canQuote: boolean;
}) {
  const { lot, live } = detail;
  const now = useNow(15_000);
  const typing = { detail, typed, onTyped, onMark };
  const set = useSetMax(typing);
  const bid = bidOf(lot, typed);
  const r = bid.value ? receipt(bid.value, detail, lot.rough) : null;
  const guess = lot.rough ? 'guess' : '';
  const notes = notesOf(lot, now, lot.seen, true);
  return (
    <Money className="deal">
      <div className="pair">
        <div>
          <span>{priceName(lot, live)}</span>
          <b className={lot.price != null && bid.value && lot.price > bid.value ? 'loss' : ''}>{usd(lot.price)}</b>
          <PriceAge lot={lot} now={now} />
        </div>
        <div>
          <span>{bid.name}</span>
          <label className={`num ${bid.look}`}><MaxInput {...typing} onSet={set} /></label>
          <span>{lot.likely ? `Likely ${num(lot.likely.low)} to ${num(lot.likely.high)}` : ''}</span>
        </div>
      </div>
      <Picks {...typing} onSet={set} />
      <div className="track"><Room lot={lot} bid={bid.value} /></div>
      <div className="tiles">
        <div><b className={guess}>{live && !lot.buy_now ? chance(r?.win, lot.rough) : pct(r?.ofRetail, lot.rough)}</b><span>{live && !lot.buy_now ? 'Win' : 'Of retail'}</span></div>
        <div><b className={guess}>{usd(r?.lands, lot.rough)}</b><span>Lands</span></div>
        <div><b className={(r?.profit ?? 0) < 0 ? 'loss' : guess}>{usd(r?.profit, lot.rough)}</b><span>Profit</span></div>
      </div>
      <div className="note"><Note lot={lot} onMark={onMark} /></div>
      <div className="flags" title={titleOf(notes)}>
        {[sizeOf(lot), lot.units ? `${num(lot.units)} units` : '', lot.condition, lot.city].filter(Boolean).join(' · ')}
        {notes.map((x) => <span key={x.tag}> · <NoteTag note={x} /></span>)}
      </div>
      <ReceiptTable detail={detail} bid={bid} onMark={onMark} canQuote={canQuote} />
      <Closes detail={detail} bid={bid} />
    </Money>
  );
}

export function PhoneLot({ id, row, next, onOpen, onClose, onMark, onFiles, isOwner, loggedIn }: {
  id: number; row: Lot | undefined; next: Lot | undefined; onOpen: (id: number) => void; onClose: () => void; onMark: Mark;
  onFiles: (files: File[], lot?: number) => void; isOwner: boolean; loggedIn: boolean;
}) {
  const query = useLot(id, row);
  const get = useGetManifest();
  const now = useNow(15_000);
  const [typed, setTyped] = useState<string | null>(null);
  const detail = query.data;
  const lot = detail?.lot ?? row;
  return (
    <Dialog fullScreen open onClose={onClose} transitionDuration={0} aria-label={lot ? words(lot) : 'Lot'}>
      <Screen>
        <div className="top">
          <button type="button" aria-label="Back" onClick={onClose}><IconBack /></button>
          {lot ? <a href={lot.url} target="_blank" rel="noopener noreferrer" title={lot.title} style={{ minWidth: 0, color: 'inherit', textDecoration: 'none' }}><b>{lot.seller} <Out size={11} /></b><small>{words(lot)}</small></a> : <span />}
          {lot && phaseOf(lot, now, true) !== 'closed' && (
            <>
              <button type="button" className={lot.mine ? 'on' : ''} aria-pressed={lot.mine} aria-label={lot.mine ? 'Stop watching' : 'Watch'} onClick={() => { allowAlarm(); onMark(lot, { watch: !lot.mine }); }}><Star on={lot.mine} size={24} /></button>
              <button type="button" aria-pressed={lot.passed} aria-label={lot.passed ? 'Bring back' : 'Pass'} onClick={() => onMark(lot, { passed: !lot.passed })}>{lot.passed ? <Back size={20} /> : <Cross size={19} />}</button>
            </>
          )}
        </div>
        <div className="scroll">
          {lot && <Clock lot={lot} />}
          {!detail && <div style={{ display: 'grid', placeItems: 'center', height: 200 }}>{query.isError ? 'This lot did not load' : <CircularProgress size={26} color="inherit" />}</div>}
          {detail && (
            <>
              <Deal detail={detail} typed={typed} onTyped={setTyped} onMark={onMark} canQuote={isOwner && loggedIn} />
              {detail.summary ? <PhoneLines detail={detail} /> : <><PhoneGuess lot={detail.lot} /><DropManifest detail={detail} onFiles={(files) => onFiles(files, id)} /></>}
            </>
          )}
        </div>
        <Foot className="bottom">
          {next ? (
            <button type="button" className="next" onClick={() => onOpen(next.id)}>
              <b>{leftText(next, now)}</b><span>{next.seller} {words(next)}</span><b style={{ color: maxLook(next) === 'rough' ? c.soft : maxLook(next) === 'his' ? c.blue : c.greenDark }}>{usd(topBid(next), topIsRough(next))}</b>
              <svg width="8" height="13" viewBox="0 0 9 14" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d="M1.5 1.5L7 7l-5.5 5.5" /></svg>
            </button>
          ) : <div className="first" />}
          {detail && <Go detail={detail} typed={typed} onTyped={setTyped} onMark={onMark} isOwner={isOwner} loggedIn={loggedIn} asking={get.isPending} onAsk={() => get.mutate(id)} />}
        </Foot>
      </Screen>
    </Dialog>
  );
}
