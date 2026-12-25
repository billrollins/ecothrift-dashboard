/** Small pieces the list, the lot window and the phone share. */
import { useEffect, useRef, useState } from 'react';
import { styled } from '@mui/material/styles';
import { Link } from 'react-router-dom';
import type { Lot, LotResult } from '../../../types/buying.types';
import { c } from './look';
import { closes, isOver, lagsBehind, msLeft, phaseOf, topBid, URGENT_MS } from './lots';

const STAR = 'M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.6 9.7l5.8-.8z';

export function Star({ on, size = 17 }: { on: boolean; size?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill={on ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth={1.7} strokeLinejoin="round" aria-hidden>
      <path d={STAR} />
    </svg>
  );
}

export function Out({ size = 12 }: { size?: number }) {
  return (
    <svg viewBox="0 0 12 12" width={size} height={size} fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M2.5 9.5l7-7M4 2.5h5.5V8" />
    </svg>
  );
}

export function Cross({ size = 14 }: { size?: number }) {
  return (
    <svg viewBox="0 0 14 14" width={size} height={size} fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinecap="round" aria-hidden>
      <path d="M3 3l8 8M11 3l-8 8" />
    </svg>
  );
}

export function Back({ size = 14 }: { size?: number }) {
  return (
    <svg viewBox="0 0 14 14" width={size} height={size} fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M2.5 2.5v3.6h3.6M2.9 6a4.7 4.7 0 1 1 .5 3.9" />
    </svg>
  );
}

/** The width of an element, kept current. */
export function useWidth(): [React.RefObject<HTMLDivElement | null>, number] {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    setWidth(el.clientWidth);
    if (typeof ResizeObserver === 'undefined') return undefined;
    const watch = new ResizeObserver(() => setWidth(el.clientWidth));
    watch.observe(el);
    return () => watch.disconnect();
  }, []);
  return [ref, width];
}

/** `to` = the page the tag opens, in the window. */
export interface LotNote { tag: string; text: string; color: string; to?: string }

/** What to know about a lot, the most pressing first. `read` = when prices were read; `all` = also what only the window says. */
export function notesOf(lot: Lot, now: number, read: string | null = lot.seen, all = false): LotNote[] {
  const notes: LotNote[] = [];
  if (lot.po) notes.push({ tag: `PO ${lot.po.number}`, text: `Purchase order ${lot.po.number}`, color: c.green, to: `/inventory/orders/${lot.po.id}` });
  if (lot.buy_now) {
    const till = closes(lot.buy_now_ends, now);
    notes.push({ tag: 'Buy now', text: `Buy now until ${till.day} ${till.time}`, color: c.greenDark });
  }
  if (lot.manifest === 'pulling') notes.push({ tag: 'Getting manifest', text: 'Dash is downloading the manifest', color: c.blue });
  if (lot.manifest === 'yes' && lot.rough) notes.push({ tag: 'Pricing', text: 'Dash is pricing the lines', color: c.blue });
  if (lot.manifest === 'requested') notes.push({ tag: 'Manifest asked', text: 'Comes with the next B-Stock login', color: c.blue });
  for (const f of lot.flags) if (f.tone === 'bad') notes.push({ tag: f.tag, text: f.text, color: c.red });
  if (phaseOf(lot, now) !== 'closed' && lagsBehind(lot, read)) {
    const hours = lot.seen ? Math.max(1, Math.round((now - Date.parse(lot.seen)) / 3_600_000)) : null;
    notes.push({ tag: hours ? `Price ${hours}h old` : 'Price not read', text: 'This lot was not read since', color: c.amber });
  }
  for (const f of lot.flags) {
    if (f.tone === 'warn' || f.tone === 'good' || (all && f.tone === 'info')) notes.push({ tag: f.tag, text: f.text, color: f.tone === 'good' ? c.green : c.soft });
  }
  return notes;
}

/** One note's tag, a link where it has a page. */
export const NoteTag = ({ note }: { note: LotNote }) => (
  note.to ? <Link to={note.to} style={{ color: note.color }}>{note.tag}</Link> : <span style={{ color: note.color }}>{note.tag}</span>
);

export const titleOf = (notes: LotNote[]): string | undefined => notes.map((x) => x.text).join('\n') || undefined;

