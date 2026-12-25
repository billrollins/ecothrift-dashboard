import { ThemeProvider, createTheme } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Chosen } from '../../api/retail.api';
import { PAGE_HEAD_SLOT_ID } from '../../components/layout/PageHead';
import { signedOff } from './quickReprice';
import QuickRepricePage from './QuickRepricePage';
import { startOver } from './quickRepriceWork';

const api = vi.hoisted(() => ({
  getItems: vi.fn(),
  quickReprice: vi.fn(),
  duplicateItemForResale: vi.fn(),
  markSoldItemOnShelf: vi.fn(),
}));
vi.mock('../../api/inventory.api', () => api);
const retail = vi.hoisted(() => ({ chooseForItem: vi.fn(), switchChoice: vi.fn(), undoAttention: vi.fn() }));
vi.mock('../../api/retail.api', () => retail);
const print = vi.hoisted(() => ({ printPriceTags: vi.fn() }));
vi.mock('../../printing/printTags', () => print);
const pink = vi.hoisted(() => ({ printBinTag: vi.fn(), LOAD_PINK: 'Load 2.25 x 1.25 Pink' }));
vi.mock('../../printing/binTag', () => pink);
const printers = vi.hoisted(() => ({ cards: null as unknown }));
vi.mock('../../components/printing/useWorkspace', () => ({ usePrinterCards: () => printers.cards }));
vi.mock('../../components/printing/PrintingDialog', () => ({ PrintingDialog: () => null }));
vi.mock('../../components/objects/ItemPeek', () => ({ ItemSkuLink: ({ sku }: { sku: string }) => <span>{sku}</span> }));
const auth = vi.hoisted(() => ({ user: { is_superuser: false, role: 'Employee' } }));
vi.mock('../../contexts/AuthContext', () => ({ useAuth: () => auth }));

const ITEM = { id: 7, sku: 'ITM0000007', title: 'Brass lamp', product_title: 'Brass lamp', status: 'on_shelf', price: '45.00' };

function Where() {
  const { pathname, search } = useLocation();
  return <div data-testid="where">{pathname}{search}</div>;
}

