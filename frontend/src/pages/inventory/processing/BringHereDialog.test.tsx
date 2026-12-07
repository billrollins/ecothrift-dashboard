/** Bring here (Dash Update #252): a scanned item on another order comes to this one, as an Added line or onto a line. */
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { BringHereLocate } from '../../../api/moveAddedLine.api';
import { BringHereDialog } from './BringHereDialog';

const api = vi.hoisted(() => ({ getBringHere: vi.fn(), bringHere: vi.fn(), OUR_SKU: /^ITM\d+$/i }));
vi.mock('../../../api/moveAddedLine.api', () => api);
vi.mock('../../../api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));

type Found = Extract<BringHereLocate, { found: true }>;

const LIKELY = { processing_row_id: 900, row_number: 12, row_kind: 'manifest' as const, title: 'Downy Softener 2pk', quantity: 4, checked_in: 1 };
const SEARCHED = { processing_row_id: 901, row_number: 40, row_kind: 'manifest' as const, title: 'Fabric softener', quantity: 2, checked_in: 0 };

const located = (extra: Partial<Found> = {}): Found => ({
  found: true,
  sku: 'ITM0012345',
  item: { id: 5, title: 'Downy Softener', price: '4.99', status: 'on_shelf' },
  order: { id: 7, order_number: 'MISFIT-2026' },
  same_order: false,
  line: { processing_row_id: 77, row_number: 3, row_kind: 'added', title: 'Downy', quantity: 2, checked_in: 2 },
  bring_blocked: '',
  lines: [LIKELY],
  ...extra,
});

const brought = {
  processing_row_id: 900, joined: true, moved_processing_row_ids: [77],
  from_order: { id: 7, order_number: 'MISFIT-2026' }, to_order: { id: 461, order_number: 'WLMRT-ORC-KLRT' },
  row_number: 12, check_ins: 1, items: 2,
  workspace_patch: { progress: { total_units: 0, dispositioned_units: 0, pending_units: 0 }, rows: [], manifest_qty_dispositioned_total: 0 },
};

function show(found: Found, onBrought = vi.fn()) {
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
        <SnackbarProvider>
          <BringHereDialog orderId={461} orderNumber="WLMRT-ORC-KLRT" located={found} onClose={() => {}} onBrought={onBrought} />
        </SnackbarProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  );
  return onBrought;
}

beforeEach(() => {
  api.getBringHere.mockReset();
  api.bringHere.mockReset();
  api.bringHere.mockResolvedValue(brought);
  api.getBringHere.mockResolvedValue(located({ lines: [SEARCHED] }));
});

describe('Bring here window', () => {
  it('says where the item is and lists Add line first, then the likely lines', () => {
    show(located());
    expect(screen.getByText(/ITM0012345 · Downy Softener · Price \$4\.99/)).toBeInTheDocument();
    expect(screen.getByText(/On MISFIT-2026, line 3 \(Added\)/)).toBeInTheDocument();
    const radios = screen.getAllByRole('radio');
    expect(radios).toHaveLength(2);
    expect(radios[0]).toBeChecked();
    expect(screen.getByLabelText(/Add line/)).toBeChecked();
    expect(screen.getByLabelText(/Line 12 · Downy Softener 2pk · 1 of 4 in/)).not.toBeChecked();
  });

  it('Bring here with Add line sends no line', async () => {
    const onBrought = show(located());
    await userEvent.click(screen.getByRole('button', { name: 'Bring here' }));
    await waitFor(() => expect(api.bringHere).toHaveBeenCalledWith(461, 'ITM0012345', null));
    expect(onBrought).toHaveBeenCalledWith(brought);
  });

  it('a picked manifest line is sent', async () => {
    show(located());
    await userEvent.click(screen.getByLabelText(/Line 12/));
    await userEvent.click(screen.getByRole('button', { name: 'Bring here' }));
    await waitFor(() => expect(api.bringHere).toHaveBeenCalledWith(461, 'ITM0012345', 900));
  });

  it('the search finds other manifest lines of this order', async () => {
    show(located());
    await userEvent.type(screen.getByLabelText('Find a manifest line on WLMRT-ORC-KLRT'), 'softener');
    expect(await screen.findByLabelText(/Line 40 · Fabric softener/)).toBeInTheDocument();
    expect(api.getBringHere).toHaveBeenLastCalledWith(461, 'ITM0012345', 'softener', expect.anything());
  });

  it('a line that cannot come says why, with no Bring here button', () => {
    show(located({ bring_blocked: 'It is on manifest line 3 of MISFIT-2026. Only Added lines can be brought over.', lines: [] }));
    expect(screen.getByText(/Only Added lines can be brought over/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Bring here' })).toBeNull();
    expect(screen.getByRole('link', { name: 'Open it there' })).toHaveAttribute('href', '/inventory/processing/7?row=77');
  });
});

describe('our SKU', () => {
  it('is ITM + digits only (a UPC or words go to the order search)', async () => {
    const { OUR_SKU } = await vi.importActual<typeof import('../../../api/moveAddedLine.api')>('../../../api/moveAddedLine.api');
    expect(OUR_SKU.test('ITM0012345')).toBe(true);
    expect(OUR_SKU.test('itm12')).toBe(true);
    expect(OUR_SKU.test('012345678905')).toBe(false);
    expect(OUR_SKU.test('ITM-12')).toBe(false);
  });
});
