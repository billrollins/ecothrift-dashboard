import { ThemeProvider, createTheme } from '@mui/material/styles';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import QuickRepricePage, { signedOff } from './QuickRepricePage';

const api = vi.hoisted(() => ({
  getItems: vi.fn(),
  quickReprice: vi.fn(),
  duplicateItemForResale: vi.fn(),
  markSoldItemOnShelf: vi.fn(),
}));
vi.mock('../../api/inventory.api', () => api);
const print = vi.hoisted(() => ({ printPriceTags: vi.fn() }));
vi.mock('../../printing/printTags', () => print);
vi.mock('../../contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_superuser: false, role: 'Employee' } }),
}));

const ITEM = { id: 7, sku: 'ITM0000007', title: 'Brass lamp', product_title: 'Brass lamp', status: 'on_shelf', price: '45.00' };

function renderPage() {
  return render(
    <ThemeProvider theme={createTheme()}>
      <SnackbarProvider>
        <MemoryRouter>
          <QuickRepricePage embedded />
        </MemoryRouter>
      </SnackbarProvider>
    </ThemeProvider>,
  );
}

async function scan(user: ReturnType<typeof userEvent.setup>, sku = 'ITM0000007') {
  await user.type(screen.getByRole('textbox', { name: 'Scan to reprice' }), `${sku}{Enter}`);
}

describe('QuickRepricePage: % off retail (#328)', () => {
  beforeEach(() => {
    localStorage.clear();
    Object.values(api).forEach((fn) => fn.mockReset());
    print.printPriceTags.mockReset().mockResolvedValue({ printed: 1 });
    api.getItems.mockResolvedValue({ data: { results: [ITEM] } });
  });

  it('offers a third choice with its own percents and sends retail_percent', async () => {
    const user = userEvent.setup();
    api.quickReprice.mockResolvedValue({
      data: {
        sku: ITEM.sku, title: ITEM.title, status: 'on_shelf', old_price: '45.00', new_price: '30.00',
        discount_amount: '15.00', discount_type: 'retail_percent', discount_value: '40', retail: '50.00',
        thriftbucks_before: '12.00', thriftbucks: '0.00',
      },
    });
    renderPage();
    expect(screen.getAllByRole('button', { name: /off/ }).map((b) => b.textContent)).toEqual(['% off', '$ off', '% off retail']);
    await user.click(screen.getByRole('button', { name: '% off retail' }));
    expect(screen.getByRole('button', { name: '% off retail' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByLabelText('Percent')).toHaveValue(40);
    expect(screen.getByText('30%')).toBeInTheDocument();
    expect(screen.getByText(/sets the Price to 40% off Retail.*starts its ThriftBucks over/)).toBeInTheDocument();

    await scan(user);
    await waitFor(() => expect(api.quickReprice).toHaveBeenCalledWith(7, {
      discount_type: 'retail_percent', discount_value: 40, min_price: 0.5,
    }));
    const card = within((await screen.findByText('Repriced and label printed')).closest('.MuiCard-root') as HTMLElement);
    for (const [label, value] of [['Old Price', '$45.00'], ['Retail', '$50.00'], ['Off retail', '40%'],
      ['New Price', '$30.00'], ['ThriftBucks', '0.00']]) {
      expect(card.getByText(label).nextElementSibling).toHaveTextContent(value);
    }
    expect(card.queryByText('Discount')).not.toBeInTheDocument();
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledWith([
      expect.objectContaining({ qr_data: ITEM.sku, text: '$30.00', include_text: true }),
    ]));
  });

  it('shows the server line when the item has no Retail', async () => {
    const user = userEvent.setup();
    api.quickReprice.mockRejectedValue({ response: { data: { detail: 'ITM0000007 has no Retail. Nothing changed.' } } });
    renderPage();
    await user.click(screen.getByRole('button', { name: '% off retail' }));
    await scan(user);
    expect(await screen.findByText('ITM0000007 has no Retail. Nothing changed.')).toBeInTheDocument();
    expect(print.printPriceTags).not.toHaveBeenCalled();
  });

  it('keeps % off as the default with its old percents', async () => {
    renderPage();
    expect(screen.getByRole('button', { name: '% off' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByLabelText('Percent')).toHaveValue(10);
    expect(screen.getByText(/Each scan takes 10% off/)).toBeInTheDocument();
  });

  it('signs the session total: a cut is minus, a raise is plus', () => {
    expect(signedOff(15)).toBe('−$15.00');
    expect(signedOff(-4)).toBe('+$4.00');
  });
});
