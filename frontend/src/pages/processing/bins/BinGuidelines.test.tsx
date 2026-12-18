import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import type { BinGuide, BinItemInfo } from '../../../api/bins.api';
import { BinGuidelines, GUIDELINES, markFor } from './BinGuidelines';

const item = (guide: BinGuide | undefined, more: Partial<BinItemInfo> = {}): BinItemInfo => ({
  sku: 'ITM1', title: 'Mug', price: '12.00', retail: '40.00', status: 'on_shelf', in_bins: false, week: [],
  tag: { title: 'Mug', retail: '$40', band: 'WEEKLY', days: [], qr: '', sku: 'ITM1' },
  product_in_bins: 0, product_most: 10, guide, ...more,
});
const marks = (it: BinItemInfo | null) => Object.fromEntries(GUIDELINES.map((g) => [g.key, markFor(g, it)]));

describe('bin guidelines', () => {
  it('are six reminders until an item is scanned', () => {
    expect(GUIDELINES.map((g) => g.key)).toEqual(['new', 'several', 'high', 'theft', 'fragile', 'adult']);
    expect(Object.values(marks(null)).every((m) => m.state === 'none' && m.fact === '')).toBe(true);
    expect(Object.values(marks(item(undefined))).every((m) => m.state === 'none')).toBe(true); // an older Dash answer
  });

  it('marks what Dash can tell and leaves the rest as reminders', () => {
    const good = marks(item({ condition: 'good', units: 12, high: '' }));
    expect(good.new).toEqual({ state: 'fits', fact: 'Good' });
    expect(good.several).toEqual({ state: 'fits', fact: '12 units' });
    expect(good.high).toEqual({ state: 'fits', fact: '$12' });
    expect([good.theft, good.fragile, good.adult].every((m) => m.state === 'none')).toBe(true);

    const poor = marks(item({ condition: 'new', units: 1, high: 'price' }, { price: '64.99' }));
    expect(poor.new).toEqual({ state: 'against', fact: 'New' });
    expect(poor.several).toEqual({ state: 'against', fact: '1 unit' });
    expect(poor.high).toEqual({ state: 'against', fact: '$64.99' });
    expect(marks(item({ condition: 'unknown', units: 3, high: 'retail' }, { retail: '180.00' })))
      .toMatchObject({ new: { state: 'none', fact: '' }, high: { state: 'against', fact: 'Retail $180' } });
    // Money over $999 reads with a comma, as everywhere on the page.
    expect(marks(item({ condition: 'good', units: 2, high: 'price' }, { price: '1850.50' })).high.fact).toBe('$1,850.50');
    expect(marks(item({ condition: 'good', units: 2, high: 'retail' }, { retail: '2499.99' })).high.fact).toBe('Retail $2,500');
  });

  it('lights the 18+ box from the item (#327)', () => {
    const g: BinGuide = { condition: 'good', units: 3, high: '' };
    expect(marks(item(g, { age_18: true })).adult).toEqual({ state: 'against', fact: '18+' });
    expect(marks(item(g, { age_18: false })).adult).toEqual({ state: 'fits', fact: '' });
  });

  it('draws the same six boxes with or without a scan', () => {
    const { rerender } = render(<BinGuidelines item={null} />);
    expect(screen.getByText('A good bin item is')).toBeTruthy();
    expect(screen.getByTestId('bin-guide-adult').getAttribute('data-state')).toBe('none');
    rerender(<BinGuidelines item={item({ condition: 'new', units: 1, high: '' })} />);
    expect(screen.getByTestId('bin-guide-new').getAttribute('data-state')).toBe('against');
    expect(screen.getByTestId('bin-guide-new').textContent).toContain('New');
    expect(screen.getByTestId('bin-guide-theft').getAttribute('data-state')).toBe('none');
  });
});
