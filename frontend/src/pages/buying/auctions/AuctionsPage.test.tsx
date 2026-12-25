import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { DailyBuying, LiveLots, Lot, LotDetail } from '../../../types/buying.types';
import AuctionsPage from './AuctionsPage';
import { withMarks } from './lots';
import { detail, lot, roughLot } from './testLots';

const api = vi.hoisted(() => ({
  fetchLiveLots: vi.fn(), fetchLotDetail: vi.fn(), fetchLotNow: vi.fn(), patchLotMarks: vi.fn(), dropManifest: vi.fn(),
  fetchDailyBuying: vi.fn(), startDailyBuying: vi.fn(), postManifestRequest: vi.fn(), fetchLotOfListing: vi.fn(), deleteLotManifest: vi.fn(),
  postFreightQuote: vi.fn(),
}));
const phone = vi.hoisted(() => ({ on: false }));
const owner = vi.hoisted(() => ({ on: true }));
const snack = vi.hoisted(() => vi.fn());
const unsnack = vi.hoisted(() => vi.fn());
vi.mock('../../../api/buying.api', () => api);
vi.mock('../../../hooks/useAuth', () => ({ useAuth: () => ({ user: { id: 1, is_superuser: owner.on } }) }));
vi.mock('../../../hooks/useIsMobileLayout', () => ({ useIsMobileLayout: () => phone.on }));
vi.mock('../../../components/layout/PageHead', () => ({ PageHead: ({ children }: { children?: React.ReactNode }) => <header>{children}</header> }));
vi.mock('notistack', () => ({ useSnackbar: () => ({ enqueueSnackbar: snack, closeSnackbar: unsnack }) }));

const later = (minutes: number) => new Date(Date.now() + minutes * 60_000).toISOString();
const live = (id: number, minutes: number, over: Partial<Lot> = {}) => lot(id, { ends: later(minutes), seen: later(-3), ...over });

const daily: DailyBuying = {
  run: {
    id: 1, trigger: 'daily', started_at: later(-300), finished_at: later(-290), running: false,
    steps: [
      { name: 'orders', status: 'needs_login', text: 'Needs a login', notes: [] }, { name: 'prep', status: 'ok', text: 'Nothing waiting', notes: [] },
      { name: 'manifests', status: 'needs_login', text: '4 wanted', notes: [] }, { name: 'lots', status: 'ok', text: '142 priced', notes: [] },
    ],
  },
  login: { connected: false, expires_at: null } as DailyBuying['login'],
  off: false,
  calls: { off: false, paused_until: null },
};

let lots: Lot[];
let ended: Lot[];
const page = (): LiveLots => ({
  generated_at: later(0), last_listed_at: later(-3), lots, ended, contract_count: 0,
  categories: [{ name: 'Sports & outdoors', short: 'Sports', lots: 3, week: 160, weeks: 5 } as LiveLots['categories'][number]],
});

let where = '';
let goBack: () => void;
function Where() {
  const at = useLocation();
  const navigate = useNavigate();
  where = `${at.pathname}${at.search}`;
  goBack = () => navigate(-1);
  return null;
}

/** He came from the dashboard. */
function open(path = '/buying/auctions') {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter initialEntries={['/dashboard', path]} initialIndex={1}>
        <Where />
        <Routes><Route path="/buying/auctions/:id?" element={<AuctionsPage />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

/** The lots in the list, top to bottom. */
const rows = () => screen.getAllByRole('link').filter((a) => /^Lot \d/.test(a.textContent ?? '')).map((a) => a.textContent);
/** The server: it keeps his marks, as the real one does. */
let opened: LotDetail;
const answer = (d: LotDetail) => { opened = d; };
const marksSaved = (id: number, marks: object) => waitFor(() => expect(api.patchLotMarks).toHaveBeenCalledWith(id, marks));
/** Try again on the newest "Not saved" message. */
const tryAgain = () => {
  const { action, key } = snack.mock.calls[snack.mock.calls.length - 1][1] as { key: string; action: (key: string) => React.ReactNode };
  const message = render(<>{action(key)}</>);
  fireEvent.click(message.getByText('Try again'));
  message.unmount();
};
/** He goes to another tab of the browser, or comes back. */
const look = (at: 'hidden' | 'visible') => {
  Object.defineProperty(document, 'visibilityState', { configurable: true, value: at });
  act(() => { document.dispatchEvent(new Event('visibilitychange')); });
};

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  snack.mockReset();
  unsnack.mockReset();
  localStorage.clear();
  phone.on = false;
  owner.on = true;
  lots = [live(1, 300), live(2, 60 * 30, { my_max: 6000, mine: true }), roughLot(3, { ends: later(90), seen: later(-3), short: false })];
  ended = [];
  api.fetchLiveLots.mockImplementation(async () => page());
  api.fetchDailyBuying.mockResolvedValue(daily);
  api.patchLotMarks.mockImplementation(async (id: number, marks) => {
    lots = lots.map((x) => (x.id === id ? withMarks(x, marks) : x));
    if (opened.lot.id === id) opened = { ...opened, lot: withMarks(opened.lot, marks) };
  });
  api.fetchLotDetail.mockImplementation(async () => opened);
  api.fetchLotNow.mockImplementation(async () => ({ lot: opened.lot, money: opened.money, pricing: opened.pricing, odds: opened.odds, live: opened.live }));
  answer(detail({ lot: live(1, 300) }));
  Object.defineProperty(HTMLElement.prototype, 'offsetHeight', { configurable: true, value: 600 });
  Object.defineProperty(HTMLElement.prototype, 'offsetWidth', { configurable: true, value: 900 });
  Object.defineProperty(HTMLElement.prototype, 'clientWidth', { configurable: true, value: 900 });
  HTMLElement.prototype.scrollTo = vi.fn() as unknown as typeof HTMLElement.prototype.scrollTo;
});

