/** The dispute's one table (Dash Update #238): the same columns, search, filters and sort as B-Stock's page. */
import type { BStockDisputeLineDTO, BStockManifestColumnDTO, BStockManifestDTO } from '../../../api/bstockDisputes.api';

export type Cell = string | number | null;

export interface DisputeRow {
  cells: Cell[];
  line: number;
  /** Has a disputed line, kept or taken off. Filters and sort use this, so a row stays in its place when clicked. */
  disputed: boolean;
  removed: boolean;
  manifestRowId: number | null;
  text: string;
}

export interface TableView {
  search: string;
  show: '' | 'Yes' | 'No';
  picks: Record<number, string>;
  sort: { i: number; dir: 1 | -1 } | null;
}

export const LINE_COL = 4;
export const VALUE_COL = 2;

/** Static parts of the rows (the search text is built once); `removed` is put on by `markRemoved`. */
export function buildRows(manifest: BStockManifestDTO): DisputeRow[] {
  return manifest.rows.map((cells) => ({
    cells,
    line: Number(cells[LINE_COL]),
    disputed: cells[0] === 'Yes',
    removed: false,
    manifestRowId: null,
    text: cells.join(' \n ').toLowerCase(),
  }));
}

export function markRemoved(rows: DisputeRow[], lines: BStockDisputeLineDTO[]): DisputeRow[] {
  const by = new Map<number, BStockDisputeLineDTO[]>();
  for (const l of lines) by.set(l.row_number, [...(by.get(l.row_number) ?? []), l]);
  return rows.map((r) => {
    const own = by.get(r.line);
    if (!own) return r;
    return { ...r, manifestRowId: own[0].manifest_row_id, removed: own.every((l) => l.removed) };
  });
}

export function firstDir(col: BStockManifestColumnDTO, i: number): 1 | -1 {
  return i < 3 || col.kind === 'money' ? -1 : 1;
}

/** A click on a column: its first direction, then the other, then the manifest's own order. */
export function nextSort(sort: TableView['sort'], i: number, col: BStockManifestColumnDTO): TableView['sort'] {
  const dir = firstDir(col, i);
  if (!sort || sort.i !== i) return { i, dir };
  return sort.dir === dir ? { i, dir: dir === 1 ? -1 : 1 } : null;
}

export function viewRows(rows: DisputeRow[], v: TableView): DisputeRow[] {
  const words = v.search.toLowerCase().split(/\s+/).filter(Boolean);
  const picks = Object.entries(v.picks).filter(([, value]) => value);
  const out = rows.filter((r) => {
    if (v.show && r.disputed !== (v.show === 'Yes')) return false;
    for (const [i, value] of picks) if (String(r.cells[Number(i)]) !== value) return false;
    return words.every((w) => r.text.includes(w));
  });
  if (!v.sort) return out;
  const { i, dir } = v.sort;
  const empty = (c: Cell) => c === null || c === '';
  return out.sort((a, b) => {
    const x = a.cells[i];
    const y = b.cells[i];
    if (empty(x) || empty(y)) return empty(x) && empty(y) ? a.line - b.line : empty(x) ? 1 : -1;
    const c = typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), 'en', { numeric: true });
    return c ? c * dir : a.line - b.line;
  });
}

export function pickValues(rows: DisputeRow[], i: number): string[] {
  return [...new Set(rows.map((r) => r.cells[i]).filter((c) => c !== null && c !== '').map(String))].sort();
}

export function cellText(kind: BStockManifestColumnDTO['kind'], v: Cell): string {
  if (v === null || v === undefined || v === '') return '';
  if (kind === 'money' && typeof v === 'number') {
    return `$${v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }
  if (kind === 'pct') return `${Number(Number(v).toFixed(1))}%`;
  return String(v);
}
