import { ThemeProvider, createTheme } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { PAGE_HEAD_SLOT_ID } from '../../components/layout/PageHead';
import type { IntakeOrderRow, IntakeOrders, IntakeUploadRow } from '../../types/buying.types';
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

const createPo = vi.fn(async (n: string) => ({ order_number: n, po_id: 470, skipped: false, manifest_note: '' }));
const applyOrder = vi.fn(async (n: string) => ({ order_number: n, po_id: 465, applied: [], manifest_note: '' }));

vi.mock('../../api/buying.api', () => ({
  fetchIntakeOrders: async () => state.orders,
  fetchIntakeUploads: async () => state.uploads,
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
});