describe('the list', () => {
  it('shows the shortlist by closing time, and every view with its count', async () => {
    open();
    await screen.findByText('Lot 1');
    expect(rows()).toEqual(['Lot 1', 'Lot 2']);
    expect(screen.getAllByRole('tab').map((tab) => tab.textContent)).toEqual(['Shortlist2', 'Mine1', 'All3']);
    fireEvent.click(screen.getByRole('tab', { name: /^All/ }));
    await waitFor(() => expect(rows()).toEqual(['Lot 3', 'Lot 1', 'Lot 2']));
    expect(where).toBe('/buying/auctions?view=all');
  });

  it("shows a manifest's max, his own max, and a rough one with ~", async () => {
    open('/buying/auctions?view=all');
    await screen.findByText('Lot 1');
    expect(screen.getByText('$6,070').className).toContain('firm');
    expect(screen.getByText('$6,000').className).toContain('his');
    expect(screen.getByText('~$14k').className).toContain('rough');
  });

  it('strikes a lot he passes through, in its place, with the way back beside it', async () => {
    open();
    await screen.findByText('Lot 1');
    fireEvent.click(screen.getAllByRole('button', { name: 'Pass' })[0]);
    await marksSaved(1, { passed: true });
    const back = await screen.findByRole('button', { name: 'Bring back' });
    expect(rows()).toEqual(['Lot 1', 'Lot 2']);
    expect(back.closest('tr')?.className).toContain('passed');
    fireEvent.click(back);
    await marksSaved(1, { passed: false });
  });

  it('copies the max and opens B-Stock from a row, only where there is one to bid', async () => {
    const write = vi.fn(async () => undefined);
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: write } });
    lots = [live(1, 300), roughLot(3, { ends: later(90), seen: later(-3) }), live(4, 200, { price: 7000 })];
    open();
    await screen.findByText('Lot 1');
    const links = screen.getAllByRole('link', { name: /on B-Stock$/ });
    expect(links.map((a) => a.getAttribute('aria-label'))).toEqual(['Bid $6,070 on B-Stock']);
    fireEvent.click(links[0]);
    expect(write).toHaveBeenCalledWith('6070');
    expect(where).toBe('/buying/auctions');
    expect(api.patchLotMarks).not.toHaveBeenCalled();
  });

  it('keeps rows where they are when prices move', async () => {
    open();
    await screen.findByText('Lot 1');
    lots = [live(2, 5, { my_max: 6000, mine: true, price: 2222 }), live(1, 300), live(9, 20)];
    fireEvent.click(screen.getAllByRole('button', { name: 'Watch' })[0]); // any mark reads the list again
    await screen.findByText('$2,222');
    expect(rows()).toEqual(['Lot 1', 'Lot 2', 'Lot 9']);
  });

  it('is built from the new lots when he comes back after a while, and read at once after a moment', async () => {
    open();
    await screen.findByText('Lot 1');
    look('hidden');
    lots = [live(9, 20), live(1, 300, { price: 1777 })];
    look('visible');
    await screen.findByText('$1,777');
    expect(rows()).toEqual(['Lot 1', 'Lot 2', 'Lot 9']); // away for a moment: every row stays
    look('hidden');
    const real = Date.now;
    vi.spyOn(Date, 'now').mockImplementation(() => real() + 10 * 60_000);
    look('visible');
    await waitFor(() => expect(rows()).toEqual(['Lot 9', 'Lot 1']));
    // The PC slept and wakes before its network: the first read fails, the next one builds the list.
    look('hidden');
    vi.mocked(Date.now).mockImplementation(() => real() + 20 * 60_000);
    const calls = api.fetchLiveLots.mock.calls.length;
    api.fetchLiveLots.mockRejectedValueOnce(new Error('down'));
    look('visible');
    await waitFor(() => expect(api.fetchLiveLots.mock.calls.length).toBe(calls + 1));
    lots = [live(8, 40), live(9, 45)];
    look('visible');
    await waitFor(() => expect(rows()).toEqual(['Lot 8', 'Lot 9']));
    vi.mocked(Date.now).mockRestore();
  });

  it('says so when the lots do not load', async () => {
    api.fetchLiveLots.mockRejectedValue(new Error('down'));
    open();
    await screen.findByText('The lots did not load');
  });

  it('opens a pasted B-Stock link, and says so when the lot is not in Dash', async () => {
    open();
    await screen.findByText('Lot 1');
    const search = screen.getByRole('textbox', { name: /Search lots/ });
    api.fetchLotOfListing.mockResolvedValueOnce(null);
    fireEvent.change(search, { target: { value: 'https://bstock.com/buy/listings/details/ffffffffffffffffffffffff' } });
    await waitFor(() => expect(snack).toHaveBeenCalledWith('That lot is not in Dash', expect.anything()));
    expect(api.fetchLotOfListing).toHaveBeenCalledWith('ffffffffffffffffffffffff');
    fireEvent.change(search, { target: { value: lots[1].url } });
    await waitFor(() => expect(where).toBe('/buying/auctions/2'));
    expect(api.fetchLotOfListing).toHaveBeenCalledTimes(1); // on the page: nothing to ask
  });

  it('opens a pasted link of a lot that is no longer on the page', async () => {
    open();
    await screen.findByText('Lot 1');
    api.fetchLotOfListing.mockResolvedValue(77);
    fireEvent.change(screen.getByRole('textbox', { name: /Search lots/ }), { target: { value: 'eeeeeeeeeeeeeeeeeeeeeeee' } });
    await waitFor(() => expect(where).toBe('/buying/auctions/77'));
  });

  it('puts a mark back when Dash says no, with its reason', async () => {
    api.patchLotMarks.mockRejectedValue({ response: { status: 400, data: { detail: 'This lot closed.' } } });
    open();
    await screen.findByText('Lot 1');
    fireEvent.click(screen.getAllByRole('button', { name: 'Pass' })[0]);
    await waitFor(() => expect(snack).toHaveBeenCalledWith('This lot closed.', { variant: 'error' }));
    expect(api.patchLotMarks).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Bring back' })).toBeNull());
  });

  it('sends a mark again when Dash does not answer, then lets him', async () => {
    open();
    await screen.findByText('Lot 1');
    api.patchLotMarks.mockRejectedValue(new Error('Network Error'));
    vi.useFakeTimers({ shouldAdvanceTime: true });
    fireEvent.click(screen.getAllByRole('button', { name: 'Pass' })[0]);
    await act(() => vi.advanceTimersByTimeAsync(5_000));
    vi.useRealTimers();
    expect(api.patchLotMarks).toHaveBeenCalledTimes(3);
    expect(snack).toHaveBeenCalledWith('Not saved: Lot 1', expect.anything());
    api.patchLotMarks.mockResolvedValue(undefined);
    tryAgain();
    await waitFor(() => expect(api.patchLotMarks).toHaveBeenCalledTimes(4));
    expect(api.patchLotMarks).toHaveBeenLastCalledWith(1, { passed: true });
  });

  it('never puts an old number over a newer one: Try again sends the last he typed', async () => {
    open('/buying/auctions/1');
    const max = await within(await screen.findByRole('dialog')).findByRole('textbox', { name: 'Your max' }) as HTMLInputElement;
    const type = (value: string) => {
      fireEvent.change(max, { target: { value } });
      fireEvent.keyDown(max, { key: 'Enter' });
    };
    api.patchLotMarks.mockRejectedValue(new Error('Network Error'));
    vi.useFakeTimers({ shouldAdvanceTime: true });
    type('9000');
    await act(() => vi.advanceTimersByTimeAsync(1_000));
    type('6000');
    await act(() => vi.advanceTimersByTimeAsync(12_000));
    vi.useRealTimers();
    // Neither went in: one message, and the box shows what Dash has.
    expect(snack).toHaveBeenCalledTimes(1);
    expect(snack.mock.calls[0][1]).not.toHaveProperty('autoHideDuration');
    await waitFor(() => expect(max.value).toBe('$6,070'));
    api.patchLotMarks.mockResolvedValue(undefined);
    tryAgain();
    await waitFor(() => expect(api.patchLotMarks).toHaveBeenLastCalledWith(1, { max_bid: 6000 }));
    // A newer number that did go in answers the message.
    unsnack.mockReset();
    type('5000');
    await waitFor(() => expect(unsnack).toHaveBeenCalledWith((snack.mock.calls[0][1] as { key: string }).key));
    tryAgain();
    await waitFor(() => expect(api.patchLotMarks).toHaveBeenLastCalledWith(1, { max_bid: 5000 }));
  });

  it('says Checking past the end of a lot of his, and Closed when B-Stock does', async () => {
    lots = [live(2, -1, { my_max: 6000, mine: true }), live(4, 200, { my_max: 2000, mine: true }), live(5, 300, { mine: true, freight: null, max: null, top_landed: null, top_profit: null })];
    open('/buying/auctions?view=mine');
    await screen.findByText('Checking');
    // Two lots could still be his; the one with no freight has no cost to add.
    expect(screen.getByText('All 2 won').closest('tr')?.textContent).toBe('All 2 won$8,000$14,184$7,016');
    lots = lots.slice(1);
    ended = [live(2, -1, { my_max: 6000, mine: true, closed: true })];
    fireEvent.click(screen.getAllByRole('button', { name: 'Pass' })[2]); // any mark reads the list again
    await waitFor(() => expect(screen.queryByText('Checking')).toBeNull());
    expect(screen.getAllByText('Closed').length).toBeGreaterThan(0);
  });

  it('says ~ on a total with a guess in it', async () => {
    lots = [live(2, 60, { my_max: 6000, mine: true }), roughLot(3, { ends: later(90), seen: later(-3), mine: true })];
    open('/buying/auctions?view=mine');
    const row = (await screen.findByText('All 2 won')).closest('tr');
    expect(row?.textContent).toBe('All 2 won~$20k~$14k~$7.0k');
  });

  it('records Won or Lost for a lot of his that closed', async () => {
    ended = [live(7, -120, { my_max: 3000, mine: true })];
    open('/buying/auctions?view=mine');
    await screen.findByText('Closed');
    fireEvent.click(screen.getByRole('button', { name: 'Won' }));
    await marksSaved(7, { result: 'won' });
  });

  it('asks nothing about a lot B-Stock cancelled', async () => {
    ended = [live(7, -120, { my_max: 3000, mine: true, closed: true, cancelled: true })];
    open('/buying/auctions?view=mine');
    await screen.findByText('Cancelled');
    expect(screen.queryByRole('button', { name: 'Won' })).toBeNull();
  });

  it('says when the daily round stopped before its end', async () => {
    api.fetchDailyBuying.mockResolvedValue({ ...daily, run: { ...daily.run, finished_at: null } });
    open();
    await screen.findByText('Lot 1');
    fireEvent.click(screen.getByRole('button', { name: /^B-Stock/ }));
    await screen.findByText('Stopped');
  });

  it('says why its prices are old', async () => {
    api.fetchDailyBuying.mockResolvedValue({ ...daily, calls: { off: true, paused_until: null } });
    lots = lots.map((lot) => ({ ...lot, seen: later(-300) }));
    open();
    fireEvent.click(await screen.findByRole('button', { name: 'B-Stockswitched off' }));
    expect(await screen.findByText('5h ago, switched off')).toBeTruthy();
  });

  it('says how long B-Stock keeps us out', async () => {
    api.fetchDailyBuying.mockResolvedValue({ ...daily, calls: { off: false, paused_until: later(20) } });
    open();
    await screen.findByText('Lot 1');
    fireEvent.click(screen.getByRole('button', { name: /^B-Stock/ }));
    expect(await screen.findByText(/^3 min ago, paused to \d+:\d\d [AP]M$/)).toBeTruthy();
  });

  it('says what did not go in, and when the daily round is switched off', async () => {
    const orders = { name: 'orders', status: 'failed', text: '1 order added, 1 not added', notes: ['C5TC0-BAD-0001: Purchase is missing.'] } as const;
    api.fetchDailyBuying.mockResolvedValue({ ...daily, off: true, run: { ...daily.run, steps: [{ ...orders, notes: [...orders.notes] }] } });
    open();
    await screen.findByText('Lot 1');
    fireEvent.click(screen.getByRole('button', { name: /^B-Stock/ }));
    await screen.findByText('1 order added, 1 not added');
    expect(screen.getByText('C5TC0-BAD-0001: Purchase is missing.')).toBeTruthy();
    expect(screen.getByText('Daily round off')).toBeTruthy();
    // It says so before he opens it, too.
    expect(screen.getByText('problem')).toBeTruthy();
  });

  it('links what the round made, and dates what an earlier one found', async () => {
    const po = { id: 31, order_number: 'TRGET-ABC-1234' };
    api.fetchDailyBuying.mockResolvedValue({ ...daily, run: { ...daily.run, steps: [
      { name: 'orders', status: 'needs_login', text: '1 order added', notes: [], orders: [po], at: later(-60 * 24 * 10) },
      { name: 'prep', status: 'ok', text: '2 trucks preprocessed', notes: [], orders: [po, { id: 32, order_number: 'TRGET-ABC-1235' }] },
    ] } });
    open();
    await screen.findByText('Lot 1');
    fireEvent.click(screen.getByRole('button', { name: /^B-Stock/ }));
    expect((await screen.findByRole('link', { name: 'TRGET-ABC-1234' })).getAttribute('href')).toBe('/inventory/orders/31');
    expect(screen.getByRole('link', { name: 'Open' }).getAttribute('href')).toBe('/prep/steps');
    expect(screen.getByText(/^1 order added, [A-Z][a-z]{2} \d+$/)).toBeTruthy();
  });

  it('copies the bookmark address, for a phone that cannot drag it', async () => {
    const write = vi.fn(async (_text: string) => undefined);
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: write } });
    open();
    await screen.findByText('Lot 1');
    fireEvent.click(screen.getByRole('button', { name: /^B-Stock/ }));
    fireEvent.click(await screen.findByText('Send to Eco-Thrift'));
    await waitFor(() => expect(snack).toHaveBeenCalledWith('Bookmark address copied', expect.anything()));
    expect(write.mock.calls[0][0]).toMatch(/^javascript:/);
  });
});

