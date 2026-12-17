/**
 * Pallet tags on 3 x 2 labels (Dash Update #282; owner 2026-12-09: "Order number: pallet # or simply pallet 1...2...etc").
 * Dash sends data only; the print server draws kind `pallet` (1.11.0, `printserver/services/tag_designs.py`).
 *
 * The QR is what the phone's Next pallet and Processing's pallet box read:
 * - a pallet the manifest names: its id (short label);
 * - a truck whose manifest names no pallets: PALLET 3, QR `#3`. Pallets are numbered in unload order, so the tags go
 *   on in that order (PALLET 1 on the first one off the truck);
 * - a pallet beyond the ones the manifest names: EXTRA 1, QR `EXTRA-1`. Not a number: the phone numbers pallets in
 *   unload order, so PALLET 7 could land on slot 3 while slot 7 holds a manifest id. Next pallet records the scanned
 *   EXTRA-1 as that pallet's label, and Processing finds it by that label.
 */
import { targetFor } from './workspace';
import type { TruckPalletDTO } from '../api/truckPallets.api';
import { localPrintService } from '../services/localPrintService';
import type { PrintTagsResult } from './printTags';

export const PALLET_TAG_SIZE = { w_in: 3, h_in: 2, dpi: 203 } as const;
export const PALLET_TAG_SERVER = '1.11.0';
/** This computer's printer for pallet tags ('' = its label printer). */
export const PALLET_TAG_PRINTER_KEY = 'pallet_tag_printer';

export interface PalletTagData {
  order_number: string;
  /** Big on the tag: the manifest pallet id, PALLET 3 or EXTRA 1. */
  pallet: string;
  qr: string;
  vendor: string;
  /** "3 of 6" for numbered pallets; '' otherwise. */
  count: string;
}

/** manifest: an id the manifest names; label: a shipper label recorded at unloading; numbered; extra. */
export type PalletTagKind = 'manifest' | 'label' | 'numbered' | 'extra';

/** A tag to print and what it is (for the window's row). */
export interface PalletTagRow {
  data: PalletTagData;
  kind: PalletTagKind;
}

type LedgerPallet = Pick<TruckPalletDTO, 'number' | 'code' | 'label' | 'from_manifest'>;

const EXTRA = /^EXTRA-(\d{1,2})$/i;

/**
 * One tag per pallet 1..total (see the rules at the top). `total` is never less than the pallets the ledger holds.
 * An EXTRA already recorded on a pallet keeps its number; new ones take the next numbers not used.
 */
export function palletTagList(
  ledger: LedgerPallet[],
  total: number,
  order: { orderNumber: string; vendor: string },
): PalletTagRow[] {
  const byNumber = new Map(ledger.map((p) => [p.number, p]));
  const n = Math.max(total, ...ledger.map((p) => p.number), 0);
  const manifestNamesPallets = ledger.some((p) => p.from_manifest && p.code);
  const used = new Set(ledger.map((p) => EXTRA.exec(p.code.trim())?.[1]).filter(Boolean).map(Number));
  let nextExtra = 1;
  const base = { order_number: order.orderNumber, vendor: order.vendor };
  return Array.from({ length: n }, (_, i): PalletTagRow => {
    const number = i + 1;
    const p = byNumber.get(number);
    const code = p?.code.trim() ?? '';
    const extra = EXTRA.exec(code);
    if (extra) {
      const k = Number(extra[1]);
      return { kind: 'extra', data: { ...base, pallet: `EXTRA ${k}`, qr: `EXTRA-${k}`, count: '' } };
    }
    if (code) {
      return { kind: p!.from_manifest ? 'manifest' : 'label', data: { ...base, pallet: p!.label, qr: p!.label, count: '' } };
    }
    if (manifestNamesPallets) {
      while (used.has(nextExtra)) nextExtra += 1;
      const k = nextExtra++;
      return { kind: 'extra', data: { ...base, pallet: `EXTRA ${k}`, qr: `EXTRA-${k}`, count: '' } };
    }
    return { kind: 'numbered', data: { ...base, pallet: `PALLET ${number}`, qr: `#${number}`, count: `${number} of ${n}` } };
  });
}

export function readPalletTagPrinter(): string {
  try {
    return localStorage.getItem(PALLET_TAG_PRINTER_KEY) ?? '';
  } catch {
    return '';
  }
}

export function writePalletTagPrinter(name: string): void {
  try {
    if (name) localStorage.setItem(PALLET_TAG_PRINTER_KEY, name);
    else localStorage.removeItem(PALLET_TAG_PRINTER_KEY);
  } catch {
    // Storage blocked: the label printer is used.
  }
}

/** Print pallet tags in order, one job each; stops at the first failure. */
export async function printPalletTags(tags: PalletTagData[], printerName?: string): Promise<PrintTagsResult> {
  const to = printerName ? null : await targetFor('pallet'); // the printer with the 3 x 2 label (#322)
  let printed = 0;
  for (const data of tags) {
    try {
      const res = await localPrintService.printTags({
        tags: [{ kind: 'pallet', data: data as unknown as Record<string, unknown>, doc_name: `Pallet-${data.qr}` }],
        ...PALLET_TAG_SIZE,
        ...(to ?? (printerName ? { printer_name: printerName } : {})),
      });
      if (res && res.success === false) {
        const why = [res.message, res.error].filter(Boolean).join(': ');
        throw new Error(
          why.includes('Unknown tag kind') ? `Update the print server to ${PALLET_TAG_SERVER} or later (${why}).` : why,
        );
      }
    } catch (err) {
      const why = err instanceof Error ? err.message : String(err);
      return {
        printed,
        failed: tags.length - printed,
        error: why.includes('Update the print server') ? why : `${why} (pallet tags need print server ${PALLET_TAG_SERVER}).`,
      };
    }
    printed += 1;
  }
  return { printed, failed: 0 };
}
