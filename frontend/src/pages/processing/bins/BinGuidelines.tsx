/**
 * THE BINS converter: the bin guidelines (owner 2026-12-18, Dash Update #322): "We want to know if this is a good item to
 * bin ... THE bins converter need to have a banner or easy place to see the guidelines (these should not BLOCK just be
 * guidelines)". Six equal boxes above the scan box, always there, the same size with or without a scan.
 *
 * A scan marks the ones Dash can tell from data (`guide` on the scanned item): green fits, amber goes against it. The
 * rest are plain reminders. Nothing here refuses a scan, a label or Print on scan.
 *
 * To add a check (e.g. 18+, row #327): put the fact in `BinGuide` (api/bins.api.ts, `bins.guide` in Dash) and give the
 * guideline a `check` below.
 */
import { Box, Paper, Typography } from '@mui/material';

import type { BinGuide, BinItemInfo } from '../../../api/bins.api';

export type GuideState = 'none' | 'fits' | 'against';
export interface GuideMark {
  state: GuideState;
  /** A few words on the right of the box: "New", "12 units", "$65". */
  fact: string;
}
export interface Guideline {
  key: string;
  name: string;
  /** The rest of the guideline, after the name. */
  more: string;
  check?: (guide: BinGuide, item: BinItemInfo) => GuideMark;
}

const NONE: GuideMark = { state: 'none', fact: '' };
const CONDITION: Record<string, string> = {
  new: 'New', like_new: 'Like new', very_good: 'Very good', good: 'Good', fair: 'Fair', salvage: 'Salvage',
};
/** "65.00" -> "$65"; "13.99" -> "$13.99"; "1850.50" -> "$1,850.50". */
const dollars = (value: string | null) => {
  const n = Number(value ?? 0);
  const cents = Number.isInteger(n) ? undefined : { minimumFractionDigits: 2, maximumFractionDigits: 2 };
  return `$${n.toLocaleString('en-US', cents)}`;
};
/** "546.66" -> "$547"; "2499.99" -> "$2,500". */
const wholeDollars = (value: string | null) => `$${Math.round(Number(value ?? 0)).toLocaleString('en-US')}`;

export const GUIDELINES: Guideline[] = [
  {
    key: 'new', name: 'Not new', more: 'if possible',
    check: (g) => (CONDITION[g.condition]
      ? { state: g.condition === 'new' ? 'against' : 'fits', fact: CONDITION[g.condition] } : NONE),
  },
  {
    key: 'several', name: 'One of several', more: 'identical or similar',
    check: (g) => ({ state: g.units > 1 ? 'fits' : 'against', fact: g.units > 1 ? `${g.units} units` : '1 unit' }),
  },
  {
    key: 'high', name: 'Not high dollar', more: 'or specialized',
    check: (g, item) => (g.high === 'retail' ? { state: 'against', fact: `Retail ${wholeDollars(item.retail)}` }
      : { state: g.high ? 'against' : 'fits', fact: dollars(item.price) }),
  },
  { key: 'theft', name: 'Not a theft risk', more: '' },
  { key: 'fragile', name: 'Not fragile', more: 'no loose parts' },
  // 18+ (#327): marked in Preprocessing or Processing. This one also stops the scan before the label (AddPanel).
  { key: 'adult', name: 'Not 18+', more: '', check: (_g, item) => (item.age_18 == null ? NONE : item.age_18 ? { state: 'against', fact: '18+' } : { state: 'fits', fact: '' }) },
];

/** The mark for one guideline: nothing scanned, no data or no check = a plain reminder. */
export function markFor(guideline: Guideline, item: BinItemInfo | null): GuideMark {
  if (!item?.guide || !guideline.check) return NONE;
  return guideline.check(item.guide, item);
}

const LOOK: Record<GuideState, { bg: string; dot: string; text: string }> = {
  none: { bg: 'action.hover', dot: 'text.disabled', text: 'text.secondary' },
  fits: { bg: 'rgba(46, 125, 50, 0.10)', dot: 'success.main', text: 'success.dark' },
  against: { bg: 'rgba(237, 108, 2, 0.18)', dot: 'warning.main', text: 'warning.dark' },
};

export function BinGuidelines({ item }: { item: BinItemInfo | null }) {
  return (
    <Paper variant="outlined" data-testid="bin-guidelines" sx={{ p: 1, mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
      <Box sx={{ width: 92, flexShrink: 0, pl: 0.5 }}>
        <Typography variant="body2" fontWeight={800} sx={{ lineHeight: 1.25 }}>A good bin item is</Typography>
      </Box>
      {/* Three across, two down, every box the same size: a fact on the right never moves or resizes a box. */}
      <Box sx={{ flex: 1, minWidth: 0, display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 0.75 }}>
        {GUIDELINES.map((g) => {
          const mark = markFor(g, item);
          const look = LOOK[mark.state];
          return (
            <Box key={g.key} data-testid={`bin-guide-${g.key}`} data-state={mark.state}
              sx={{ minWidth: 0, height: 30, px: 1.25, borderRadius: 1, bgcolor: look.bg, display: 'flex',
                alignItems: 'center', gap: 0.75 }}>
              <Box sx={{ width: 9, height: 9, borderRadius: '50%', bgcolor: look.dot, flexShrink: 0 }} />
              <Typography variant="body2" fontWeight={700} noWrap sx={{ flexShrink: 0 }}>{g.name}</Typography>
              <Typography variant="body2" color="text.secondary" noWrap sx={{ flex: 1, minWidth: 0 }}>{g.more}</Typography>
              <Typography variant="body2" fontWeight={800} noWrap sx={{ flexShrink: 0, color: look.text }}>
                {mark.fact}
              </Typography>
            </Box>
          );
        })}
      </Box>
    </Paper>
  );
}
