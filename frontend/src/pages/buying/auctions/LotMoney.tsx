/** The left of the lot window, and the phone's lot screen: what it is, his number, and what that number does. */
import { useEffect, useMemo, useRef, useState, type ReactNode, type Ref } from 'react';
import { styled } from '@mui/material/styles';
import { allowAlarm } from '../../../hooks/useBuyingAlarm';
import { IconOpenExternal } from '../../../icons/ecoIcons';
import type { Lot, LotDetail } from '../../../types/buying.types';
import { copyBid, isUrgent, maxLook, notesOf, NoteTag, Out, Star, titleOf, useWidth, WonLost } from './bits';
import { c, CUT, SHORT, SHORTEST, TABULAR } from './look';
import {
  age, chance, endsAt, leftText, msLeft, NONE, num, pct, phaseOf, priceName, readMoney, receipt, seenAt, sizeOf, topBid, topIsRough, usd, words, type Receipt,
} from './lots';
import { sendLogin } from './TopBar';
import { useFreightQuote, useNow, type Mark } from './useAuctions';

export const Money = styled('div')({
  fontSize: 13, color: c.ink, ...TABULAR,
  '& .id': { display: 'flex', alignItems: 'center', justifyContent: 'space-between', height: 20 },
  '& .id span': { minWidth: 0, color: c.soft, ...CUT },
  '& .id b': { fontWeight: 700, fontSize: 13.5, color: c.ink },
  '& .id a': { color: c.greenDark, fontWeight: 600, textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 5, flex: 'none', marginLeft: 12 },
  '& .id a:hover': { textDecoration: 'underline' },
  '& h1': { fontSize: 17, lineHeight: '22px', fontWeight: 700, margin: '1px 0 2px', height: 44, overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' },
  '& .facts, & .flags': { height: 18, lineHeight: '18px', fontSize: 12.5, color: c.soft, ...CUT },
  '& .flags': { fontWeight: 600 },

  '& .bans': { display: 'grid', gridTemplateColumns: '1fr 1.12fr 1.12fr', height: 72, marginTop: 6, borderTop: `1px solid ${c.hair}`, alignItems: 'start', paddingTop: 6, gap: 10 },
  '& .bans > div': { minWidth: 0 },
  '& .bans span': { display: 'block', fontSize: 12, lineHeight: '16px', color: c.soft, ...CUT },
  '& .bans b': { display: 'block', fontSize: 19, lineHeight: '24px', fontWeight: 700, whiteSpace: 'nowrap' },
  '& .bans .red b, & .bans .red .over': { color: c.red },
  '& .bans .late': { color: c.amber, fontWeight: 600 },

  '& .box': { display: 'flex', alignItems: 'center', gap: 8, height: 56, padding: '0 14px', border: `2px solid ${c.line}`, borderRadius: 10, background: '#fff', cursor: 'text' },
  '& .box b': { fontSize: 14, fontWeight: 700, whiteSpace: 'nowrap' },
  '& .box input': { flex: 1, minWidth: 0, width: '100%', border: 0, outline: 0, background: 'none', font: 'inherit', fontSize: 28, fontWeight: 800, letterSpacing: '-0.01em', textAlign: 'right', color: 'inherit', padding: 0 },
  '& .box.firm': { borderColor: c.green, color: c.greenDark },
  '& .box.his': { borderColor: c.blue, color: c.blue },
  '& .box.try': { borderColor: c.ink },
  '& .box.rough': { color: c.soft },
  '& .box.rough input': { fontWeight: 700 },
  '& .picks': { display: 'flex', alignItems: 'center', gap: 6, height: 38 },
  '& .picks button': { height: 28, border: `1px solid ${c.line}`, borderRadius: 7, background: '#fff', padding: '0 9px', font: 'inherit', color: c.soft, cursor: 'pointer', whiteSpace: 'nowrap' },
  '& .picks button:hover': { background: c.hover },
  '& .picks button:disabled': { cursor: 'default', background: 'none' },
  '& .picks button b': { marginLeft: 6, fontWeight: 700, color: c.ink },
  '& .picks button.on': { background: c.greenWash, borderColor: c.greenEdge },
  '& .picks .end': { marginLeft: 'auto', minWidth: 78, fontWeight: 600, color: c.blue, borderColor: c.blueEdge },
  '& .picks .end.set': { background: c.blue, borderColor: c.blue, color: '#fff' },
  '& .picks .end.set:hover': { background: '#2A4468' },
  '& .picks .end.set:disabled': { background: 'none', color: c.soft, borderColor: c.line },
  '& .picks span': { fontWeight: 600, color: c.soft },
  '& .picks span.red': { color: c.red },

  '& table': { width: '100%', tableLayout: 'fixed', borderCollapse: 'separate', borderSpacing: 0 },
  '& th': { height: 22, fontSize: 12, fontWeight: 600, color: c.soft, textAlign: 'right', padding: 0 },
  '& td': { height: 23, textAlign: 'right', padding: 0, whiteSpace: 'nowrap' },
  '& td:nth-of-type(1)': { textAlign: 'left' },
  '& td:nth-of-type(2)': { textAlign: 'left', color: c.soft, fontSize: 12.5 },
  '& td:nth-of-type(4)': { fontWeight: 600 },
  '& tr.sum td': { fontWeight: 700, borderTop: '1px solid #C9CEC8' },
  '& tr.sum td:nth-of-type(2)': { fontWeight: 400 },
  '& tr.space td': { paddingTop: 3 },
  '& .guess, & tr.sum .guess': { color: c.soft, fontWeight: 500 },
  '& .loss': { color: c.red },
  '& td input': {
    font: 'inherit', textAlign: 'right', width: 74, height: 20, border: 0, borderBottom: '1px dashed #9AA29B', background: 'none', color: 'inherit', padding: 0, outline: 0, borderRadius: 0,
  },
  '& td input.mine': { color: c.blue, borderBottomColor: c.blue },
  '& td input:focus': { borderBottom: `1px solid ${c.blue}`, background: c.blueWash },
  '& td input:disabled': { borderBottomColor: 'transparent' },
  '& td button': { font: 'inherit', fontWeight: 600, color: c.greenDark, border: 0, background: 'none', padding: 0, cursor: 'pointer' },
  '& td button:hover': { textDecoration: 'underline' },
  '& td button:disabled': { color: c.soft, cursor: 'default', textDecoration: 'none' },

  '& .strip': { height: 66, marginTop: 4 },
  '& .strip text': { fontFamily: 'inherit', fontSize: 11.5, fontWeight: 600 },

  [SHORT]: {
    '& .bans': { height: 67 },
    '& .box': { height: 50 },
    '& .picks': { height: 34 },
    '& th': { height: 20 },
    '& td': { height: 21 },
  },
  [SHORTEST]: { '& .bans': { height: 64, marginTop: 3, paddingTop: 4 }, '& .box': { height: 46 }, '& td': { height: 20 }, '& tr.space td': { paddingTop: 0 }, '& .strip': { display: 'none' } },
});

export function Identity({ lot }: { lot: Lot }) {
  const now = useNow(30_000);
  const notes = notesOf(lot, now, lot.seen, true);
  const facts = [sizeOf(lot), lot.units ? `${num(lot.units)} units` : '', lot.retail ? `${usd(lot.retail)} retail` : '', lot.city].filter(Boolean).join(' · ');
  return (
    <>
      <div className="id"><span><b>{lot.seller}</b>{lot.condition && ` · ${lot.condition}`}</span><a href={lot.url} target="_blank" rel="noopener noreferrer">B-Stock<Out size={11} /></a></div>
      <h1 title={lot.title}>{words(lot)}</h1>
      <div className="facts" title={facts}>{facts}</div>
      <div className="flags" title={titleOf(notes)}>{notes.map((x, i) => <span key={x.tag}>{i > 0 && ' · '}<NoteTag note={x} /></span>)}</div>
    </>
  );
}

/** Closes, price, likely close. Its own clock, so only this ticks. */
export function Numbers({ lot }: { lot: Lot }) {
  const [fast, setFast] = useState(false);
  const now = useNow(fast ? 1000 : 10_000);
  const live = phaseOf(lot, now, true) !== 'closed';
  const soon = live && msLeft(lot.ends, now) < 11 * 60_000;
  useEffect(() => setFast(soon), [soon]);
  const top = topBid(lot);
  const over = lot.price != null && top != null && lot.price > top;
  return (
    <div className="bans">
      <div className={isUrgent(lot, now) ? 'red' : ''}>
        <span>{live ? 'Closes' : 'Closed'}</span><b>{live ? leftText(lot, now, 10 * 60_000, true) : dayOf(lot.ends, now)}</b><span>{live ? endsAt(lot.ends, now) : clockOf(lot.ends, now)}</span>
      </div>
      <div className={over ? 'red' : ''}>
        <span>{priceName(lot, live)}</span><b>{usd(lot.price)}</b><PriceAge lot={lot} now={now} />
      </div>
      {lot.likely
        ? <div><span>Likely</span><b>{usd(lot.likely.mid)}</b><span>{num(lot.likely.low)} to {num(lot.likely.high)}</span></div>
        : <div><span>Retail</span><b>{usd(lot.retail)}</b><span>{lot.units ? `${num(lot.units)} units` : ''}</span></div>}
    </div>
  );
}

const CLOCK = / ?(\d+:\d+ [AP]M)$/;
/** "Thu", "Jan 9"; "Today" for one that closed since midnight. */
export const dayOf = (ends: string | null, now: number): string => endsAt(ends, now).replace(CLOCK, '') || 'Today';
export const clockOf = (ends: string | null, now: number): string => CLOCK.exec(endsAt(ends, now))?.[1] ?? '';

const LATE_MS = 25 * 60_000;
/** In the last quarter hour prices are read every minute. */
const LATE_AT_THE_END_MS = 3 * 60_000;

/** "6 bids, 2 min ago", amber when the price is too old for the time left; a closed lot says when it was last seen. */
export function PriceAge({ lot, now }: { lot: Lot; now: number }) {
  if (phaseOf(lot, now, true) === 'closed') return <span>Seen {seenAt(lot.seen, now)}</span>;
  if (lot.buy_now) return <span>Until {endsAt(lot.buy_now_ends, now)}</span>;
  const old = lot.seen ? now - Date.parse(lot.seen) : Infinity;
  const late = old > (isUrgent(lot, now) ? LATE_AT_THE_END_MS : LATE_MS);
  return <span className={late ? 'late' : ''}>{lot.bids} bid{lot.bids === 1 ? '' : 's'}, {age(lot.seen, now)}</span>;
}

// ── His number ───────────────────────────────────────────────────────────────

export interface Bid {
  /** Null until what he types is a number, and one under the lot's retail: more is a slip of the finger. */
  value: number | null;
  look: 'try' | 'his' | 'firm' | 'rough';
  name: 'Try' | 'Your max' | 'Max';
}

/** The number the window is about: what he types, else his max, else ours. Text that is no bid is never ours again: nothing to bid. */
export function bidOf(lot: Lot, typed: string | null): Bid {
  if (typed != null) {
    const read = readMoney(typed);
    const value = !read || (lot.retail != null && read > lot.retail) ? null : read;
    if (read == null || (read || null) !== lot.my_max) return { value, look: 'try', name: 'Try' };
  }
  const look = maxLook(lot);
  return { value: topBid(lot) || null, look, name: look === 'his' ? 'Your max' : 'Max' };
}

export interface Typing { detail: LotDetail; typed: string | null; onTyped: (text: string | null) => void; onMark: Mark }

/** Saving his max. His click is also what lets the browser sound the five-minute alarm later. */
export function useSetMax({ detail, onTyped, onMark }: Omit<Typing, 'typed'>): (value: number | null) => void {
  return (value) => {
    allowAlarm();
    onMark(detail.lot, { max_bid: value });
    onTyped(null);
  };
}

/** The box itself: a tap selects the number, Enter makes it his, Esc puts it back. Until he touches it the arrows walk the lots (`data-steps`). */
export function MaxInput({ detail, typed, onTyped, onSet, onDone, autoFocus }: Omit<Typing, 'onMark'> & { onSet: (value: number) => void; onDone?: () => void; autoFocus?: boolean }) {
  const { lot, live } = detail;
  const bid = bidOf(lot, typed);
  const [touched, setTouched] = useState(false);
  const box = useRef<HTMLInputElement>(null);
  const shown = usd(topBid(lot), topIsRough(lot));
  // After Esc, and when Dash has a new number (its lines are in): selected again, so his next digit starts his own.
  useEffect(() => { if (typed == null && document.activeElement === box.current) box.current?.select(); }, [shown, typed]);
  // Not what he is typing: back from B-Stock's tab, or a digit faster than the timer, and the next one would replace it.
  const grab = (el: HTMLInputElement) => { if (typed == null) window.setTimeout(() => { if (el.value === shown) el.select(); }, 0); };
  return (
    <input
      ref={box} aria-label="Your max" inputMode="decimal" disabled={!live} autoFocus={autoFocus && live} data-steps={(!touched && typed == null) || undefined}
      value={typed ?? shown}
      onFocus={(e) => grab(e.currentTarget)} onClick={(e) => { setTouched(true); grab(e.currentTarget); }}
      onChange={(e) => onTyped(e.target.value)} onBlur={() => { setTouched(false); if (typed != null && !typed.trim()) onTyped(null); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter' && bid.look === 'try' && bid.value) { onSet(bid.value); (onDone ?? (() => e.currentTarget.blur()))(); }
        if (e.key === 'Escape' && typed != null) { e.stopPropagation(); onTyped(null); }
      }}
    />
  );
}

/** Half and 60% of what it sells for, as bids; and the place to keep or clear his own. */
export function Picks({ detail, typed, onTyped, onSet }: Omit<Typing, 'onMark'> & { onSet: (value: number | null) => void }) {
  const { lot, money, live } = detail;
  const bid = bidOf(lot, typed);
  const top = topBid(lot);
  const off = lot.price != null && top ? lot.price - top : null;
  const pick = (name: string, value: number | null) => (
    <button type="button" disabled={!value} className={value && bid.value === value ? 'on' : ''} title={`Lands at ${name} of what it sells for`} onClick={() => onTyped(String(value))}>
      {name}<b>{num(value, lot.rough)}</b>
    </button>
  );
  return (
    <div className="picks">
      {live ? <>{pick('50%', money.max)}{pick('60%', money.stretch)}</>
        : off != null && <span className={off > 0 ? 'red' : ''}>{off > 0 ? `Over by ${usd(off)}` : `Under by ${usd(-off)}`}</span>}
      {live && bid.look === 'try' && <button type="button" className="end set" disabled={!bid.value} onClick={() => onSet(bid.value)}>Set max</button>}
      {live && bid.look !== 'try' && lot.my_max != null && <button type="button" className="end" onClick={() => onSet(null)}>Clear</button>}
    </div>
  );
}

/** One box: our max, his, or the bid he tries. */
export function MaxBox({ autoFocus, onDone, ...typing }: Typing & { autoFocus?: boolean; onDone?: () => void }) {
  const set = useSetMax(typing);
  const bid = bidOf(typing.detail.lot, typing.typed);
  return (
    <div>
      <label className={`box ${bid.look}`}><b>{bid.name}</b><MaxInput {...typing} onSet={set} onDone={onDone} autoFocus={autoFocus} /></label>
      <Picks {...typing} onSet={set} />
    </div>
  );
}

/** Esc, Back and a closed tab take a box away without a blur: what he typed in it is saved all the same. */
function useKeep(save: () => void): void {
  const last = useRef(save);
  last.current = save;
  useEffect(() => () => last.current(), []);
}

const BASIS = { yours: 'Yours', quote: 'Quote', estimate: 'Estimate', '': 'Unknown' } as const;

/** An estimate says so, to the dollar: "~651", so the column still adds up. */
const freightText = (lot: Lot): string => (
  lot.freight == null ? NONE : lot.rough ? num(lot.freight, true) : `${lot.freight_basis === 'estimate' ? '~' : ''}${num(lot.freight)}`
);

function Freight({ detail, onMark }: { detail: LotDetail; onMark: Mark }) {
  const { lot } = detail;
  const [typing, setTyping] = useState<string | null>(null);
  const save = () => {
    if (typing == null) return;
    const value = readMoney(typing);
    setTyping(null);
    if (value == null || (typing.trim() && value === Math.round(lot.freight ?? -1))) return;
    if (!typing.trim() && lot.freight_basis !== 'yours') return;
    onMark(lot, { freight: typing.trim() ? value : null });
  };
  useKeep(save);
  return (
    <input
      aria-label="Freight" inputMode="decimal" placeholder={NONE} disabled={!detail.live} tabIndex={-1} className={lot.freight_basis === 'yours' ? 'mine' : ''}
      value={typing ?? (lot.freight == null ? '' : freightText(lot))}
      onFocus={(e) => { setTyping(lot.freight == null ? '' : String(Math.round(lot.freight))); const el = e.currentTarget; window.setTimeout(() => el.select(), 0); }}
      onChange={(e) => setTyping(e.target.value)} onBlur={save}
      onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur(); if (e.key === 'Escape' && typing != null) { const el = e.currentTarget; e.stopPropagation(); setTyping(null); window.setTimeout(() => el.select(), 0); } }}
    />
  );
}

