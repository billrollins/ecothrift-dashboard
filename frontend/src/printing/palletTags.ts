/**
 * Pallet tags on 3 x 2 labels (Dash Update #282; owner 2026-12-09: "Order number: pallet # or simply pallet 1...2...etc").
 * Dash sends data only; the print server draws kind `pallet` (1.11.0, `printserver/services/tag_designs.py`).
 *
 * The QR is what the phone's Next pallet and Processing's pallet box read: the manifest pallet id when there is one
 * (its short label), else `#3` (the pallet number).
 */
import type { TruckPalletDTO } from '../api/truckPallets.api';
import { localPrintService } from '../services/localPrintService';
import type { PrintTagsResult } from './printTags';

export const PALLET_TAG_SIZE = { w_in: 3, h_in: 2, dpi: 203 } as const;
export const PALLET_TAG_SERVER = '1.11.0';
/** This computer's printer for pallet tags ('' = its label printer). */
export const PALLET_TAG_PRINTER_KEY = 'pallet_tag_printer';

export interface PalletTagData {
  order_number: string;
  /** Big on the tag: the manifest pallet id, or PALLET 3. */
  pallet: string;
  qr: string;
  vendor: string;
  /** "3 of 6" for numbered pallets; '' when the manifest names it. */
  count: string;
}

type LedgerPallet = Pick<TruckPalletDTO, 'number' | 'code' | 'label'>;

export function palletTagData(
  pallet: LedgerPallet,
  order: { orderNumber: string; vendor: string; total: number },
): PalletTagData {
  const named = Boolean(pallet.code);
  return {
    order_number: order.orderNumber,
    pallet: named ? pallet.label : `PALLET ${pallet.number}`,
    qr: named ? pallet.label : `#${pallet.number}`,
    vendor: order.vendor,
    count: named ? '' : `${pallet.number} of ${order.total}`,
  };
}

/**
 * One tag per pallet 1..total: the ledger's pallet when it has one (a manifest id prints that id), else PALLET n.
 * `total` is never less than the pallets the ledger already holds.
 */
export function palletTagList(
  ledger: LedgerPallet[],
  total: number,
  order: { orderNumber: string; vendor: string },
): PalletTagData[] {
  const byNumber = new Map(ledger.map((p) => [p.number, p]));
  const n = Math.max(total, ...ledger.map((p) => p.number), 0);
  return Array.from({ length: n }, (_, i) => {
    const number = i + 1;
    const p = byNumber.get(number) ?? { number, code: '', label: '' };
    return palletTagData(p, { ...order, total: n });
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
  let printed = 0;
  for (const data of tags) {
    try {
      const res = await localPrintService.printTags({
        tags: [{ kind: 'pallet', data: data as unknown as Record<string, unknown>, doc_name: `Pallet-${data.qr}` }],
        ...PALLET_TAG_SIZE,
        ...(printerName ? { printer_name: printerName } : {}),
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