function renderPage(path = '/retail/quick-reprice') {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <ThemeProvider theme={createTheme()}>
        <SnackbarProvider>
          <MemoryRouter initialEntries={[path]}>
            <div id={PAGE_HEAD_SLOT_ID} />
            <QuickRepricePage />
            <Where />
          </MemoryRouter>
        </SnackbarProvider>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

const scanBox = () => screen.getByRole('textbox', { name: 'Scan to reprice' });

async function scan(user: ReturnType<typeof userEvent.setup>, sku = 'ITM0000007') {
  await user.type(scanBox(), `${sku}{Enter}`);
}

beforeEach(() => {
  localStorage.clear();
  startOver();
  [api, retail, print].forEach((mocks) => Object.values(mocks).forEach((fn) => fn.mockReset()));
  pink.printBinTag.mockReset().mockResolvedValue(null);
  print.printPriceTags.mockResolvedValue({ printed: 1 });
  api.getItems.mockResolvedValue({ data: { results: [ITEM] } });
  printers.cards = null;
  auth.user = { is_superuser: false, role: 'Employee' };
});

describe('QuickRepricePage: % off retail (#328)', () => {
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

  it('keeps % off with its old percents', async () => {
    renderPage();
    fireEvent.click(screen.getByRole('button', { name: '% off' }));
    expect(screen.getByRole('button', { name: '% off' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByLabelText('Percent')).toHaveValue(10);
    expect(screen.getByText(/Each scan takes 10% off/)).toBeInTheDocument();
  });

  it('signs the session total: a cut is minus, a raise is plus', () => {
    expect(signedOff(15)).toBe('−$15.00');
    expect(signedOff(-4)).toBe('+$4.00');
    expect(signedOff(0)).toBe('$0.00');
  });
});

// ── AI choose and the page around it (2026-12-24) ─────────────────────────────

const LABEL = { qr_data: 'ITM0000007', text: '$9.00', product_title: 'Brass lamp', product_brand: '', product_model: '', include_text: true };
const TAG = { title: 'Brass lamp', retail: '$50', band: 'WEEKLY', sku: 'ITM0000007', qr: 'q', days: [] };
const BIN = {
  sku: 'ITM0000007', title: 'Brass lamp', price: '15.00', retail: '50.00', status: 'on_shelf', in_bins: true, week: [], tag: TAG,
  product_in_bins: 3, product_most: 10,
};
const PRICED: Chosen = {
  item_id: 7, sku: 'ITM0000007', title: 'Brass lamp', brand: '', retail: '50.00', action: 'price', repeat: false, why: '3 here, 2 sold in 90 days',
  source: 'ai', old_price: '15.00', new_price: '9.00', flagged: true, days: 61, more: 11, label: LABEL, bin: null,
  other: { action: 'bins', new_price: null }, other_blocked: '',
};
const BINNED: Chosen = {
  ...PRICED, action: 'bins', why: '24 here, 1 sold in 90 days', new_price: '15.00', label: null, bin: BIN,
  other: { action: 'price', new_price: '9.00' },
};
/** The same answer for another item. */
const forSku = (done: Chosen, sku: string): Chosen => ({
  ...done, sku, title: `Item ${sku}`, label: done.label && { ...done.label, qr_data: sku }, bin: done.bin && { ...done.bin, tag: { ...TAG, sku } },
});
const refused = (code: string, detail: string, more = {}) => ({ response: { data: { code, detail, ...more } } });

const card = () => within(screen.getByTestId('reprice-card'));
const rows = () => screen.queryAllByTestId('reprice-scan');
const press = (name: string) => fireEvent.click(card().getByRole('button', { name }));

/** What a scan gun does, in one go. */
function gun(sku = 'ITM0000007') {
  fireEvent.change(scanBox(), { target: { value: sku } });
  fireEvent.keyDown(scanBox(), { key: 'Enter' });
}
async function chosen(done: Chosen) {
  retail.chooseForItem.mockResolvedValueOnce(done);
  gun(done.sku);
  await waitFor(() => expect(card().queryByText('Choosing…')).not.toBeInTheDocument());
  await waitFor(() => expect(card().getByRole('button', { name: 'Undo' })).toBeEnabled());
}

describe('QuickRepricePage: AI choose', () => {
  afterEach(() => vi.restoreAllMocks());

  it('is the first mode, and the one on a first visit', () => {
    renderPage();
    const modes = within(screen.getByRole('group', { name: 'How to reprice' })).getAllByRole('button');
    expect(modes.map((b) => b.textContent)).toEqual(['AI choose', '% off', '$ off', '% off retail']);
    expect(modes[0]).toHaveAttribute('aria-pressed', 'true');
    expect(document.getElementById(PAGE_HEAD_SLOT_ID)).toContainElement(modes[0]);
    expect(screen.getByRole('heading', { name: 'Quick reprice' })).toBeInTheDocument();
  });

  it('a New Price prints its price tag; the box is free and has the focus again', async () => {
    renderPage();
    await chosen(PRICED);
    expect(retail.chooseForItem).toHaveBeenCalledWith({ sku: 'ITM0000007' });
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledWith([LABEL]));
    expect(pink.printBinTag).not.toHaveBeenCalled();
    expect(card().getByText('New Price').nextElementSibling).toHaveTextContent('$9.00');
    expect(card().getByText('$15.00').tagName).toBe('S');
    expect(card().getByText('3 here, 2 sold in 90 days')).toBeInTheDocument();
    expect(card().getByText(/61 days at \$15.00/)).toBeInTheDocument();
    expect(card().getByRole('link', { name: '11 more like it' })).toHaveAttribute('href', '/retail/attention?q=Brass%20lamp');
    // Not at 10% yet, so not in that list: only words.
    await chosen({ ...forSku(PRICED, 'ITM0000008'), flagged: false });
    expect(card().getByText(/11 more like it/)).toBeInTheDocument();
    expect(card().queryByRole('link', { name: '11 more like it' })).not.toBeInTheDocument();
  });

  it('after a New Price the list has it and the box is ready', async () => {
    renderPage();
    await chosen(PRICED);
    expect(rows()).toHaveLength(1);
    expect(rows()[0]).toHaveTextContent('$9.00was $15.00');
    expect(scanBox()).toHaveValue('');
    await waitFor(() => expect(scanBox()).toHaveFocus());
  });

  it('THE BINS prints its pink label', async () => {
    renderPage();
    await chosen(BINNED);
    await waitFor(() => expect(pink.printBinTag).toHaveBeenCalledWith(TAG, 'Bin-ITM0000007', { anyway: false }));
    expect(print.printPriceTags).not.toHaveBeenCalled();
    expect(card().getByText('THE BINS')).toBeInTheDocument();
    expect(card().getByText('24 here, 1 sold in 90 days')).toBeInTheDocument();
    expect(within(rows()[0]).getByText('THE BINS')).toBeInTheDocument();
  });

  it('switches to the other choice, both ways, and prints the other label', async () => {
    renderPage();
    await chosen(PRICED);
    retail.switchChoice.mockResolvedValueOnce(BINNED);
    press('THE BINS instead');
    expect(await card().findByText('THE BINS')).toBeInTheDocument();
    expect(retail.switchChoice).toHaveBeenLastCalledWith({ sku: 'ITM0000007', to: 'bins' });
    await waitFor(() => expect(pink.printBinTag).toHaveBeenCalledTimes(1));

    retail.switchChoice.mockResolvedValueOnce(PRICED);
    press('New Price $9.00 instead');
    expect(await card().findByText('New Price')).toBeInTheDocument();
    expect(retail.switchChoice).toHaveBeenLastCalledWith({ sku: 'ITM0000007', to: 'price', new_price: '9.00' });
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(2));
    expect(rows()).toHaveLength(1);
  });

  it('a switch that is refused leaves it as it was and says why', async () => {
    renderPage();
    await chosen(PRICED);
    retail.switchChoice.mockRejectedValueOnce(refused('BINS_ROOM', 'THE BINS are full for this product.'));
    press('THE BINS instead');
    expect(await card().findByText('THE BINS are full for this product.')).toBeInTheDocument();
    expect(card().getByText('New Price')).toBeInTheDocument();
    expect(rows()[0]).toHaveTextContent('THE BINS are full for this product.');
  });

  it('the other choice is off with its reason when it cannot be', async () => {
    renderPage();
    await chosen({ ...PRICED, other: null, other_blocked: '18+ items stay out' });
    expect(card().getByRole('button', { name: '18+ items stay out' })).toBeDisabled();
    expect(card().queryByRole('button', { name: 'THE BINS instead' })).not.toBeInTheDocument();
  });

  it('undoes it; Print again then prints the old Price', async () => {
    renderPage();
    await chosen(PRICED);
    retail.undoAttention.mockResolvedValueOnce({ undone: 1, skipped: 0 });
    press('Undo');
    expect(await card().findByText('Undone')).toBeInTheDocument();
    expect(retail.undoAttention).toHaveBeenCalledWith({ action: 'price', item_ids: [7], old_price: '15.00' });
    expect(card().getByText('Price $15.00 again')).toBeInTheDocument();
    card().getByRole('button', { name: 'Print again' }).focus();
    press('Print again');
    await waitFor(() => expect(print.printPriceTags).toHaveBeenLastCalledWith([{ ...LABEL, text: '$15.00' }]));
    await waitFor(() => expect(scanBox()).toHaveFocus());
    // An undone scan is no double read: the item can be done again.
    retail.chooseForItem.mockResolvedValueOnce(BINNED);
    gun();
    expect(await card().findByText('THE BINS')).toBeInTheDocument();
  });

  it('says so when it cannot be undone any more', async () => {
    renderPage();
    await chosen(BINNED);
    retail.undoAttention.mockResolvedValueOnce({ undone: 0, skipped: 1 });
    press('Undo');
    expect(await card().findByText('Not undone: it changed since')).toBeInTheDocument();
    expect(card().getByText('THE BINS')).toBeInTheDocument();
  });

  it('a sold item: the window, a copy, then it chooses for the new SKU', async () => {
    api.getItems.mockResolvedValue({ data: { results: [{ ...ITEM, status: 'sold' }] } });
    api.duplicateItemForResale.mockResolvedValue({ data: { ...ITEM, id: 99, sku: 'ITM0000099' } });
    retail.chooseForItem.mockRejectedValueOnce(refused('ITEM_SOLD', 'It is sold.'));
    renderPage();
    gun();
    const sold = within(await screen.findByRole('dialog', { name: 'Item is sold' }));
    expect(sold.queryByRole('button', { name: 'Mark on shelf again' })).not.toBeInTheDocument();
    retail.chooseForItem.mockResolvedValueOnce({ ...forSku(PRICED, 'ITM0000099'), item_id: 99 });
    fireEvent.click(sold.getByRole('button', { name: 'Create unsold copy & choose' }));
    await waitFor(() => expect(retail.chooseForItem).toHaveBeenLastCalledWith({ sku: 'ITM0000099' }));
    expect(api.duplicateItemForResale).toHaveBeenCalledWith(7);
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledWith([expect.objectContaining({ qr_data: 'ITM0000099' })]));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(rows()).toHaveLength(1);
    expect(rows()[0]).toHaveTextContent('ITM0000099');
  });

  it('already in THE BINS: says so and offers its label again', async () => {
    retail.chooseForItem.mockRejectedValueOnce(refused('ALREADY_IN', 'It is in THE BINS already.', { bin: BIN }));
    renderPage();
    gun('HTTPS://ECOTHRIFT.US/I/BN-ITM0000007'); // its pink label
    expect(await card().findByText('In THE BINS')).toBeInTheDocument();
    expect(retail.chooseForItem).toHaveBeenCalledWith({ sku: 'ITM0000007' });
    expect(card().getByText('It is in THE BINS already.')).toBeInTheDocument();
    expect(pink.printBinTag).not.toHaveBeenCalled();
    press('Print again');
    await waitFor(() => expect(pink.printBinTag).toHaveBeenCalledWith(TAG, 'Bin-ITM0000007', { anyway: false }));
  });

  it.each([
    ['NOT_FOUND', 'Not found'], ['NOT_ACTIVE', 'Not in stock'], ['NO_LOWER', 'No lower Price'], ['NO_PRICE', 'No Price'], ['', 'Not done'],
  ])('%s: says it on the card and on the row, and the next scan goes on', async (code, word) => {
    retail.chooseForItem.mockRejectedValueOnce(refused(code, 'The words of the server.'));
    renderPage();
    gun('ITM0000001');
    expect(await card().findByText(word)).toBeInTheDocument();
    expect(card().getByText('The words of the server.')).toBeInTheDocument();
    expect(within(rows()[0]).getByText(word)).toBeInTheDocument();
    expect(rows()[0]).toHaveTextContent('ITM0000001');
    await chosen(PRICED);
    expect(rows()).toHaveLength(2);
  });

  it('with no answer it says to check the Price', async () => {
    retail.chooseForItem.mockRejectedValueOnce(new Error('timeout of 20000ms exceeded'));
    renderPage();
    gun();
    expect(await card().findByText('No answer. Check its Price, then try again.')).toBeInTheDocument();
  });

  it('a double read asks nothing and shows the item again; a minute later it is a new scan', async () => {
    renderPage();
    await chosen(PRICED);
    await chosen(forSku(BINNED, 'ITM0000008'));
    expect(card().getByText('THE BINS')).toBeInTheDocument();
    gun('ITM0000007');
    expect(card().getByText('New Price')).toBeInTheDocument();
    expect(retail.chooseForItem).toHaveBeenCalledTimes(2);
    expect(print.printPriceTags).toHaveBeenCalledTimes(1);
    expect(rows()).toHaveLength(2);

    const later = Date.now() + 61_000;
    vi.spyOn(Date, 'now').mockReturnValue(later);
    retail.chooseForItem.mockResolvedValueOnce(PRICED);
    gun('ITM0000007');
    await waitFor(() => expect(retail.chooseForItem).toHaveBeenCalledTimes(3));
  });

  it('two quick scans both land, in order', async () => {
    const answers: Array<(done: Chosen) => void> = [];
    retail.chooseForItem.mockImplementation(() => new Promise((resolve) => { answers.push(resolve); }));
    renderPage();
    gun('ITM0000001');
    gun('ITM0000002');
    gun('ITM0000002'); // read twice while it waits
    expect(rows().map((r) => within(r).getByText('Choosing…') && r.textContent?.includes('ITM0000002'))).toEqual([true, false]);
    await waitFor(() => expect(answers).toHaveLength(1));
    await act(async () => answers[0](forSku(PRICED, 'ITM0000001')));
    await waitFor(() => expect(answers).toHaveLength(2));
    await act(async () => answers[1](forSku(PRICED, 'ITM0000002')));
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(2));
    expect(retail.chooseForItem.mock.calls.map(([body]) => body.sku)).toEqual(['ITM0000001', 'ITM0000002']);
    expect(print.printPriceTags.mock.calls.map(([[label]]) => label.qr_data)).toEqual(['ITM0000001', 'ITM0000002']);
    expect(rows().map((r) => r.textContent?.includes('ITM0000002'))).toEqual([true, false]);
  });

  it('an item scanned again later counts once in the totals', async () => {
    renderPage();
    await chosen(PRICED);
    const later = Date.now() + 61_000;
    vi.spyOn(Date, 'now').mockReturnValue(later);
    await chosen({ ...PRICED, repeat: true }); // nothing was done, and its label prints again
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(2));
    expect(rows()).toHaveLength(2);
    expect(screen.getByText('Items').previousElementSibling).toHaveTextContent('1');
    expect(screen.getByText('Prices').previousElementSibling).toHaveTextContent('−$6.00');
  });

  it('Undo of a tag scanned twice undoes both scans, and Print again on either prints the Price of now', async () => {
    renderPage();
    await chosen(PRICED);
    vi.spyOn(Date, 'now').mockReturnValue(Date.now() + 61_000);
    await chosen({ ...PRICED, repeat: true });
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(2));
    retail.undoAttention.mockResolvedValueOnce({ undone: 1, skipped: 0 });
    press('Undo');
    await waitFor(() => expect(rows().map((r) => !!within(r).queryByText('Undone'))).toEqual([true, true]));
    expect(screen.getByText('Items').previousElementSibling).toHaveTextContent('0');
    fireEvent.click(within(rows()[1]).getByRole('button', { name: 'Print again' }));
    await waitFor(() => expect(print.printPriceTags).toHaveBeenLastCalledWith([{ ...LABEL, text: '$15.00' }]));
  });

  it('the other choice for a tag scanned twice counts once, and the older row prints its label too', async () => {
    renderPage();
    await chosen(PRICED);
    vi.spyOn(Date, 'now').mockReturnValue(Date.now() + 61_000);
    await chosen({ ...PRICED, repeat: true });
    retail.switchChoice.mockResolvedValueOnce(BINNED);
    press('THE BINS instead');
    await waitFor(() => expect(rows().map((r) => !!within(r).queryByText('THE BINS'))).toEqual([true, true]));
    await waitFor(() => expect(pink.printBinTag).toHaveBeenCalledTimes(1));
    expect(screen.getByText('Items').previousElementSibling).toHaveTextContent('1');
    expect(screen.getByText('Prices').previousElementSibling).toHaveTextContent('$0.00');
    fireEvent.click(within(rows()[1]).getByRole('button', { name: 'Print again' }));
    await waitFor(() => expect(pink.printBinTag).toHaveBeenCalledTimes(2));
  });

  it('a page that is left goes on with its scans, and shows them when it comes back', async () => {
    const answers: Array<(done: Chosen) => void> = [];
    retail.chooseForItem.mockImplementation(() => new Promise((resolve) => { answers.push(resolve); }));
    const first = renderPage();
    gun('ITM0000001');
    gun('ITM0000002');
    await waitFor(() => expect(answers).toHaveLength(1));
    first.unmount();
    renderPage();
    expect(rows().map((r) => !!within(r).queryByText('Choosing…'))).toEqual([true, true]);
    await act(async () => answers[0](forSku(PRICED, 'ITM0000001')));
    await waitFor(() => expect(answers).toHaveLength(2));
    await act(async () => answers[1](forSku(PRICED, 'ITM0000002')));
    await waitFor(() => expect(print.printPriceTags.mock.calls.map(([[label]]) => label.qr_data)).toEqual(['ITM0000001', 'ITM0000002']));
    expect(screen.queryByText('Not done')).not.toBeInTheDocument();
    expect(screen.getByText('Items').previousElementSibling).toHaveTextContent('2');
    expect(card().getByText('Item ITM0000002')).toBeInTheDocument(); // the last one, with its Undo
    expect(card().getByRole('button', { name: 'Undo' })).toBeEnabled();
  });

  it('after a reload: a scan nobody saw the end of says so; one that was being undone is still done', async () => {
    const first = renderPage();
    await chosen(PRICED);
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(1));
    retail.undoAttention.mockImplementationOnce(() => new Promise(() => {}));
    press('Undo');
    gun('ITM0000008');
    first.unmount();
    startOver();
    renderPage();
    expect(rows()[0]).toHaveTextContent('The page closed before it was done. Check its Price.');
    expect(within(rows()[0]).getByText('Not done')).toBeInTheDocument();
    expect(rows()[1]).toHaveTextContent('$9.00was $15.00');
    expect(rows()[1]).toHaveTextContent('The page closed before it was changed. Check its Price.');
  });

  it('a new day starts a new list; one still being worked on at midnight gets its label', async () => {
    vi.useFakeTimers({ toFake: ['Date'], now: new Date(2026, 11, 24, 23, 59, 30) });
    try {
      renderPage();
      await chosen(PRICED);
      let answer = (_done: Chosen) => {};
      retail.chooseForItem.mockImplementationOnce(() => new Promise((resolve) => { answer = resolve; }));
      gun('ITM0000008');
      await waitFor(() => expect(retail.chooseForItem).toHaveBeenCalledTimes(2));
      vi.setSystemTime(new Date(2026, 11, 25, 0, 0, 5));
      retail.chooseForItem.mockResolvedValueOnce(forSku(PRICED, 'ITM0000009'));
      gun('ITM0000009');
      expect(rows()).toHaveLength(2);
      await act(async () => answer(forSku(PRICED, 'ITM0000008')));
      await waitFor(() => expect(print.printPriceTags.mock.calls.map(([[label]]) => label.qr_data))
        .toEqual(['ITM0000007', 'ITM0000008', 'ITM0000009']));
    } finally {
      vi.useRealTimers();
    }
  });

  it('no pink label here: says what to load, prints anyway, and asks only once', async () => {
    pink.printBinTag.mockImplementation(async (_tag, _doc, { anyway }) => (anyway ? null : pink.LOAD_PINK));
    renderPage();
    await chosen(BINNED);
    expect(await card().findByText('Load 2.25 x 1.25 Pink')).toBeInTheDocument();
    expect(rows()[0]).toHaveTextContent('Load 2.25 x 1.25 Pink');
    press('Print anyway');
    await waitFor(() => expect(card().queryByText('Load 2.25 x 1.25 Pink')).not.toBeInTheDocument());
    expect(pink.printBinTag).toHaveBeenLastCalledWith(TAG, 'Bin-ITM0000007', { anyway: true });
    await chosen(forSku(BINNED, 'ITM0000008'));
    await waitFor(() => expect(pink.printBinTag).toHaveBeenLastCalledWith({ ...TAG, sku: 'ITM0000008' }, 'Bin-ITM0000008', { anyway: true }));
    expect(card().getByRole('button', { name: 'Print again' })).toBeEnabled();
  });

  it('the top bar says it before the first scan when no printer here has the pink label', () => {
    printers.cards = [{ name: 'Nelko', brand: 'Nelko', number: 1, size: '1.5x1', color: 'green' }];
    renderPage();
    expect(screen.getByRole('button', { name: 'Load 2.25 x 1.25 Pink' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '% off' })); // no pink label needed
    expect(screen.getByRole('button', { name: 'Printers' })).toBeInTheDocument();
  });

  it('?mode=ai&sku= opens AI choose with the tag in the box: nothing is done before Enter, and a scan takes its place', async () => {
    localStorage.setItem('quick_reprice_prefs', JSON.stringify({ mode: 'percent' }));
    retail.chooseForItem.mockResolvedValue(PRICED);
    renderPage('/retail/quick-reprice?mode=ai&sku=itm0000007');
    expect(screen.getByRole('button', { name: 'AI choose' })).toHaveAttribute('aria-pressed', 'true');
    expect(scanBox()).toHaveValue('ITM0000007');
    const box = scanBox() as HTMLInputElement;
    await waitFor(() => expect([box.selectionStart, box.selectionEnd]).toEqual([0, 10]));
    expect(scanBox()).toHaveFocus();
    expect(screen.getByTestId('where')).toHaveTextContent(/^\/retail\/quick-reprice$/);
    expect(retail.chooseForItem).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Choose' }));
    expect(await card().findByText('New Price')).toBeInTheDocument();
    expect(retail.chooseForItem.mock.calls).toEqual([[{ sku: 'ITM0000007' }]]);
  });
});

