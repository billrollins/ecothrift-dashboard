import { ThemeProvider, createTheme } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { PAGE_HEAD_SLOT_ID } from '../../components/layout/PageHead';
import type { IntakeBids, IntakeLots, IntakeOrderRow, IntakeOrders, IntakeUploadRow } from '../../types/buying.types';
import GrokIntakePage from './GrokIntakePage';

function row(over: Partial<IntakeOrderRow>): IntakeOrderRow {
  return {
    order_number: 'C5TC0-OE0-KPFE', seller: 'Costco', vendor_code: 'CST', title: '3 Pallets of Small Kitchen Appliances',
    units: 151, pallets: 3, retail: '9827.00', bid: '1000.00', fee: '30.00', shipping: '523.44', total: '1553.44',
    ordered_date: '2026-12-08', paid: true, payment_date: '2026-12-09', payment_due: null, shipment_status: 'In transit',
    carrier: 'XPO', shipped_date: null, delivery_date: '2026-12-18', cancelled: false, manifest: 'held', manifest_rows: 148,
    seen_at: '2026-12-14T15:00:00-06:00', po_id: null, po_status: '', changes: [], differs: [],
    ...over,
  };
}

const state: { orders: IntakeOrders; uploads: IntakeUploadRow[] } = {
  orders: {
    counts: { on_bstock: 74, in_dash: 69, not_in_dash: 5, cancelled: 1, dash_only: 0, last_file_at: '2026-12-14T15:00:00-06:00' },
    new: [row({})],
    older: [row({ order_number: 'TRGET-OLD-0001', seller: 'Target', ordered_date: '2026-06-01', manifest: 'wanted', manifest_rows: null })],
    updates: [row({
      order_number: 'C5TC0-OEN-0QGE', po_id: 465, po_status: 'ordered', manifest: 'on_po',
      changes: [
        { field: 'shipped_date', label: 'Shipped', from: '', to: '2026-12-12' },
        { field: 'status', label: 'Status', from: 'ordered', to: 'shipped' },
      ],
      differs: [{ label: 'Shipping', bstock: '523.44', dash: '500.00' }],
    })],
    dash_only: [],
    can_write: true,
  },
  uploads: [
    {
      id: 2, kind: 'orders', received_at: '2026-12-14T15:00:00-06:00', sent_by: 'Grok Bot', via: 'token', subject: '',
      filename: 'orders.json', size: 48211, status: 'partly', counts: { records: 74, new: 5, changed: 0, same: 67, rejected: 2 },
      errors: [
        { record: 'C5TC0-AAA-0001', reason: 'bid: a dollar amount expected.' },
        { record: '#9', reason: 'An order must be an object.' },
      ],
    },
    {
      id: 1, kind: 'order_manifest', received_at: '2026-12-14T14:58:00-06:00', sent_by: 'Grok Bot', via: 'token',
      subject: 'C5TC0-OE0-KPFE', filename: 'OWA-7219704.csv', size: 20480, status: 'loaded', counts: { records: 1, lines: 148 }, errors: [],
    },
  ],
};

const lots: IntakeLots = {
  counts: { live: 2, with_manifest: 1, shipping_shown: 1, ending_24h: 2, last_file_at: '2026-12-14T15:05:00-06:00' },
  lots: [
    {
      auction_id: 9001, listing_id: 'aaa111', seller: 'Costco', title: '2 Pallets of Hair Care & More', units: 289, pallets: 2,
      retail: '15174.62', current_bid: '1303.00', buy_now_price: null, shown_shipping: '35.00', ends_at: '2026-12-14T21:19:50+00:00',
      ends_approx: true, manifest: true,
    },
    {
      auction_id: 9002, listing_id: 'bbb222', seller: 'Costco', title: '1 Pallet of Small Kitchen Appliances', units: null,
      pallets: null, retail: '4210.40', current_bid: '310.00', buy_now_price: '900.00', shown_shipping: null,
      ends_at: '2026-12-14T21:22:00+00:00', ends_approx: false, manifest: false,
    },
  ],
};

