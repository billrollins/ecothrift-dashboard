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

/**
 * Existing Receiving photos in navigation order:
 * BOL → Truck → Pallet 1 Front/Right/Back/Left → Pallet 2 … 
 */
export function buildReceivingPhotoGallery(rec: ReceivingDetailDTO): ReceivingGalleryItem[] {
  const items: ReceivingGalleryItem[] = [];
  const bol = rec.attachments.find((a) => a.kind === 'bol');
  if (bol) items.push({ attachment: bol, title: 'Bill of lading' });
  const truck = rec.attachments.find((a) => a.kind === 'truck');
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
