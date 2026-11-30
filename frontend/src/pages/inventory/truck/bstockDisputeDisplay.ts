import type {
  BStockDisputeActivityDTO,
  BStockDisputeDTO,
  BStockDisputeLineDTO,
  BStockDisputeTotalsDTO,
} from '../../../api/bstockDisputes.api';

/** Our own looks are tagged so they never count as B-Stock's. */
export function staffPreviewUrl(url: string): string {
  return `${url}${url.includes('?') ? '&' : '?'}from=dash`;
}

const DOWNLOAD_WORDS: Record<string, string> = { xlsx: 'Excel', csv: 'CSV', zip: 'packet', photo: 'photo' };

/** "Opened 3 times by 2 people, last Oct 21. Downloaded: Excel 1, photo 4." */
export function activityText(a: BStockDisputeActivityDTO): string {
  if (a.outside_views === 0 && Object.keys(a.outside_by_kind).length === 0) {
    return 'Not opened outside Dash yet.';
  }
  const last = a.last_outside_at ? `, last ${new Date(a.last_outside_at).toLocaleString()}` : '';
  const people = a.outside_visitors === 1 ? '1 person' : `${a.outside_visitors} people`;
  const opened = `Opened ${a.outside_views} time${a.outside_views === 1 ? '' : 's'} by ${people}${last}.`;
  const downloads = Object.entries(a.outside_by_kind)
    .filter(([k]) => k !== 'view')
    .map(([k, n]) => `${DOWNLOAD_WORDS[k] ?? k} ${n}`);
  return downloads.length ? `${opened} Opened or downloaded: ${downloads.join(', ')}.` : opened;
}

export const detailKey = (orderId: number, disputeId: number) => ['bstock-dispute', orderId, disputeId] as const;

/** B-Stock's page on this site, for the B-Stock view (never counted as B-Stock's own look). */
export function bstockViewPath(url: string): string {
  return staffPreviewUrl(new URL(url, window.location.origin).pathname);
}

const cents = (n: number) =>
  `$${n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

/** The totals of the kept lines, the same rule as the server (`dispute_value`), so the top moves with the click. */
export function totalsOf(lines: BStockDisputeLineDTO[], t: BStockDisputeTotalsDTO): BStockDisputeTotalsDTO {
  const kept = lines.filter((l) => !l.removed);
  const retail = kept.reduce((sum, l) => sum + Math.round(Number(l.disputed_value ?? 0) * 100), 0) / 100;
  const manifest = Number(t.manifest_retail ?? 0);
  const price = t.price_paid == null ? null : Number(t.price_paid);
  const share = manifest > 0 ? retail / manifest : null;
  const pct = share == null ? null : Math.round(share * 1000) / 10;
  const value = share == null || price == null ? null : Math.round(price * Math.max(0, share - t.first_pct / 100) * 100) / 100;
  return {
    ...t,
    claimed_units: kept.reduce((sum, l) => sum + l.units, 0),
    claimed_retail: retail.toFixed(2),
    claimed_pct: pct,
    dispute_value: value == null ? null : value.toFixed(2),
    dispute_sum:
      pct == null || price == null || value == null
        ? ''
        : `${cents(price)} x (${pct.toFixed(1)}% - ${t.first_pct}%) = ${cents(value)}`,
  };
}

/** The dispute with one manifest line taken off or put back, shown at once. */
export function withRow<T extends BStockDisputeDTO>(d: T, rowNumber: number, removed: boolean): T {
  const lines = d.lines.map((l) => (l.row_number === rowNumber ? { ...l, removed } : l));
  const totals = totalsOf(lines, d.totals);
  return { ...d, lines, totals, line_count: lines.filter((l) => !l.removed).length, refund_expected: totals.dispute_value };
}