/** Where the freight is from. With his login live, an estimate is one tap from B-Stock's own quote. */
function Basis({ detail: { lot, live }, canQuote }: { detail: LotDetail; canQuote: boolean }) {
  const get = useFreightQuote();
  if (!canQuote || !live || lot.freight_basis === 'yours' || lot.freight_basis === 'quote') return BASIS[lot.freight_basis];
  return <button type="button" disabled={get.isPending} onClick={() => get.mutate(lot.id)}>Get quote</button>;
}

/** From the bid to the profit, at the likely close and at his number. Every column adds up as shown. `canQuote` = Dash holds his login. */
export function ReceiptTable({ detail, bid, onMark, canQuote }: { detail: LotDetail; bid: Bid; onMark: Mark; canQuote: boolean }) {
  const { lot, money, live, closes } = detail;
  const rough = lot.rough;
  const first = !live ? { name: 'Last', bid: lot.price } : lot.buy_now ? { name: 'Buy now', bid: lot.price } : { name: 'Likely', bid: lot.likely ? Math.max(lot.likely.mid, lot.next_bid ?? 0) : null };
  const a = first.bid ? receipt(first.bid, detail, rough) : null;
  const b = bid.value ? receipt(bid.value, detail, rough) : null;
  const cash = (v: number | null) => (v == null ? NONE : <span className={v < 0 ? 'loss' : rough ? 'guess' : ''}>{num(v, rough)}</span>);
  const share = (v: number | null) => <span className={rough ? 'guess' : ''}>{pct(v, rough)}</span>;
  const row = (name: string, sub: ReactNode, cell: (r: Receipt, his: boolean) => ReactNode, kind = '') => (
    <tr className={kind}><td>{name}</td><td>{sub}</td><td>{a && cell(a, false)}</td><td>{b && cell(b, true)}</td></tr>
  );
  return (
    <table className="eco-no-stack">
      <colgroup><col style={{ width: 86 }} /><col /><col style={{ width: 80 }} /><col style={{ width: 86 }} /></colgroup>
      <thead><tr><th /><th /><th>{a && first.name}</th><th>{bid.name}</th></tr></thead>
      <tbody>
        {row('Bid', '', (r, his) => (his && bid.look === 'rough' ? <span className="guess">{num(r.bid, rough)}</span> : num(r.bid)))}
        {row('Fee', `${pct(money.fee_rate)}${money.card_rate ? ` + card ${pct(money.card_rate)}` : ''}`, (r) => cash(r.fee))}
        <tr>
          <td>Freight</td><td><Basis detail={detail} canQuote={canQuote} /></td><td>{a && <span className={rough ? 'guess' : ''}>{freightText(lot)}</span>}</td>
          <td className={rough ? 'guess' : ''}><Freight detail={detail} onMark={onMark} /></td>
        </tr>
        {row('Lands', '', (r) => cash(r.lands), 'sum')}
        {row('Of sells for', num(lot.sells_for, rough), (r) => share(r.ofSells))}
        {row('Of retail', num(lot.retail), (r) => share(r.ofRetail))}
        {row('Sells', lot.moves == null ? '' : pct(lot.moves), (r) => cash(r.sells), 'space')}
        {row('THE BINS', lot.moves == null ? '' : `${pct(1 - lot.moves)} at 30%`, (r) => cash(r.bins))}
        {row('Profit', '', (r) => cash(r.profit), 'sum')}
        {/* Its place stays when the lot closes, so nothing below it moves. */}
        {live && !lot.buy_now ? row('Win', closes.length ? `${closes.length} closes` : '', (r) => <span className={rough ? 'guess' : ''}>{chance(r.win, rough)}</span>, 'sum')
          : <tr aria-hidden><td colSpan={4} /></tr>}
      </tbody>
    </table>
  );
}

