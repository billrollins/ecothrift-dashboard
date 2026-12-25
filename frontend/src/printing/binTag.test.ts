import { beforeEach, describe, expect, it, vi } from 'vitest';

const printTags = vi.fn();
vi.mock('../services/localPrintService', () => ({ localPrintService: { printTags: (r: unknown) => printTags(r) } }));

import { printBinTag, printBinTags, SAMPLE_BIN_TAG } from './binTag';
import { readPrintPrefs, writePrintPrefs } from './printPrefs';

describe('the bins printer (#322)', () => {
  beforeEach(() => {
    localStorage.clear();
    printTags.mockReset().mockResolvedValue({ success: true });
  });

  it('prints 2.25 x 1.25 on the label printer until this computer says otherwise', async () => {
    expect(await printBinTag(SAMPLE_BIN_TAG, 'Bin-1')).toBeNull();
    const sent = printTags.mock.calls[0][0];
    expect([sent.w_in, sent.h_in, sent.dpi, sent.tags[0].kind]).toEqual([2.25, 1.25, 203, 'bin']);
    expect('printer_name' in sent).toBe(false);
  });

  it('uses the pink printer and its label size, and leaves the price tag size alone', async () => {
    writePrintPrefs({ binPrinter: 'Pink', binSize: '1.5x1' });
    writePrintPrefs({ size: '3x2' });
    await printBinTag(SAMPLE_BIN_TAG, 'Bin-1');
    expect(printTags.mock.calls[0][0]).toMatchObject({ w_in: 1.5, h_in: 1, printer_name: 'Pink' });
    expect(readPrintPrefs()).toMatchObject({ size: '3x2', binSize: '1.5x1', binPrinter: 'Pink' });
  });

  it('says to update an old print server', async () => {
    printTags.mockResolvedValue({ success: false, message: 'Unknown tag kind bin' });
    expect(await printBinTag(SAMPLE_BIN_TAG, 'Bin-1')).toContain('1.14.0');
  });

  it('many labels go out in one request, in order, on the same printer as one', async () => {
    writePrintPrefs({ binPrinter: 'Pink' });
    const tags = ['A', 'B', 'C'].map((sku) => ({ ...SAMPLE_BIN_TAG, sku }));
    expect(await printBinTags(tags, 'Bins-7')).toBeNull();
    expect(printTags).toHaveBeenCalledTimes(1);
    const sent = printTags.mock.calls[0][0];
    expect(sent.tags.map((t: { kind: string; data: { sku: string }; doc_name: string }) => [t.kind, t.data.sku, t.doc_name]))
      .toEqual([['bin', 'A', 'Bins-7'], ['bin', 'B', 'Bins-7'], ['bin', 'C', 'Bins-7']]);
    expect(sent).toMatchObject({ w_in: 2.25, h_in: 1.25, printer_name: 'Pink' });
    printTags.mockResolvedValue({ success: false, message: 'Tag print failed', error: 'out of paper' });
    expect(await printBinTags(tags, 'Bins-7')).toBe('Tag print failed: out of paper');
  });

  it('no labels: nothing is sent', async () => {
    expect(await printBinTags([], 'Bins-7')).toBeNull();
    expect(printTags).not.toHaveBeenCalled();
  });
});
