/**
 * One row of Needs attention: a table row on a computer, a card on a phone, with the same two buttons (THE BINS and New
 * Price) and, once done, Print again and Undo. Nothing in a row changes its size: every note has its room already.
 */
import { memo, type ReactNode } from 'react';
import { Box, Button, IconButton, Link, Paper, Stack, TableCell, TableRow, Typography } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import type { AttentionRow, RetailAction } from '../../api/retail.api';
import { useOptionalObjectModal } from '../../components/objects/ObjectModal';
import { IconEdit } from '../../icons/ecoIcons';
import { formatCurrency, formatNumber } from '../../utils/format';
import { printOwedWords, type RowWork } from './attentionWork';

const PINK = '#e0267d';
const PINK_DARK = '#b81d66';

const ROW_HEIGHT = 56;
/** More units than this are never done at once: the server refuses them (`TOO_MANY`, `apps/retail/services/moves.py`). */
const MOST_UNITS = 2000;

/** "9.00" -> "$9", "9.50" -> "$9.50": short enough for a button. */
export const shortMoney = (value: string) => formatCurrency(value).replace(/\.00$/, '');

/** A typed Price ("12", "$12.50") as the server takes it; null for anything else (a scan, or the Price it has). */
export function typedPrice(text: string, now: string): string | null {
  const m = text.trim().match(/^\$?(\d{1,5}(?:\.\d{0,2})?|\.\d{1,2})$/);
  const price = m ? Number(m[1]) : 0;
  return price > 0 && price !== Number(now) ? price.toFixed(2) : null;
}

export interface RowHandlers {
  /** `noTags`: a New Price without printing (hundreds of tags are a sign's work). */
  act: (row: AttentionRow, action: RetailAction, newPrice?: string, noTags?: boolean) => void;
  /** Ask for another New Price, in a field beside the button that was clicked. */
  askPrice: (row: AttentionRow, anchor: HTMLElement) => void;
  printAgain: (row: AttentionRow, work: RowWork) => void;
  undo: (row: AttentionRow, work: RowWork) => void;
}

interface RowProps extends RowHandlers {
  row: AttentionRow;
  work?: RowWork;
}

const over = (work?: RowWork) => !!(work?.done || work?.gone);

// ── The two buttons, or what was done ─────────────────────────────────────────

export const binsLook = (solid: boolean) => (solid
  ? { bgcolor: PINK, color: 'common.white', '&:hover': { bgcolor: PINK_DARK } }
  : { color: PINK, borderColor: PINK, '&:hover': { borderColor: PINK_DARK, bgcolor: 'rgba(224, 38, 125, 0.08)' } });