const DOT = 7.6;

/** Every similar lot is a dot at what it closed for, with the price and his number among them. */
export function Closes({ detail, bid }: { detail: LotDetail; bid: Bid }) {
  const [ref, width] = useWidth();
  const { lot, closes } = detail;
  const top = bid.value;
  const price = lot.price;
  const high = Math.max(...closes, top ?? 0, price ?? 0, 1) * 1.03;
  const at = (v: number) => 5 + (Math.min(v, high) / high) * Math.max(width - 10, 1);
  const base = 46;
  const hot = bid.look === 'firm' ? c.green : bid.look === 'his' ? c.blue : bid.look === 'try' ? c.ink : '#5F6660';
  const dots = useMemo(() => {
    const last: number[] = [];
    return closes.map((v) => {
      const x = 5 + (Math.min(v, high) / high) * Math.max(width - 10, 1);
      let level = 0;
      while (last[level] != null && x - last[level] < DOT) level += 1;
      last[level] = x;
      return { v, x, level };
    });
  }, [closes, high, width]);
  const step = Math.min(DOT, 34 / Math.max(1, ...dots.map((d) => d.level)));
  const under = top == null ? 0 : closes.filter((v) => v <= top).length;
  if (!closes.length) return <div className="strip" ref={ref} />;
  const a = price == null ? null : at(price);
  const b = top == null ? null : at(top);
  const near = a != null && b != null && Math.abs(a - b) < 56;
  const label = (x: number, text: string, color: string, first: boolean) => (
    <text x={near ? x + (first ? -3 : 3) : Math.max(16, Math.min(width - 24, x))} y={base + 16} textAnchor={near ? (first ? 'end' : 'start') : 'middle'} style={{ fill: color }}>{text}</text>
  );
  return (
    <div className="strip" ref={ref}>
      {width > 0 && (
        <svg width={width} height={66} role="img" aria-label={`${under} of ${closes.length} similar lots closed at ${usd(top)} or less`}>
          <path d={`M0 ${base + 0.5}H${width}`} stroke="#C9CEC8" />
          {dots.map((d, i) => (
            <circle key={i} cx={d.x} cy={base - 5 - d.level * step} r={3.3} fill={top != null && d.v <= top ? hot : '#C6CCC6'} opacity={top != null && d.v <= top ? 0.62 : 1}>
              <title>{usd(d.v)}{lot.retail ? `, ${pct(d.v / lot.retail)} of retail` : ''}</title>
            </circle>
          ))}
          {a != null && <><path d={`M${a} ${base - 7}v12`} stroke={c.ink} strokeWidth={2} />{label(a, detail.live ? 'Price' : 'Last', c.ink, b == null || a <= b)}</>}
          {b != null && <><path d={`M${b} 3V${base + 4}`} stroke={hot} strokeWidth={2} />{label(b, bid.look === 'try' ? 'Try' : 'Max', hot, a != null && b < a)}</>}
        </svg>
      )}
    </div>
  );
}