describe('QuickRepricePage: the set modes', () => {
  const REPRICED = {
    sku: ITEM.sku, title: ITEM.title, status: 'on_shelf', old_price: '45.00', new_price: '40.50', discount_amount: '4.50',
    discount_type: 'percent', discount_value: '10', retail: null, thriftbucks_before: '4.50', thriftbucks: '2.03',
  };
  const open = (mode: string) => fireEvent.click(screen.getByRole('button', { name: mode }));

  it('% off shows the ThriftBucks starting over, and Print again works from the card and the list', async () => {
    api.quickReprice.mockResolvedValue({ data: REPRICED });
    renderPage();
    open('% off');
    gun();
    expect(await card().findByText('Repriced and label printed')).toBeInTheDocument();
    expect(card().getByText('ThriftBucks').nextElementSibling).toHaveTextContent('4.50 → 2.03');
    expect(card().getByText('Off').nextElementSibling).toHaveTextContent('−$4.50');
    press('Print again');
    fireEvent.click(within(rows()[0]).getByRole('button', { name: 'Print again' }));
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(3));
    expect(print.printPriceTags).toHaveBeenLastCalledWith([expect.objectContaining({ qr_data: ITEM.sku, text: '$40.50' })]);
  });

  it('after a set percent, AI choose looks at the item anew, even within the minute', async () => {
    api.quickReprice.mockResolvedValue({ data: REPRICED });
    renderPage();
    await chosen(PRICED);
    open('% off');
    gun();
    await card().findByText('Repriced and label printed');
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(2));
    open('AI choose');
    await chosen(BINNED);
    expect(retail.chooseForItem).toHaveBeenCalledTimes(2);
    expect(rows()).toHaveLength(3);
  });

  it('says it when the label did not print', async () => {
    api.quickReprice.mockResolvedValue({ data: REPRICED });
    print.printPriceTags.mockResolvedValue({ printed: 0, failed: 1, error: 'Printer is out of labels' });
    renderPage();
    open('% off');
    gun();
    expect(await card().findByText('Repriced, no label')).toBeInTheDocument();
    expect(card().getByText('Printer is out of labels')).toBeInTheDocument();
  });

  it('a tag read twice before its label is out is one New Price; scanned again after that it is a second one', async () => {
    api.quickReprice.mockResolvedValue({ data: REPRICED });
    let printed = (_done: { printed: number }) => {};
    print.printPriceTags.mockImplementationOnce(() => new Promise((resolve) => { printed = resolve; }));
    renderPage();
    open('% off');
    gun();
    gun(); // while it is looked up
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(1));
    gun(); // while its label prints
    await act(async () => printed({ printed: 1 }));
    expect(api.quickReprice).toHaveBeenCalledTimes(1);
    expect(rows()).toHaveLength(1);
    gun();
    await waitFor(() => expect(api.quickReprice).toHaveBeenCalledTimes(2));
    expect(rows()).toHaveLength(2);
  });

  it('a sold item: a manager marks it on the shelf again and it is repriced; Cancel changes nothing', async () => {
    auth.user = { is_superuser: true, role: 'Admin' };
    api.getItems.mockResolvedValue({ data: { results: [{ ...ITEM, status: 'sold' }] } });
    renderPage();
    open('% off');
    gun();
    fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Cancel' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(card().getByText('Nothing changed.')).toBeInTheDocument();

    api.markSoldItemOnShelf.mockImplementation(async () => {
      api.getItems.mockResolvedValue({ data: { results: [ITEM] } });
      return { data: ITEM };
    });
    api.quickReprice.mockResolvedValue({ data: REPRICED });
    gun();
    fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Mark on shelf again' }));
    expect(await card().findByText('Repriced and label printed')).toBeInTheDocument();
    expect(api.markSoldItemOnShelf).toHaveBeenCalledWith(7);
  });

  it('remembers the mode, its percent and the session in this browser', async () => {
    api.quickReprice.mockResolvedValue({ data: REPRICED });
    const first = renderPage();
    open('% off');
    fireEvent.change(screen.getByLabelText('Percent'), { target: { value: '15' } });
    gun();
    await card().findByText('Repriced and label printed');
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(1));
    first.unmount();
    startOver(); // the browser loads the page anew

    renderPage();
    expect(screen.getByRole('button', { name: '% off' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByLabelText('Percent')).toHaveValue(15);
    expect(rows()).toHaveLength(1);
    fireEvent.click(screen.getByText('Brass lamp'));
    expect(card().getByText('Repriced and label printed')).toBeInTheDocument();
  });

  it('?sku= waits in the box, as the percent may need setting first', async () => {
    localStorage.setItem('quick_reprice_prefs', JSON.stringify({ mode: 'percent' }));
    renderPage('/retail/quick-reprice?sku=ITM0000007');
    expect(scanBox()).toHaveValue('ITM0000007');
    expect(api.getItems).not.toHaveBeenCalled();
    expect(screen.getByTestId('where')).toHaveTextContent(/^\/retail\/quick-reprice$/);
  });

  it('takes no scan without a percent it can use', () => {
    renderPage();
    open('% off');
    fireEvent.change(screen.getByLabelText('Percent'), { target: { value: '110' } });
    expect(scanBox()).toBeDisabled();
    expect(scanBox()).toHaveAttribute('placeholder', 'Set the percent first');
  });

  it('a price tag scanned into Never below is no lowest Price: no scan until it is right', () => {
    renderPage();
    open('% off');
    const lowest = screen.getByLabelText('Never below');
    fireEvent.change(lowest, { target: { value: '50240005' } }); // 5, then ITM0240005: a number box drops the letters
    expect(lowest).toBeInvalid();
    expect(scanBox()).toBeDisabled();
    expect(scanBox()).toHaveAttribute('placeholder', 'Set the lowest Price first');
    fireEvent.change(lowest, { target: { value: '5' } });
    expect(scanBox()).toBeEnabled();
    open('AI choose'); // needs neither
    expect(scanBox()).toBeEnabled();
  });

  it('Print again on an older row prints the Price the item has now', async () => {
    api.quickReprice.mockResolvedValueOnce({ data: REPRICED })
      .mockResolvedValueOnce({ data: { ...REPRICED, old_price: '40.50', new_price: '36.45' } });
    renderPage();
    open('% off');
    gun();
    await card().findByText('Repriced and label printed');
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(1));
    gun();
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(rows()).toHaveLength(2));
    fireEvent.click(within(rows()[1]).getByRole('button', { name: 'Print again' }));
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(3));
    expect(print.printPriceTags).toHaveBeenLastCalledWith([expect.objectContaining({ text: '$36.45' })]);
  });
});

describe('QuickRepricePage on a phone', () => {
  const before = window.matchMedia;
  afterEach(() => { window.matchMedia = before; });

  it('has the modes above the scan box, not in the top bar', () => {
    window.matchMedia = ((query: string) => ({
      matches: query.includes('max-width'), media: query, addEventListener: () => {}, removeEventListener: () => {},
      addListener: () => {}, removeListener: () => {},
    })) as unknown as typeof window.matchMedia;
    renderPage();
    const ai = screen.getByRole('button', { name: 'AI choose' });
    expect(document.getElementById(PAGE_HEAD_SLOT_ID)).not.toContainElement(ai);
    expect(ai.compareDocumentPosition(scanBox()) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByRole('heading', { name: 'Quick reprice' })).toBeInTheDocument();
  });
});
