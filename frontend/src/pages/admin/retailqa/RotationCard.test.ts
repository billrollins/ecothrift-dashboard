import { describe, expect, it } from 'vitest';
import { dayChip } from './RotationCard';

describe('restroom rotation day chip (#256)', () => {
  it('says Done with the time, Missed, Open, or a dash', () => {
    expect(dayChip('done', '2026-12-07T09:41:00').text).toBe('Done 9:41');
    expect(dayChip('done', null)).toEqual({ cls: 'in', text: 'Done' });
    expect(dayChip('missed', null)).toEqual({ cls: 'call', text: 'Missed' });
    expect(dayChip('open', null)).toEqual({ cls: 'exp', text: 'Open' });
    expect(dayChip('upcoming', null).text).toBe('—');
  });
});
