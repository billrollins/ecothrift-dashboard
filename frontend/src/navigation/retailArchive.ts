import { resolveNavItems, type NavAccessUser } from './navResolve';
import type { NavIconKey, ResolvedNavItem } from './navTypes';
import { resolveNavIcon } from './navIcons';

/**
 * Retail > Archive (Bill 2026-12-24, "archive a lot of those legacy things"): the pages nobody had used for weeks, off
 * the Retail menu and on one page. Each keeps its address, and shows to the same people as before: `item` is the
 * sidebar entry whose access rule (and, for a whole page, name and icon) it goes by.
 */
interface ArchivedPage {
  item: string;
  /** What it was, in five words at most. */
  was: string;
  /** Only a tab of that page: the `?tab=` it opens, with its own name and icon. */
  tab?: { id: string; label: string; icon: NavIconKey };
}

export const RETAIL_ARCHIVE: { label: string; pages: ArchivedPage[] }[] = [
  {
    label: 'Counting',
    pages: [
      { item: 'inventoryCount', was: 'Scanning the floor by section' },
      { item: 'inventories', was: 'Every count and its numbers' },
      { item: 'prFixit', was: 'Fixing what a count found' },
    ],
  },
  {
    label: 'Prices',
    pages: [
      { item: 'pricingStandards', was: 'Steady Prices for commodities' },
      { item: 'thriftPlus', was: 'Trying out ThriftBucks rules', tab: { id: 'calculator', label: 'Price calculator', icon: 'assumptions' } },
      { item: 'thriftPlus', was: 'Over a year of supply', tab: { id: 'overstock', label: 'Overstock', icon: 'vendor' } },
      { item: 'thriftPlus', was: 'What launch stock would earn', tab: { id: 'floor', label: 'Floor stock', icon: 'salesFloor' } },
    ],
  },
  { label: 'Numbers', pages: [{ item: 'inventoryReview', was: 'Weekly numbers by category' }] },
  { label: 'Printing', pages: [{ item: 'posPrintables', was: 'Delivery logs, appliance policy' }] },
];

export interface ArchiveRow extends Pick<ResolvedNavItem, 'id' | 'label' | 'Icon'> {
  was: string;
  to: string;
}

/** What this person finds on the Archive page: only what they may open, and no empty section. */
export function retailArchiveFor(user: NavAccessUser): { label: string; rows: ArchiveRow[] }[] {
  return RETAIL_ARCHIVE.map(({ label, pages }) => ({
    label,
    rows: pages.flatMap(({ item, was, tab }) =>
      resolveNavItems(user, [item]).map((page) => ({
        id: page.id,
        label: tab?.label ?? page.label,
        Icon: tab ? resolveNavIcon(tab.icon) : page.Icon,
        was,
        to: tab ? `${page.path}?tab=${tab.id}` : page.path,
      })),
    ),
  })).filter((section) => section.rows.length > 0);
}
