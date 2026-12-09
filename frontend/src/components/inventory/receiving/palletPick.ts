/**
 * Which pallet sides a pick of several photos fills (owner 2026-11-25: "when selecting files or drawer allow me to
 * select up to 4"). The first photo goes on the side that was clicked; the rest go on that pallet's other empty
 * sides, in the pallet's own order. A filled side is never written over, and photos past the empty sides are left out.
 */
export function sidesForPick<Side extends string>(clicked: Side, emptySides: readonly Side[], photos: number): Side[] {
  const order = [clicked, ...emptySides.filter((side) => side !== clicked)];
  return order.slice(0, Math.max(0, photos));
}

/** The server takes pallet numbers 1-99; photos past pallet 99 are left out. */
const MAX_PALLET = 99;

export interface PalletPhotoSlot<Side extends string> {
  pallet: number;
  side: Side;
  /** The side already has a photo: this one replaces it (only ever a pick of one photo). */
  replace: boolean;
}

/**
 * Where each photo of one pick goes (owner 2026-12-09: "select 4 at a time per pallet ... if more than 4 it would be
 * filled in by date and separate"; past the last pallet: "Yes, add pallets"). The photos come in oldest first.
 *
 * One photo goes on the clicked side, replacing a photo already there. Several never replace: the clicked pallet's
 * empty sides take them first (the clicked side first when it is empty), then 4 to a pallet on the next pallets with
 * no photo yet, then new pallets. A pallet number that already has a photo is skipped, counted or not (a count
 * lowered on the computer leaves its photos behind), so one pallet's photos never land on another's. `pallets` is
 * the pallet count the pick needs (never fewer than `received`).
 */
export function planPalletPhotos<Side extends string>({
  pallet, clicked, sides, received, isFilled, photos,
}: {
  pallet: number;
  clicked: Side;
  sides: readonly Side[];
  received: number;
  isFilled: (pallet: number, side: Side) => boolean;
  photos: number;
}): { slots: PalletPhotoSlot<Side>[]; pallets: number } {
  if (photos === 1) {
    return { slots: [{ pallet, side: clicked, replace: isFilled(pallet, clicked) }], pallets: Math.max(received, pallet) };
  }
  const empty = sides.filter((side) => !isFilled(pallet, side));
  const first = empty.includes(clicked) ? sidesForPick(clicked, empty, photos) : empty.slice(0, Math.max(0, photos));
  const slots: PalletPhotoSlot<Side>[] = first.map((side) => ({ pallet, side, replace: false }));
  let next = Math.max(pallet, 0) + 1;
  while (slots.length < photos && sides.length > 0 && next <= MAX_PALLET) {
    const started = sides.some((side) => isFilled(next, side));
    if (!started) {
      for (const side of sides.slice(0, photos - slots.length)) slots.push({ pallet: next, side, replace: false });
    }
    next += 1;
  }
  const last = slots.reduce((most, slot) => Math.max(most, slot.pallet), 0);
  return { slots, pallets: Math.max(received, last) };
}
