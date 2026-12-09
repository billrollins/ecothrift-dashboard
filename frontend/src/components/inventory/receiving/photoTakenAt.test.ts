import { describe, expect, it } from 'vitest';
import { exifTakenAt, exifTime, oldestFirst } from './photoTakenAt';

/** A tiny JPEG head: SOI, an APP1 EXIF block with one date tag, then SOS. */
function jpegWithDate(date: string, { little = false, original = true } = {}): ArrayBuffer {
  const tiff: number[] = [];
  const u16 = (v: number) => (little ? [v & 255, v >> 8] : [v >> 8, v & 255]);
  const u32 = (v: number) => (little ? [v & 255, (v >> 8) & 255, (v >> 16) & 255, v >>> 24] : [v >>> 24, (v >> 16) & 255, (v >> 8) & 255, v & 255]);
  const text = [...date].map((c) => c.charCodeAt(0)).concat(0); // 20 bytes
  tiff.push(...(little ? [0x49, 0x49] : [0x4d, 0x4d]), ...u16(42), ...u32(8));
  if (original) {
    // IFD0 at 8: one entry, the Exif IFD pointer -> 26. Exif IFD at 26: DateTimeOriginal, text at 44.
    tiff.push(...u16(1), ...u16(0x8769), ...u16(4), ...u32(1), ...u32(26), ...u32(0));
    tiff.push(...u16(1), ...u16(0x9003), ...u16(2), ...u32(text.length), ...u32(44), ...u32(0));
  } else {
    // IFD0 at 8: DateTime only, text at 26.
    tiff.push(...u16(1), ...u16(0x0132), ...u16(2), ...u32(text.length), ...u32(26), ...u32(0));
  }
  tiff.push(...text);
  const app1 = [0x45, 0x78, 0x69, 0x66, 0, 0, ...tiff];
  const len = app1.length + 2;
  const bytes = [0xff, 0xd8, 0xff, 0xe1, len >> 8, len & 255, ...app1, 0xff, 0xda, 0, 2];
  return new Uint8Array(bytes).buffer;
}

describe('exifTakenAt', () => {
  it('reads the camera time (big-endian, from the Exif block)', () => {
    expect(exifTakenAt(jpegWithDate('2026:12:09 14:03:22'))).toBe(new Date(2026, 11, 9, 14, 3, 22).getTime());
  });

  it('falls back to the photo time in the first block (little-endian)', () => {
    const buf = jpegWithDate('2026:12:09 08:00:05', { little: true, original: false });
    expect(exifTakenAt(buf)).toBe(new Date(2026, 11, 9, 8, 0, 5).getTime());
  });

  it('no EXIF, not a JPEG, or cut off: no time', () => {
    expect(exifTakenAt(new Uint8Array([0xff, 0xd8, 0xff, 0xda, 0, 2]).buffer)).toBeNull();
    expect(exifTakenAt(new Uint8Array([0x89, 0x50, 0x4e, 0x47]).buffer)).toBeNull();
    expect(exifTakenAt(jpegWithDate('2026:12:09 14:03:22').slice(0, 30))).toBeNull();
  });

  it('a blank date is no time', () => {
    expect(exifTime('    :  :     :  :  ')).toBeNull();
  });
});

describe('oldestFirst', () => {
  it('sorts by camera time, then file time; ties keep the pick order', async () => {
    const at = (h: number) => new File([jpegWithDate(`2026:12:09 ${String(h).padStart(2, '0')}:00:00`)], `h${h}.jpg`, { type: 'image/jpeg', lastModified: 1 });
    const plain = (name: string, time: number) => new File([new Uint8Array([1, 2, 3])], name, { type: 'image/png', lastModified: time });
    const nine = new Date(2026, 11, 9, 9, 30).getTime();
    const files = [at(11), plain('b.png', nine), at(9), plain('a.png', nine)];
    expect((await oldestFirst(files)).map((f) => f.name)).toEqual(['h9.jpg', 'b.png', 'a.png', 'h11.jpg']);
  });
});
