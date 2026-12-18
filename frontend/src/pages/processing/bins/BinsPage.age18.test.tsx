import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { BinAdded, BinItemInfo } from '../../../api/bins.api';
import BinsPage, { BIN_PREFS_KEY } from './BinsPage';

const api = vi.hoisted(() => ({ addToBins: vi.fn(), getBinItem: vi.fn(), getBins: vi.fn(), removeFromBins: vi.fn() }));
const printBinTag = vi.hoisted(() => vi.fn());
vi.mock('../../../api/bins.api', () => api);
vi.mock('../../../printing/binTag', () => ({ LOAD_PINK: 'Load the pink label', printBinTag }));
vi.mock('../../../printing/usePrintPrefs', () => ({ usePrintPrefs: () => ({ prefs: { binSize: '2.25x1.25', binPrinter: '' } }) }));
vi.mock('../../../components/printing/useWorkspace', () => ({ usePrinterCards: () => null }));
vi.mock('../../../components/printing/PrintingDialog', () => ({ PrintingDialog: () => null }));
vi.mock('../../../components/layout/PageHead', () => ({ PageHead: ({ children }: { children?: React.ReactNode }) => <div>{children}</div> }));
vi.mock('notistack', () => ({ useSnackbar: () => ({ enqueueSnackbar: vi.fn() }) }));

const item: BinItemInfo = {
  sku: 'ITM9', title: 'Shot glass set', price: '12.00', retail: '40.00', status: 'on_shelf', in_bins: false, week: [],
  tag: { title: 'Shot glass set', retail: '$40', band: 'WEEKLY', days: [], qr: 'q', sku: 'ITM9' },
  product_in_bins: 0, product_most: 10, guide: { condition: 'good', units: 3, high: '' }, age_18: true,
};
const added: BinAdded = { ...item, in_bins: true, how: 'added', scanned: 'ITM9' };
const stop = { response: { status: 400, data: { detail: 'ITM9 is an 18+ item. It was not put in THE BINS.', code: 'AGE_18' } } };

const open = (printOnScan: boolean) => {
  localStorage.setItem(BIN_PREFS_KEY, JSON.stringify({ printOnScan, onProblem: 'warn' }));
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><BinsPage /></QueryClientProvider>);
};
const scan = (code: string) => {
  const box = screen.getByRole('textbox');
  fireEvent.change(box, { target: { value: code } });
  fireEvent.keyDown(box, { key: 'Enter', code: 'Enter' });
  fireEvent.submit(box.closest('form') ?? box);
};

describe('THE BINS stop before the label on an 18+ item (#327)', () => {
  beforeEach(() => {
    Object.values(api).forEach((f) => f.mockReset());
    printBinTag.mockReset().mockResolvedValue('');
    api.getBins.mockResolvedValue({ rows: [], today: 'Fri' });
    api.getBinItem.mockResolvedValue(item);
  });

  it('Print on scan: nothing prints until the one tap on the row', async () => {
    api.addToBins.mockRejectedValueOnce(stop).mockResolvedValueOnce(added);
    open(true);
    scan('ITM9');
    await screen.findByText('18+ stopped');
    expect(api.addToBins).toHaveBeenCalledWith('ITM9', 'warn', false);
    expect(printBinTag).not.toHaveBeenCalled();
    expect(screen.getByTestId('bin-guide-adult').getAttribute('data-state')).toBe('against');

    fireEvent.click(screen.getByText('Put in anyway'));
    await screen.findByText('In + printed');
    expect(api.addToBins).toHaveBeenLastCalledWith('ITM9', 'warn', true);
    expect(printBinTag).toHaveBeenCalledTimes(1);
    expect(screen.queryByText('Put in anyway')).toBeNull();
  });

  it('one at a time: the button is the override', async () => {
    api.addToBins.mockResolvedValue(added);
    open(false);
    scan('ITM9');
    const button = await screen.findByText('18+ item: put in anyway + print');
    expect(api.addToBins).not.toHaveBeenCalled();
    fireEvent.click(button);
    await waitFor(() => expect(printBinTag).toHaveBeenCalledTimes(1));
    expect(api.addToBins).toHaveBeenCalledWith('ITM9', 'warn', true);
  });
});