describe('the lot window', () => {
  it('opens from a row with the arithmetic, the lines and what each price rests on', async () => {
    open();
    fireEvent.click(await screen.findByText('Lot 1'));
    const box = await screen.findByRole('dialog');
    await within(box).findByText('Heated vest');
    expect(where).toBe('/buying/auctions/1');
    expect(within(box).getByText('This item, 50 sold')).toBeTruthy();
    expect(within(box).getByText('Costco Sports')).toBeTruthy();
    expect((within(box).getByRole('textbox', { name: 'Your max' }) as HTMLInputElement).value).toBe('$6,070');
    expect(within(box).getByText('3 lines')).toBeTruthy();
    expect(within(box).getAllByText('14,200').length).toBe(3); // the receipt, All, and under the lines
    // The lines of what we sold before.
    fireEvent.click(within(box).getByRole('button', { name: /^This item/ }));
    await waitFor(() => expect(within(box).queryByText('Tent')).toBeNull());
    expect(within(box).getByText('Heated vest')).toBeTruthy();
    // The lots behind the likely close, with what each comes to on this one.
    fireEvent.click(within(box).getByRole('tab', { name: 'Similar lots' }));
    const bikes = (await within(box).findByTitle('3 Pallets of Bikes')).closest('.line') as HTMLElement;
    expect([...bikes.children].slice(3).map((x) => x.textContent)).toEqual(['$20,000', '~$2.0k', '10.0%', '~$3.5k']);
  });

  it('tries a bid as he types and saves it as his max on Enter', async () => {
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    const max = await within(box).findByRole('textbox', { name: 'Your max' });
    fireEvent.change(max, { target: { value: '4k' } });
    expect(within(box).getAllByText('Try').length).toBe(3); // the box, the receipt's column, the mark among the closes
    expect(within(box).getByText('4,960')).toBeTruthy(); // 4,000 x 1.03 + 840
    fireEvent.keyDown(max, { key: 'Enter' });
    await marksSaved(1, { max_bid: 4000 });
    expect(await within(box).findByRole('button', { name: 'Clear' })).toBeTruthy();
    expect(document.activeElement).toBe(within(box).getByRole('textbox', { name: 'Note' }));
  });

  it('puts the old number back on Esc and stays open', async () => {
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    const max = await within(box).findByRole('textbox', { name: 'Your max' }) as HTMLInputElement;
    fireEvent.change(max, { target: { value: '9999' } });
    fireEvent.keyDown(max, { key: 'Escape' });
    expect(max.value).toBe('$6,070');
    expect(where).toBe('/buying/auctions/1');
    await waitFor(() => expect([max.selectionStart, max.selectionEnd]).toEqual([0, 6])); // the next digit starts a new number
  });

  it('selects a new max that comes while he is in the box, so his digits replace it', async () => {
    const full = opened;
    lots = [live(1, 300, { rough: true, max: 13642 })];
    answer(detail({ lot: lots[0], summary: null, lines: { cols: [], rows: [] }, pricing: true }));
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    const max = await within(box).findByRole('textbox', { name: 'Your max' }) as HTMLInputElement;
    expect(document.activeElement).toBe(max);
    lots = [live(1, 300)];
    answer(full);
    look('visible'); // or the next minute
    await waitFor(() => expect(max.value).toBe('$6,070'));
    await waitFor(() => expect([max.selectionStart, max.selectionEnd]).toEqual([0, 6]));
  });

  it('leaves a number he is halfway through as it is when he comes back from another tab', async () => {
    open('/buying/auctions/1');
    const max = await within(await screen.findByRole('dialog')).findByRole('textbox', { name: 'Your max' }) as HTMLInputElement;
    const rest = () => act(() => new Promise<void>((resolve) => { window.setTimeout(resolve, 20); }));
    await rest();
    fireEvent.change(max, { target: { value: '55' } });
    fireEvent.focus(max); // the window is his again
    await rest();
    expect([max.value, max.selectionStart, max.selectionEnd]).toEqual(['55', 2, 2]);
  });

  it('never bids what is not a number, or is over the retail', async () => {
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    const max = await within(box).findByRole('textbox', { name: 'Your max' });
    for (const slip of ['5500.', '$6,070700', '900700']) {
      fireEvent.change(max, { target: { value: slip } });
      expect(within(box).getByRole('link', { name: 'Open on B-Stock' })).toBeTruthy();
      expect(within(box).queryByRole('link', { name: /^Bid/ })).toBeNull();
      expect((within(box).getByRole('button', { name: 'Set max' }) as HTMLButtonElement).disabled).toBe(true);
      fireEvent.keyDown(max, { key: 'Enter' });
    }
    expect(api.patchLotMarks).not.toHaveBeenCalled();
    fireEvent.change(max, { target: { value: '5500' } });
    expect(within(box).getByRole('link', { name: 'Bid $5,500 on B-Stock' })).toBeTruthy();
  });

  it('gives him the arrows once he clicks in the max box', async () => {
    open();
    fireEvent.click(await screen.findByText('Lot 1'));
    const max = await within(await screen.findByRole('dialog')).findByRole('textbox', { name: 'Your max' });
    fireEvent.click(max);
    fireEvent.keyDown(max, { key: 'ArrowRight' });
    expect(where).toBe('/buying/auctions/1');
    fireEvent.blur(max);
    fireEvent.keyDown(document.body, { key: 'ArrowRight' });
    await waitFor(() => expect(where).toBe('/buying/auctions/2'));
  });

  it('keeps a note he was typing when Esc closes the lot', async () => {
    open('/buying/auctions/1');
    const note = await within(await screen.findByRole('dialog')).findByRole('textbox', { name: 'Note' });
    fireEvent.change(note, { target: { value: 'Ask about freight' } });
    fireEvent.keyDown(note, { key: 'Escape' });
    await waitFor(() => expect(where).toBe('/buying/auctions'));
    await marksSaved(1, { buyer_notes: 'Ask about freight' });
  });

  it('keeps a freight he was typing when he goes back', async () => {
    open();
    fireEvent.click(await screen.findByText('Lot 1'));
    const freight = await within(await screen.findByRole('dialog')).findByRole('textbox', { name: 'Freight' });
    fireEvent.focus(freight);
    fireEvent.change(freight, { target: { value: '912' } });
    act(() => goBack());
    await waitFor(() => expect(where).toBe('/buying/auctions'));
    await marksSaved(1, { freight: 912 });
  });

  it('follows the list to a newer price', async () => {
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    await within(box).findByRole('textbox', { name: 'Your max' });
    lots = [live(1, 300, { price: 2345, seen: later(0) }), lots[1]];
    answer(detail({ lot: lots[0] }));
    look('visible');
    await within(box).findByText('$2,345');
  });

  it('asks again by itself for a lot that did not load', async () => {
    api.fetchLotDetail.mockRejectedValueOnce(new Error('down'));
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    vi.useFakeTimers({ shouldAdvanceTime: true });
    await within(box).findByText('This lot did not load');
    await act(() => vi.advanceTimersByTimeAsync(16_000));
    vi.useRealTimers();
    await within(box).findByText('Heated vest');
  });

  it('takes the lines of a wrong file off, on the second tap', async () => {
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    fireEvent.click(await within(box).findByRole('button', { name: 'Remove manifest' }));
    expect(api.deleteLotManifest).not.toHaveBeenCalled();
    lots = [live(1, 300, { rough: true, max: 13642, manifest: 'none' }), lots[1]];
    answer(detail({ lot: lots[0], summary: null, lines: { cols: [], rows: [] } }));
    api.deleteLotManifest.mockResolvedValue(undefined);
    fireEvent.click(await screen.findByRole('menuitem', { name: 'Remove 3 lines' }));
    await waitFor(() => expect(api.deleteLotManifest.mock.calls[0][0]).toBe(1));
    await within(box).findByText('Drop the manifest');
  });

  it('has a dash where a lot without a retail has no number', async () => {
    lots = [roughLot(3, { ends: later(90), seen: later(-3), retail: null, sells_for: null, max: null })];
    answer(detail({ lot: lots[0], summary: null, lines: { cols: [], rows: [] } }));
    open('/buying/auctions/3?view=all');
    const box = await screen.findByRole('dialog');
    await within(box).findByText('From the title');
    expect(box.textContent).not.toContain('~$0');
    expect(box.textContent).not.toMatch(/~0(?!\d)/);
  });

  it('is one step in the history, however many lots he looks at', async () => {
    open('/buying/auctions?view=all');
    fireEvent.click(await screen.findByRole('link', { name: 'Lot 1' }));
    const box = await screen.findByRole('dialog');
    fireEvent.click(within(box).getByRole('button', { name: 'Next lot' }));
    await waitFor(() => expect(where).toBe('/buying/auctions/2?view=all'));
    fireEvent.click(within(box).getByRole('button', { name: 'Close' }));
    await waitFor(() => expect(where).toBe('/buying/auctions?view=all'));
    act(() => goBack());
    await waitFor(() => expect(where).toBe('/dashboard'));
  });

  it('shows the lines as soon as they are priced, whoever says it first', async () => {
    const full = opened;
    answer(detail({ lot: live(1, 300, { rough: true, max: 13642 }), summary: null, lines: { cols: [], rows: [] }, pricing: true }));
    // The price is read from B-Stock while Dash prices the lines: its answer is the first to know.
    api.fetchLotNow.mockImplementation(async () => {
      answer(full);
      return { lot: full.lot, money: full.money, pricing: false, odds: full.odds, live: true };
    });
    open('/buying/auctions/1');
    await within(await screen.findByRole('dialog')).findByText('Heated vest');
  });

  it('shows a manifest that came while the lot was open', async () => {
    const full = opened;
    lots = [live(1, 300, { rough: true, max: 13642, manifest: 'none' })];
    answer(detail({ lot: lots[0], summary: null, lines: { cols: [], rows: [] } }));
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    await within(box).findByText('Drop the manifest');
    lots = [live(1, 300)];
    answer(full);
    look('visible'); // or the next minute
    await within(box).findByText('Heated vest');
  });

  it('reads the price at once when he is back from B-Stock near the end', async () => {
    answer(detail({ lot: live(1, 12) }));
    open('/buying/auctions/1');
    await within(await screen.findByRole('dialog')).findByRole('textbox', { name: 'Your max' });
    await waitFor(() => expect(api.fetchLotNow).toHaveBeenCalledTimes(1));
    look('hidden');
    look('visible');
    await waitFor(() => expect(api.fetchLotNow).toHaveBeenCalledTimes(2));
  });

  it('bids his number on B-Stock: copied, and kept as his max', async () => {
    const write = vi.fn(async () => undefined);
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: write } });
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    const go = await within(box).findByRole('link', { name: 'Bid $6,070 on B-Stock' });
    expect(go.getAttribute('href')).toBe(lots[0].url);
    fireEvent.click(go);
    expect(write).toHaveBeenCalledWith('6070');
    await marksSaved(1, { max_bid: 6070 });
  });

  it('has no number to bid once the price is past it', async () => {
    answer(detail({ lot: live(1, 300, { price: 7000 }) }));
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    await within(box).findByRole('link', { name: 'Open on B-Stock' });
    expect(within(box).queryByRole('link', { name: /^Bid/ })).toBeNull();
  });

  it('keeps the bid button past the end until B-Stock says closed', async () => {
    answer(detail({ lot: live(1, -1) }));
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    await within(box).findByRole('link', { name: 'Bid $6,070 on B-Stock' });
    expect(within(box).getAllByText('Checking').length).toBe(2); // the clock and its tab
  });

  it('offers Buy now only at a price the lot is worth', async () => {
    answer(detail({ lot: live(1, 300, { buy_now: true, buy_now_ends: later(100), price: 5000, likely: null }) }));
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    await within(box).findByRole('link', { name: 'Buy now $5,000 on B-Stock' });
    const max = within(box).getByRole('textbox', { name: 'Your max' });
    fireEvent.change(max, { target: { value: '4000' } });
    expect(within(box).getByRole('link', { name: 'Open on B-Stock' })).toBeTruthy();
    expect(within(box).queryByRole('link', { name: /^B(uy|id)/ })).toBeNull();
  });

  it('keeps the lots he opened as tabs, and the arrows walk the list', async () => {
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    await within(box).findByRole('textbox', { name: 'Your max' });
    answer(detail({ lot: lots[1] }));
    fireEvent.click(within(box).getByRole('button', { name: 'Next lot' }));
    await waitFor(() => expect(where).toBe('/buying/auctions/2'));
    expect(within(box).getByRole('button', { name: 'Costco · Lot 1' })).toBeTruthy();
    const tab = await within(box).findByRole('button', { name: 'Costco · Lot 2' });
    expect(tab.nextElementSibling?.textContent).toMatch(/^1d /); // the time left on the tab
    // A late bid moves the end of the one he is not on: the list knows.
    lots = [live(1, 8), lots[1]];
    look('visible');
    await waitFor(() => expect(within(box).getByRole('button', { name: 'Costco · Lot 1' }).nextElementSibling?.textContent).toMatch(/^[78] min$/));
    fireEvent.click(within(box).getByRole('button', { name: 'Close Costco · Lot 2' }));
    await waitFor(() => expect(where).toBe('/buying/auctions/1'));
    fireEvent.click(within(box).getByRole('button', { name: 'Close' }));
    await waitFor(() => expect(where).toBe('/buying/auctions'));
  });

  it('asks for the manifest of a lot priced from its title', async () => {
    answer(detail({ lot: roughLot(3, { ends: later(90), seen: later(-3) }), summary: null, lines: { cols: [], rows: [] } }));
    api.postManifestRequest.mockResolvedValue({ note: 'Waiting for a B-Stock login' });
    open('/buying/auctions/3?view=all');
    const box = await screen.findByRole('dialog');
    fireEvent.click(await within(box).findByRole('button', { name: 'Get manifest' }));
    await waitFor(() => expect(api.postManifestRequest).toHaveBeenCalledWith(3));
    // Dash has no login, so that is the next step.
    expect(await within(box).findByRole('button', { name: 'Send B-Stock login' })).toBeTruthy();
    expect(within(box).getByText('From the title')).toBeTruthy();
  });

  it("gets B-Stock's own freight quote while Dash has his login", async () => {
    api.fetchDailyBuying.mockResolvedValue({ ...daily, login: { connected: true, expires_at: later(40) } });
    api.postFreightQuote.mockImplementation(async () => { answer(detail({ lot: live(1, 300, { freight: 612, freight_basis: 'quote' }) })); });
    open('/buying/auctions/1');
    const box = await screen.findByRole('dialog');
    fireEvent.click(await within(box).findByRole('button', { name: 'Get quote' }));
    await within(box).findByText('Quote');
    expect(api.postFreightQuote.mock.calls[0][0]).toBe(1);
    expect((within(box).getByRole('textbox', { name: 'Freight' }) as HTMLInputElement).value).toBe('612');
  });

  it('says the condition, salvage first, and links the PO', async () => {
    const flags: Lot['flags'] = [{ tag: 'Salvage', text: 'B-Stock sells it as salvage', tone: 'bad' }];
    lots = [live(1, 300, { flags, verdict: 'pass', condition: 'Used Fair', po: { id: 31, number: 'TRGET-ABC-1234' } })];
    answer(detail({ lot: lots[0] }));
    open('/buying/auctions/1?view=all');
    const box = await screen.findByRole('dialog');
    expect((await within(box).findByRole('link', { name: 'PO TRGET-ABC-1234' })).getAttribute('href')).toBe('/inventory/orders/31');
    expect(within(box).getByText('Salvage')).toBeTruthy();
    expect(box.querySelector('.id')?.textContent).toContain('Costco · Used Fair');
    // Dash has no number for salvage: gray, and nothing to bid until he sets his own.
    expect(within(box).queryByRole('link', { name: /^Bid / })).toBeNull();
  });

  it('hides the owner buttons from staff', async () => {
    owner.on = false;
    answer(detail({ lot: roughLot(3, { ends: later(90), seen: later(-3) }), summary: null, lines: { cols: [], rows: [] } }));
    open('/buying/auctions/3?view=all');
    const box = await screen.findByRole('dialog');
    await within(box).findByText('Drop the manifest');
    expect(within(box).queryByRole('button', { name: 'Get manifest' })).toBeNull();
    expect(within(box).getByRole('link', { name: 'Open on B-Stock' })).toBeTruthy();
  });
});

