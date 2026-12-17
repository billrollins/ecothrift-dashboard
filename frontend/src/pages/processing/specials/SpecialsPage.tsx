/**
 * Processing > Specials (Dash Update #285, owner 2026-12-11): "So when we do new things it will always be in there."
 * Pick the deal (2026 White Elephant), then either print its generic tags (X-rated $5, Kids $5 / $10 / $20, Generic
 * $5 / $10 / $20) or Convert: scan an item, pick the type and price, and its White Elephant tag prints. A converted item
 * takes that price and leaves the website; the register sells it through the new tag. The print server draws the tag
 * (kind `white_elephant`, 1.12.0).
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Alert, Box, Button, IconButton, MenuItem, Paper, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField,
  Typography,
} from '@mui/material';
import AddRounded from '@mui/icons-material/AddRounded';
import RemoveRounded from '@mui/icons-material/RemoveRounded';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';

import {
  convertToSpecial, getSpecialItem, getSpecials, unwrapSpecial, type SpecialItemDTO, type SpecialRow,
  type SpecialTagData,
} from '../../../api/specials.api';
import { PageHead } from '../../../components/layout/PageHead';
import { currentLabelSize } from '../../../printing/printTags';
import { targetFor } from '../../../printing/workspace';
import { localPrintService } from '../../../services/localPrintService';

export const SPECIAL_TAG_SERVER = '1.12.0';
const DEAL_KEY = 'specials_deal';

/** Staff words for a row: "X-rated", "Kids", "Generic". */
export function rowKind(row: Pick<SpecialRow, 'cheeky' | 'type'>): string {
  if (row.cheeky) return 'X-rated';
  if (row.type.toUpperCase() === 'KIDS') return 'Kids';
  return 'Generic';
}

const dollars = (price: string) => `$${price.replace(/\.00$/, '')}`;

async function printSpecialTags(tag: SpecialTagData, copies: number, docName: string): Promise<string | null> {
  const size = (await targetFor('general')) ?? (await currentLabelSize());
  try {
    const res = await localPrintService.printTags({
      tags: Array.from({ length: copies }, () => ({
        kind: 'white_elephant' as const, data: tag as unknown as Record<string, unknown>, doc_name: docName,
      })),
      ...size,
    });
    if (res && res.success === false) {
      const why = [res.message, res.error].filter(Boolean).join(': ');
      return why.includes('Unknown tag kind') ? `Update the print server to ${SPECIAL_TAG_SERVER} or later.` : why;
    }
    return null;
  } catch (err) {
    const why = err instanceof Error ? err.message : String(err);
    return `${why} (White Elephant tags need print server ${SPECIAL_TAG_SERVER}).`;
  }
}

function PrintRow({ row }: { row: SpecialRow }) {
  const { enqueueSnackbar } = useSnackbar();
  const [copies, setCopies] = useState(1);
  const [busy, setBusy] = useState(false);
  const print = async () => {
    setBusy(true);
    const error = await printSpecialTags(row.tag, copies, `Tag-${row.code}`);
    setBusy(false);
    enqueueSnackbar(error ?? `${copies} ${rowKind(row)} ${dollars(row.price)} tag${copies === 1 ? '' : 's'} sent`,
      { variant: error ? 'error' : 'success' });
  };
  return (
    <TableRow>
      <TableCell sx={{ fontWeight: 700 }}>{rowKind(row)}</TableCell>
      <TableCell sx={{ fontWeight: 800, fontSize: 20 }}>{dollars(row.price)}</TableCell>
      <TableCell>
        <Stack direction="row" alignItems="center" spacing={0.5}>
          <IconButton size="small" aria-label="Fewer" onClick={() => setCopies((c) => Math.max(1, c - 1))}>
            <RemoveRounded fontSize="small" />
          </IconButton>
          <TextField
            size="small" value={copies} inputProps={{ inputMode: 'numeric', 'aria-label': 'Copies', style: { textAlign: 'center' } }}
            onChange={(e) => setCopies(Math.min(100, Math.max(1, Number(e.target.value.replace(/\D/g, '')) || 1)))}
            sx={{ width: 56 }}
          />
          <IconButton size="small" aria-label="More" onClick={() => setCopies((c) => Math.min(100, c + 1))}>
            <AddRounded fontSize="small" />
          </IconButton>
        </Stack>
      </TableCell>
      <TableCell align="right">
        <Button variant="contained" onClick={print} disabled={busy} sx={{ minWidth: 72 }}>Print</Button>
      </TableCell>
    </TableRow>
  );
}

