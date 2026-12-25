/**
 * This session on Quick reprice: every scan of today in this browser, newest first, with how it went and its label
 * again. A click on a row shows it on the card. Rows have one height; an undone one stays where it is, greyed.
 */
import { memo } from 'react';
import { Box, IconButton, Paper, Stack, Typography, type SxProps, type Theme } from '@mui/material';
import { ItemSkuLink } from '../../components/objects/ItemPeek';
import { IconPrint } from '../../icons/ecoIcons';
import { formatCurrency, formatNumber } from '../../utils/format';
import { clockTime } from '../inventory/count/countTimer';
import { pricesOf, printWords, scanWords, signedOff, totalsOf, wentInBins, type Scan } from './quickReprice';

interface RowProps {
  scan: Scan;
  /** It is the one on the card. */
  shown: boolean;
  onShow: (id: number) => void;
  onPrint: (scan: Scan) => void;
}

const Row = memo(function Row({ scan, shown, onShow, onPrint }: RowProps) {
  const { text, color } = scanWords(scan);
  const was = wentInBins(scan) ? null : pricesOf(scan)?.old;
  const trouble = scan.note || scan.problem?.text;
  return (
    <Stack
      direction="row" alignItems="center" spacing={1} onClick={() => onShow(scan.id)} data-testid="reprice-scan"
      sx={{
        height: 56, px: 1.5, borderTop: 1, borderColor: 'divider', cursor: 'pointer',
        bgcolor: shown ? 'action.selected' : undefined, opacity: scan.state === 'undone' ? 0.55 : 1, '&:hover': { bgcolor: 'action.hover' },
      }}
    >
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <Typography variant="body2" fontWeight={700} noWrap title={scan.title}>{scan.title || scan.code}</Typography>
        <Typography variant="caption" color="text.secondary" component="div" noWrap title={trouble}>
          {clockTime(scan.at)}
          {scan.title ? <> · {scan.itemId ? <ItemSkuLink itemId={scan.itemId} sku={scan.sku} /> : scan.sku}</> : null}
          {trouble ? <Box component="span" sx={{ color: 'error.main' }}> · {trouble}</Box> : null}
        </Typography>
      </Box>
      <Box sx={{ width: 104, flexShrink: 0, textAlign: 'right', whiteSpace: 'nowrap' }}>
        <Typography variant="body2" fontWeight={800} sx={{ color }}>{text}</Typography>
        {was != null && <Typography variant="caption" color="text.secondary" component="div">was {formatCurrency(was)}</Typography>}
      </Box>
      <IconButton
        aria-label={printWords(scan)} title={printWords(scan)} color={scan.unprinted ? 'error' : 'default'}
        disabled={!scan.label || scan.state === 'working'}
        onClick={(e) => { e.stopPropagation(); onPrint(scan); }} sx={{ width: 44, height: 44, flexShrink: 0 }}
      >
        <IconPrint />
      </IconButton>
    </Stack>
  );
});

export function SessionList({ scans, shown, onShow, onPrint, sx }: {
  scans: Scan[]; shown: number | null; onShow: RowProps['onShow']; onPrint: RowProps['onPrint']; sx?: SxProps<Theme>;
}) {
  const { done, bins, off } = totalsOf(scans);
  return (
    <Paper variant="outlined" sx={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', ...sx }}>
      <Stack direction="row" spacing={{ xs: 1.5, sm: 3 }} alignItems="center" sx={{ height: 64, px: 1.5, flexShrink: 0 }}>
        <Typography variant="subtitle1" component="h2" fontWeight={800} noWrap sx={{ flex: 1 }}>Session</Typography>
        {[['Items', formatNumber(done)], ['THE BINS', formatNumber(bins)], ['Prices', signedOff(off)]].map(([label, value]) => (
          <Box key={label} sx={{ textAlign: 'right', whiteSpace: 'nowrap' }}>
            <Typography component="div" sx={{ fontSize: { xs: 18, sm: 20 }, lineHeight: 1.2, fontWeight: 800 }}>{value}</Typography>
            <Typography variant="caption" color="text.secondary" component="div">{label}</Typography>
          </Box>
        ))}
      </Stack>
      <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto' }}>
        {scans.map((scan) => <Row key={scan.id} scan={scan} shown={scan.id === shown} onShow={onShow} onPrint={onPrint} />)}
      </Box>
    </Paper>
  );
}
