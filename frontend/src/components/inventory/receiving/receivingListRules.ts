/**
 * The Receiving order list on phones and tablets (Dash Update #281): which orders show, in which section and order,
 * and the words on each row. Pure, so the rules are tested without a screen.
 *
 * - **To receive:** trucks being received (started, not finished, worked on in the last two weeks), most recent work
 *   first; then trucks not here yet (paid or shipped) and trucks delivered in the last two weeks that nobody
 *   started, the date that matters nearest to today first, so today's truck is on top and a late one stays close by.
 * - **Received:** receiving finished, newest first.
 * - **Older:** everything else the computer's order picker lists (delivered long ago, processing, complete; drafts
 *   nobody touched for two weeks), latest date first, chip = the order's status. No order is out of reach.
 */
import type { OrderForReceivingRow } from '../../../types/inventory.types';

/** A started receiving stays "in progress" this long after its last change; a delivered truck nobody started too. */
export const RECEIVING_RECENT_DAYS = 14;

export type ReceivingRowState =
  | 'in_progress'
  | 'paid'
  | 'shipped'
  | 'delivered'
  | 'received'
  | 'processing'
  | 'complete';

export interface ReceivingRowTone {
  bg: string;
  fg: string;
}

/** Chip word and colours per state (the same colours as the desktop order picker's badges). */
export const RECEIVING_STATE_LOOK: Record<ReceivingRowState, { label: string } & ReceivingRowTone> = {
  in_progress: { label: 'In progress', bg: '#ffedd5', fg: '#9a3412' },
  shipped: { label: 'Shipped', bg: '#dbeafe', fg: '#1d4ed8' },
  paid: { label: 'Paid', bg: '#f1f5f9', fg: '#475569' },
  delivered: { label: 'Delivered', bg: '#e0f2fe', fg: '#075985' },
  received: { label: 'Received', bg: '#dcfce7', fg: '#166534' },
  processing: { label: 'Processing', bg: '#ccfbf1', fg: '#0f766e' },
  complete: { label: 'Complete', bg: '#e2e8f0', fg: '#334155' },
};

export interface ReceivingListRow {
  order: OrderForReceivingRow;
  state: ReceivingRowState;
  /** "13 of 24 pallets", "6 pallets", or '' when nobody knows. */
  palletLine: string;
  /** "Expected tomorrow", "Shipped Dec 5", "Started today", "Received Nov 25". */
  dateLine: string;
}

export interface ReceivingListSections {
  toReceive: ReceivingListRow[];
  received: ReceivingListRow[];
  older: ReceivingListRow[];
}

const DAY_MS = 24 * 60 * 60 * 1000;

/** Calendar day number of a date in local time (whole days, no clock or time zone left in it). */
function localDay(d: Date): number {
  return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / DAY_MS;
}

/** Local calendar day number of a `YYYY-MM-DD` date or an ISO time (null when empty or unreadable). */
function dayNumber(value: string | null | undefined): number | null {
  const raw = (value ?? '').trim();
  if (!raw) return null;
  const d = /^\d{4}-\d{2}-\d{2}$/.test(raw) ? new Date(`${raw}T00:00:00`) : new Date(raw);
  if (Number.isNaN(d.getTime())) return null;
  return localDay(d);
}

function todayNumber(today: Date): number {
  return localDay(today);
}

/** today / yesterday / tomorrow / Dec 10 / Dec 10, 2025. */
export function relativeDay(value: string | null | undefined, today: Date): string {
  const n = dayNumber(value);
  if (n == null) return '';
  const diff = n - todayNumber(today);
  if (diff === 0) return 'today';
  if (diff === -1) return 'yesterday';
  if (diff === 1) return 'tomorrow';
  const d = new Date(n * DAY_MS);
  const local = new Date(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate());
  return local.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    ...(local.getFullYear() === today.getFullYear() ? {} : { year: 'numeric' }),
  });
}

function isDone(o: OrderForReceivingRow): boolean {
  return o.receiving_status === 'done' || o.has_receiving_complete;
}

function withinRecent(value: string | null | undefined, today: Date): boolean {
  const n = dayNumber(value);
  return n != null && todayNumber(today) - n <= RECEIVING_RECENT_DAYS;
}

/** Which chip an order gets in To receive or Received; null = it goes to Older (see olderRowState). */
export function receivingRowState(o: OrderForReceivingRow, today: Date): ReceivingRowState | null {
  if (isDone(o)) return 'received';
  const started = o.receiving_status === 'active' || o.has_receiving_draft;
  // A draft nobody touched for two weeks is not the truck at the dock (the desktop still lists it).
  if (started && withinRecent(o.receiving_updated_at ?? o.receiving_started_at, today)) {
    return 'in_progress';
  }
  if (o.status === 'shipped') return 'shipped';
  if (o.status === 'paid') return 'paid';
  if (o.status === 'delivered' && withinRecent(o.delivered_date, today)) return 'delivered';
  return null;
}

