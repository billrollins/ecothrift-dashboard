/**
 * One scan of Quick reprice, big: what became of it and what can still be done. The card has one height and every line
 * and button its own place, so nothing moves while a scan is worked on. AI choose shows its reason, the other choice,
 * Print again and Undo; a set percent or dollars shows its numbers and Print again.
 */
import type { ReactNode } from 'react';
import { Box, Button, Card, CircularProgress, Link, Stack, Typography } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import type { QuickRepriceResponse } from '../../api/inventory.api';
import type { Chosen } from '../../api/retail.api';
import { ItemSkuLink } from '../../components/objects/ItemPeek';
import { tbNumber } from '../../components/thriftplus/ThriftBucks';
import { IconConfirm, IconPrint, IconScan, IconUndo } from '../../icons/ecoIcons';
import { formatCurrency } from '../../utils/format';
import { PINK, pricesOf, printWords, scanWords, signedOff, wentInBins, type Scan } from './quickReprice';

const clamp = { display: '-webkit-box', WebkitBoxOrient: 'vertical', overflow: 'hidden', overflowWrap: 'anywhere' } as const;

/** "THE BINS", "New Price $9.00" with the old one struck through, "Choosing…", or what is wrong. */
function Headline({ scan }: { scan: Scan }) {
  const { text, color } = scanWords(scan);
  const prices = scan.state === 'done' && !wentInBins(scan) ? pricesOf(scan) : null;
  const side = { fontSize: { xs: 16, sm: 20 } };
  const [size, height] = scan.as.mode === 'ai' ? [44, 56] : [34, 44]; // on a computer
  return (
    <Stack
      direction="row" spacing={1} alignItems="baseline"
      sx={{ height: { xs: 44, md: height }, flexShrink: 0, whiteSpace: 'nowrap', overflow: 'hidden', color }}
    >
      {prices && <Box component="span" sx={{ ...side, fontWeight: 800 }}>New Price</Box>}
      <Box component="span" sx={{ fontSize: { xs: prices ? 28 : 34, md: size }, lineHeight: { xs: '44px', md: `${height}px` }, fontWeight: 900 }}>
        {text}
      </Box>
      {prices && <Box component="s" sx={{ ...side, color: 'text.secondary' }}>{formatCurrency(prices.old)}</Box>}
      {scan.state === 'working' && <CircularProgress size={18} thickness={5} color="inherit" />}
    </Stack>
  );
}

/** The item; the tag as scanned until the server has said what it is. */
function Who({ scan }: { scan: Scan }) {
  return (
    <Box sx={{ height: { xs: 66, md: 46 }, flexShrink: 0 }}>
      <Typography title={scan.title} sx={{ ...clamp, WebkitLineClamp: { xs: 2, md: 1 }, lineHeight: '22px', fontWeight: 700 }}>
        {scan.title || scan.code}
      </Typography>
      {scan.title ? (
        <Typography variant="body2" color="text.secondary" component="div" noWrap>
          {scan.itemId ? <ItemSkuLink itemId={scan.itemId} sku={scan.sku} /> : scan.sku}
        </Typography>
      ) : null}
    </Box>
  );
}

function Stat({ label, big, struck, children }: { label: string; big?: boolean; struck?: boolean; children: ReactNode }) {
  return (
    <Box sx={{ whiteSpace: 'nowrap' }}>
      <Typography variant="caption" component="div" color={big ? 'success.main' : 'text.secondary'} sx={{ lineHeight: '16px' }}>{label}</Typography>
      <Typography
        component="div" color={big ? 'success.main' : struck ? 'text.secondary' : undefined}
        sx={{ fontSize: big ? { xs: 24, md: 28 } : 18, lineHeight: '28px', fontWeight: big ? 800 : 600, textDecoration: struck ? 'line-through' : undefined }}
      >
        {children}
      </Typography>
    </Box>
  );
}

/** What a set percent or dollars did. The ThriftBucks start over with every New Price. */
function Numbers({ done }: { done: QuickRepriceResponse }) {
  return (
    <Stack direction="row" flexWrap="wrap" useFlexGap columnGap={{ xs: 1.5, md: 2.5 }} rowGap={{ xs: 1, md: 0 }}>
      <Stat label="Old Price" struck>{formatCurrency(done.old_price)}</Stat>
      {done.discount_type === 'retail_percent' ? (
        <>
          <Stat label="Retail">{formatCurrency(done.retail)}</Stat>
          <Stat label="Off retail">{Number(done.discount_value)}%</Stat>
        </>
      ) : <Stat label="Off">{signedOff(Number(done.old_price) - Number(done.new_price))}</Stat>}
      <Stat label="New Price" big>{formatCurrency(done.new_price)}</Stat>
      <Stat label="ThriftBucks">
        {Number(done.thriftbucks_before) > 0 && (
          <Box component="span" sx={{ color: 'text.secondary', fontWeight: 400 }}>{tbNumber(done.thriftbucks_before)} → </Box>
        )}
        {tbNumber(done.thriftbucks)}
      </Stat>
    </Stack>
  );
}

