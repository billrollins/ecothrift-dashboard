import { describe, expect, it } from 'vitest';
import {
  codeForScan,
  isNumberedPalletTag,
  isPalletLabelFormat,
  manifestHasPallets,
  nextPalletChoices,
} from './nextPallet';

const P = (number: number, code: string, extra: { arrived?: boolean; manifest?: boolean } = {}) => ({
  number,
  code,
  label: code.includes(':') ? code.split(':').pop() ?? code : code,
  from_manifest: extra.manifest ?? Boolean(code),
  arrived_at: extra.arrived ? '2026-12-09T15:00:00Z' : null,
});

const LEDGER = [
  P(1, 'LIQ:3PL:PALLET:LNRM:PAL-82404', { arrived: true }),
  P(3, 'LIQ:3PL:PALLET:LNRM:PAL-82406'),
  P(2, 'LIQ:3PL:PALLET:LNRM:PAL-82405'),
  P(4, ''),
];

describe('nextPalletChoices', () => {
  it('offers manifest pallets not yet unloaded, in manifest order', () => {
    expect(nextPalletChoices(LEDGER).map((p) => p.label)).toEqual(['PAL-82405', 'PAL-82406']);
  });

  it('offers nothing when the manifest has no pallet ids', () => {
    expect(nextPalletChoices([P(1, ''), P(2, '')])).toEqual([]);
    expect(manifestHasPallets([P(1, ''), P(2, '')])).toBe(false);
    expect(manifestHasPallets(LEDGER)).toBe(true);
    expect(manifestHasPallets(undefined)).toBe(false);
  });
});

describe('codeForScan', () => {
  it('a scanned short label or full code becomes the manifest code', () => {
    expect(codeForScan(LEDGER, 'PAL-82405')).toBe('LIQ:3PL:PALLET:LNRM:PAL-82405');
    expect(codeForScan(LEDGER, ' liq:3pl:pallet:lnrm:pal-82406 ')).toBe('LIQ:3PL:PALLET:LNRM:PAL-82406');
  });

  it('the only code ending in the text wins; an unknown label is kept as typed', () => {
    expect(codeForScan(LEDGER, '82405')).toBe('LIQ:3PL:PALLET:LNRM:PAL-82405');
    expect(codeForScan(LEDGER, 'NEW-77')).toBe('NEW-77');
    expect(codeForScan(LEDGER, '   ')).toBe('');
  });

  it('a short manifest id does not claim a longer barcode that ends in it', () => {
    const short = [P(1, '7'), P(2, '12')];
    expect(codeForScan(short, '7')).toBe('7');
    expect(codeForScan(short, '1Z999AA10123456787')).toBe('1Z999AA10123456787');
    expect(codeForScan(LEDGER, 'X:PAL-82406')).toBe('LIQ:3PL:PALLET:LNRM:PAL-82406');
  });
});

describe('isPalletLabelFormat', () => {
  it('takes QR and Code 128, refuses product barcodes', () => {
    expect(isPalletLabelFormat('qr_code')).toBe(true);
    expect(isPalletLabelFormat('code_128')).toBe(true);
    expect(isPalletLabelFormat(undefined)).toBe(true);
    for (const f of ['upc_a', 'upc_e', 'ean_13', 'ean_8']) expect(isPalletLabelFormat(f)).toBe(false);
  });
});

describe('isNumberedPalletTag', () => {
  it('our numbered pallet tag (#3) is told apart from a label', () => {
    expect(isNumberedPalletTag('#3')).toBe(true);
    expect(isNumberedPalletTag(' #21 ')).toBe(true);
    expect(isNumberedPalletTag('PAL-82405')).toBe(false);
    expect(isNumberedPalletTag('#')).toBe(false);
  });

  it('our EXTRA tag is a label: it is recorded as the pallet code as scanned', () => {
    expect(isNumberedPalletTag('EXTRA-2')).toBe(false);
    expect(codeForScan(LEDGER, 'EXTRA-2')).toBe('EXTRA-2');
  });
});
