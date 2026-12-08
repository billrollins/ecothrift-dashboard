/**
 * The light box station (Dash Update #264): a barcode in view starts an item by itself, Process sends the front photo,
 * Yes and No save the answer, Scan codes gathers codes. jsdom has no camera, so the camera hook is a stand-in whose
 * `onCode` the test calls, the way the real one does for every code it reads.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { LightBoxItem } from '../../../api/lightbox.api';
import { LightBoxStation, codeKey, usableCode } from './LightBoxStation';

const api = vi.hoisted(() => ({
  startLightBoxItem: vi.fn(),
  addToLightBoxItem: vi.fn(),
  fetchLightBoxItem: vi.fn(),
  answerLightBoxItem: vi.fn(),
  dropLightBoxItem: vi.fn(),
  searchLightBoxLines: vi.fn(async () => []),
}));
vi.mock('../../../api/lightbox.api', () => api);

const camera = vi.hoisted(() => ({ onCode: (_code: string) => undefined as void, photo: null as Blob | null }));
vi.mock('./useLightBoxCamera', () => ({
  useLightBoxCamera: ({ onCode }: { onCode: (code: string) => void }) => {
    camera.onCode = onCode;
    return { videoRef: { current: null }, status: 'live', takePhoto: async () => camera.photo, restart: () => undefined };
  },
}));

const LAMP = '786302942636';

function item(over: Partial<LightBoxItem> = {}): LightBoxItem {
  return {
    id: 7, state: 'pick', photos: [], codes: [], need: '', others: [], rounds: 1, error: '', verdict: '', outcome: '',
    pick: { kind: 'line', id: 27806, row_number: 509, title: 'Govvep LED Floor Lamp', brand: 'Govvep', price: '18.00', from: 'code', confidence: 'high', reason: '' },
    ...over,
  };
}

const see = (code: string) => act(() => camera.onCode(code));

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

describe('LightBoxStation', () => {
  const onAnswered = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    camera.photo = new Blob(['jpeg'], { type: 'image/jpeg' });
  });

  it('a barcode in view starts the item; Yes saves it; the same code still in view does not start another', async () => {
    api.startLightBoxItem.mockResolvedValue(item({ codes: [LAMP] }));
    api.answerLightBoxItem.mockResolvedValue(item({ state: 'done', verdict: 'yes' }));
    render(<LightBoxStation order={461} maxPhotos={8} onAnswered={onAnswered} />);
    expect(screen.getByTestId('lightbox-ready')).toHaveTextContent('Ready');

    see(LAMP);
    see(LAMP);
    expect(await screen.findByTestId('lightbox-pick')).toHaveTextContent('Line 509');
    expect(screen.getByTestId('lightbox-pick')).toHaveTextContent('By code');
    expect(api.startLightBoxItem).toHaveBeenCalledTimes(1);
    expect(api.startLightBoxItem).toHaveBeenCalledWith({ photo: camera.photo, role: 'code', codes: [LAMP] }, 461);

    await userEvent.click(screen.getByTestId('lightbox-yes'));
    await waitFor(() => expect(screen.getByTestId('lightbox-ready')).toHaveTextContent('Saved'));
    expect(api.answerLightBoxItem).toHaveBeenCalledWith(7, { yes: true, kind: undefined, id: undefined });
    expect(onAnswered).toHaveBeenCalledTimes(1);

    see(LAMP);
    see('0786302942636');                  // the same barcode, read as 13 digits
    expect(api.startLightBoxItem).toHaveBeenCalledTimes(1);
    // Another product's code is a new item at once.
    see('850056482967');
    await waitFor(() => expect(api.startLightBoxItem).toHaveBeenCalledTimes(2));
  });

  it('Process sends the front photo, waits for the pick, and No saves the right answer', async () => {
    api.startLightBoxItem.mockResolvedValue(item({ state: 'thinking', pick: null }));
    api.fetchLightBoxItem.mockResolvedValue(item({
      need: 'back label',
      pick: { kind: 'line', id: 27492, row_number: 195, title: 'DaddyGoFish Chest Waders', from: 'ai', confidence: 'medium', reason: '' },
      others: [{ kind: 'line', id: 27516, row_number: 219, title: 'DaddyGoFish Chest Waders XL' }],
    }));
    api.answerLightBoxItem.mockResolvedValue(item({ state: 'done', verdict: 'no' }));
    render(<LightBoxStation maxPhotos={8} onAnswered={onAnswered} />);

    await userEvent.click(screen.getByTestId('lightbox-process'));
    expect(api.startLightBoxItem).toHaveBeenCalledWith({ photo: camera.photo, role: 'front', codes: [] }, undefined);
    expect(await screen.findByTestId('lightbox-thinking')).toBeInTheDocument();
    expect(await screen.findByTestId('lightbox-pick', undefined, { timeout: 3000 })).toHaveTextContent('By photo');
    expect(screen.getByTestId('lightbox-need')).toHaveTextContent('Show: back label');

    await userEvent.click(screen.getByTestId('lightbox-no'));
    const rows = await screen.findAllByTestId('lightbox-which-row');
    expect(rows).toHaveLength(1);
    await userEvent.click(rows[0]);
    await waitFor(() => expect(api.answerLightBoxItem).toHaveBeenCalledWith(7, { yes: false, kind: 'line', id: 27516 }));
    await waitFor(() => expect(screen.getByTestId('lightbox-ready')).toHaveTextContent('Saved'));
    expect(screen.queryByTestId('lightbox-which')).not.toBeInTheDocument();
  });

  it('Scan codes gathers the codes the camera reads and Done sends them', async () => {
    api.startLightBoxItem.mockResolvedValue(item({ codes: [LAMP] }));
    api.addToLightBoxItem.mockResolvedValue(item({ codes: [LAMP, 'GV-FL100'] }));
    render(<LightBoxStation maxPhotos={8} onAnswered={onAnswered} />);
    see(LAMP);
    await screen.findByTestId('lightbox-pick');

    await userEvent.click(screen.getByTestId('lightbox-scan-codes'));
    see(LAMP);                             // already on the item
    see('GV-FL100');
    see('GV-FL100');
    see('https://govvep.com/manual');      // a web link is no code
    expect(screen.getByTestId('lightbox-scanned')).toHaveTextContent('1 new');
    await userEvent.click(screen.getByTestId('lightbox-scan-done'));
    await waitFor(() => expect(api.addToLightBoxItem).toHaveBeenCalledWith(7, { codes: ['GV-FL100'] }));
    expect(await screen.findByTestId('lightbox-codes')).toHaveTextContent('2 codes');
  });

  it('a failed question shows what went wrong, with Try again and Start over', async () => {
    api.startLightBoxItem.mockResolvedValue(item({ state: 'failed', pick: null, error: 'The AI did not answer. Try again.' }));
    api.addToLightBoxItem.mockResolvedValue(item());
    api.dropLightBoxItem.mockResolvedValue(item({ state: 'done', verdict: 'dropped' }));
    render(<LightBoxStation maxPhotos={8} onAnswered={onAnswered} />);
    await userEvent.click(screen.getByTestId('lightbox-process'));
    expect(await screen.findByTestId('lightbox-error')).toHaveTextContent('The AI did not answer. Try again.');
    await userEvent.click(screen.getByTestId('lightbox-retry'));
    expect(await screen.findByTestId('lightbox-pick')).toBeInTheDocument();
    expect(api.addToLightBoxItem).toHaveBeenCalledWith(7);
    await userEvent.click(screen.getByTestId('lightbox-start-over'));
    await waitFor(() => expect(screen.getByTestId('lightbox-ready')).toHaveTextContent('Ready'));
    expect(api.dropLightBoxItem).toHaveBeenCalledWith(7);
    expect(onAnswered).not.toHaveBeenCalled();
  });
});