/** Why AI choose did it, and what else there is of the product. */
function Reason({ chosen }: { chosen: Chosen }) {
  return (
    <>
      <Typography sx={{ ...clamp, WebkitLineClamp: 2, fontSize: { xs: 16, md: 18 }, lineHeight: { xs: '22px', md: '26px' } }}>{chosen.why}</Typography>
      <Typography variant="body2" color="text.secondary" component="div" noWrap>
        {chosen.days != null && `${chosen.days} ${chosen.days === 1 ? 'day' : 'days'} at ${formatCurrency(chosen.old_price)}`}
        {chosen.days != null && chosen.more > 0 && ' · '}
        {/* Needs attention lists them only once their ThriftBucks are at 10%. */}
        {chosen.more > 0 && (chosen.flagged
          ? <Link component={RouterLink} to={`/retail/attention?q=${encodeURIComponent(chosen.title)}`}>{chosen.more} more like it</Link>
          : `${chosen.more} more like it`)}
      </Typography>
    </>
  );
}

function Middle({ scan }: { scan: Scan }) {
  const { chosen, repriced, state } = scan;
  if (state === 'undone' && chosen) {
    return <Typography>{chosen.action === 'bins' ? 'Out of THE BINS, ' : ''}Price {formatCurrency(chosen.old_price)} again</Typography>;
  }
  if (chosen) return <Reason chosen={chosen} />;
  if (repriced) return <Numbers done={repriced} />;
  return <Typography title={scan.problem?.text} sx={{ ...clamp, WebkitLineClamp: 3, lineHeight: '22px' }}>{scan.problem?.text}</Typography>;
}

/** "THE BINS instead" or "New Price $9.00 instead"; with no other choice, why not. */
function insteadWords({ other, other_blocked }: Chosen): string {
  if (!other) return other_blocked || 'No other choice';
  return other.action === 'bins' ? 'THE BINS instead' : `New Price ${other.new_price ? `${formatCurrency(other.new_price)} ` : ''}instead`;
}

export interface CardActions {
  onSwitch: (scan: Scan) => void;
  onPrint: (scan: Scan) => void;
  onUndo: (scan: Scan) => void;
}

function Buttons({ scan, onSwitch, onPrint, onUndo }: CardActions & { scan: Scan }) {
  const busy = scan.state === 'working';
  const chosen = scan.state === 'undone' ? null : scan.chosen;
  const pink = chosen?.other?.action === 'bins'
    ? { color: PINK, borderColor: PINK, '&:hover': { borderColor: PINK, bgcolor: 'rgba(224, 38, 125, 0.08)' } } : {};
  const print = scan.label && (
    <Button
      variant="outlined" color={scan.unprinted ? 'error' : 'primary'} startIcon={<IconPrint />} disabled={busy} onClick={() => onPrint(scan)}
      sx={{ gridArea: { xs: '2 / 1', md: '1 / 2' }, px: 1, whiteSpace: 'nowrap' }}
    >
      {printWords(scan)}
    </Button>
  );
  if (scan.as.mode !== 'ai') {
    return <Stack direction="row" justifyContent="flex-end" sx={{ height: { xs: 44, md: 40 }, flexShrink: 0 }}>{print}</Stack>;
  }
  return (
    <Box
      sx={{
        height: { xs: 96, md: 40 }, flexShrink: 0, display: 'grid', gap: 1,
        gridTemplateColumns: { xs: 'minmax(0, 1fr) minmax(0, 1fr)', md: 'minmax(0, 1fr) 136px 96px' },
        gridTemplateRows: { xs: '44px 44px', md: '40px' },
      }}
    >
      {chosen && (
        <>
          <Button
            variant="outlined" disabled={busy || !chosen.other} onClick={() => onSwitch(scan)}
            sx={{ gridArea: { xs: '1 / 1 / 2 / 3', md: '1 / 1' }, px: 1, fontWeight: 700, lineHeight: 1.2, ...pink }}
          >
            {insteadWords(chosen)}
          </Button>
          <Button
            variant="outlined" color="inherit" startIcon={<IconUndo />} disabled={busy} onClick={() => onUndo(scan)}
            sx={{ gridArea: { xs: '2 / 2', md: '1 / 3' }, px: 1 }}
          >
            Undo
          </Button>
        </>
      )}
      {print}
    </Box>
  );
}

export function RepriceCard({ scan, ...actions }: CardActions & { scan: Scan | null }) {
  const plain = !scan || scan.state === 'working';
  return (
    <Card
      variant="outlined" data-testid="reprice-card"
      sx={{
        flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', px: 2, py: 1.5,
        borderWidth: 2, borderColor: plain ? 'divider' : scanWords(scan).color,
      }}
    >
      {scan ? (
        <>
          {scan.state === 'done' && scan.repriced ? (
            <Stack direction="row" alignItems="center" spacing={1} sx={{ height: 44, flexShrink: 0, color: 'success.main' }}>
              <IconConfirm />
              <Typography variant="subtitle1" fontWeight={600} noWrap>
                {scan.unprinted ? 'Repriced, no label' : 'Repriced and label printed'}
              </Typography>
            </Stack>
          ) : <Headline scan={scan} />}
          <Who scan={scan} />
          <Box sx={{ flex: 1, minHeight: 0, overflow: 'hidden', pt: 0.5 }}><Middle scan={scan} /></Box>
          <Typography variant="body2" color="error" noWrap title={scan.note} sx={{ height: 22, flexShrink: 0 }}>{scan.note}</Typography>
          <Buttons scan={scan} {...actions} />
        </>
      ) : (
        <Stack alignItems="center" justifyContent="center" spacing={1} sx={{ flex: 1, color: 'text.secondary' }}>
          <IconScan sx={{ fontSize: 40 }} />
          <Typography>Scan a price tag</Typography>
        </Stack>
      )}
    </Card>
  );
}
