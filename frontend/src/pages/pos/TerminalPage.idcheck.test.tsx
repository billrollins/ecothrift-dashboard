import { ThemeProvider, createTheme } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Cart, IdCheck } from '../../types/pos.types';

/**
 * 18+ items at the register (owner 2026-12-18, Dash Update #327): the line is flagged, "Check ID" comes up when the
 * item is rung, one tap says the ID was checked, and payment waits for it. The terminal is real; its server calls are not.
 */
const m = vi.hoisted(() => ({
  idChecked: vi.fn(),
  cart: null as unknown,
}));

vi.mock('../../hooks/usePOS', async (importOriginal) => {
  const mutation = () => ({ mutateAsync: vi.fn(), isPending: false });
  return {
    ...(await importOriginal<typeof import('../../hooks/usePOS')>()),
    useRegisters: () => ({ data: { results: [{ id: 1, code: 'R1', name: 'Register 1' }] }, isLoading: false }),
    useDrawers: () => ({
      data: {
        results: [{
          id: 7, register: 1, register_code: 'R1', register_name: 'Register 1', status: 'open', current_cashier: 1,
          register_is_training: false,
        }],
      },
      isLoading: false,
    }),
    useCreateCart: mutation, useAddItemToCart: mutation, useAddManualLineToCart: mutation, useAddAssemblyToCart: mutation,
    useAddDiscountToCart: mutation, useAddDeliveryToCart: mutation, useAddResaleCopyToCart: mutation, useSetCartLineSale: mutation,
    useSyncCartSale: mutation, useSetLaborDayOverride: mutation, useUpdateCartLine: mutation, useRemoveCartLine: mutation,
    useVoidCart: mutation, useOpenDrawer: mutation, useOpenTrainingDrawer: mutation, useDrawerTakeover: mutation,
    useCompleteCart: mutation,
    useSaleMode: () => ({ data: undefined }),
    useDeliveryAvailabilities: () => ({ data: [], isFetching: false }),
  };
});

vi.mock('../../hooks/useDeviceConfig', () => ({
  useDeviceConfig: () => ({
    config: { deviceType: 'register', registerId: 1, registerName: 'Register 1', registerCode: 'R1', configuredAt: '2026-10-01T12:00:00Z' },
    isRegister: true,
    registerId: 1,
  }),
}));
vi.mock('../../hooks/useLocalPrintStatus', () => ({ useLocalPrintStatus: () => ({ online: false }) }));
vi.mock('../../hooks/useEmployees', () => ({ useLookupCustomer: () => ({ mutateAsync: vi.fn() }) }));
vi.mock('../../contexts/AuthContext', () => ({ useAuth: () => ({ user: { id: 1, is_superuser: false }, hasRole: () => false }) }));
vi.mock('../../components/routines/WorkCyclePill', () => ({ WorkCyclePill: () => null }));
vi.mock('./WorkCyclePromptDialog', () => ({ WorkCyclePromptDialog: () => null }));
vi.mock('../../services/localPrintService', () => ({
  localPrintService: { printReceipt: vi.fn(async () => ({ drawer_opened: true })), getHealth: vi.fn() },
}));
vi.mock('../../api/pos.api', () => ({
  updateCart: vi.fn(),
  getCarts: vi.fn(async () => ({ data: { results: [m.cart] } })),
  getCartCardPreview: vi.fn(),
  getStaffPurchaseSettings: vi.fn(async () => ({ data: { payroll_deduction: false } })),
  suggestDeliveryAddresses: vi.fn(),
  confirmIdChecked: m.idChecked,
}));
vi.mock('../../api/thriftplusRegister.api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/thriftplusRegister.api')>()),
  getThriftRegisterStatus: async () => ({ live: false }),
}));

import TerminalPage from './TerminalPage';
import { ObjectModalProvider } from '../../components/objects/ObjectModal';