const bids: IntakeBids = {
  counts: { bids: 184, won: 74, lost: 110, win_rate: 40, last_file_at: '2026-12-14T15:06:00-06:00' },
  bids: [
    {
      id: 2, listing_id: 'ccc333', seller: 'Target', title: 'Truckload (24 Pallets) of Home Goods', max_bid: '27000.00',
      winning_bid: '25600.00', result: 'won', close_date: '2025-08-02', auction_id: 8123, dash_max: '26000.00', po_id: 412,
      po_number: 'TRGET-AAA-0001',
    },
    {
      id: 1, listing_id: '', seller: 'Target', title: 'Truckload (22 Pallets) of Outdoor Living', max_bid: '3150.00',
      winning_bid: null, result: 'lost', close_date: '2025-08-01', auction_id: null, dash_max: null, po_id: null, po_number: '',
    },
  ],
};

const learnLayout = vi.fn(async (id: number) => ({ upload_id: id, status: 'loaded', counts: { records: 1, lines: 98 }, errors: [] }));
const createPo = vi.fn(async (n: string) => ({ order_number: n, po_id: 470, skipped: false, manifest_note: '' }));
const applyOrder = vi.fn(async (n: string) => ({ order_number: n, po_id: 465, applied: [], manifest_note: '' }));

vi.mock('../../api/buying.api', () => ({
  fetchIntakeOrders: async () => state.orders,
  fetchIntakeUploads: async () => state.uploads,
  fetchIntakeLots: async () => lots,
  learnIntakeLayout: (id: number) => learnLayout(id),
  fetchIntakeBids: async () => bids,
  createIntakeOrderPo: (n: string) => createPo(n),
  applyIntakeOrder: (n: string) => applyOrder(n),
}));