function RowActions({ row, work, big, act, askPrice, printAgain, undo }: RowProps & { big?: boolean }) {
  const height = big ? 44 : 34;

  if (work && over(work)) {
    const { done } = work;
    const quiet = { height, px: 1, minWidth: 0, flexShrink: 0, whiteSpace: 'nowrap', textTransform: 'none' } as const;
    return (
      <Stack direction="row" alignItems="center" spacing={0.5} sx={{ height }}>
        <Typography noWrap sx={{ flex: 1, minWidth: 0, fontSize: 15, fontWeight: 800, fontVariantNumeric: 'tabular-nums' }}>
          {!done ? 'Already done'
            : done.action === 'bins' ? `${formatNumber(done.done)} in THE BINS`
              : `${formatNumber(done.done)} at ${formatCurrency(done.new_price)}`}
        </Typography>
        {done ? (
          <>
            <Button size="small" disabled={!!work.busy} onClick={() => printAgain(row, work)} sx={quiet}>
              {work.printed ? printOwedWords(work) : 'Print'}
            </Button>
            <Button size="small" color="inherit" disabled={!!work.busy} onClick={() => undo(row, work)} sx={quiet}>Undo</Button>
          </>
        ) : null}
      </Stack>
    );
  }

  const off = !!work?.busy;
  const newPrice = row.pick?.new_price;
  const tooMany = row.units_all > MOST_UNITS;
  // Not all of them fit: on THE BINS page they are scanned one by one, as many as there is room for.
  const room = work?.room ?? row.bins_room;
  const fits = work?.room == null && room >= row.units_all && !tooMany;
  const binsWords = row.age_18 ? '18+' : fits ? 'THE BINS' : room ? `THE BINS: ${formatNumber(room)} fit` : 'THE BINS: full';
  const look = {
    height, px: 0.5, minWidth: 0, whiteSpace: 'nowrap', textTransform: 'none', fontSize: big ? 14 : 13, fontWeight: 800, letterSpacing: 0,
  } as const;
  const binsProps = {
    fullWidth: true,
    variant: row.pick?.action === 'bins' ? 'contained' as const : 'outlined' as const,
    disableElevation: true,
    sx: [look, binsLook(row.pick?.action === 'bins')],
  };
  return (
    // Two buttons of one width, so the same thing is always under the pointer from row to row.
    <Box sx={{ display: 'grid', gridTemplateColumns: `minmax(0, 1fr) minmax(0, 1fr) ${big ? 44 : 28}px`, gap: 0.75, alignItems: 'center' }}>
      {!fits && room && !row.age_18 ? (
        <Button {...binsProps} component={RouterLink} to="/processing/bins" disabled={off}>{binsWords}</Button>
      ) : (
        <Button {...binsProps} disabled={off || row.age_18 || !fits} onClick={() => act(row, 'bins')}>{binsWords}</Button>
      )}
      <Button
        fullWidth variant={row.pick?.action === 'price' ? 'contained' : 'outlined'} disableElevation disabled={off || tooMany} sx={look}
        onClick={(e) => (newPrice ? act(row, 'price', newPrice) : askPrice(row, e.currentTarget))}
      >
        {tooMany ? `Over ${formatNumber(MOST_UNITS)}` : newPrice ? `New Price ${shortMoney(newPrice)}` : 'New Price'}
      </Button>
      <IconButton
        size="small" disabled={off || tooMany} aria-label="Another New Price" title="Another New Price"
        onClick={(e) => askPrice(row, e.currentTarget)} sx={{ width: big ? 44 : 28, height: big ? 44 : 28 }}
      >
        <IconEdit fontSize="small" />
      </IconButton>
    </Box>
  );
}

// ── The facts ─────────────────────────────────────────────────────────────────

