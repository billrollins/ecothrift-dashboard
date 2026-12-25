import { ThemeProvider, createTheme } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { afterAll, beforeEach, describe, expect, it, vi } from 'vitest';
import type { AttentionDone, AttentionList, AttentionQuery, AttentionRow, PriceLabel } from '../../api/retail.api';
import AttentionPage from './AttentionPage';
import { typedPrice } from './attentionRow';

const api = vi.hoisted(() => ({ getAttention: vi.fn(), actOnAttention: vi.fn(), undoAttention: vi.fn() }));
vi.mock('../../api/retail.api', () => api);
const print = vi.hoisted(() => ({ printPriceTags: vi.fn(), printBinTags: vi.fn() }));
vi.mock('../../printing/printTags', () => ({ printPriceTags: print.printPriceTags }));
vi.mock('../../printing/binTag', () => ({ LOAD_PINK: 'Load 2.25 x 1.25 Pink', printBinTags: print.printBinTags }));
vi.mock('../../components/layout/PageHead', () => ({ PageHead: ({ children }: { children?: React.ReactNode }) => <div>{children}</div> }));
const openObject = vi.hoisted(() => vi.fn());
vi.mock('../../components/objects/ObjectModal', () => ({ useOptionalObjectModal: () => ({ openObject }) }));

const row = (over: Partial<AttentionRow> = {}): AttentionRow => ({
  key: '7:14.00', product_id: 7, title: 'Brass table lamp', brand: 'Threshold', category: 'Home décor & lighting', photo: null,
  price: '14.00', retail: '28.00', units: 10, units_all: 12, days: 41, sold_90: 1, in_bins: 0, bins_room: 12, age_18: false,
  pick: { action: 'price', new_price: '9.00', why: 'Threshold lamp, priced over most shoppers', source: 'ai' }, ...over,
});
const LAMP = row();
const SHIRT = row({
  key: '8:5.00', product_id: 8, title: 'Plaid flannel shirt', brand: '', category: 'Apparel & accessories', price: '5.00', retail: null,
  units: 10, units_all: 10, bins_room: 10, days: 30, sold_90: 0,
  pick: { action: 'bins', new_price: '2.50', why: '10 here, none sold in 90 days', source: 'rule' },
});
const MANY = row({
  key: '9:6.00', product_id: 9, title: 'Glass candle', price: '6.00', units: 45, units_all: 45, bins_room: 45,
  pick: { action: 'price', new_price: '4.00', why: '45 here, 3 sold in 90 days', source: 'ai' },
});

const listOf = (rows: AttentionRow[], over: Partial<AttentionList> = {}): AttentionList => ({
  totals: { units: 29812, products: 7504, money: '412345.60', done_today: 36 },
  categories: [{ name: 'Apparel & accessories', units: 900, rows: 40 }, { name: 'Toys & games', units: 700, rows: 1312 }],
  picks: { bins: 1, price: 1 }, count: rows.length, start: 0, rows, ...over,
});

const labels = (n: number, price = '$9.00'): PriceLabel[] => Array.from({ length: n }, (_, i) => ({
  qr_data: `ITM${i}`, text: price, product_title: 'Brass table lamp', product_brand: 'Threshold', product_model: '', include_text: true,
}));
const NEW_PRICE: AttentionDone = {
  action: 'price', done: 12, old_price: '14.00', new_price: '9.00', item_ids: [1, 2, 3], labels: labels(12), bin_tags: [],
};
const IN_BINS: AttentionDone = {
  action: 'bins', done: 10, old_price: '5.00', new_price: null, item_ids: [4, 5], labels: [],
  bin_tags: [{ title: 'Plaid flannel shirt', retail: '$10', band: 'WEEKLY', days: [], qr: 'q', sku: 'ITM4' }],
};
const refused = (status: number, data: { code: string; detail: string; room?: number }) => ({ isAxiosError: true, message: 'x', response: { status, data } });

/** A window this wide, for MUI's breakpoints. */
const realMatchMedia = window.matchMedia;
function setWidth(px: number) {
  window.matchMedia = ((query: string) => {
    const min = /min-width:\s*([\d.]+)px/.exec(query);
    const max = /max-width:\s*([\d.]+)px/.exec(query);
    return {
      matches: (!min || px >= Number(min[1])) && (!max || px <= Number(max[1])), media: query, onchange: null,
      addListener: () => {}, removeListener: () => {}, addEventListener: () => {}, removeEventListener: () => {}, dispatchEvent: () => false,
    };
  }) as unknown as typeof window.matchMedia;
}

function Address() {
  const at = useLocation();
  return <output data-testid="address">{at.pathname + at.search}</output>;
}
const address = () => screen.getByTestId('address').textContent;

