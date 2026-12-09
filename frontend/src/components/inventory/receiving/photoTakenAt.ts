/**
 * When a picked photo was taken, so a pick of many pallet photos goes on in the order they were shot (owner
 * 2026-12-09: "filled in by date"). The camera's own time inside the JPEG comes first; a photo without it (a PNG, a
 * HEIC, a photo the phone stripped) falls back to the file's time; a drawer photo's file time is when it was dropped.
 */

const HEAD_BYTES = 256 * 1024;
const TAG_EXIF_IFD = 0x8769;
const TAG_TAKEN = 0x9003; // DateTimeOriginal
const TAG_CHANGED = 0x0132; // DateTime

/** The camera time inside a JPEG's EXIF block, as local time in ms; null when the bytes hold none. */
export function exifTakenAt(buf: ArrayBuffer): number | null {
  try {
    const view = new DataView(buf);
    if (view.byteLength < 4 || view.getUint16(0) !== 0xffd8) return null;
    let at = 2;
    while (at + 4 <= view.byteLength) {
      if (view.getUint8(at) !== 0xff) return null;
      const marker = view.getUint8(at + 1);
      if (marker === 0xda || marker === 0xd9) return null; // the picture itself starts: no EXIF before it
      const length = view.getUint16(at + 2);
      const isExif = marker === 0xe1 && view.getUint32(at + 4) === 0x45786966 && view.getUint16(at + 8) === 0;
      if (isExif) return tiffTakenAt(view, at + 10);
      at += 2 + length;
    }
    return null;
  } catch {
    return null; // a cut-off or odd file: no time from it
  }
}

function tiffTakenAt(view: DataView, start: number): number | null {
  const order = view.getUint16(start);
  if (order !== 0x4949 && order !== 0x4d4d) return null;
  const little = order === 0x4949;
  const u16 = (offset: number) => view.getUint16(start + offset, little);
  const u32 = (offset: number) => view.getUint32(start + offset, little);
  const entry = (ifd: number, tag: number): number | null => {
    const count = u16(ifd);
    for (let i = 0; i < count; i += 1) {
      const at = ifd + 2 + i * 12;
      if (u16(at) === tag) return at;
    }
    return null;
  };
  const text = (at: number): string => {
    const count = u32(at + 4);
    const from = count > 4 ? u32(at + 8) : at + 8;
    let out = '';
    for (let i = 0; i < count; i += 1) {
      const code = view.getUint8(start + from + i);
      if (code === 0) break;
      out += String.fromCharCode(code);
    }
    return out;
  };
  const ifd0 = u32(4);
  const exifPointer = entry(ifd0, TAG_EXIF_IFD);
  const taken = exifPointer != null ? entry(u32(exifPointer + 8), TAG_TAKEN) : null;
  const found = taken ?? entry(ifd0, TAG_CHANGED);
  return found == null ? null : exifTime(text(found));
}

/** "2026:12:09 14:03:22" as local time in ms. */
export function exifTime(value: string): number | null {
  const m = /^(\d{4}):(\d{2}):(\d{2}) (\d{2}):(\d{2}):(\d{2})/.exec(value.trim());
  if (!m) return null;
  const [y, mo, d, h, mi, s] = m.slice(1).map(Number);
  if (!y || !mo || !d) return null;
  const time = new Date(y, mo - 1, d, h, mi, s).getTime();
  return Number.isFinite(time) ? time : null;
}

function readHead(file: Blob): Promise<ArrayBuffer> {
  const head = file.slice(0, HEAD_BYTES);
  if (typeof head.arrayBuffer === 'function') return head.arrayBuffer();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result as ArrayBuffer);
    reader.onerror = () => reject(reader.error);
    reader.readAsArrayBuffer(head);
  });
}

export async function photoTakenAt(file: File): Promise<number> {
  try {
    const taken = exifTakenAt(await readHead(file));
    if (taken != null) return taken;
  } catch {
    /* unreadable: use the file time */
  }
  return file.lastModified || 0;
}

/** The photos oldest first; photos with the same time keep the order they were picked in. */
export async function oldestFirst(files: readonly File[]): Promise<File[]> {
  const times = await Promise.all(files.map(photoTakenAt));
  return files
    .map((file, index) => ({ file, index, time: times[index] }))
    .sort((a, b) => a.time - b.time || a.index - b.index)
    .map((row) => row.file);
}