// ── What to do ───────────────────────────────────────────────────────────────

export const Foot = styled('div')({
  fontSize: 14,
  '& input': { width: '100%', height: 36, border: `1px solid ${c.line}`, borderRadius: 8, padding: '0 11px', font: 'inherit', color: c.blue, fontWeight: 500, outline: 0, background: '#fff' },
  '& input:focus': { borderColor: c.blue },
  '& input::placeholder': { color: '#6B726C', fontWeight: 400, opacity: 1 },
  '& .go, & .acts > *': {
    borderRadius: 8, border: `1px solid ${c.line}`, background: '#fff', color: c.ink, font: 'inherit', fontWeight: 600, display: 'flex', alignItems: 'center',
    justifyContent: 'center', gap: 7, textDecoration: 'none', whiteSpace: 'nowrap', cursor: 'pointer', width: '100%',
  },
  '& .go': { height: 46, marginTop: 8, fontSize: 16 },
  '& .go:hover, & .acts > *:hover': { background: c.hover },
  '& .go.main': { background: c.green, borderColor: c.green, color: '#fff', fontWeight: 700 },
  '& .go.main:hover': { background: '#27692B' },
  '& .go:disabled, & .go.main:disabled': { background: '#F4F6F3', borderColor: c.line, color: c.soft, cursor: 'default' },
  '& .acts': { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginTop: 8, height: 36 },
  '& .acts > *': { height: 36 },
  '& .acts .mine': { background: c.greenWash, borderColor: c.greenEdge, color: c.greenDark },
  '& .acts .passed': { background: '#565E58', borderColor: '#565E58', color: '#fff' },
  [SHORT]: { '& input': { height: 32 }, '& .go': { height: 40, marginTop: 6 }, '& .acts': { marginTop: 6, height: 32 }, '& .acts > *': { height: 32 }, '& .big': { height: 40, marginTop: 6 } },
});

