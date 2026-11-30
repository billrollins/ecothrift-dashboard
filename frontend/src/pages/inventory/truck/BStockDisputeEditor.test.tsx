import { useQuery, QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { SnackbarProvider } from 'notistack';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { BStockDisputeDetailDTO, BStockDisputeLineDTO } from '../../../api/bstockDisputes.api';
import { BStockDisputeEditor } from './BStockDisputeEditor';
import { detailKey, totalsOf, withRow } from './bstockDisputeDisplay';
import { buildRows, cellText, markRemoved, nextSort, viewRows, type TableView } from './disputeTable';

const setLine = vi.hoisted(() => vi.fn());
vi.mock('../../../api/bstockDisputes.api', async (orig) => ({
  ...(await orig<typeof import('../../../api/bstockDisputes.api')>()),
  setBStockDisputeLine: setLine,
}));
vi.mock('../processing/RowDisputeDialog', () => ({
  RowDisputeDialog: (p: { open: boolean; processingRowId: number | null; items?: { sku: string }[] }) =>
    (p.open ? <div data-testid="mark">{`row ${p.processingRowId} ${p.items?.map((i) => i.sku).join() ?? 'units'}`}</div> : null),
}));

function line(n: number, over: Partial<BStockDisputeLineDTO> = {}): BStockDisputeLineDTO {
  return {
    manifest_row_id: 100 + n, issue_key: 'missing', row_number: n, title: `Sofa ${n}`, condition: 'Fair', issue: 'Not received',
    units: 1, unit_retail: '1000.00', total_retail: '1000.00', disputed_pct: 100, disputed_value: '1000.00',
    pallet_id: 'BO1', lpn: `LPN${n}`, photos: 0, removed: false, ...over,
  };
}

function dispute(over: Partial<BStockDisputeDetailDTO> = {}): BStockDisputeDetailDTO {
  const lines = [
    line(1),
    line(2, { issue_key: 'broken', issue: 'Damaged', disputed_pct: 85, disputed_value: '850.00', photos: 2 }),
    line(3, { unit_retail: null, total_retail: null, disputed_value: null }),
  ];
  return {
    id: 1, status: 'draft', status_label: 'Draft', bstock_dispute_id: '', note: '', url: 'http://elsewhere/dispute/abc/', suggested_note: '',
    refund_expected: '1.00', refund_received: null, filed_at: null, closed_at: null, created_at: '2026-11-30T00:00:00Z',
    frozen: false, line_count: 3, lines,
    totals: {
      manifest_units: 20, manifest_retail: '10000.00', price_paid: '2000.00', first_pct: 5, claimed_units: 3,
      claimed_retail: '1850.00', claimed_pct: 18.5, dispute_value: '270.00', dispute_sum: '$2,000.00 x (18.5% - 5%) = $270.00',
    },
    activity: { outside_views: 0, outside_by_kind: {}, outside_visitors: 0, last_outside_at: null, recent: [] },
    order: { order_number: 'PO-1', vendor: 'Wayfair', description: '', delivered_date: null },
    photo_groups: [],
    happened: [
      { row_number: 1, words: 'Not checked in', processing_row_id: 11, left: true, items: [] },
      { row_number: 4, words: '', processing_row_id: 14, left: false, items: [{ id: 90, sku: 'ITM90' }] },
    ],
    manifest: {
      columns: [
        { label: 'Disputed', kind: 'yn', width: 84 }, { label: 'Disputed %', kind: 'pct', width: 96 },
        { label: 'Disputed value', kind: 'money', width: 120 }, { label: 'Dispute type', kind: 'text', width: 140, filter: true },
        { label: 'Line', kind: 'num', width: 56 }, { label: 'Item Description', kind: 'text', width: 340 },
        { label: 'Unit Retail', kind: 'money', width: 108 }, { label: 'Pallet ID', kind: 'text', width: 100, filter: true },
      ],
      rows: [
        ['Yes', 100, 1000, 'Not received', 1, 'Leather Sofa', 1000, 'BO2'],
        ['Yes', 85, 850, 'Damaged', 2, 'Gold Mirror', 1000, 'BO1'],
        ['Yes', 100, null, 'Not received', 3, 'Bed rails', null, 'BO2'],
        ['No', null, null, '', 4, 'Sunrise chaise', 9999, 'BO1'],
        ['No', null, null, '', 5, 'Sofa table', 80.5, 'BO10'],
      ],
    },
    ...over,
  };
}

function Host({ initial }: { initial: BStockDisputeDetailDTO }) {
  const { data } = useQuery({ queryKey: detailKey(462, 1), queryFn: async () => initial, initialData: initial, staleTime: Infinity });
  return <BStockDisputeEditor orderId={462} dispute={data} />;
}

function show(initial = dispute()) {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <SnackbarProvider>
        <Host initial={initial} />
      </SnackbarProvider>
    </QueryClientProvider>,
  );
}