/** Long words end in "..." after one line or two; the whole text is on hover. */
const CUT = {
  1: { display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' },
  2: { display: '-webkit-box', WebkitBoxOrient: 'vertical', WebkitLineClamp: 2, overflow: 'hidden', wordBreak: 'break-word' },
} as const;

function Photo({ url, size }: { url: string | null; size: number }) {
  return (
    <Box sx={{ width: size, height: size, flexShrink: 0, borderRadius: 1, overflow: 'hidden', bgcolor: 'action.hover' }}>
      {url ? (
        <Box component="img" src={url} alt="" loading="lazy" onError={(e) => { e.currentTarget.style.visibility = 'hidden'; }}
          sx={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
      ) : null}
    </Box>
  );
}

function Title({ row, lines = 1 }: { row: AttentionRow; lines?: 1 | 2 }) {
  const modal = useOptionalObjectModal();
  return (
    <Link
      component="button" type="button" underline="hover" color="text.primary" title={row.title}
      onClick={() => modal?.openObject({ type: 'product', id: row.product_id })}
      sx={{
        ...CUT[lines], width: '100%', textAlign: 'left', fontSize: 14, fontWeight: 700, lineHeight: 1.3,
      }}
    >
      {row.title}
    </Link>
  );
}

const under = (row: AttentionRow) => [row.brand, row.category].filter(Boolean).join(' · ');

/** Why this pick; in red what went wrong; while a long print runs, how many. Never more than two lines. */
function Reason({ row, work, lines = 2 }: { row: AttentionRow; work?: RowWork; lines?: 1 | 2 }) {
  const labels = work?.busy === 'printing' && work.done ? work.left?.length ?? work.done.done : 0;
  const text = work?.problem || (labels ? `Printing ${formatNumber(labels)}` : row.pick?.why ?? '');
  return (
    <Typography
      title={text} role={work?.problem ? 'alert' : undefined} color={work?.problem ? 'error' : 'text.secondary'}
      sx={{
        ...CUT[lines], fontSize: 13, lineHeight: 1.3, fontWeight: work?.problem ? 700 : 500,
        opacity: over(work) && !work?.problem ? 0.5 : 1,
      }}
    >
      {text}
    </Typography>
  );
}

/** Units that need attention; under it "of 12" when more of them are on the shelf at this Price. */
function Units({ row }: { row: AttentionRow }) {
  return (
    <>
      <Box component="span" sx={{ fontSize: 15, fontWeight: 800 }}>{formatNumber(row.units)}</Box>
      {row.units_all > row.units ? (
        <Typography component="div" variant="caption" color="text.secondary" sx={{ lineHeight: 1 }}>of {formatNumber(row.units_all)}</Typography>
      ) : null}
    </>
  );
}

/** A computer's row. `wide`: photo, Retail, Sold and the reason have their own columns; else the reason is under the title. */
export const AttentionTableRow = memo(function AttentionTableRow({ row, work, wide, ...on }: RowProps & { wide: boolean }) {
  const fact = over(work) ? { opacity: 0.45 } : undefined;
  return (
    <TableRow hover data-testid={`attention-${row.key}`} sx={{ height: ROW_HEIGHT, bgcolor: over(work) ? 'action.hover' : undefined }}>
      {wide ? <TableCell sx={fact}><Photo url={row.photo} size={40} /></TableCell> : null}
      <TableCell>
        <Box sx={fact}><Title row={row} /></Box>
        {wide ? (
          <Typography variant="caption" color="text.secondary" noWrap component="div" title={under(row)} sx={{ lineHeight: 1.4, ...fact }}>
            {under(row)}
          </Typography>
        ) : <Reason row={row} work={work} lines={1} />}
      </TableCell>
      <TableCell align="right" sx={fact}><Units row={row} /></TableCell>
      <TableCell align="right" sx={{ fontWeight: 700, ...fact }}>{formatCurrency(row.price)}</TableCell>
      {wide ? <TableCell align="right" sx={fact}>{row.retail ? formatCurrency(row.retail) : ''}</TableCell> : null}
      <TableCell align="right" sx={fact}>{formatNumber(row.days)}</TableCell>
      {wide ? <TableCell align="right" sx={fact}>{formatNumber(row.sold_90)}</TableCell> : null}
      {wide ? <TableCell className="why"><Reason row={row} work={work} /></TableCell> : null}
      <TableCell><RowActions row={row} work={work} {...on} /></TableCell>
    </TableRow>
  );
});

/** A phone's row: the same facts and buttons as a card. */
export const AttentionCard = memo(function AttentionCard({ row, work, ...on }: RowProps) {
  const fact = over(work) ? { opacity: 0.45 } : undefined;
  const facts: Array<[string, ReactNode]> = [
    ['Units', <Units key="u" row={row} />],
    ['Price', formatCurrency(row.price)],
    ['Retail', row.retail ? formatCurrency(row.retail) : ''],
    ['Days', formatNumber(row.days)],
    ['Sold 90d', formatNumber(row.sold_90)],
  ];
  return (
    <Paper variant="outlined" data-testid={`attention-${row.key}`} sx={{ p: 1.25, mb: 1, bgcolor: over(work) ? 'action.hover' : undefined }}>
      <Stack direction="row" spacing={1.25} sx={fact}>
        <Photo url={row.photo} size={52} />
        <Box sx={{ minWidth: 0, flex: 1 }}>
          <Title row={row} lines={2} />
          <Typography variant="caption" color="text.secondary" noWrap component="div">{under(row)}</Typography>
        </Box>
      </Stack>
      <Box sx={{ display: 'grid', gridTemplateColumns: '0.8fr 1.2fr 1.2fr 0.7fr 1fr', gap: 0.5, mt: 0.75, ...fact }}>
        {facts.map(([label, value]) => (
          <Box key={label} sx={{ minWidth: 0, fontSize: 14, fontWeight: 700, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }}>
            <Typography variant="caption" color="text.secondary" component="div" sx={{ lineHeight: 1.2 }}>{label}</Typography>
            {value}
          </Box>
        ))}
      </Box>
      <Box sx={{ height: 34, my: 0.75 }}><Reason row={row} work={work} /></Box>
      <RowActions row={row} work={work} big {...on} />
    </Paper>
  );
});
