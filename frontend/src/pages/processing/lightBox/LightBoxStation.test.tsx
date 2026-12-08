/**
 * The light box station, V2 (Dash Update #264, Bill 2026-12-08): Hold to scan reads codes only while held, Take photo
 * asks the AI, every step shows, Print checks the unit in and sends its tag to the desk the phone picked, Not it
 * chooses the line. jsdom has no camera, so the camera hook is a stand-in whose `onCode` the test calls, the way the
 * real one does for every code it reads.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AxiosError, AxiosHeaders } from 'axios';
import type { LightBoxItem } from '../../../api/lightbox.api';
import { LightBoxStation, PRINTER_KEY, choosePrinter, codeKey, itemSteps, usableCode } from './LightBoxStation';

const api = vi.hoisted(() => ({
  startLightBoxItem: vi.fn(),
  addToLightBoxItem: vi.fn(),
  fetchLightBoxItem: vi.fn(),
  answerLightBoxItem: vi.fn(),
  dropLightBoxItem: vi.fn(),
  printLightBoxItem: vi.fn(),
  fetchPrintStations: vi.fn(),
  searchLightBoxLines: vi.fn(async () => []),
}));
vi.mock('../../../api/lightbox.api', () => api);

const camera = vi.hoisted(() => ({
  onCode: (_code: string) => undefined as void,
  reading: (() => true) as () => boolean,
  photo: null as Blob | null,
}));
vi.mock('./useLightBoxCamera', () => ({
  useLightBoxCamera: ({ onCode, reading }: { onCode: (code: string) => void; reading: () => boolean }) => {
    camera.onCode = onCode;
    camera.reading = reading;
    return { videoRef: { current: null }, status: 'live', takePhoto: async () => camera.photo, restart: () => undefined };
  },
}));

const LAMP = '786302942636';
const DESK = { id: 3, name: 'Processing desk', printer: 'ZD421' };
const LAMP_LINE = { kind: 'line' as const, id: 27806, row_number: 509, title: 'Govvep LED Floor Lamp', brand: 'Govvep', price: '18.00' };

function item(over: Partial<LightBoxItem> = {}): LightBoxItem {
  return {
    id: 7, state: 'pick', photos: [], codes: [], need: '', others: [], rounds: 1, error: '', verdict: '', outcome: '',
    pick: { ...LAMP_LINE, from: 'code', confidence: 'high', reason: '' },
    answer: null, unit: null, job: null, steps: null,
    ...over,
  };
}

const see = (code: string) => act(() => camera.onCode(code));

function renderStation() {
  const onAnswered = vi.fn();
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <LightBoxStation order={461} maxPhotos={8} onAnswered={onAnswered} />
    </QueryClientProvider>,
  );
  return onAnswered;
}

describe('usableCode', () => {
  it('keeps product codes and our own tag, drops web links', () => {
    expect(usableCode('0 78630-29426 36')).toBe('0786302942636');
    expect(usableCode('HTTPS://ECOTHRIFT.US/I/ITMABC123')).toBe('ITMABC123');
    expect(usableCode('GV-FL100')).toBe('GV-FL100');
    expect(usableCode('https://govvep.com/manual')).toBe('');
    expect(usableCode('www.govvep.com')).toBe('');
    expect(usableCode('abc')).toBe('');
  });

  it('one code read two ways is one code', () => {
    expect(codeKey('0786302942636')).toBe(codeKey('786302942636'));
    expect(codeKey('gv-fl100')).toBe(codeKey('GV-FL100'));
    expect(codeKey('786302942636')).not.toBe(codeKey('850056482967'));
  });
});

describe('steps and printer', () => {
  it('lists what was heard, read and done', () => {
    const steps = itemSteps(item({
      state: 'printed', verdict: 'yes', codes: [LAMP], photos: [{ url: null, role: 'code' }],
      steps: { kind: 'code', status: 'done', lookups: [{ code: LAMP, where: 'this truck', title: 'Govvep LED Floor Lamp' }], read: null, codes_read: [], candidates: 1, second_look: false, seconds: null },
      answer: LAMP_LINE, unit: { id: 9, sku: 'ITM0001234', price: '18.00' },
      job: { id: 4, status: 'printed', error: '', station: 'Processing desk', at: '' },
    }), false).map((s) => s.text);
    expect(steps).toEqual([
      `Codes: ${LAMP}`,
      'On this truck: Govvep LED Floor Lamp',
      '1 photo',
      'Pick: Line 509 (by code)',
      'Answer: Line 509',
      'Checked in ITM0001234 at $18.00',
      'Printed on Processing desk',
    ]);
  });

  it('uses the chosen printer, else the only one online', () => {
    const other = { id: 4, name: 'Back room', printer: '' };
    expect(choosePrinter([DESK, other], 4)).toBe(other);
    expect(choosePrinter([DESK], null)).toBe(DESK);
    expect(choosePrinter([DESK], 99)).toBe(DESK);
    expect(choosePrinter([DESK, other], null)).toBeNull();
    expect(choosePrinter([], 3)).toBeNull();
  });
});

describe('LightBoxStation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.removeItem(PRINTER_KEY);
    camera.photo = new Blob(['jpeg'], { type: 'image/jpeg' });
    api.fetchPrintStations.mockResolvedValue([DESK]);
  });

  it('Hold to scan reads codes only while held, then Print sends the tag and Next item clears', async () => {
    api.startLightBoxItem.mockResolvedValue(item({ codes: [LAMP] }));
    api.printLightBoxItem.mockResolvedValue(item({
      state: 'printing', verdict: 'yes', answer: LAMP_LINE, unit: { id: 9, sku: 'ITM0001234', price: '18.00' },
      job: { id: 4, status: 'queued', error: '', station: 'Processing desk', at: '' },
    }));
    api.fetchLightBoxItem.mockResolvedValue(item({
      state: 'printed', verdict: 'yes', answer: LAMP_LINE, unit: { id: 9, sku: 'ITM0001234', price: '18.00' },
      job: { id: 4, status: 'printed', error: '', station: 'Processing desk', at: '' },
    }));
    const onAnswered = renderStation();
    expect(screen.getByTestId('lightbox-ready')).toHaveTextContent('Ready');
    await waitFor(() => expect(screen.getByTestId('lightbox-printer')).toHaveTextContent('Processing desk'));

    see(LAMP);                                         // not held: not read
    expect(camera.reading()).toBe(false);
    const hold = screen.getByTestId('lightbox-hold-scan');
    fireEvent.pointerDown(hold, { pointerId: 1 });
    expect(camera.reading()).toBe(true);
    see(LAMP);
    see('0786302942636');                              // the same barcode, read as 13 digits
    see('https://govvep.com/manual');                  // a web link is no code
    expect(screen.getByTestId('lightbox-scanning')).toHaveTextContent('1 code');
    fireEvent.pointerUp(hold, { pointerId: 1 });
    await waitFor(() => expect(api.startLightBoxItem).toHaveBeenCalledWith({ photo: camera.photo, role: 'code', codes: [LAMP] }, 461));
    expect(await screen.findByTestId('lightbox-pick')).toHaveTextContent('Line 509');
    expect(screen.getByTestId('lightbox-price')).toHaveTextContent('$18.00');

    await userEvent.click(screen.getByTestId('lightbox-print'));
    expect(api.printLightBoxItem).toHaveBeenCalledWith(7, { station: 3, key: expect.stringMatching(/^[A-Za-z0-9-]{8,40}$/) });
    expect(onAnswered).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(screen.getAllByTestId('lightbox-step').map((s) => s.textContent)).toContain('Printed on Processing desk'), { timeout: 3000 });
    expect(screen.getByTestId('lightbox-print')).toHaveTextContent('Print again');

    await userEvent.click(screen.getByTestId('lightbox-next'));
    expect(screen.getByTestId('lightbox-ready')).toHaveTextContent('Ready');
  });

  it('a hold with no code says so', async () => {
    renderStation();
    const hold = screen.getByTestId('lightbox-hold-scan');
    fireEvent.pointerDown(hold, { pointerId: 1 });
    fireEvent.pointerUp(hold, { pointerId: 1 });
    expect(await screen.findByTestId('lightbox-note')).toHaveTextContent('No code seen');
    expect(api.startLightBoxItem).not.toHaveBeenCalled();
  });

  it('Take photo waits for the pick; Not it chooses the line, which then prints', async () => {
    api.startLightBoxItem.mockResolvedValue(item({ state: 'thinking', pick: null }));
    api.fetchLightBoxItem.mockResolvedValue(item({
      need: 'back label',
      pick: { kind: 'line', id: 27492, row_number: 195, title: 'DaddyGoFish Chest Waders', price: '40.00', from: 'ai', confidence: 'medium', reason: '' },
      others: [{ kind: 'line', id: 27516, row_number: 219, title: 'DaddyGoFish Chest Waders XL', price: '45.00' }],
    }));
    const chosen = { kind: 'line' as const, id: 27516, row_number: 219, title: 'DaddyGoFish Chest Waders XL', price: '45.00' };
    api.answerLightBoxItem.mockResolvedValue(item({ state: 'answered', verdict: 'no', answer: chosen, pick: null }));
    api.printLightBoxItem.mockResolvedValue(item({ state: 'printing', verdict: 'no', answer: chosen, job: { id: 5, status: 'sent', error: '', station: 'Processing desk', at: '' } }));
    renderStation();
    await screen.findByText('Processing desk');

    await userEvent.click(screen.getByTestId('lightbox-take-photo'));
    expect(api.startLightBoxItem).toHaveBeenCalledWith({ photo: camera.photo, role: 'front' }, 461);
    expect(await screen.findByTestId('lightbox-thinking')).toBeInTheDocument();
    expect(await screen.findByTestId('lightbox-pick', undefined, { timeout: 3000 })).toHaveTextContent('By photo · medium');
    expect(screen.getAllByTestId('lightbox-step').map((s) => s.textContent)).toContain('To be sure, show the back label');

    await userEvent.click(screen.getByTestId('lightbox-no'));
    const rows = await screen.findAllByTestId('lightbox-which-row');
    await userEvent.click(rows[0]);
    await waitFor(() => expect(api.answerLightBoxItem).toHaveBeenCalledWith(7, { yes: false, kind: 'line', id: 27516 }));
    expect(await screen.findByTestId('lightbox-pick')).toHaveTextContent('You chose');
    expect(screen.getByTestId('lightbox-print')).toHaveTextContent('Print $45.00');
    await userEvent.click(screen.getByTestId('lightbox-print'));
    expect(api.printLightBoxItem).toHaveBeenCalledWith(7, { station: 3, key: expect.stringMatching(/^[A-Za-z0-9-]{8,40}$/) });
  });

  it('a flagged retail asks before it prints', async () => {
    api.startLightBoxItem.mockResolvedValue(item({ codes: [LAMP] }));
    const ask = { code: 'retail_check', detail: 'Check the retail before the tag prints.', retail: '30.00', price: '18.00', reasons: ['This retail is an estimate.'], typical: null };
    api.printLightBoxItem
      .mockRejectedValueOnce(new AxiosError('409', 'ERR', undefined, undefined, { status: 409, data: ask, statusText: '', headers: {}, config: { headers: new AxiosHeaders() } }))
      .mockResolvedValueOnce(item({ state: 'printing', verdict: 'yes', answer: LAMP_LINE, job: { id: 6, status: 'queued', error: '', station: 'Processing desk', at: '' } }));
    renderStation();
    await screen.findByText('Processing desk');
    const hold = screen.getByTestId('lightbox-hold-scan');
    fireEvent.pointerDown(hold, { pointerId: 1 });
    see(LAMP);
    fireEvent.pointerUp(hold, { pointerId: 1 });
    await screen.findByTestId('lightbox-pick');
    await userEvent.click(screen.getByTestId('lightbox-print'));
    expect(await screen.findByTestId('lightbox-retail')).toHaveTextContent('Retail $30.00 on the tag?');
    await userEvent.click(screen.getByTestId('lightbox-retail-confirm'));
    await waitFor(() => expect(api.printLightBoxItem).toHaveBeenLastCalledWith(7, { station: 3, key: expect.any(String), retail_check: 'confirm' }));
    const [first, second] = api.printLightBoxItem.mock.calls.map((call) => call[1].key);
    expect(second).toBe(first);                                     // the same tap: no second unit
  });

  it('a Print lost on the way is sent again with the same key; the next tap gets a new one', async () => {
    api.startLightBoxItem.mockResolvedValue(item({ codes: [LAMP] }));
    api.printLightBoxItem
      .mockRejectedValueOnce(new AxiosError('Network Error', 'ERR_NETWORK'))
      .mockResolvedValueOnce(item({ state: 'printed', verdict: 'yes', answer: LAMP_LINE, job: { id: 6, status: 'printed', error: '', station: 'Processing desk', at: '' } }))
      .mockResolvedValueOnce(item({ state: 'printing', verdict: 'yes', answer: LAMP_LINE, job: { id: 8, status: 'queued', error: '', station: 'Processing desk', at: '' } }));
    renderStation();
    await screen.findByText('Processing desk');
    const hold = screen.getByTestId('lightbox-hold-scan');
    fireEvent.pointerDown(hold, { pointerId: 1 });
    see(LAMP);
    fireEvent.pointerUp(hold, { pointerId: 1 });
    await screen.findByTestId('lightbox-pick');
    await userEvent.click(screen.getByTestId('lightbox-print'));
    await waitFor(() => expect(api.printLightBoxItem).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(screen.getByTestId('lightbox-print')).toBeEnabled());
    await userEvent.click(screen.getByTestId('lightbox-print'));
    await waitFor(() => expect(screen.getByTestId('lightbox-print')).toHaveTextContent('Print again'));
    await userEvent.click(screen.getByTestId('lightbox-print'));
    await waitFor(() => expect(api.printLightBoxItem).toHaveBeenCalledTimes(3));
    const keys = api.printLightBoxItem.mock.calls.map((call) => call[1].key);
    expect(keys[1]).toBe(keys[0]);
    expect(keys[2]).not.toBe(keys[0]);
  });

  it('with no printer online Print is off; a failed question offers Try again and Start over', async () => {
    api.fetchPrintStations.mockResolvedValue([]);
    api.startLightBoxItem.mockResolvedValue(item({ state: 'failed', pick: null, error: 'Could not read the item. Take another photo or choose the line.' }));
    api.addToLightBoxItem.mockResolvedValue(item());
    api.dropLightBoxItem.mockResolvedValue(item({ state: 'done', verdict: 'dropped' }));
    renderStation();
    expect(await screen.findByText('No printer online')).toBeInTheDocument();
    await userEvent.click(screen.getByTestId('lightbox-take-photo'));
    expect(await screen.findByTestId('lightbox-error')).toHaveTextContent('Could not read the item.');
    expect(screen.getByTestId('lightbox-no')).toHaveTextContent('Choose line');
    await userEvent.click(screen.getByTestId('lightbox-retry'));
    expect(await screen.findByTestId('lightbox-pick')).toBeInTheDocument();
    expect(api.addToLightBoxItem).toHaveBeenCalledWith(7);
    expect(screen.getByTestId('lightbox-print')).toBeDisabled();
    expect(screen.getByTestId('lightbox-print')).toHaveTextContent('No printer');
    await userEvent.click(screen.getByTestId('lightbox-start-over'));
    await waitFor(() => expect(screen.getByTestId('lightbox-ready')).toHaveTextContent('Ready'));
    expect(api.dropLightBoxItem).toHaveBeenCalledWith(7);
  });
});
