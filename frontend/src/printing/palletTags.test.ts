import { describe, expect, it } from 'vitest';
import { palletTagList } from './palletTags';

const order = { orderNumber: 'TRGET-ODH-78G9', vendor: 'Target' };

describe('palletTagList', () => {
  it('numbered pallets print PALLET n with "n of total" and a #n code', () => {
    const tags = palletTagList([], 3, order);
    expect(tags.map((t) => [t.pallet, t.qr, t.count])).toEqual([
      ['PALLET 1', '#1', '1 of 3'],
      ['PALLET 2', '#2', '2 of 3'],
      ['PALLET 3', '#3', '3 of 3'],
    ]);
    expect(tags[0].order_number).toBe('TRGET-ODH-78G9');
  });

  it('a manifest pallet prints its id; extra pallets past the manifest are numbered', () => {
    const ledger = [
      { number: 1, code: 'LIQ:3PL:PALLET:LNRM:PAL-82404', label: 'PAL-82404' },
      { number: 2, code: '', label: '' },
    ];
    const tags = palletTagList(ledger, 3, order);
    expect(tags.map((t) => [t.pallet, t.qr, t.count])).toEqual([
      ['PAL-82404', 'PAL-82404', ''],
      ['PALLET 2', '#2', '2 of 3'],
      ['PALLET 3', '#3', '3 of 3'],
    ]);
  });

  it('never prints fewer tags than the ledger holds', () => {
    const ledger = [1, 2, 3, 4].map((number) => ({ number, code: `C${number}`, label: `C${number}` }));
    expect(palletTagList(ledger, 2, order)).toHaveLength(4);
  });
});