/** The lot on screen, in its last quarter hour or just past its end. */
export const isUrgent = (lot: Lot, now: number): boolean => phaseOf(lot, now, true) !== 'closed' && msLeft(lot.ends, now) < URGENT_MS;

/** Green = Dash's max from a manifest, blue = his own, gray = rough or not worth a bid. */
export function maxLook(lot: Lot): 'his' | 'firm' | 'rough' {
  if (lot.my_max != null) return 'his';
  return lot.rough || !lot.max || lot.verdict === 'pass' || lot.verdict === 'no_math' ? 'rough' : 'firm';
}

/** There is a number to bid: his, or ours from a manifest, and B-Stock would still take it. */
export const canBid = (lot: Lot): boolean => maxLook(lot) !== 'rough' && !isOver(lot) && (topBid(lot) ?? 0) >= (lot.next_bid ?? 0);

/** His number, ready to paste in B-Stock's bid box. The link he taps opens the lot; he bids there himself. */
export function copyBid(bid: number | null): void {
  if (bid) void navigator.clipboard?.writeText(String(Math.floor(bid))).catch(() => undefined);
}

const Track = styled('div')({
  position: 'relative', height: 8, borderRadius: 4, background: '#DCE8DC',
  '& i': { position: 'absolute', left: 0, top: 0, bottom: 0, borderRadius: 4 },
  '& s': { position: 'absolute', top: -4, bottom: -4, width: 2, marginLeft: -1, background: c.ink },
});

/** From $0 to the max: the price now, and a mark where lots like it close. */
export function Room({ lot, bid = topBid(lot) }: { lot: Lot; bid?: number | null }) {
  if (!bid) return <Track />;
  const at = (v: number) => `${Math.min(100, Math.max(0, (v / bid) * 100))}%`;
  const over = lot.price != null && lot.price > bid;
  return (
    <Track role="img" aria-label={`Price ${Math.round(((lot.price ?? 0) / bid) * 100)}% of the max`}>
      <i style={{ width: at(lot.price ?? 0), minWidth: lot.price ? 6 : 0, background: over ? c.red : c.green }} />
      {lot.likely && lot.likely.mid <= bid && !over && <s style={{ left: at(lot.likely.mid) }} />}
    </Track>
  );
}

const Toggle = styled('span')({
  display: 'inline-grid', gridTemplateColumns: '1fr 1fr', height: 32, border: `1px solid ${c.line}`, borderRadius: 8, overflow: 'hidden', background: '#fff',
  '&.big': { height: 46, width: '100%', marginTop: 8 },
  '& button': { border: 0, background: 'none', padding: '0 14px', font: 'inherit', fontWeight: 600, color: c.mid, cursor: 'pointer' },
  '&.big button': { fontSize: 16 },
  '& button + button': { borderLeft: `1px solid ${c.line}` },
  '& button:hover': { background: c.hover },
  '& button:disabled': { cursor: 'default' },
  '& button.won': { background: c.green, color: '#fff' },
  '& button.lost': { background: '#565E58', color: '#fff' },
});

const Pulled = styled('span')({
  display: 'inline-flex', alignItems: 'center', height: 32, color: c.soft, fontWeight: 600,
  '&.big': { height: 46, marginTop: 8, fontSize: 16 },
});

export function WonLost({ lot, big, onPick }: { lot: Lot; big?: boolean; onPick: (result: LotResult) => void }) {
  if (lot.cancelled && !lot.result) return <Pulled className={big ? 'big' : ''}>Cancelled</Pulled>;
  const pick = (result: LotResult) => (e: React.MouseEvent) => {
    e.stopPropagation();
    onPick(lot.result === result ? '' : result);
  };
  return (
    <Toggle className={big ? 'big' : ''}>
      <button type="button" className={lot.result === 'won' ? 'won' : ''} aria-pressed={lot.result === 'won'} disabled={!!lot.po} onClick={pick('won')}>Won</button>
      <button type="button" className={lot.result === 'lost' ? 'lost' : ''} aria-pressed={lot.result === 'lost'} disabled={!!lot.po} onClick={pick('lost')}>Lost</button>
    </Toggle>
  );
}