describe('manifests', () => {
  const file = new File(['a,b'], 'BStock_Oral Care & More_Manifest (1).csv', { type: 'text/csv' });
  const drop = () => {
    const input = document.querySelector('input[type=file]') as HTMLInputElement;
    fireEvent.change(input, { target: { files: [file] } });
  };

  it('opens the lot a dropped file belongs to', async () => {
    api.dropManifest.mockResolvedValue({ status: 'ok', lot: { id: 1, seller: 'Costco', short_title: 'Lot 1', retail: 34787, ends: null }, lines: 309, retail: 34787, choices: [], detail: '' });
    open();
    fireEvent.click(await screen.findByRole('button', { name: /^B-Stock/ }));
    drop();
    await waitFor(() => expect(where).toBe('/buying/auctions/1'));
    expect(snack).toHaveBeenCalledWith('Costco Lot 1: 309 lines', expect.anything());
  });

  it('leaves him in the lot he is typing in, and says the file is in', async () => {
    let landed: (done: unknown) => void = () => undefined;
    api.dropManifest.mockReturnValue(new Promise((resolve) => { landed = resolve; }));
    open();
    await screen.findByText('Lot 2');
    fireEvent.click(screen.getByRole('button', { name: /^B-Stock/ }));
    drop();
    answer(detail({ lot: lots[1] }));
    fireEvent.click(screen.getByText('Lot 2'));
    await waitFor(() => expect(where).toBe('/buying/auctions/2'));
    await act(async () => landed({ status: 'ok', lot: { id: 1, seller: 'Costco', short_title: 'Lot 1', retail: 34787, ends: null }, lines: 309, retail: 34787, choices: [], detail: '' }));
    await waitFor(() => expect(snack).toHaveBeenCalledWith('Costco Lot 1: 309 lines', expect.anything()));
    expect(where).toBe('/buying/auctions/2');
  });

  it('never pulls him back once he left the page', async () => {
    let landed: (done: unknown) => void = () => undefined;
    api.dropManifest.mockReturnValue(new Promise((resolve) => { landed = resolve; }));
    open();
    await screen.findByText('Lot 1');
    fireEvent.click(screen.getByRole('button', { name: /^B-Stock/ }));
    drop();
    act(() => goBack());
    await waitFor(() => expect(where).toBe('/dashboard'));
    await act(async () => landed({ status: 'ok', lot: { id: 1, seller: 'Costco', short_title: 'Lot 1', retail: 34787, ends: null }, lines: 309, retail: 34787, choices: [], detail: '' }));
    await waitFor(() => expect(snack).toHaveBeenCalled());
    expect(where).toBe('/dashboard');
  });

  it('asks which lot when two could be it', async () => {
    api.dropManifest
      .mockResolvedValueOnce({ status: 'choose', lot: null, lines: 5, retail: 100, detail: '', choices: [
        { id: 1, seller: 'Costco', short_title: 'Lot 1', retail: 34787, ends: later(300) }, { id: 2, seller: 'Costco', short_title: 'Lot 2', retail: 34787, ends: later(900) },
      ] })
      .mockResolvedValueOnce({ status: 'ok', lot: { id: 2, seller: 'Costco', short_title: 'Lot 2', retail: 34787, ends: null }, lines: 5, retail: 100, choices: [], detail: '' });
    open();
    fireEvent.click(await screen.findByRole('button', { name: /^B-Stock/ }));
    drop();
    await screen.findByText('Which lot is Oral Care & More?');
    fireEvent.click(screen.getByRole('button', { name: /Lot 2/ }));
    await waitFor(() => expect(api.dropManifest).toHaveBeenLastCalledWith(file, 2));
    await waitFor(() => expect(where).toBe('/buying/auctions/2'));
  });

  it('opens no lot over a question that is still up', async () => {
    const choices = [{ id: 1, seller: 'Costco', short_title: 'Lot 1', retail: 34787, ends: later(300) }, { id: 2, seller: 'Costco', short_title: 'Lot 2', retail: 34787, ends: later(900) }];
    const ask = { status: 'choose', lot: null, lines: 5, retail: 100, detail: '', choices };
    const saved = (i: number) => ({ status: 'ok', lot: choices[i], lines: 5, retail: 100, choices: [], detail: '' });
    api.dropManifest.mockResolvedValueOnce(ask).mockResolvedValueOnce(ask).mockResolvedValueOnce(saved(0)).mockResolvedValueOnce(saved(1));
    open();
    fireEvent.click(await screen.findByRole('button', { name: /^B-Stock/ }));
    const input = document.querySelector('input[type=file]') as HTMLInputElement;
    fireEvent.change(input, { target: { files: [new File(['a'], 'one.csv'), new File(['b'], 'two.csv')] } });
    await screen.findByText('Which lot is one?');
    await waitFor(() => expect(api.dropManifest).toHaveBeenCalledTimes(2));
    fireEvent.click(screen.getByRole('button', { name: /Lot 1/ }));
    await screen.findByText('Which lot is two?');
    await waitFor(() => expect(snack).toHaveBeenCalledWith('Costco Lot 1: 5 lines', expect.anything()));
    expect(where).toBe('/buying/auctions');
    fireEvent.click(screen.getByRole('button', { name: /Lot 2/ }));
    await waitFor(() => expect(where).toBe('/buying/auctions/2'));
  });
});

