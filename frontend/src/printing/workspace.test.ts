import { afterEach, describe, expect, it, vi } from 'vitest';
import { localPrintService } from '../services/localPrintService';
import { LOAD_PINK, printBinTag, SAMPLE_BIN_TAG } from './binTag';
import { cardFor, labelName, labelWords, nextNumber, targetFor, type PrinterCard } from './workspace';

const PINK: PrinterCard = { name: 'Rollo', brand: 'Rollo', number: 1, size: '2.25x1.25', color: 'pink', send_size: true };
const GREEN: PrinterCard = { name: 'Nelko', brand: 'Nelko', number: 2, size: '1.5x1', color: 'green' };
const PALLET: PrinterCard = { name: 'Big', brand: 'Rollo', number: 4, size: '3x2', color: 'white' };
const RECEIPT: PrinterCard = { name: 'POS', brand: 'Munbyn', number: 3 };

const withCards = (printers: PrinterCard[]) =>
  vi.spyOn(localPrintService, 'getCards').mockResolvedValue({ area: 'Retail', number: 1, printers });

describe('printer cards', () => {
  afterEach(() => vi.restoreAllMocks());

  it('names the everyday labels and counts printers up', () => {
    expect(labelWords({ size: '2.25x1.25', color: 'pink' })).toBe('2.25 x 1.25 Pink');
    expect(labelName({ size: '2.25x1.25', color: 'pink' })).toBe('Weekly Bins');
    expect(labelName({ size: '3x2', color: 'pink' })).toBe('');
    expect(nextNumber([PINK, RECEIPT])).toBe(2);
  });

  it('picks the printer by the label loaded in it', () => {
    const all = [RECEIPT, PALLET, GREEN, PINK];
    expect(cardFor('weekly_bins', all)?.name).toBe('Rollo');
    expect(cardFor('general', all)?.name).toBe('Nelko');
    expect(cardFor('pallet', all)?.name).toBe('Big');
    expect(cardFor('weekly_bins', [GREEN, { ...PINK, name: 'Small pink', size: '1.5x1' }])?.name).toBe('Small pink');
    expect(cardFor('weekly_bins', [GREEN, { ...PINK, color: 'blue' }])).toBeNull();
  });

  it('prints as before with no cards, or an older print server', async () => {
    withCards([]);
    expect(await targetFor('general')).toBeNull();
    vi.spyOn(localPrintService, 'getCards').mockRejectedValue(new Error('404'));
    expect(await targetFor('general')).toBeNull();
  });

  it('a bin label goes to pink; with none loaded it says what to load, and Print anyway uses green', async () => {
    const sent = vi.spyOn(localPrintService, 'printTags').mockResolvedValue({ success: true } as never);
    withCards([GREEN, PINK]);
    expect(await printBinTag(SAMPLE_BIN_TAG, 'Bin')).toBeNull();
    expect(sent).toHaveBeenLastCalledWith(expect.objectContaining({ printer_name: 'Rollo', w_in: 2.25, h_in: 1.25, send_size: true }));
    withCards([GREEN]);
    expect(await printBinTag(SAMPLE_BIN_TAG, 'Bin')).toBe(LOAD_PINK);
    expect(sent).toHaveBeenCalledTimes(1);
    expect(await printBinTag(SAMPLE_BIN_TAG, 'Bin', { anyway: true })).toBeNull();
    expect(sent).toHaveBeenLastCalledWith(expect.objectContaining({ printer_name: 'Nelko', w_in: 1.5, h_in: 1 }));
  });
});