function dash(page: React.ReactNode, url = '/retail/attention',
  client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 30_000 } } })) {
  return (
    <QueryClientProvider client={client}>
      <ThemeProvider theme={createTheme()}>
        <SnackbarProvider>
          <MemoryRouter initialEntries={[url]}>{page}<Address /></MemoryRouter>
        </SnackbarProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
const open = (url?: string, client?: QueryClient) => render(dash(<AttentionPage />, url, client));
const line = async (r: AttentionRow) => within(await screen.findByTestId(`attention-${r.key}`));
const press = (where: ReturnType<typeof within>, name: string) => fireEvent.click(where.getByRole('button', { name }));
const searchBox = () => screen.getByLabelText('Search');
/** What a scan gun does: its text comes after what is in the box. */
function gun(text: string) {
  fireEvent.change(searchBox(), { target: { value: text } });
  fireEvent.keyDown(searchBox(), { key: 'Enter' });
}
const reload = () => fireEvent.click(screen.getByRole('button', { name: 'Load the list again' }));
/** The last request for the list; what is not named was not asked for. */
const asked = (what: Partial<AttentionQuery>) => expect(api.getAttention).toHaveBeenLastCalledWith({
  q: undefined, category: undefined, pick: undefined, sort: 'money', ...what,
});
const question = () => within(screen.getByRole('dialog'));
/** The question fades out; the page under it takes no click before that. */
const faded = () => waitFor(() => expect(document.querySelector('.MuiModal-root')).toBeNull());

describe('Needs attention', () => {
  beforeEach(() => {
    setWidth(1440);
    openObject.mockReset();
    Object.values(api).forEach((f) => f.mockReset());
    api.getAttention.mockResolvedValue(listOf([LAMP, SHIRT]));
    api.actOnAttention.mockResolvedValue(NEW_PRICE);
    api.undoAttention.mockResolvedValue({ undone: 12, skipped: 0 });
    print.printPriceTags.mockReset().mockImplementation(async (tags: PriceLabel[]) => ({ printed: tags.length, failed: 0 }));
    print.printBinTags.mockReset().mockResolvedValue(null);
  });
  afterAll(() => { window.matchMedia = realMatchMedia; });

  it('one row per product and Price, with its numbers, why, and the pick as the solid button', async () => {
    open();
    const lamp = await line(LAMP);
    for (const text of ['Threshold · Home décor & lighting', '10', 'of 12', '$14.00', '$28.00', '41', '1', LAMP.pick!.why]) {
      expect(lamp.getByText(text)).toBeInTheDocument();
    }
    expect(lamp.getByRole('button', { name: 'New Price $9' })).toHaveClass('MuiButton-contained');
    expect(lamp.getByRole('button', { name: 'THE BINS' })).toHaveClass('MuiButton-outlined');
    const shirt = await line(SHIRT);
    expect(shirt.getByRole('button', { name: 'THE BINS' })).toHaveClass('MuiButton-contained');
    expect(shirt.getByRole('button', { name: 'New Price $2.50' })).toHaveClass('MuiButton-outlined');
    expect(shirt.getByText('Apparel & accessories')).toBeInTheDocument(); // no brand, no dot
    expect(shirt.queryByText(/^of /)).not.toBeInTheDocument();
    for (const text of ['29,812', '7,504', '$412,346', '36']) expect(screen.getByText(text)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'AI choose' })).toHaveAttribute('href', '/retail/quick-reprice?mode=ai');
    fireEvent.click(lamp.getByText('Brass table lamp'));
    expect(openObject).toHaveBeenCalledWith({ type: 'product', id: 7 });
  });

  it('New Price: one click sends the Price on the button, prints every price tag, and the row stays, done', async () => {
    open();
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    expect(lamp.getByRole('button', { name: 'New Price $9' })).toBeDisabled();
    expect(lamp.getByRole('button', { name: 'THE BINS' })).toBeDisabled();
    expect(api.actOnAttention).toHaveBeenCalledWith({ product_id: 7, price: '14.00', action: 'price', new_price: '9.00' });
    expect(await lamp.findByText('12 at $9.00')).toBeInTheDocument();
    expect(print.printPriceTags).toHaveBeenCalledWith(NEW_PRICE.labels);
    await waitFor(() => expect(lamp.getByRole('button', { name: 'Undo' })).toBeEnabled());
    expect(lamp.queryByRole('button', { name: /THE BINS|New Price/ })).not.toBeInTheDocument();
    expect(lamp.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.getByText('48')).toBeInTheDocument(); // done today: 36 and these 12
    expect(api.getAttention).toHaveBeenCalledTimes(1); // the list is not loaded again: nothing jumps
    // The next scan goes in the search box, never on Print again or Undo.
    await waitFor(() => expect(screen.getByLabelText('Search')).toHaveFocus());
    press(lamp, 'Print again');
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(2));
    expect(print.printPriceTags).toHaveBeenLastCalledWith(NEW_PRICE.labels);
  });

  it('THE BINS: puts them in and prints their pink labels in one go', async () => {
    api.actOnAttention.mockResolvedValue(IN_BINS);
    open();
    const shirt = await line(SHIRT);
    press(shirt, 'THE BINS');
    expect(api.actOnAttention).toHaveBeenCalledWith({ product_id: 8, price: '5.00', action: 'bins' });
    expect(await shirt.findByText('10 in THE BINS')).toBeInTheDocument();
    expect(print.printBinTags).toHaveBeenCalledWith(IN_BINS.bin_tags, 'Bins-8', { anyway: false });
    expect(print.printPriceTags).not.toHaveBeenCalled();
  });

  it('another New Price is typed in one field; a scan is never a Price', async () => {
    api.getAttention.mockResolvedValue(listOf([LAMP, row({ ...SHIRT, pick: null })]));
    open();
    const lamp = await line(LAMP);
    press(lamp, 'Another New Price');
    const field = screen.getByRole('textbox', { name: 'New Price' });
    const go = within(field.closest('form')!).getByRole('button', { name: 'New Price' });
    fireEvent.change(field, { target: { value: 'ITM0000007' } });
    expect(go).toBeDisabled();
    fireEvent.submit(field.closest('form')!);
    expect(api.actOnAttention).not.toHaveBeenCalled();
    fireEvent.change(field, { target: { value: '10.5' } });
    fireEvent.submit(field.closest('form')!);
    fireEvent.submit(field.closest('form')!); // the second click of a double click, while the field fades
    expect(api.actOnAttention).toHaveBeenCalledTimes(1);
    expect(api.actOnAttention).toHaveBeenCalledWith({ product_id: 7, price: '14.00', action: 'price', new_price: '10.50' });
    await faded();
    // No pick, so no Price to offer: the button asks for one.
    press(await line(SHIRT), 'New Price');
    expect(screen.getByRole('textbox', { name: 'New Price' })).toBeInTheDocument();
    expect(['$12', ' .5 ', '3.', '14', '0', '', '012345678905', '-4'].map((t) => typedPrice(t, '14.00')))
      .toEqual(['12.00', '0.50', '3.00', null, null, null, null, null]);
  });

  it('over 20 labels ask first, with how many', async () => {
    api.getAttention.mockResolvedValue(listOf([MANY]));
    open();
    const many = await line(MANY);
    press(many, 'New Price $4');
    expect(question().getByText('45 price tags will print')).toBeInTheDocument();
    press(question(), 'Cancel');
    await faded();
    press(many, 'THE BINS');
    expect(question().getByText('45 pink labels will print')).toBeInTheDocument();
    press(question(), 'Cancel');
    await faded();
    // A typed Price asks too.
    press(many, 'Another New Price');
    const field = screen.getByRole('textbox', { name: 'New Price' });
    fireEvent.change(field, { target: { value: '3.50' } });
    fireEvent.submit(field.closest('form')!);
    expect(question().getByRole('button', { name: 'New Price $3.50' })).toBeInTheDocument();
    press(question(), 'Cancel');
    await faded();
    expect(api.actOnAttention).not.toHaveBeenCalled();

    press(many, 'New Price $4');
    const outside = document.querySelector('.MuiDialog-container')!;
    fireEvent.mouseDown(outside);
    fireEvent.click(outside); // the second click of a double click on the row: the question stays
    const yes = question().getByRole('button', { name: 'New Price $4' });
    fireEvent.click(yes);
    fireEvent.click(yes);
    expect(api.actOnAttention).toHaveBeenCalledTimes(1);
    expect(api.actOnAttention).toHaveBeenCalledWith({ product_id: 9, price: '6.00', action: 'price', new_price: '4.00' });
    await faded();
    await many.findByText('12 at $9.00');
  });

  it('a rack of hundreds gets its New Price without tags; Print later asks how many first', async () => {
    const huge = row({ key: '6:5.00', product_id: 6, price: '5.00', units: 1419, units_all: 1419, bins_room: 142 });
    api.getAttention.mockResolvedValue(listOf([huge]));
    api.actOnAttention.mockResolvedValue({ ...NEW_PRICE, done: 1419, old_price: '5.00', new_price: '3.50', labels: labels(1419) });
    open();
    const rack = within(await screen.findByTestId('attention-6:5.00'));
    expect(rack.getByRole('link', { name: 'THE BINS: 142 fit' })).toHaveAttribute('href', '/processing/bins');
    press(rack, 'New Price $9');
    expect(question().getByText('1,419 price tags will print')).toBeInTheDocument();
    press(question(), 'New Price, no tags');
    expect(await rack.findByText('1,419 at $3.50')).toBeInTheDocument();
    expect(api.actOnAttention).toHaveBeenCalledWith({ product_id: 6, price: '5.00', action: 'price', new_price: '9.00' });
    expect(print.printPriceTags).not.toHaveBeenCalled();
    await faded();
    press(rack, 'Print');
    expect(question().getByText('1,419 price tags will print')).toBeInTheDocument();
    expect(question().queryByRole('button', { name: 'New Price, no tags' })).not.toBeInTheDocument();
    expect(print.printPriceTags).not.toHaveBeenCalled();
    press(question(), 'Print');
    await waitFor(() => expect(print.printPriceTags).toHaveBeenCalledTimes(1));
    expect(await rack.findByRole('button', { name: 'Print again' })).toBeEnabled();
    expect(api.actOnAttention).toHaveBeenCalledTimes(1);
  });

  it('over 2,000 units are never done at once: New Price is off, THE BINS opens its page', async () => {
    const huge = row({ key: '6:5.00', product_id: 6, units: 2001, units_all: 2001, bins_room: 201 });
    api.getAttention.mockResolvedValue(listOf([huge, row({ ...huge, key: '5:5.00', product_id: 5, bins_room: 3000 })]));
    open();
    for (const [key, words] of [['6:5.00', 'THE BINS: 201 fit'], ['5:5.00', 'THE BINS: 3,000 fit']]) {
      const at = within(await screen.findByTestId(`attention-${key}`));
      expect(at.getByRole('button', { name: 'Over 2,000' })).toBeDisabled();
      expect(at.getByRole('button', { name: 'Another New Price' })).toBeDisabled();
      expect(at.getByRole('link', { name: words })).toHaveAttribute('href', '/processing/bins');
    }
  });

  it('a print that fails keeps the row done, says why in red, and Print again prints what is left', async () => {
    print.printPriceTags.mockResolvedValueOnce({ printed: 5, failed: 7, error: 'Tag print failed: out of paper' });
    open();
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    expect(await lamp.findByRole('alert')).toHaveTextContent('7 of 12 did not print. Tag print failed: out of paper');
    expect(lamp.getByText('12 at $9.00')).toBeInTheDocument();
    expect(lamp.getByRole('button', { name: 'Undo' })).toBeEnabled();
    press(lamp, 'Print again');
    await waitFor(() => expect(print.printPriceTags).toHaveBeenLastCalledWith(NEW_PRICE.labels.slice(5)));
    await waitFor(() => expect(lamp.queryByRole('alert')).not.toBeInTheDocument());
    // The print server is off: the same, in words.
    print.printPriceTags.mockRejectedValueOnce(new TypeError('Failed to fetch'));
    press(lamp, 'Print again');
    expect(await lamp.findByRole('alert')).toHaveTextContent('The print server did not answer. Is it running?');
    expect(print.printPriceTags).toHaveBeenLastCalledWith(NEW_PRICE.labels);
    expect(api.actOnAttention).toHaveBeenCalledTimes(1);
  });

  it('no pink label here: says what to load, prints anyway, and does not ask on the next row', async () => {
    api.getAttention.mockResolvedValue(listOf([SHIRT, LAMP]));
    api.actOnAttention.mockResolvedValue(IN_BINS);
    print.printBinTags.mockResolvedValueOnce('Load 2.25 x 1.25 Pink');
    open();
    const shirt = await line(SHIRT);
    press(shirt, 'THE BINS');
    expect(await shirt.findByRole('alert')).toHaveTextContent('Load 2.25 x 1.25 Pink');
    expect(shirt.getByText('10 in THE BINS')).toBeInTheDocument();
    press(shirt, 'Print anyway');
    await waitFor(() => expect(print.printBinTags).toHaveBeenLastCalledWith(IN_BINS.bin_tags, 'Bins-8', { anyway: true }));
    expect(await shirt.findByRole('button', { name: 'Print again' })).toBeInTheDocument();
    press(await line(LAMP), 'THE BINS');
    await waitFor(() => expect(print.printBinTags).toHaveBeenLastCalledWith(IN_BINS.bin_tags, 'Bins-7', { anyway: true }));
  });

  it('Undo puts it back and the buttons return; what was sold since is said', async () => {
    open();
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    await waitFor(() => expect(lamp.getByRole('button', { name: 'Undo' })).toBeEnabled());
    press(lamp, 'Undo');
    expect(lamp.getByRole('button', { name: 'Undo' })).toBeDisabled();
    expect(api.undoAttention).toHaveBeenCalledWith({ action: 'price', item_ids: [1, 2, 3], old_price: '14.00' });
    expect(await lamp.findByRole('button', { name: 'New Price $9' })).toBeEnabled();
    expect(lamp.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.getByText('36')).toBeInTheDocument();

    api.undoAttention.mockResolvedValueOnce({ undone: 0, skipped: 12 }).mockResolvedValueOnce({ undone: 10, skipped: 2 });
    press(lamp, 'New Price $9');
    await waitFor(() => expect(lamp.getByRole('button', { name: 'Undo' })).toBeEnabled());
    press(lamp, 'Undo');
    expect(await lamp.findByRole('alert')).toHaveTextContent('All sold or changed since');
    expect(lamp.getByText('12 at $9.00')).toBeInTheDocument();
    press(lamp, 'Undo');
    expect(await lamp.findByRole('button', { name: 'New Price $9' })).toBeEnabled();
    expect(lamp.getByRole('alert')).toHaveTextContent('2 sold or changed since');
  });

  it('THE BINS: opens its page when they do not all fit; off when full and for 18+', async () => {
    api.getAttention.mockResolvedValue(listOf([
      LAMP,
      row({ key: '1:1.00', product_id: 1, bins_room: 4 }),
      row({ key: '2:1.00', product_id: 2, bins_room: 0 }),
      row({ key: '3:1.00', product_id: 3, bins_room: 0, age_18: true }),
    ]));
    open();
    const some = within(await screen.findByTestId('attention-1:1.00'));
    expect(within(screen.getByTestId('attention-2:1.00')).getByRole('button', { name: 'THE BINS: full' })).toBeDisabled();
    expect(within(screen.getByTestId('attention-3:1.00')).getByRole('button', { name: '18+' })).toBeDisabled();
    fireEvent.click(some.getByRole('link', { name: 'THE BINS: 4 fit' }));
    expect(address()).toBe('/processing/bins');
    expect(api.actOnAttention).not.toHaveBeenCalled();
  });

  it('a refusal is said in the row: already done, or how many fit', async () => {
    api.actOnAttention.mockRejectedValueOnce(refused(409, { code: 'GONE', detail: 'Someone already did this row.' }))
      .mockRejectedValueOnce(refused(400, { code: 'BINS_ROOM', detail: 'Only 4 more of these fit in THE BINS.', room: 4 }))
      .mockRejectedValueOnce(refused(400, { code: 'BINS_ROOM', detail: 'THE BINS are full for this product.', room: 0 }))
      .mockRejectedValueOnce({ isAxiosError: true, message: 'Network Error' });
    const pens = row({ key: '4:3.00', product_id: 4, bins_room: 12 });
    const cups = row({ key: '5:3.00', product_id: 5, bins_room: 12 });
    api.getAttention.mockResolvedValue(listOf([LAMP, SHIRT, pens, cups]));
    open();
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    expect(await lamp.findByText('Already done')).toBeInTheDocument();
    expect(lamp.queryByRole('button', { name: /THE BINS|New Price|Print|Undo/ })).not.toBeInTheDocument();
    const shirt = await line(SHIRT);
    press(shirt, 'THE BINS');
    expect(await shirt.findByRole('alert')).toHaveTextContent('Only 4 more of these fit in THE BINS.');
    expect(shirt.getByRole('link', { name: 'THE BINS: 4 fit' })).toHaveAttribute('href', '/processing/bins');
    expect(shirt.getByRole('button', { name: 'New Price $2.50' })).toBeEnabled();
    press(await line(pens), 'THE BINS');
    expect(await (await line(pens)).findByRole('button', { name: 'THE BINS: full' })).toBeDisabled();
    press(await line(cups), 'THE BINS');
    expect(await (await line(cups)).findByRole('alert')).toHaveTextContent('No answer. Try again.');
    expect((await line(cups)).getByRole('button', { name: 'THE BINS' })).toBeEnabled();
    expect(print.printPriceTags).not.toHaveBeenCalled();
    expect(print.printBinTags).not.toHaveBeenCalled();
  });

  it('a problem on a row that left the screen is said in a message', async () => {
    let answer: (v: AttentionDone) => void = () => {};
    api.actOnAttention.mockReturnValue(new Promise((ok) => { answer = ok; }));
    print.printPriceTags.mockResolvedValue({ printed: 0, failed: 12, error: 'Tag print failed: out of paper' });
    open();
    press(await line(LAMP), 'New Price $9');
    api.getAttention.mockResolvedValue(listOf([SHIRT]));
    fireEvent.click(screen.getByRole('button', { name: 'THE BINS 1' }));
    await waitFor(() => expect(screen.queryByTestId(`attention-${LAMP.key}`)).not.toBeInTheDocument());
    answer(NEW_PRICE);
    expect(await screen.findByText('Brass table lamp: Tag print failed: out of paper')).toBeInTheDocument();
  });

  it('labels that did not print are not forgotten with their row: a message keeps them, with Print', async () => {
    api.actOnAttention.mockResolvedValue(IN_BINS);
    print.printBinTags.mockResolvedValueOnce('Load 2.25 x 1.25 Pink');
    const page = open();
    const shirt = await line(SHIRT);
    press(shirt, 'THE BINS');
    expect(await shirt.findByRole('alert')).toHaveTextContent('Load 2.25 x 1.25 Pink');
    expect(screen.queryByText(/^Plaid flannel shirt: /)).not.toBeInTheDocument();
    api.getAttention.mockResolvedValue(listOf([LAMP]));
    gun('ITM0000007');
    expect(await screen.findByText('Plaid flannel shirt: Load 2.25 x 1.25 Pink')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Print anyway' }));
    await waitFor(() => expect(print.printBinTags).toHaveBeenLastCalledWith(IN_BINS.bin_tags, 'Bins-8', { anyway: true }));
    await waitFor(() => expect(screen.queryByText(/^Plaid flannel shirt: /)).not.toBeInTheDocument());

    // The page is left: the same. What did print is not said.
    api.actOnAttention.mockResolvedValue(NEW_PRICE);
    print.printPriceTags.mockResolvedValueOnce({ printed: 5, failed: 7, error: 'Tag print failed: out of paper' });
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    await lamp.findByRole('alert');
    page.rerender(dash(null));
    fireEvent.click(within(await screen.findByRole('alert')).getByRole('button', { name: 'Print again' }));
    await waitFor(() => expect(print.printPriceTags).toHaveBeenLastCalledWith(NEW_PRICE.labels.slice(5)));
  });

  it('Print asks how many also after an Undo that got no answer', async () => {
    api.getAttention.mockResolvedValue(listOf([MANY]));
    api.actOnAttention.mockResolvedValue({ ...NEW_PRICE, done: 45, old_price: '6.00', new_price: '4.00', labels: labels(45) });
    api.undoAttention.mockRejectedValueOnce({ isAxiosError: true, message: 'Network Error' });
    open();
    const many = await line(MANY);
    press(many, 'New Price $4');
    press(question(), 'New Price, no tags');
    await many.findByText('45 at $4.00');
    await faded();
    press(many, 'Undo');
    expect(await many.findByRole('alert')).toHaveTextContent('No answer. Try again.');
    press(many, 'Print');
    expect(question().getByText('45 price tags will print')).toBeInTheDocument();
    expect(print.printPriceTags).not.toHaveBeenCalled();
  });

  it('a New Price whose answer was lost: the second click says it was done and that no labels printed', async () => {
    api.actOnAttention.mockRejectedValueOnce({ isAxiosError: true, message: 'Network Error' })
      .mockRejectedValueOnce(refused(409, { code: 'GONE', detail: 'Someone already did this row.' }));
    open();
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    expect(await lamp.findByRole('alert')).toHaveTextContent('No answer. Try again.');
    press(lamp, 'New Price $9');
    expect(await lamp.findByText('Already done')).toBeInTheDocument();
    expect(lamp.getByRole('alert')).toHaveTextContent('Done, but no labels printed');
  });

  it('pages, picks and sorting go to the address and to the request; another filter starts at the top', async () => {
    api.getAttention.mockImplementation(async ({ start }: AttentionQuery) => listOf([LAMP, SHIRT], { count: 230, start }));
    open();
    await line(LAMP);
    asked({ start: 0 });
    expect(screen.getByText('1 to 100 of 230')).toBeInTheDocument();
    expect(screen.getByLabelText('Go to previous page')).toBeDisabled();

    fireEvent.click(screen.getByLabelText('Go to next page'));
    expect(address()).toBe('/retail/attention?start=100');
    expect(await screen.findByText('101 to 200 of 230')).toBeInTheDocument();
    asked({ start: 100 });
    fireEvent.click(screen.getByLabelText('Go to next page'));
    expect(await screen.findByText('201 to 230 of 230')).toBeInTheDocument();
    expect(screen.getByLabelText('Go to next page')).toBeDisabled();
    fireEvent.click(screen.getByLabelText('Go to previous page'));
    expect(address()).toBe('/retail/attention?start=100');

    fireEvent.click(within(screen.getByLabelText('Pick')).getByRole('button', { name: 'New Price 1' }));
    expect(address()).toBe('/retail/attention?pick=price');
    await waitFor(() => asked({ pick: 'price', start: 0 }));

    fireEvent.click(screen.getByText('Days'));
    expect(address()).toBe('/retail/attention?pick=price&sort=days');
    await waitFor(() => asked({ pick: 'price', sort: 'days', start: 0 }));
    fireEvent.click(screen.getByText('Days')); // back to the most money first
    expect(address()).toBe('/retail/attention?pick=price');
  });

  it('the next page skips none: rows done on this one have left the list', async () => {
    let count = 201;
    api.getAttention.mockImplementation(async ({ start }: AttentionQuery) => listOf(start ? [MANY] : [LAMP, SHIRT], { count, start }));
    open();
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    await lamp.findByText('12 at $9.00');
    count = 200;
    fireEvent.click(screen.getByLabelText('Go to next page'));
    expect(address()).toBe('/retail/attention?start=99');
    expect(await screen.findByText('100 to 199 of 200')).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText('Go to next page')); // one more is left
    expect(await screen.findByText('200 to 200 of 200')).toBeInTheDocument();
    expect(screen.getByLabelText('Go to next page')).toBeDisabled();
    fireEvent.click(screen.getByLabelText('Go to previous page'));
    expect(await screen.findByText('100 to 199 of 200')).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText('Go to previous page'));
    expect(address()).toBe('/retail/attention');
  });

  it('a page worked to its end: the next page has moved up into its place, so the same page loads again', async () => {
    const pageOne = Array.from({ length: 100 }, (_, i) => row({ key: `${i + 1}:15.00`, product_id: i + 1, title: `Lamp ${i + 1}` }));
    api.getAttention.mockResolvedValue(listOf(pageOne, { count: 230 }));
    api.actOnAttention.mockRejectedValue(refused(409, { code: 'GONE', detail: 'Someone already did this row.' }));
    open();
    await line(pageOne[0]);
    act(() => screen.getAllByText('New Price $9').forEach((button) => button.click()));
    await waitFor(() => expect(screen.getAllByText('Already done')).toHaveLength(100));
    api.getAttention.mockResolvedValue(listOf([MANY], { count: 130 }));
    fireEvent.click(screen.getByLabelText('Go to next page'));
    expect(address()).toBe('/retail/attention');
    expect(await line(MANY)).toBeTruthy();
    expect(screen.queryByText('Lamp 1')).not.toBeInTheDocument();
    expect(screen.getByText('1 to 100 of 130')).toBeInTheDocument();
  });

  it('while the list loads again its rows take no clicks: they move when it comes', async () => {
    let answer: (v: AttentionList) => void = () => {};
    open();
    const rows = (await screen.findByTestId(`attention-${LAMP.key}`)).parentElement!;
    expect(rows).not.toHaveStyle({ pointerEvents: 'none' });
    api.getAttention.mockReturnValueOnce(new Promise((ok) => { answer = ok; }));
    reload();
    await waitFor(() => expect(rows).toHaveStyle({ pointerEvents: 'none' }));
    answer(listOf([SHIRT]));
    await waitFor(() => expect(rows).not.toHaveStyle({ pointerEvents: 'none' }));
  });

  it('whatever was clicked, the next scan goes in the search box', async () => {
    api.getAttention.mockImplementation(async ({ start }: AttentionQuery) => listOf([MANY], { count: 230, start }));
    open();
    const many = await line(MANY);
    const click = (button: HTMLElement) => { button.focus(); fireEvent.click(button); };
    for (const name of ['Go to next page', 'Load the list again']) {
      click(screen.getByRole('button', { name }));
      await waitFor(() => expect(searchBox()).toHaveFocus());
      await line(MANY);
    }
    click(screen.getByText('Units', { selector: '[role=button]' }));
    await waitFor(() => expect(searchBox()).toHaveFocus());
    click(within(screen.getByLabelText('Pick')).getByRole('button', { name: 'New Price 1' }));
    await waitFor(() => expect(searchBox()).toHaveFocus());
    await line(MANY);
    click(many.getByRole('button', { name: 'New Price $4' }));
    click(question().getByRole('button', { name: 'Cancel' }));
    await faded();
    await waitFor(() => expect(searchBox()).toHaveFocus());
  });

  it('the categories, with their counts, go to the address and to the request', async () => {
    open('/retail/attention?start=100');
    await line(LAMP);
    fireEvent.mouseDown(screen.getByRole('combobox', { name: 'Category' }));
    const options = within(screen.getByRole('listbox')).getAllByRole('option');
    expect(options.map((o) => o.textContent)).toEqual(['All categories', 'Toys & games1,312', 'Apparel & accessories40']);
    fireEvent.click(options[1]);
    expect(address()).toBe('/retail/attention?category=Toys+%26+games');
    await waitFor(() => asked({ category: 'Toys & games', start: 0 }));
  });

  it('a scanned price tag is its SKU and goes at once; typed words go after a pause', async () => {
    open('/retail/attention?pick=bins&start=200');
    await line(LAMP);
    const box = screen.getByLabelText('Search');
    fireEvent.change(box, { target: { value: 'HTTPS://ECOTHRIFT.US/I/ITM0000007' } });
    fireEvent.keyDown(box, { key: 'Enter' });
    expect(box).toHaveValue('ITM0000007');
    expect(address()).toBe('/retail/attention?pick=bins&q=ITM0000007');
    await waitFor(() => asked({ q: 'ITM0000007', pick: 'bins', start: 0 }));

    fireEvent.change(box, { target: { value: 'brass la' } });
    expect(address()).toBe('/retail/attention?pick=bins&q=ITM0000007');
    fireEvent.change(box, { target: { value: 'brass lamp' } });
    await waitFor(() => asked({ q: 'brass lamp', pick: 'bins', start: 0 }));
    expect(box).toHaveValue('brass lamp');
    expect(api.getAttention).toHaveBeenCalledTimes(3); // never for the half-typed words
  });

  it('a scan after words that are still in the box counts alone', async () => {
    open('/retail/attention?q=Brass+table+lamp');
    await line(LAMP);
    for (const [text, sku] of [['Brass table lampITM0146867', 'ITM0146867'], ['ITM0146867ITM49TU3DL', 'ITM49TU3DL'],
      ['ITM49TU3DLHTTPS://ECOTHRIFT.US/I/ITM0000007', 'ITM0000007']]) {
      gun(text);
      expect(searchBox()).toHaveValue(sku);
      expect(address()).toBe(`/retail/attention?q=${sku}`);
      await waitFor(() => asked({ q: sku, start: 0 }));
    }
  });

  it('opens as the address says; what it does not know is left out', async () => {
    open('/retail/attention?q=lamp&category=Toys&pick=price&sort=units&start=100');
    await line(LAMP);
    asked({ q: 'lamp', category: 'Toys', pick: 'price', sort: 'units', start: 100 });
    expect(screen.getByLabelText('Search')).toHaveValue('lamp');
    expect(screen.getByRole('combobox', { name: 'Category' })).toHaveTextContent('Toys');
    open('/retail/attention?pick=other&sort=cost&start=x');
    await waitFor(() => asked({ start: 0 }));
  });

  it('a list loaded again shows the row as the server has it', async () => {
    open();
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    await waitFor(() => expect(lamp.getByRole('button', { name: 'Undo' })).toBeEnabled());
    await new Promise((r) => setTimeout(r, 5));
    api.getAttention.mockResolvedValue(listOf([LAMP], { totals: { units: 1, products: 1, money: '14.00', done_today: 61 } }));
    fireEvent.click(screen.getByRole('button', { name: 'Load the list again' }));
    expect(await screen.findByText('61')).toBeInTheDocument();
    expect((await line(LAMP)).getByRole('button', { name: 'New Price $9' })).toBeEnabled();
  });

  it('Done today counts a row once when the list was asked for while it was being done', async () => {
    let done: (v: AttentionDone) => void = () => {};
    let list: (v: AttentionList) => void = () => {};
    open();
    const lamp = await line(LAMP);
    api.actOnAttention.mockReturnValueOnce(new Promise((ok) => { done = ok; }));
    press(lamp, 'New Price $9');
    api.getAttention.mockReturnValueOnce(new Promise((ok) => { list = ok; }));
    await new Promise((r) => setTimeout(r, 5));
    reload();
    await new Promise((r) => setTimeout(r, 5));
    done(NEW_PRICE);
    await lamp.findByText('12 at $9.00');
    await new Promise((r) => setTimeout(r, 5));
    list(listOf([LAMP, SHIRT], { totals: { units: 29800, products: 7503, money: '412200.00', done_today: 48 } }));
    expect(await screen.findByText('29,800')).toBeInTheDocument();
    expect(screen.getByText('48')).toBeInTheDocument();
  });

  it('coming back to the page loads the list again: a row done before is never shown as not done', async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 30_000 } } });
    const page = open('/retail/attention', client);
    const lamp = await line(LAMP);
    press(lamp, 'New Price $9');
    await lamp.findByText('12 at $9.00');
    page.unmount();
    await waitFor(() => expect(client.getQueryCache().getAll()).toHaveLength(0));
    api.getAttention.mockResolvedValue(listOf([SHIRT]));
    open('/retail/attention', client);
    expect(screen.queryByTestId(`attention-${LAMP.key}`)).not.toBeInTheDocument();
    await line(SHIRT);
    expect(api.getAttention).toHaveBeenCalledTimes(2);
  });

  it('nothing to do, nothing found, and a list that does not load', async () => {
    api.getAttention.mockResolvedValueOnce(listOf([])).mockResolvedValueOnce(listOf([])).mockRejectedValueOnce(new Error('down'));
    open();
    expect(await screen.findByText('Nothing needs attention')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /^THE BINS/ }));
    expect(await screen.findByText('Nothing found here')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /^New Price/ }));
    expect(await screen.findByText('The list did not load.')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    await line(LAMP);
  });

  it('a phone gets cards with the same facts and buttons, and no keyboard after a tap', async () => {
    setWidth(375);
    open();
    const lamp = await line(LAMP);
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
    for (const text of ['Units', 'Price', 'Retail', 'Days', 'Sold 90d', '10', 'of 12', '$14.00', '$28.00', '41', LAMP.pick!.why]) {
      expect(lamp.getByText(text)).toBeInTheDocument();
    }
    print.printPriceTags.mockRejectedValue(new TypeError('Failed to fetch'));
    press(lamp, 'New Price $9');
    expect(await lamp.findByText('12 at $9.00')).toBeInTheDocument();
    expect(await lamp.findByRole('alert')).toBeInTheDocument();
    expect(lamp.getByRole('button', { name: 'Print again' })).toBeEnabled();
    await new Promise((r) => setTimeout(r, 5));
    expect(screen.getByLabelText('Search')).not.toHaveFocus();
    // A list that does not load is said on its button: words would push the four numbers together.
    api.getAttention.mockRejectedValueOnce(new Error('down'));
    reload();
    expect(await screen.findByTitle('Did not load. Load the list again')).toBeInTheDocument();
    expect(screen.queryByText('Did not load')).not.toBeInTheDocument();
  });
});
