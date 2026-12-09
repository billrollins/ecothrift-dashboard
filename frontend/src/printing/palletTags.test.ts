import { describe, expect, it } from 'vitest';
import { palletTagList } from './palletTags';

const order = { orderNumber: 'TRGET-ODH-78G9', vendor: 'Target' };
const slot = (number: number, code = '', from_manifest = Boolean(code)) => ({
  number,
  code,
  label: code.includes(':') ? code.split(':').pop()! : code,
  from_manifest,
});
const shown = (rows: ReturnType<typeof palletTagList>) => rows.map((r) => [r.kind, r.data.pallet, r.data.qr, r.data.count]);

describe('palletTagList', () => {
  it('a truck whose manifest names no pallets: PALLET n, "n of total", QR #n', () => {
    const rows = palletTagList([slot(1), slot(2)], 3, order);
    expect(shown(rows)).toEqual([
      ['numbered', 'PALLET 1', '#1', '1 of 3'],
      ['numbered', 'PALLET 2', '#2', '2 of 3'],
      ['numbered', 'PALLET 3', '#3', '3 of 3'],
    ]);
    expect(rows[0].data.order_number).toBe('TRGET-ODH-78G9');
  });

  it('a manifest pallet prints its id; pallets past the manifest are EXTRA, never a number', () => {
    const ledger = [slot(1, 'LIQ:3PL:PALLET:LNRM:PAL-82404'), slot(2, 'LIQ:3PL:PALLET:LNRM:PAL-82405'), slot(3)];
    expect(shown(palletTagList(ledger, 4, order))).toEqual([
      ['manifest', 'PAL-82404', 'PAL-82404', ''],
      ['manifest', 'PAL-82405', 'PAL-82405', ''],
      ['extra', 'EXTRA 1', 'EXTRA-1', ''],
      ['extra', 'EXTRA 2', 'EXTRA-2', ''],
    ]);
  });

  it('an EXTRA recorded at unloading keeps its number; new ones skip it; a scanned shipper label prints as is', () => {
    const ledger = [slot(1, 'PAL-1'), slot(2, 'EXTRA-1', false), slot(3, '1Z999', false), slot(4)];
    expect(shown(palletTagList(ledger, 4, order))).toEqual([
      ['manifest', 'PAL-1', 'PAL-1', ''],
      ['extra', 'EXTRA 1', 'EXTRA-1', ''],
      ['label', '1Z999', '1Z999', ''],
      ['extra', 'EXTRA 2', 'EXTRA-2', ''],
    ]);
  });

  it('never prints fewer tags than the ledger holds', () => {
    const ledger = [1, 2, 3, 4].map((n) => slot(n, `C${n}`));
    expect(palletTagList(ledger, 2, order)).toHaveLength(4);
  });
});