function ConvertPanel({ rows }: { rows: SpecialRow[] }) {
  const { enqueueSnackbar } = useSnackbar();
  const qc = useQueryClient();
  const scanRef = useRef<HTMLInputElement>(null);
  const [code, setCode] = useState('');
  const [item, setItem] = useState<SpecialItemDTO | null>(null);
  const [error, setError] = useState('');
  const [pick, setPick] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);

  const look = async () => {
    const raw = code.trim();
    if (!raw) return;
    setError('');
    try {
      setItem(await getSpecialItem(raw));
      setCode('');
    } catch (err: unknown) {
      setItem(null);
      setError((err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? 'No item with that tag.');
    }
  };

  const wrap = async () => {
    if (!item || pick == null) return;
    setBusy(true);
    try {
      const gift = await convertToSpecial(item.sku, pick);
      const printError = await printSpecialTags(gift.tag, 1, `Tag-WE-${gift.sku}`);
      enqueueSnackbar(printError ?? `${gift.sku} wrapped as ${gift.special}; tag sent`, { variant: printError ? 'warning' : 'success' });
      setItem(null);
      setPick(null);
      qc.invalidateQueries({ queryKey: ['specials'] });
      scanRef.current?.focus();
    } catch (err: unknown) {
      setError((err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? 'Could not wrap it.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Paper variant="outlined" sx={{ p: 2, flex: 1, minWidth: 360 }}>
      <Typography variant="h6" fontWeight={800}>Convert an item</Typography>
      <Stack direction="row" spacing={1} sx={{ mt: 1.5 }}>
        <TextField
          inputRef={scanRef} autoFocus fullWidth size="small" placeholder="Scan the item's tag" value={code}
          onChange={(e) => setCode(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') look(); }}
        />
        <Button variant="outlined" onClick={look}>Find</Button>
      </Stack>
      {/* Fixed height: the item, an error or nothing never moves the buttons below. */}
      <Box sx={{ height: 64, mt: 1.5 }}>
        {error ? <Alert severity="error" sx={{ py: 0 }}>{error}</Alert> : item ? (
          <Box>
            <Typography fontWeight={700} noWrap>{item.title || item.sku}</Typography>
            <Typography variant="body2" color="text.secondary" noWrap>
              {item.sku} · Price ${item.price}{item.status !== 'on_shelf' ? ` · ${item.status}` : ''}
              {item.wrapped_as ? ` · now ${item.wrapped_as}` : ''}
            </Typography>
          </Box>
        ) : <Typography color="text.secondary">Scan an item, pick its gift, print.</Typography>}
      </Box>
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 1, mt: 1 }}>
        {rows.map((r) => (
          <Button
            key={r.id} variant={pick === r.id ? 'contained' : 'outlined'} onClick={() => setPick(r.id)} disabled={!item}
            sx={{ py: 1, flexDirection: 'column', lineHeight: 1.1, gridRow: r.cheeky ? 'span 2' : undefined }}
          >
            <span style={{ fontSize: 12 }}>{rowKind(r)}</span>
            <span style={{ fontSize: 20, fontWeight: 800 }}>{dollars(r.price)}</span>
          </Button>
        ))}
      </Box>
      <Button
        fullWidth variant="contained" color="success" size="large" sx={{ mt: 1.5 }} disabled={!item || pick == null || busy}
        onClick={wrap}
      >
        Wrap + print tag
      </Button>
    </Paper>
  );
}

export default function SpecialsPage() {
  const { enqueueSnackbar } = useSnackbar();
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ['specials'], queryFn: getSpecials });
  const deals = data?.deals ?? [];
  const [deal, setDeal] = useState(() => localStorage.getItem(DEAL_KEY) ?? '');
  const current = useMemo(() => deals.find((d) => d.name === deal) ?? deals[0], [deals, deal]);
  useEffect(() => { if (current && current.name !== deal) setDeal(current.name); }, [current, deal]);
  const pickDeal = (name: string) => { setDeal(name); localStorage.setItem(DEAL_KEY, name); };

  const rowIds = new Set((current?.rows ?? []).map((r) => r.id));
  const gifts = (data?.gifts ?? []).filter((g) => rowIds.has(g.special_id));

  const unwrap = async (sku: string) => {
    try {
      const res = await unwrapSpecial(sku);
      enqueueSnackbar(`${sku} unwrapped; Price back to $${res.price}`, { variant: 'success' });
      qc.invalidateQueries({ queryKey: ['specials'] });
    } catch {
      enqueueSnackbar(`Could not unwrap ${sku}`, { variant: 'error' });
    }
  };
  const reprint = async (tag: SpecialTagData, sku: string) => {
    const error = await printSpecialTags(tag, 1, `Tag-WE-${sku}`);
    enqueueSnackbar(error ?? `Tag for ${sku} sent`, { variant: error ? 'error' : 'success' });
  };

  return (
    <Box sx={{ p: 2 }}>
      <PageHead>
        <TextField
          select size="small" value={current?.name ?? ''} onChange={(e) => pickDeal(e.target.value)}
          sx={{ minWidth: 220 }} inputProps={{ 'aria-label': 'Deal' }}
        >
          {deals.map((d) => <MenuItem key={d.name} value={d.name}>{d.name}</MenuItem>)}
        </TextField>
      </PageHead>
      {!isLoading && !current ? <Alert severity="info">No specials with tags yet.</Alert> : null}
      {current ? (
        <Stack direction={{ xs: 'column', lg: 'row' }} spacing={2} alignItems="stretch">
          <Paper variant="outlined" sx={{ p: 2, flex: 1, minWidth: 360 }}>
            <Typography variant="h6" fontWeight={800}>Print tags</Typography>
            <Table size="small" sx={{ mt: 1 }}>
              <TableBody>{current.rows.map((r) => <PrintRow key={r.id} row={r} />)}</TableBody>
            </Table>
          </Paper>
          <ConvertPanel rows={current.rows} />
        </Stack>
      ) : null}
      {current ? (
        <Paper variant="outlined" sx={{ p: 2, mt: 2 }}>
          <Typography variant="h6" fontWeight={800}>Wrapped ({gifts.length})</Typography>
          <Box sx={{ maxHeight: 360, overflow: 'auto' }}>
            <Table size="small" stickyHeader>
              <TableHead>
                <TableRow>
                  <TableCell>Item</TableCell><TableCell>As</TableCell><TableCell>Was</TableCell>
                  <TableCell>By</TableCell><TableCell align="right" />
                </TableRow>
              </TableHead>
              <TableBody>
                {gifts.map((g) => (
                  <TableRow key={g.sku}>
                    <TableCell>
                      <Typography variant="body2" fontWeight={700} noWrap sx={{ maxWidth: 360 }}>{g.title || g.sku}</Typography>
                      <Typography variant="caption" color="text.secondary">{g.sku}{g.status === 'sold' ? ' · sold' : ''}</Typography>
                    </TableCell>
                    <TableCell>{g.special}</TableCell>
                    <TableCell>${g.old_price}</TableCell>
                    <TableCell>{g.by}</TableCell>
                    <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
                      <Button size="small" onClick={() => reprint(g.tag, g.sku)}>Reprint</Button>
                      {g.status !== 'sold' ? <Button size="small" color="inherit" onClick={() => unwrap(g.sku)}>Unwrap</Button> : null}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        </Paper>
      ) : null}
    </Box>
  );
}