function cartWith(idCheck: IdCheck | null): Cart {
  return {
    id: 3, drawer: 7, cashier: 1, cashier_name: 'Pat', customer: null, status: 'open', subtotal: '25.00', tax_rate: '0.0700',
    tax_amount: '1.75', total: '26.75', payment_method: 'cash', cash_tendered: null, change_given: null, card_amount: null,
    completed_at: null, created_at: '2026-12-18T15:00:00Z', thrift_credit: '0.00', thrift_plus: null, id_check: idCheck,
    lines: [
      { id: 11, cart: 3, item: 5, description: 'Throwing knives', quantity: 1, unit_price: '20.00', line_total: '20.00', line_kind: 'item', created_at: '2026-12-18T15:00:00Z' },
      { id: 12, cart: 3, item: 6, description: 'Stoneware mug', quantity: 1, unit_price: '5.00', line_total: '5.00', line_kind: 'item', created_at: '2026-12-18T15:00:01Z' },
    ],
  } as unknown as Cart;
}

const NEEDED: IdCheck = { line_ids: [11], needed: true, checked_at: null, checked_by: '' };
const DONE: IdCheck = { line_ids: [11], needed: false, checked_at: '2026-12-18T15:01:00Z', checked_by: 'Jess' };

function renderTerminal() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <ThemeProvider theme={createTheme()}>
        <SnackbarProvider>
          <MemoryRouter initialEntries={['/pos/terminal']}>
            <ObjectModalProvider>
              <TerminalPage />
            </ObjectModalProvider>
          </MemoryRouter>
        </SnackbarProvider>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  window.matchMedia = ((query: string) => ({
    matches: false, media: query, onchange: null, addEventListener: () => undefined, removeEventListener: () => undefined,
    addListener: () => undefined, removeListener: () => undefined, dispatchEvent: () => false,
  })) as unknown as typeof window.matchMedia;
  m.idChecked.mockReset();
  m.idChecked.mockResolvedValue({ data: cartWith(DONE) });
  m.cart = cartWith(NEEDED);
});

describe('18+ items at the register (#327)', () => {
  it('flags the line, asks for ID by itself, and one tap records it', async () => {
    const user = userEvent.setup();
    renderTerminal();
    expect(await screen.findByTestId('age18-line-11')).toHaveTextContent('18+ · Check ID');
    expect(screen.queryByTestId('age18-line-12')).not.toBeInTheDocument();
    const dialog = await screen.findByTestId('id-check-dialog');
    expect(dialog).toHaveTextContent('Check ID');
    expect(within(dialog).getByText('Throwing knives')).toBeInTheDocument();
    expect(within(dialog).queryByText('Stoneware mug')).not.toBeInTheDocument();

    await user.click(within(dialog).getByTestId('id-checked'));
    expect(m.idChecked).toHaveBeenCalledWith(3);
    await waitFor(() => expect(screen.queryByTestId('id-check-dialog')).not.toBeInTheDocument());
    expect(screen.getByTestId('age18-line-11')).toHaveTextContent('18+ · ID checked · Jess');
  });

  it('payment waits: Not now closes it, and Cash brings it back instead of the cash window', async () => {
    const user = userEvent.setup();
    renderTerminal();
    await user.click(await screen.findByTestId('id-check-later'));
    await waitFor(() => expect(screen.queryByTestId('id-check-dialog')).not.toBeInTheDocument());
    // #329: the scan box has the focus again for the next item.
    await waitFor(() => expect(screen.getByPlaceholderText('Scan or type SKU')).toHaveFocus());
    await user.click(screen.getByTestId('pay-cash'));
    expect(await screen.findByTestId('id-check-dialog')).toBeInTheDocument();
    expect(screen.queryByTestId('cash-hundreds')).not.toBeInTheDocument();
    expect(m.idChecked).not.toHaveBeenCalled();
  });

  it("a scanner's Enter never counts as the tap", async () => {
    renderTerminal();
    const button = await screen.findByTestId('id-checked');
    fireEvent.click(button, { detail: 0 }); // a key press on the focused button arrives as a click with no pointer
    expect(m.idChecked).not.toHaveBeenCalled();
  });

  it('a sale with no 18+ item shows nothing', async () => {
    m.cart = cartWith({ line_ids: [], needed: false, checked_at: null, checked_by: '' });
    renderTerminal();
    expect(await screen.findByTestId('pay-cash')).toBeInTheDocument();
    expect(screen.queryByTestId('id-check-dialog')).not.toBeInTheDocument();
    expect(screen.queryByTestId('age18-line-11')).not.toBeInTheDocument();
  });
});