/** The chip for an Older row: the order's own status, never In progress (a stale draft is not being received). */
export function olderRowState(o: OrderForReceivingRow): ReceivingRowState {
  if (o.status === 'processing') return 'processing';
  if (o.status === 'complete') return 'complete';
  if (o.status === 'shipped') return 'shipped';
  if (o.status === 'paid') return 'paid';
  return 'delivered';
}

function plural(n: number): string {
  return n === 1 ? 'pallet' : 'pallets';
}

export function receivingPalletLine(o: OrderForReceivingRow, state: ReceivingRowState): string {
  const expected = o.pallet_count ?? 0;
  const got = o.received_pallet_count ?? 0;
  // Orders closed before the phone flow have no pallets recorded; "0 of 24" would read as a miss.
  const counted = state === 'in_progress' || (state !== 'paid' && state !== 'shipped' && got > 0);
  if (counted) {
    if (expected > 0) return `${got} of ${expected} ${plural(expected)}`;
    return got > 0 ? `${got} ${plural(got)}` : '';
  }
  return expected > 0 ? `${expected} ${plural(expected)}` : '';
}

/** The date that matters for this row, in words. */
export function receivingDateLine(o: OrderForReceivingRow, state: ReceivingRowState, today: Date): string {
  const say = (word: string, value: string | null | undefined) => {
    const when = relativeDay(value, today);
    return when ? `${word} ${when}` : '';
  };
  switch (state) {
    case 'received':
      return say('Received', o.receiving_done_at) || say('Delivered', o.delivered_date);
    case 'in_progress':
      return say('Started', o.receiving_started_at) || say('Started', o.receiving_updated_at);
    case 'delivered':
    case 'processing':
    case 'complete':
      return (
        say('Delivered', o.delivered_date) ||
        say('Shipped', o.shipped_date) ||
        say('Paid', o.paid_date) ||
        say('Ordered', o.ordered_date)
      );
    default:
      return (
        say('Expected', o.expected_delivery) ||
        say('Shipped', o.shipped_date) ||
        say('Paid', o.paid_date) ||
        say('Ordered', o.ordered_date)
      );
  }
}

/** The date a not-started truck is sorted by: when it is due, else its latest milestone. */
function dueDay(o: OrderForReceivingRow, state: ReceivingRowState): number | null {
  if (state === 'delivered') return dayNumber(o.delivered_date);
  return (
    dayNumber(o.expected_delivery) ??
    dayNumber(o.shipped_date) ??
    dayNumber(o.paid_date) ??
    dayNumber(o.ordered_date)
  );
}

function timeOf(value: string | null | undefined): number {
  const t = value ? new Date(value).getTime() : Number.NaN;
  return Number.isNaN(t) ? Number.NEGATIVE_INFINITY : t;
}

export function receivingListSections(rows: OrderForReceivingRow[], today: Date): ReceivingListSections {
  const now = todayNumber(today);
  const toReceive: ReceivingListRow[] = [];
  const received: ReceivingListRow[] = [];
  const older: ReceivingListRow[] = [];
  for (const order of rows) {
    const listed = receivingRowState(order, today);
    const state = listed ?? olderRowState(order);
    const row = {
      order,
      state,
      palletLine: receivingPalletLine(order, state),
      dateLine: receivingDateLine(order, state, today),
    };
    (listed == null ? older : state === 'received' ? received : toReceive).push(row);
  }
  toReceive.sort((a, b) => {
    const aNow = a.state === 'in_progress';
    const bNow = b.state === 'in_progress';
    if (aNow !== bNow) return aNow ? -1 : 1;
    if (aNow) {
      const byWork =
        timeOf(b.order.receiving_updated_at ?? b.order.receiving_started_at) -
        timeOf(a.order.receiving_updated_at ?? a.order.receiving_started_at);
      return byWork || b.order.id - a.order.id;
    }
    const aDue = dueDay(a.order, a.state);
    const bDue = dueDay(b.order, b.state);
    const aGap = aDue == null ? Number.POSITIVE_INFINITY : Math.abs(aDue - now);
    const bGap = bDue == null ? Number.POSITIVE_INFINITY : Math.abs(bDue - now);
    if (aGap !== bGap) return aGap - bGap;
    return b.order.id - a.order.id;
  });
  received.sort((a, b) => {
    const byDone =
      timeOf(b.order.receiving_done_at ?? b.order.delivered_date) -
      timeOf(a.order.receiving_done_at ?? a.order.delivered_date);
    return byDone || b.order.id - a.order.id;
  });
  const latestDay = (o: OrderForReceivingRow) =>
    dayNumber(o.delivered_date) ?? dayNumber(o.shipped_date) ?? dayNumber(o.paid_date) ?? dayNumber(o.ordered_date);
  older.sort((a, b) => {
    const byDay = (latestDay(b.order) ?? Number.NEGATIVE_INFINITY) - (latestDay(a.order) ?? Number.NEGATIVE_INFINITY);
    return byDay || b.order.id - a.order.id;
  });
  return { toReceive, received, older };
}