const row = (n: number) => screen.getByTestId(`dispute-line-${n}`);
const order = () => screen.getAllByTestId(/^dispute-line-/).map((r) => Number(r.getAttribute('data-testid')!.slice(13)));

describe('the dispute totals', () => {
  it('follow the kept lines, by the rule of the server', () => {
    const d = dispute();
    expect(totalsOf(d.lines, d.totals)).toEqual(d.totals);
    const off = withRow(d, 1, true);
    expect(off.totals).toMatchObject({
      claimed_units: 2, claimed_retail: '850.00', claimed_pct: 8.5, dispute_value: '70.00',
      dispute_sum: '$2,000.00 x (8.5% - 5%) = $70.00',
    });
    expect([off.line_count, off.refund_expected]).toEqual([2, '70.00']);
    // Never below $0.
    expect(withRow(off, 2, true).totals).toMatchObject({ claimed_retail: '0.00', dispute_value: '0.00' });
    expect(withRow(off, 1, false).totals).toEqual(d.totals);
  });

  it('need the price and the manifest retail', () => {
    const d = dispute();
    expect(totalsOf(d.lines, { ...d.totals, price_paid: null })).toMatchObject({ dispute_value: null, dispute_sum: '' });
    expect(totalsOf(d.lines, { ...d.totals, manifest_retail: null })).toMatchObject({ claimed_pct: null, dispute_value: null });
  });
});

describe('the one table', () => {
  const d = dispute();
  const all = markRemoved(buildRows(d.manifest), withRow(d, 1, true).lines);
  const view = (over: Partial<TableView> = {}) =>
    viewRows(all, { search: '', show: '', picks: {}, sort: null, ...over }).map((r) => r.line);

  it('searches every column, all the words, in any order', () => {
    expect(view({ search: 'sofa' })).toEqual([1, 5]);
    expect(view({ search: 'bo1 mirror' })).toEqual([2]);
    expect(view({ search: '9999' })).toEqual([4]);
    expect(view({ search: 'nothing here' })).toEqual([]);
  });

  it('filters by disputed and by a column; a line taken off stays with the disputed ones', () => {
    expect(view({ show: 'Yes' })).toEqual([1, 2, 3]);
    expect(view({ show: 'No' })).toEqual([4, 5]);
    expect(view({ picks: { 7: 'BO1' } })).toEqual([2, 4]);
    expect(view({ show: 'Yes', picks: { 3: 'Not received', 7: 'BO2' } })).toEqual([1, 3]);
  });

  it('sorts by any column, blanks last, and back to the manifest order', () => {
    const col = (i: number) => d.manifest.columns[i];
    const first = nextSort(null, 6, col(6));
    expect(first).toEqual({ i: 6, dir: -1 });
    expect(view({ sort: first })).toEqual([4, 1, 2, 5, 3]);
    const second = nextSort(first, 6, col(6));
    expect(view({ sort: second })).toEqual([5, 1, 2, 4, 3]);
    expect(nextSort(second, 6, col(6))).toBeNull();
    expect(view({ sort: nextSort(null, 5, col(5)) })).toEqual([3, 2, 1, 5, 4]);
    expect(view({ sort: { i: 7, dir: 1 } })).toEqual([2, 4, 1, 3, 5]);      // BO1, BO2, BO10
  });

  it('is quick on a big manifest', () => {
    const big = Array.from({ length: 5000 }, (_, n) => ['No', null, null, '', n, `Item ${n}`, n / 7, `P${n % 40}`]);
    const rows = buildRows({ ...d.manifest, rows: big });
    const started = performance.now();
    viewRows(rows, { search: 'item 49', show: '', picks: {}, sort: { i: 6, dir: -1 } });
    expect(performance.now() - started).toBeLessThan(250);
  });

  it('writes the cells', () => {
    expect([cellText('money', 1234.5), cellText('pct', 62.5), cellText('pct', 100), cellText('text', null)])
      .toEqual(['$1,234.50', '62.5%', '100%', '']);
  });
});