function show() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <ThemeProvider theme={createTheme()}>
      <QueryClientProvider client={client}>
        <MemoryRouter>
          <div id={PAGE_HEAD_SLOT_ID} />
          <GrokIntakePage />
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('Grok Bot page', () => {
  beforeEach(() => {
    createPo.mockClear();
    applyOrder.mockClear();
    learnLayout.mockClear();
    state.orders.can_write = true;
  });

  it('shows B-Stock against Dash and makes a PO only on the click', async () => {
    show();
    expect(await screen.findByText('C5TC0-OE0-KPFE')).toBeInTheDocument();
    expect(screen.getByText('74')).toBeInTheDocument();
    expect(screen.getByText('69')).toBeInTheDocument();
    expect(screen.getByText('Not in Dash').parentElement).toHaveTextContent('5');
    expect(screen.getByText('Held')).toBeInTheDocument();
    expect(screen.getByText('148 lines')).toBeInTheDocument();
    expect(screen.getByText('Paid 12/9/26')).toBeInTheDocument();
    expect(screen.getByText('In transit · XPO · arrives 12/18/26')).toBeInTheDocument();
    expect(createPo).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Create PO' }));
    await waitFor(() => expect(createPo).toHaveBeenCalledWith('C5TC0-OE0-KPFE'));
    const made = await screen.findByText('PO made');
    expect(made.closest('a')).toHaveAttribute('href', '/inventory/orders/470');
  });

  it('lists the changes for a PO and the money that differs, and updates on the click', async () => {
    show();
    fireEvent.click(await screen.findByRole('button', { name: 'Updates 1' }));
    expect(await screen.findByText('Shipped: 12/12/26')).toBeInTheDocument();
    expect(screen.getByText('Status: shipped')).toBeInTheDocument();
    expect(screen.getByText('Shipping: B-Stock $523.44, Dash $500')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Update PO' }));
    await waitFor(() => expect(applyOrder).toHaveBeenCalledWith('C5TC0-OEN-0QGE'));
    expect(await screen.findByText('PO updated')).toBeInTheDocument();
  });

  it('shows staff everything but the two buttons', async () => {
    state.orders.can_write = false;
    show();
    expect(await screen.findByText('C5TC0-OE0-KPFE')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Create PO' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Older 1' }));
    expect(await screen.findByText('TRGET-OLD-0001')).toBeInTheDocument();
    expect(screen.getByText('Not sent')).toBeInTheDocument();
  });

  it('lists every file with who, when, what loaded, what failed and why', async () => {
    show();
    fireEvent.click(await screen.findByRole('button', { name: 'Files 2' }));
    expect(await screen.findByText('orders.json')).toBeInTheDocument();
    expect(screen.getAllByText('Grok Bot')).toHaveLength(2);
    expect(screen.getByText('Partly loaded')).toBeInTheDocument();
    expect(screen.getByText('5 new · 67 same')).toBeInTheDocument();
    expect(screen.getByText('C5TC0-AAA-0001: bid: a dollar amount expected.')).toBeInTheDocument();
    expect(screen.getByText('148 lines')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'All 2 reasons' }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText('An order must be an object.')).toBeInTheDocument();
  });

  it('holds a manifest with a layout Dash does not know until the owner clicks', async () => {
    const held: IntakeUploadRow = {
      id: 3, kind: 'lot_manifest', received_at: '2026-12-14T15:10:00-06:00', sent_by: 'Grok Bot', via: 'token',
      subject: 'aaa111', filename: 'lot.csv', size: 9000, status: 'held', counts: { records: 1, lines: 98, columns: 12 },
      errors: [{ record: 'aaa111', reason: 'Dash does not know this manifest layout yet. It holds the file; do not send it again.' }],
    };
    state.uploads = [held, ...state.uploads];
    try {
      state.orders.can_write = false;
      const staff = show();
      fireEvent.click(await screen.findByRole('button', { name: 'Files 3' }));
      expect(await screen.findByText('Layout not known')).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: 'Learn layout' })).toBeNull();
      staff.unmount();
      state.orders.can_write = true;
      show();
      fireEvent.click(await screen.findByRole('button', { name: 'Files 3' }));
      expect(learnLayout).not.toHaveBeenCalled();
      fireEvent.click(await screen.findByRole('button', { name: 'Learn layout' }));
      await waitFor(() => expect(learnLayout).toHaveBeenCalledWith(3));
      const row = screen.getByText('aaa111').closest('tr') as HTMLElement;
      expect(await within(row).findByText('98 lines')).toBeInTheDocument();
      expect(within(row).getByText('Loaded')).toBeInTheDocument();
      expect(within(row).queryByText('Layout not known')).toBeNull();
    } finally {
      state.uploads = state.uploads.filter((u) => u.id !== 3);
    }
  });

  it('shows the live lots Grok read, with what each still lacks', async () => {
    show();
    fireEvent.click(await screen.findByRole('button', { name: 'Lots 2' }));
    const lot = await screen.findByText('2 Pallets of Hair Care & More');
    expect(lot.closest('a')).toHaveAttribute('href', '/buying/auctions/9001');
    expect(screen.getByText('Costco · 289 units · 2 pallets')).toBeInTheDocument();
    expect(screen.getByText('$1,303')).toBeInTheDocument();
    expect(screen.getByText('$35 shipping')).toBeInTheDocument();
    expect(screen.getByText('B-Stock shows')).toBeInTheDocument();
    expect(screen.getAllByText(/^about /)).toHaveLength(1);
    expect(screen.getByText('Shipping shown').parentElement).toHaveTextContent('1');
    expect(screen.getByText('In Dash')).toBeInTheDocument();
    expect(screen.getByText('Not sent')).toBeInTheDocument();
    expect(screen.getByText('Ending in 24 h').parentElement).toHaveTextContent('2');
    expect(screen.getByText('With manifest').parentElement).toHaveTextContent('1');
    expect(screen.queryByText('On B-Stock')).toBeNull();
    expect(screen.queryByRole('button', { name: /PO/ })).toBeNull();
  });

  it("shows B-Stock's bids with the result and the PO a win became", async () => {
    show();
    fireEvent.click(await screen.findByRole('button', { name: 'Bids 184' }));
    const won = await screen.findByText('Truckload (24 Pallets) of Home Goods');
    expect(won.closest('a')).toHaveAttribute('href', '/buying/auctions/8123');
    expect(screen.getByText('TRGET-AAA-0001').closest('a')).toHaveAttribute('href', '/inventory/orders/412');
    expect(screen.getByText('$27,000')).toBeInTheDocument();
    expect(screen.getByText('$25,600')).toBeInTheDocument();
    const lostRow = screen.getByText('Truckload (22 Pallets) of Outdoor Living').closest('tr') as HTMLElement;
    expect(within(lostRow).getByText('Lost')).toBeInTheDocument();
    expect(within(lostRow).queryByRole('link')).toBeNull();
    expect(screen.getByText('Win rate').parentElement).toHaveTextContent('40%');
    expect(screen.getByText('8/2/25')).toBeInTheDocument();
  });
});
