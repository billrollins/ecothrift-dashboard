import type { ReceivingAttachmentDTO, ReceivingDetailDTO } from '../types/inventory.types';
import { PALLET_SIDES } from '../services/receiving/receivingClient';

const SIDE_LABEL: Record<(typeof PALLET_SIDES)[number], string> = {
  front: 'Front',
  right: 'Right',
  back: 'Back',
  left: 'Left',
};

export type ReceivingGalleryItem = {
  attachment: ReceivingAttachmentDTO;
  title: string;
};

/**
 * A pallet side's photo: the newest one. A side can hold older duplicates (Replace used to add a second photo);
 * the card and the viewer's gallery must show the same one, or the viewer loses its place (#281, 12-09).
 */
export function palletSidePhoto(
  rec: ReceivingDetailDTO,
  palletNumber: number,
  side: string,
): ReceivingAttachmentDTO | undefined {
  let newest: ReceivingAttachmentDTO | undefined;
  for (const a of rec.attachments) {
    if (a.kind !== 'pallet_side' || a.pallet_number !== palletNumber || a.side !== side) continue;
    if (!newest || a.id > newest.id) newest = a;
  }
  return newest;
}

/** How a BOL or truck pick lands (Bill 12-10): `replacePage` swaps that bill-of-lading page; none adds pages. */
export interface BolTruckPickOptions {
  replacePage?: number;
}

/** The bill of lading's pages, in the order they were added (Bill 12-10: "add a page"). */
export function bolPages(rec: ReceivingDetailDTO): ReceivingAttachmentDTO[] {
  return rec.attachments.filter((a) => a.kind === 'bol').sort((a, b) => a.id - b.id);
}

/** The truck photo: the newest, like a pallet side (an older Replace could leave a hidden copy). */
export function truckPhoto(rec: ReceivingDetailDTO): ReceivingAttachmentDTO | undefined {
  let newest: ReceivingAttachmentDTO | undefined;
  for (const a of rec.attachments) if (a.kind === 'truck' && (!newest || a.id > newest.id)) newest = a;
  return newest;
}

/** "Bill of lading", or "Bill of lading · page 2 of 3" when it has pages. */
export function bolPageTitle(page: number, pages: number): string {
  return pages > 1 ? `Bill of lading · page ${page} of ${pages}` : 'Bill of lading';
}

/**
 * Existing Receiving photos in navigation order:
 * BOL pages → Truck → Pallet 1 Front/Right/Back/Left → Pallet 2 …
 */
export function buildReceivingPhotoGallery(rec: ReceivingDetailDTO): ReceivingGalleryItem[] {
  const items: ReceivingGalleryItem[] = [];
  const pages = bolPages(rec);
  pages.forEach((page, i) => items.push({ attachment: page, title: bolPageTitle(i + 1, pages.length) }));
  const truck = truckPhoto(rec);
  if (truck) items.push({ attachment: truck, title: 'Truck photo' });

  const palletCount = Math.max(0, rec.received_pallet_count || 0);
  for (let n = 1; n <= palletCount; n += 1) {
    for (const side of PALLET_SIDES) {
      const att = palletSidePhoto(rec, n, side);
      if (att) {
        items.push({
          attachment: att,
          title: `Pallet ${n} · ${SIDE_LABEL[side]}`,
        });
      }
    }
  }
  return items;
}

export function galleryIndexForAttachment(
  gallery: ReceivingGalleryItem[],
  attachmentId: number,
): number {
  return gallery.findIndex((g) => g.attachment.id === attachmentId);
}
