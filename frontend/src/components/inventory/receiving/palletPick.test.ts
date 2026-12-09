import { describe, expect, it } from 'vitest';
import { planPalletPhotos, sidesForPick } from './palletPick';

const ALL = ['front', 'right', 'back', 'left'] as const;
type Side = (typeof ALL)[number];

describe('sidesForPick (up to 4 pallet photos in one pick)', () => {
  it('four photos on an empty pallet fill all four sides, the clicked side first', () => {
    expect(sidesForPick('front', ALL, 4)).toEqual(['front', 'right', 'back', 'left']);
    expect(sidesForPick('back', ALL, 4)).toEqual(['back', 'front', 'right', 'left']);
  });

  it('one photo goes on the side that was clicked', () => {
    expect(sidesForPick('left', ALL, 1)).toEqual(['left']);
  });

  it('a filled side is never written over', () => {
    expect(sidesForPick('right', ['right', 'left'], 4)).toEqual(['right', 'left']);
  });

  it('two photos take the clicked side and the next empty one', () => {
    expect(sidesForPick('right', ['front', 'right', 'left'], 2)).toEqual(['right', 'front']);
  });

  it('no photos, no sides', () => {
    expect(sidesForPick('front', ALL, 0)).toEqual([]);
  });
});

/** Filled sides as "pallet:side". */
function plan(args: { pallet: number; clicked: Side; received: number; photos: number; filled?: string[] }) {
  const filled = new Set(args.filled ?? []);
  return planPalletPhotos({
    pallet: args.pallet,
    clicked: args.clicked,
    sides: ALL,
    received: args.received,
    isFilled: (p, s) => filled.has(`${p}:${s}`),
    photos: args.photos,
  });
}
const where = (r: ReturnType<typeof plan>) => r.slots.map((s) => `${s.pallet}:${s.side}`);

describe('planPalletPhotos (more than 4 photos split 4 to a pallet)', () => {
  it('four or fewer stay on the clicked pallet and add nothing', () => {
    const r = plan({ pallet: 2, clicked: 'front', received: 3, photos: 3 });
    expect(where(r)).toEqual(['2:front', '2:right', '2:back']);
    expect(r.pallets).toBe(3);
  });

  it('eight photos fill this pallet and the next empty one', () => {
    const r = plan({ pallet: 1, clicked: 'front', received: 2, photos: 8 });
    expect(where(r)).toEqual(['1:front', '1:right', '1:back', '1:left', '2:front', '2:right', '2:back', '2:left']);
    expect(r.pallets).toBe(2);
  });

  it('past the last pallet the rest start new pallets', () => {
    const r = plan({ pallet: 1, clicked: 'front', received: 1, photos: 10 });
    expect(where(r).slice(4)).toEqual(['2:front', '2:right', '2:back', '2:left', '3:front', '3:right']);
    expect(r.pallets).toBe(3);
  });

  it('a pallet that already has a photo is skipped', () => {
    const r = plan({ pallet: 1, clicked: 'front', received: 3, photos: 6, filled: ['2:back'] });
    expect(where(r).slice(4)).toEqual(['3:front', '3:right']);
    expect(r.pallets).toBe(3);
  });

  it('a part-filled clicked pallet takes only its empty sides', () => {
    const r = plan({ pallet: 1, clicked: 'right', received: 1, photos: 5, filled: ['1:front', '1:back'] });
    expect(where(r)).toEqual(['1:right', '1:left', '2:front', '2:right', '2:back']);
    expect(r.pallets).toBe(2);
  });

  it('one photo on a filled side replaces it, as before', () => {
    const r = plan({ pallet: 1, clicked: 'front', received: 1, photos: 1, filled: ['1:front'] });
    expect(where(r)).toEqual(['1:front']);
    expect(r.pallets).toBe(1);
  });
});
