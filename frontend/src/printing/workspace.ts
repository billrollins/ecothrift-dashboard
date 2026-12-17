/**
 * This computer's workspace (Dash Update #322, Bill 2026-12-17): its name (Retail-1, Processing-3) and one card per
 * printer, with the label loaded in it (size and color). Kept on the print server (1.15.0), so every browser on the
 * computer shares it. Nobody picks a printer to print: a tag goes to the printer that has its label.
 */
import { localPrintService } from '../services/localPrintService';
import { LABEL_PRESETS, type LabelSize } from './labelSize';

export const WORKSPACE_SERVER = '1.15.0';

/** Each area and how many of it there are (Misc takes any number). */
export const AREAS = { Retail: 2, Processing: 4, Mobile: 1, Office: 3, Misc: 20 } as const;
export type Area = keyof typeof AREAS;

export const LABEL_BRANDS = ['Nelko', 'Rollo'] as const;
export const RECEIPT_BRANDS = ['Munbyn', 'Star'] as const;
export type PrinterBrand = (typeof LABEL_BRANDS)[number] | (typeof RECEIPT_BRANDS)[number];

export type LabelSizeKey = '1.5x1' | '2.25x1.25' | '3x2';
export type LabelColor = 'green' | 'blue' | 'orange' | 'pink' | 'white';
export interface LoadedLabel {
  size: LabelSizeKey;
  color: LabelColor;
}

export const LABEL_COLORS: Record<LabelColor, { word: string; hex: string }> = {
  green: { word: 'Green', hex: '#9CCC3C' },
  blue: { word: 'Blue', hex: '#64B5F6' },
  orange: { word: 'Orange', hex: '#FFA94D' },
  pink: { word: 'Pink', hex: '#F48FB1' },
  white: { word: 'White', hex: '#FFFFFF' },
};

/** The labels we load every day, by name. */
export const COMMON_LABELS: Array<LoadedLabel & { name: string }> = [
  { name: 'General', size: '1.5x1', color: 'green' },
  { name: 'Weekly Bins', size: '2.25x1.25', color: 'pink' },
  { name: 'Monthly Bins', size: '2.25x1.25', color: 'blue' },
];

export interface PrinterCard extends Partial<LoadedLabel> {
  /** The printer's name in Windows. */
  name: string;
  brand: PrinterBrand;
  number: number;
  /** Dash gives the printer the label size with each job, so the Windows paper setting does not matter. */
  send_size?: boolean;
  /** The paper Windows has for it (label printers; only from `GET /workspace`). */
  windows?: { w_in: number | null; h_in: number | null; state: 'ok' | 'turned' | 'wrong' | 'unknown'; takes_size: boolean };
}

export interface Workspace {
  area: Area | '';
  number: number;
  printers: PrinterCard[];
}

export type LabelCard = PrinterCard & LoadedLabel;
export const isLabelPrinter = (c: PrinterCard): c is LabelCard => !!c.size && !!c.color;

/** "2.25 x 1.25 Pink" */
export const labelWords = (l: LoadedLabel) => `${l.size.replace('x', ' x ')} ${LABEL_COLORS[l.color].word}`;
/** "Weekly Bins", or '' for a label without a name. */
export const labelName = (l: LoadedLabel) => COMMON_LABELS.find((c) => c.size === l.size && c.color === l.color)?.name ?? '';
export const workspaceName = (ws: Pick<Workspace, 'area' | 'number'>) => (ws.area ? `${ws.area}-${ws.number}` : '');
export const labelKey = (l: LoadedLabel) => `${l.size}|${l.color}`;

/** The next free printer number. */
export function nextNumber(printers: PrinterCard[]): number {
  let n = 1;
  while (printers.some((p) => p.number === n)) n += 1;
  return n;
}

/** What a tag needs: the everyday green label, the pink bin label, or the 3 x 2 pallet label. */
export type LabelNeed = 'general' | 'weekly_bins' | 'pallet';

/** The printer with the label a tag needs: the exact label first, then the same color (or, for a pallet, the size). */
export function cardFor(need: LabelNeed, printers: PrinterCard[]): LabelCard | null {
  const cards = printers.filter(isLabelPrinter);
  if (need === 'pallet') return cards.find((c) => c.size === '3x2') ?? null;
  const want = COMMON_LABELS[need === 'general' ? 0 : 1];
  return cards.find((c) => c.size === want.size && c.color === want.color) ?? cards.find((c) => c.color === want.color) ?? null;
}

export interface PrintTarget extends LabelSize {
  printer_name?: string;
  send_size?: boolean;
}

export function targetOf(card: LabelCard): PrintTarget {
  const p = LABEL_PRESETS.find((x) => x.key === card.size)!;
  return { w_in: p.w_in, h_in: p.h_in, dpi: 203, printer_name: card.name, ...(card.send_size ? { send_size: true } : {}) };
}

/** This computer's cards, or null when none are set up (or its print server is older): everything prints as before. */
export async function readCards(): Promise<PrinterCard[] | null> {
  try {
    const ws = await localPrintService.getCards();
    return ws?.printers?.length ? ws.printers : null;
  } catch {
    return null;
  }
}

/** Where a tag prints: the printer with its label, or null to print as before (no cards, or none has that label). */
export async function targetFor(need: LabelNeed): Promise<PrintTarget | null> {
  const cards = await readCards();
  const card = cards && cardFor(need, cards);
  return card ? targetOf(card) : null;
}
