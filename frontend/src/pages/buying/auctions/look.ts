/**
 * Colours of the Auctions page, one meaning each: green = Dash's number from a manifest, blue = his own number,
 * gray with "~" = rough (priced from the title). Red = over the max or minutes left.
 */
import { eco } from '../../../theme/eco';

export const c = {
  ink: eco.ink,
  mid: eco.inkSoft,
  soft: eco.inkFaint,
  line: '#DFE2DB',
  hair: '#EEF0EB',
  head: '#F8F8F5',
  hover: '#F4F8F3',
  open: '#EAF3E9',
  ground: '#F4F4F4',
  green: '#2E7D32',
  greenDark: '#1B5E20',
  greenWash: '#E6F0E6',
  greenEdge: '#B9D2BA',
  greenBar: '#8CBF8F',
  blue: eco.denim,
  blueWash: '#E8EEF6',
  blueEdge: '#BBC8DA',
  amber: '#7A4F01',
  red: eco.problem,
  redWash: eco.problemSoft,
  grayBar: '#CFD3CC',
  track: '#EEF0EC',
  band: '#C6D0DC',
} as const;

/** A computer window with less room than a full HD screen: the same places, tighter. */
export const NARROW = '@media (min-width: 900px) and (max-width: 1399px)';
export const SHORT = '@media (min-width: 900px) and (max-height: 875px)';
export const SHORTEST = '@media (min-width: 900px) and (max-height: 800px)';

/** Every digit the same width, so columns line up. */
export const TABULAR = { fontVariantNumeric: 'tabular-nums' } as const;
export const CUT = { overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' } as const;