export function Note({ lot, onMark, inputRef }: { lot: Lot; onMark: Mark; inputRef?: Ref<HTMLInputElement> }) {
  const [text, setText] = useState<string | null>(null);
  const save = () => {
    if (text != null && text.trim() !== lot.notes) onMark(lot, { buyer_notes: text.trim() });
    setText(null);
  };
  useKeep(save);
  return (
    <input
      ref={inputRef} aria-label="Note" placeholder="Note" maxLength={5000} value={text ?? lot.notes} onChange={(e) => setText(e.target.value)} onBlur={save}
      onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur(); }}
    />
  );
}

export interface Asking {
  isOwner: boolean;
  /** Dash holds his B-Stock login right now. */
  loggedIn: boolean;
  asking: boolean;
  onAsk: () => void;
}

/**
 * The next step, and only one: bid his number on B-Stock (copied, and kept as his max), get the manifest of a lot that
 * has none, or say Won or Lost. Dash never bids.
 */
export function Go({ detail, typed, onTyped, onMark, isOwner, loggedIn, asking, onAsk }: Typing & Asking) {
  const { lot, live, pricing } = detail;
  if (!live) return <WonLost lot={lot} big onPick={(result) => onMark(lot, { result })} />;
  const bid = bidOf(lot, typed);
  const out = <IconOpenExternal style={{ fontSize: 18 }} />;
  const link = { href: lot.url, target: '_blank', rel: 'noopener noreferrer' } as const;
  if (lot.buy_now && bid.look !== 'rough' && (bid.value ?? 0) >= (lot.price ?? Infinity)) return <a {...link} className="go main">Buy now {usd(lot.price)} on B-Stock{out}</a>;
  if (!lot.buy_now && bid.look !== 'rough' && bid.value && bid.value >= (lot.next_bid ?? lot.price ?? 0)) {
    const go = () => {
      copyBid(bid.value);
      allowAlarm();
      if (bid.value !== lot.my_max) onMark(lot, { max_bid: bid.value });
      onTyped(null);
    };
    return <a {...link} className="go main" title={`Copies ${num(bid.value)}`} onClick={go}>Bid {usd(bid.value)} on B-Stock{out}</a>;
  }
  if (lot.rough && isOwner && lot.can_pull && !pricing && bid.look === 'rough') {
    if (lot.manifest === 'pulling') return <button type="button" className="go main" disabled>Getting manifest</button>;
    if (lot.manifest === 'requested' || asking) {
      return loggedIn || asking ? <button type="button" className="go main" disabled>Manifest asked</button>
        : <button type="button" className="go main" onClick={sendLogin}>Send B-Stock login{out}</button>;
    }
    return <button type="button" className="go main" onClick={onAsk}>{lot.manifest === 'failed' ? 'Get manifest again' : 'Get manifest'}</button>;
  }
  return <a {...link} className="go">Open on B-Stock{out}</a>;
}

/** An empty place on a closed lot, so the note above it stays where it is. */
export function WatchPass({ lot, live, onMark }: { lot: Lot; live: boolean; onMark: Mark }) {
  if (!live) return <div className="acts" />;
  return (
    <div className="acts">
      <button type="button" className={lot.mine ? 'mine' : ''} aria-pressed={lot.mine} onClick={() => { allowAlarm(); onMark(lot, { watch: !lot.mine }); }}><Star on={lot.mine} size={16} />Watch</button>
      <button type="button" className={lot.passed ? 'passed' : ''} aria-pressed={lot.passed} onClick={() => onMark(lot, { passed: !lot.passed })}>{lot.passed ? 'Passed' : 'Pass'}</button>
    </div>
  );
}