describe('the dispute editor', () => {
  beforeEach(() => {
    setLine.mockReset();
  });

  it('shows every manifest line; only the disputed ones have a button', () => {
    show();
    expect(order()).toEqual([1, 2, 3, 4, 5]);
    expect(within(row(4)).queryByRole('button', { name: 'Remove from dispute' })).toBeNull();
    expect(screen.getByTestId('dispute-count')).toHaveTextContent('5 lines, $1,850.00 disputed');
  });

  it('removes a line at once, in its place, and puts it back', async () => {
    let answer: (v: unknown) => void = () => undefined;
    setLine.mockImplementation(() => new Promise((resolve) => { answer = resolve; }));
    show();
    fireEvent.click(screen.getByRole('button', { name: 'Disputed' }));
    expect(order()).toEqual([1, 2, 3]);
    fireEvent.click(within(row(1)).getByRole('button', { name: 'Remove from dispute' }));
    // Before the server answers: the line is grey, in the same place, and the top has moved.
    await waitFor(() => expect(row(1)).toHaveAttribute('data-removed', 'yes'));
    expect(order()).toEqual([1, 2, 3]);
    expect(within(row(1)).getByText('No')).toBeInTheDocument();
    expect(screen.getByTestId('dispute-units')).toHaveTextContent('2');
    expect(screen.getByTestId('dispute-value')).toHaveTextContent('$70.00');
    expect(setLine).toHaveBeenCalledWith(462, 1, { manifest_row_id: 101, issue: 'all', removed: true });
    await act(async () => answer({ data: withRow(dispute(), 1, true) }));
    fireEvent.click(within(row(1)).getByRole('button', { name: 'Put back' }));
    await waitFor(() => expect(row(1)).toHaveAttribute('data-removed', 'no'));
    expect(screen.getByTestId('dispute-value')).toHaveTextContent('$270.00');
    await act(async () => answer({ data: dispute() }));
  });

  it('keeps quick clicks: an early answer does not flip a later click back', async () => {
    const answers: ((v: unknown) => void)[] = [];
    setLine.mockImplementation(() => new Promise((resolve) => { answers.push(resolve); }));
    show();
    fireEvent.click(within(row(1)).getByRole('button', { name: 'Remove from dispute' }));
    await waitFor(() => expect(row(1)).toHaveAttribute('data-removed', 'yes'));
    fireEvent.click(within(row(2)).getByRole('button', { name: 'Remove from dispute' }));
    await waitFor(() => expect(row(2)).toHaveAttribute('data-removed', 'yes'));
    await act(async () => answers[0]({ data: withRow(dispute(), 1, true) }));
    expect(row(2)).toHaveAttribute('data-removed', 'yes');
    await waitFor(() => expect(answers).toHaveLength(2));
    await act(async () => answers[1]({ data: withRow(withRow(dispute(), 1, true), 2, true) }));
    expect([row(1), row(2)].map((r) => r.getAttribute('data-removed'))).toEqual(['yes', 'yes']);
  });

  it('puts the line back when the server says no', async () => {
    setLine.mockRejectedValue({ response: { data: { detail: 'This dispute is filed, so its lines are frozen.' } } });
    show();
    fireEvent.click(within(row(1)).getByRole('button', { name: 'Remove from dispute' }));
    expect(await screen.findByText('This dispute is filed, so its lines are frozen.')).toBeInTheDocument();
    expect(row(1)).toHaveAttribute('data-removed', 'no');
    expect(screen.getByTestId('dispute-value')).toHaveTextContent('$270.00');
  });

  it('says what really happened on each line, and opens the one dispute window to mark it', () => {
    show();
    fireEvent.click(within(row(1)).getByRole('button', { name: 'Not checked in' }));
    expect(screen.getByTestId('mark')).toHaveTextContent('row 11 units');
    fireEvent.click(within(row(4)).getByRole('button', { name: 'Mark' }));
    expect(screen.getByTestId('mark')).toHaveTextContent('row 14 ITM90');
  });

  it('a filed dispute has no line buttons', () => {
    show(dispute({ status: 'filed', frozen: true }));
    expect(screen.queryByRole('button', { name: 'Remove from dispute' })).toBeNull();
    expect(row(2)).toHaveTextContent('85%');
  });

  it('B-Stock view shows their very page on this site, and the X leaves it', async () => {
    show();
    fireEvent.click(screen.getByRole('button', { name: 'B-Stock view' }));
    expect(screen.getByTitle('B-Stock view')).toHaveAttribute('src', '/dispute/abc/?from=dash');
    fireEvent.click(screen.getByRole('button', { name: 'Close B-Stock view' }));
    await waitFor(() => expect(screen.queryByTitle('B-Stock view')).toBeNull());
  });
});
