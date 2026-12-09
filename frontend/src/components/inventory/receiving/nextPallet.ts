/**
 * Next pallet on the phone (Dash Update #281 phase 2): which manifest pallets can still be picked, and which one a
 * scanned label is. Pure, so the rules are tested without a camera.
 */
import type { TruckPalletDTO } from '../../../api/truckPallets.api';

type LedgerPallet = Pick<TruckPalletDTO, 'number' | 'code' | 'label' | 'from_manifest' | 'arrived_at'>;

/** Manifest pallets not yet unloaded, in manifest order: what Next pallet offers to pick. */
export function nextPalletChoices(pallets: readonly LedgerPallet[] | undefined): LedgerPallet[] {
  return (pallets ?? [])
    .filter((p) => p.from_manifest && p.code && !p.arrived_at)
    .sort((a, b) => a.number - b.number);
}

/** True when the manifest names its pallets, so Next pallet asks which one; else it is simply the next number. */
export function manifestHasPallets(pallets: readonly LedgerPallet[] | undefined): boolean {
  return (pallets ?? []).some((p) => p.from_manifest && p.code);
}

/** Our own numbered pallet tag ("#3", Dash Update #282): the pallet has no manifest label. */
export function isNumberedPalletTag(raw: string): boolean {
  return /^#\d{1,2}$/.test(raw.trim());
}

/**
 * The code to record for a scanned or typed label: a manifest pallet's code when the text is its code, its short
 * label, or the only code ending in it (as the server's `find_pallet`); else the text itself (a label we did not know).
 */
export function codeForScan(pallets: readonly LedgerPallet[] | undefined, raw: string): string {
  const text = raw.trim();
  if (!text) return '';
  const low = text.toLowerCase();
  const withCode = (pallets ?? []).filter((p) => p.code);
  const exact = withCode.find((p) => p.code.toLowerCase() === low || p.label.toLowerCase() === low);
  if (exact) return exact.code;
  if (low.length >= 3) {
    // A short id ("7", "A12") is not allowed to claim a longer barcode that merely ends in it.
    const ends = withCode.filter(
      (p) => p.code.toLowerCase().endsWith(low) || (p.label.length >= 4 && low.endsWith(p.label.toLowerCase())),
    );
    if (ends.length === 1) return ends[0].code;
  }
  return text;
}

/**
 * True for the code kinds a pallet label uses (QR, Code 128), and when the decoder names no kind. Product barcodes
 * (UPC, EAN) are refused: the boxes on a pallet are covered in them.
 */
export function isPalletLabelFormat(format: string | undefined): boolean {
  return !format || format === 'qr_code' || format === 'code_128';
}