describe('on a phone', () => {
  it('lists the lots and opens one full screen', async () => {
    phone.on = true;
    open();
    const row = await screen.findByRole('button', { name: /Lot 1/ });
    expect(row.textContent).toContain('$6,070');
    expect(row.textContent).toContain('$1,525');
    fireEvent.click(row);
    const box = await screen.findByRole('dialog');
    await within(box).findByText('Heated vest');
    expect(within(box).getByRole('link', { name: 'Bid $6,070 on B-Stock' }).getAttribute('href')).toBe(lots[0].url);
    // The next lot to close, one tap away.
    fireEvent.click(within(box).getByRole('button', { name: /Lot 2/ }));
    await waitFor(() => expect(where).toBe('/buying/auctions/2'));
    fireEvent.click(await screen.findByRole('button', { name: 'Pass' }));
    await waitFor(() => expect(api.patchLotMarks).toHaveBeenCalledWith(expect.any(Number), { passed: true }));
  });

  it('hangs the B-Stock panel from its button, so a late note moves nothing', async () => {
    phone.on = true;
    open();
    fireEvent.click(await screen.findByRole('button', { name: 'B-Stock' }));
    const panel = (await screen.findByText('Send login')).closest<HTMLElement>('.MuiPopover-paper');
    expect(panel).not.toBeNull();
    expect(within(panel as HTMLElement).getByRole('button', { name: 'Drop manifests' })).toBeTruthy();
  });

  it('shows what each lot leaves, and sorts by it', async () => {
    phone.on = true;
    lots = [live(1, 300, { profit: 1200 }), live(2, 400, { profit: 6567 }), live(4, 500, { profit: -350 })];
    open();
    const names = () => screen.getAllByRole('button', { name: /Lot \d/ }).map((x) => /Lot \d/.exec(x.textContent ?? '')?.[0]);
    await screen.findByText('+$1,200');
    expect(screen.getByText('−$350').className).toBe('red');
    expect(names()).toEqual(['Lot 1', 'Lot 2', 'Lot 4']);
    fireEvent.click(screen.getByRole('button', { name: 'Sorted by end' }));
    await waitFor(() => expect(names()).toEqual(['Lot 2', 'Lot 1', 'Lot 4']));
    fireEvent.click(screen.getByRole('button', { name: 'Sorted by profit' }));
    await waitFor(() => expect(names()).toEqual(['Lot 1', 'Lot 2', 'Lot 4']));
  });
});
