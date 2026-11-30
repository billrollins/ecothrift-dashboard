import { useDeferredValue, useEffect, useMemo, useRef, useState } from 'react';
import { Box, Button, MenuItem, TextField, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import type { BStockDisputeLineDTO, BStockHappenedDTO, BStockManifestDTO } from '../../../api/bstockDisputes.api';
import {
  buildRows, cellText, markRemoved, nextSort, pickValues, VALUE_COL, viewRows, type DisputeRow, type TableView,
} from './disputeTable';

const ROW = 32;
const OVER = 12;
const HEIGHT = 620;
const ACTION = 164;
const HAPPENED = 250;

const right = (kind: string) => kind === 'money' || kind === 'num' || kind === 'pct';

/** The one table: search, filters, sort. Only the rows in sight are drawn, so a 3,000-line manifest is as fast as 60. */
export function BStockDisputeTable({
  manifest, lines, happened, editable, onMove, onMark,
}: {
  manifest: BStockManifestDTO;
  lines: BStockDisputeLineDTO[];
  happened: BStockHappenedDTO[];
  editable: boolean;
  onMove: (row: DisputeRow, removed: boolean) => void;
  /** Mark what really happened on a line (the Processing dispute window). */
  onMark: (line: number) => void;
}) {
  const [view, setView] = useState<TableView>({ search: '', show: '', picks: {}, sort: null });
  const [top, setTop] = useState(0);
  const grid = useRef<HTMLDivElement>(null);
  const fixed = useMemo(() => buildRows(manifest), [manifest]);
  const rows = useMemo(() => markRemoved(fixed, lines), [fixed, lines]);
  const words = useMemo(() => new Map(happened.map((h) => [h.row_number, h.words])), [happened]);
  const search = useDeferredValue(view.search);
  const shown = useMemo(() => viewRows(rows, { ...view, search }), [rows, view, search]);
  const cols = manifest.columns;

  // A new search, filter or sort starts at the top; taking a line off does not.
  useEffect(() => {
    if (grid.current) grid.current.scrollTop = 0;
    setTop(0);
  }, [search, view.show, view.picks, view.sort]);

  const from = Math.max(0, Math.floor(top / ROW) - OVER);
  const to = Math.min(shown.length, Math.ceil((top + HEIGHT) / ROW) + OVER);
  const width = cols.reduce((sum, c) => sum + c.width, 0) + (editable ? ACTION + HAPPENED : 0);
  const value = shown.reduce((sum, r) => sum + (r.removed ? 0 : Number(r.cells[VALUE_COL] ?? 0)), 0);
  const picks = cols.map((c, i) => ({ c, i })).filter(({ c }) => c.filter)
    .map(({ c, i }) => ({ label: c.label, i, values: pickValues(fixed, i) })).filter((p) => p.values.length > 1);

  return (
    <Box>
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, alignItems: 'center', mb: 1 }}>
        <TextField
          size="small" placeholder="Search" type="search" value={view.search} sx={{ flex: '1 1 260px', minWidth: 220 }}
          inputProps={{ 'aria-label': 'Search', spellCheck: false }}
          onChange={(e) => setView((v) => ({ ...v, search: e.target.value }))}
        />
        <ToggleButtonGroup
          size="small" exclusive value={view.show}
          onChange={(_e, show: TableView['show'] | null) => { if (show !== null) setView((v) => ({ ...v, show })); }}
        >
          <ToggleButton value="" sx={{ px: 1.5, textTransform: 'none' }}>All</ToggleButton>
          <ToggleButton value="Yes" sx={{ px: 1.5, textTransform: 'none' }}>Disputed</ToggleButton>
          <ToggleButton value="No" sx={{ px: 1.5, textTransform: 'none' }}>Not disputed</ToggleButton>
        </ToggleButtonGroup>
        {picks.map((p) => (
          <TextField
            key={p.label} select size="small" value={view.picks[p.i] ?? ''} sx={{ width: 150 }}
            SelectProps={{ displayEmpty: true, 'aria-label': p.label } as object}
            onChange={(e) => setView((v) => ({ ...v, picks: { ...v.picks, [p.i]: e.target.value } }))}
          >
            <MenuItem value="">{p.label}: all</MenuItem>
            {p.values.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
          </TextField>
        ))}
        <Typography data-testid="dispute-count" sx={{ fontSize: 13, color: 'text.secondary', minWidth: 190, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
          {shown.length.toLocaleString('en-US')} {shown.length === 1 ? 'line' : 'lines'}, {cellText('money', value)} disputed
        </Typography>
      </Box>

      <Box
        ref={grid}
        onScroll={(e) => setTop(e.currentTarget.scrollTop)}
        sx={{
          height: HEIGHT, overflow: 'auto', border: 1, borderColor: 'divider', borderRadius: 1, bgcolor: 'background.paper', overflowAnchor: 'none',
          '& table': { width, borderCollapse: 'separate', borderSpacing: 0, tableLayout: 'fixed', fontSize: 13 },
          '& th': { position: 'sticky', top: 0, zIndex: 1, height: 34, px: 1, bgcolor: 'grey.100', borderBottom: 1, borderColor: 'divider', fontSize: 12, color: 'text.secondary', textAlign: 'left', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', cursor: 'pointer', userSelect: 'none' },
          '& td': { height: ROW, boxSizing: 'border-box', px: 1, py: 0, borderBottom: 1, borderColor: 'divider', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' },
          '& .n': { textAlign: 'right', fontVariantNumeric: 'tabular-nums' },
          '& tr.y td': { bgcolor: '#fff5f5' },
          '& tr.y td.yn': { color: 'error.main', fontWeight: 800 },
          '& tr.off td': { bgcolor: 'grey.100', color: 'text.disabled' },
          '& .act': { position: 'sticky', left: 0, zIndex: 1 },
          '& th.act': { zIndex: 2, cursor: 'default' },
          '& tr.no td.act': { bgcolor: 'background.paper' },
          '& tr.pad td': { height: 'auto', p: 0, border: 0 },
        }}
      >
        <table>
          <colgroup>
            {editable ? <col style={{ width: ACTION }} /> : null}
            {editable ? <col style={{ width: HAPPENED }} /> : null}
            {cols.map((c) => <col key={c.label} style={{ width: c.width }} />)}
          </colgroup>
          <thead>
            <tr>
              {editable ? <th className="act" aria-label="Action" /> : null}
              {editable ? <th style={{ cursor: 'default' }}>What happened</th> : null}
              {cols.map((c, i) => (
                <th
                  key={c.label} className={right(c.kind) ? 'n' : undefined} title={c.label}
                  aria-sort={view.sort?.i === i ? (view.sort.dir > 0 ? 'ascending' : 'descending') : 'none'}
                  onClick={() => setView((v) => ({ ...v, sort: nextSort(v.sort, i, c) }))}
                >
                  {c.label} <Box component="span" sx={{ display: 'inline-block', width: 12, color: 'success.main' }}>{view.sort?.i === i ? (view.sort.dir > 0 ? '▲' : '▼') : ''}</Box>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {from > 0 ? <tr className="pad"><td colSpan={cols.length + 2} style={{ height: from * ROW }} /></tr> : null}
            {shown.slice(from, to).map((r) => (
              <tr
                key={r.line} className={r.disputed ? (r.removed ? 'off' : 'y') : 'no'}
                data-testid={`dispute-line-${r.line}`} data-removed={r.removed ? 'yes' : 'no'}
              >
                {editable ? (
                  <td className="act">
                    {r.disputed ? (
                      <Button
                        size="small" fullWidth variant="outlined" color={r.removed ? 'primary' : 'inherit'}
                        onClick={() => onMove(r, !r.removed)}
                        sx={{ whiteSpace: 'nowrap', height: 24, py: 0, px: 0.5, fontSize: 12, bgcolor: 'background.paper' }}
                      >
                        {r.removed ? 'Put back' : 'Remove from dispute'}
                      </Button>
                    ) : null}
                  </td>
                ) : null}
                {editable ? (
                  <td title={words.get(r.line) || undefined}>
                    <Button
                      size="small" variant="text" color="inherit" onClick={() => onMark(r.line)}
                      sx={{ justifyContent: 'flex-start', textTransform: 'none', fontWeight: 400, fontSize: 12.5, height: 24, py: 0, px: 0.5, maxWidth: '100%', minWidth: 60, overflow: 'hidden', whiteSpace: 'nowrap', color: words.get(r.line) ? 'inherit' : 'text.disabled' }}
                    >
                      {words.get(r.line) || 'Mark'}
                    </Button>
                  </td>
                ) : null}
                {cols.map((c, i) => {
                  const text = i === 0 ? (r.disputed && !r.removed ? 'Yes' : 'No') : cellText(c.kind, r.cells[i]);
                  return <td key={c.label} className={i === 0 ? 'yn' : right(c.kind) ? 'n' : undefined} title={text}>{text}</td>;
                })}
              </tr>
            ))}
            {to < shown.length ? <tr className="pad"><td colSpan={cols.length + 2} style={{ height: (shown.length - to) * ROW }} /></tr> : null}
          </tbody>
        </table>
      </Box>
    </Box>
  );
}
