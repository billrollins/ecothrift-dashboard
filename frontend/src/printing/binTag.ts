/**
 * The pink THE BINS label (Dash Update #322): drawn by the print server (`bin`). It prints on the printer with the pink
 * label (`workspace.ts`), at that label's size. A computer without printer cards uses its Printing > THE BINS choice.
 */
import type { BinTagData } from '../api/bins.api';
import { localPrintService } from '../services/localPrintService';
import { cardFor, COMMON_LABELS, labelWords, readCards, targetOf, type PrintTarget } from './workspace';
import { binLabelSize, readPrintPrefs, type PrintPrefs } from './printPrefs';

/** The release that draws today's label (1.13.0 drew the first one; older ones answer "Unknown tag kind"). */
export const BIN_TAG_SERVER = '1.14.0';

export const SAMPLE_BIN_TAG: BinTagData = {
  title: 'Test label, do not use', retail: '$28', band: 'WEEKLY', sku: 'TEST', qr: 'HTTPS://ECOTHRIFT.US/I/BN-ITM0000000',
  days: [['Fri', '$14', '$13'], ['Sat', '$13', '$11'], ['Sun', '$11', '$10'], ['Mon', '$6', '$4'], ['Tue', '$4', '$3'],
    ['Wed', '$3', '$1'], ['Thu', '$1', 'FREE']],
};

/** Said when no printer here has the pink label. */
export const LOAD_PINK = `Load ${labelWords(COMMON_LABELS[1])}`;

export interface BinPrintOptions {
  prefs?: PrintPrefs;
  anyway?: boolean;
}

/**
 * Print one bin label. Answers the error, or null. With no pink label on this computer it answers "Load 2.25 x 1.25
 * Pink"; `anyway` prints it on the label printer instead.
 */
export function printBinTag(tag: BinTagData, docName: string, options?: BinPrintOptions): Promise<string | null> {
  return printBinTags([tag], docName, options);
}

/** Many bin labels in one request, in order (the print server takes up to 200): same printer and answers as one. */
export async function printBinTags(
  tags: BinTagData[], docName: string, { prefs = readPrintPrefs(), anyway = false }: BinPrintOptions = {},
): Promise<string | null> {
  if (!tags.length) return null;
  const cards = await readCards();
  const card = cards && (cardFor('weekly_bins', cards) ?? (anyway ? cardFor('general', cards) : null));
  if (cards && !card && !anyway) return LOAD_PINK;
  const to: PrintTarget = card ? targetOf(card)
    : { ...binLabelSize(prefs), ...(prefs.binPrinter ? { printer_name: prefs.binPrinter } : {}) };
  try {
    const res = await localPrintService.printTags({
      tags: tags.map((tag) => ({ kind: 'bin' as const, data: tag as unknown as Record<string, unknown>, doc_name: docName })),
      ...to,
    });
    if (res && res.success === false) {
      const why = [res.message, res.error].filter(Boolean).join(': ');
      return why.includes('Unknown tag kind') ? `Update the print server to ${BIN_TAG_SERVER} or later.` : why;
    }
    return null;
  } catch (err) {
    const why = err instanceof Error ? err.message : String(err);
    return `${why} (bin labels need print server ${BIN_TAG_SERVER}).`;
  }
}
