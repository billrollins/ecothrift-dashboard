"""Light box photos: saved private, with a thumbnail and a standard square copy.

- The photo as taken: JPEG, long side at most 2,048 px (the house size for item photos).
- A 480 px thumbnail for the results list.
- The standard product photo (Bill 2026-12-08: "product photos all with a standard crop and size"): a square of
  1,600 px, the item centred on white with the same margin every time. It is cut from the front photo by finding
  the item against the white background. When the item cannot be told from the background, the copy is the centre
  square of the photo. The photo as taken is always kept beside it.

These are staff photos (owner rule 2026-11-19): private storage, read through signed links on the Light box page
only, never public and never reused elsewhere.
"""
from __future__ import annotations

import base64
import io
import logging
import uuid

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils import timezone

logger = logging.getLogger(__name__)

FOLDER = 'lightbox'
STANDARD_EDGE = 1600          # the standard product photo is a square of this many pixels
STANDARD_MARGIN = 0.08        # white space kept around the item, as a share of the square
AI_EDGE = 1536                # long side of the copy the AI reads
WHITE_FLOOR = 40              # how far from the background a pixel must be to count as the item (0 to 255)
MIN_ITEM_SHARE = 0.02         # an "item" smaller than this share of the photo is noise
MAX_PHOTOS = 8                # photos kept per item

ROLE_FRONT = 'front'
ROLE_ANGLE = 'angle'
ROLE_CODE = 'code'            # the frame taken when a barcode was read
ROLES = (ROLE_FRONT, ROLE_ANGLE, ROLE_CODE)


class PhotoError(ValueError):
    pass


def _open(raw: bytes):
    from apps.inventory.services.receiving_photos import ReceivingPhotoError, _open_image

    try:
        return _open_image(raw)
    except ReceivingPhotoError as exc:
        raise PhotoError('That photo could not be read. Take it again.') from exc


def item_box(img) -> tuple[int, int, int, int] | None:
    """The box around the item on a white (or any plain, light) background, or None when it cannot be told apart.

    The background colour is read from the photo's corners, so a grey or warm white still works. Pure, so it is
    tested on its own.
    """
    from PIL import Image, ImageChops, ImageFilter

    small = img.copy()
    small.thumbnail((320, 320))
    w, h = small.size
    if w < 8 or h < 8:
        return None
    patch = max(2, min(w, h) // 16)
    corners = [small.crop(box).resize((1, 1), Image.Resampling.BOX).getpixel((0, 0)) for box in (
        (0, 0, patch, patch), (w - patch, 0, w, patch), (0, h - patch, patch, h), (w - patch, h - patch, w, h))]
    background = tuple(sorted(c[i] for c in corners)[len(corners) // 2] for i in range(3))
    diff = ImageChops.difference(small, Image.new('RGB', small.size, background)).convert('L')
    mask = diff.point(lambda v: 255 if v > WHITE_FLOOR else 0).filter(ImageFilter.MedianFilter(5))
    box = mask.getbbox()
    if box is None:
        return None
    left, top, right, bottom = box
    if (right - left) * (bottom - top) < MIN_ITEM_SHARE * w * h:
        return None
    sx, sy = img.size[0] / w, img.size[1] / h
    return int(left * sx), int(top * sy), int(right * sx), int(bottom * sy)


def standard_photo(img):
    """The standard square copy: the item centred on white with a fixed margin, ``STANDARD_EDGE`` px a side."""
    from PIL import Image

    box = item_box(img)
    if box is None:
        w, h = img.size
        side = min(w, h)
        left, top = (w - side) // 2, (h - side) // 2
        return img.crop((left, top, left + side, top + side)).resize((STANDARD_EDGE, STANDARD_EDGE),
                                                                      Image.Resampling.LANCZOS)
    left, top, right, bottom = box
    item = img.crop(box)
    room = int(round(STANDARD_EDGE * (1 - 2 * STANDARD_MARGIN)))
    scale = room / max(right - left, bottom - top)
    size = (max(1, int(round((right - left) * scale))), max(1, int(round((bottom - top) * scale))))
    item = item.resize(size, Image.Resampling.LANCZOS)
    canvas = Image.new('RGB', (STANDARD_EDGE, STANDARD_EDGE), (255, 255, 255))
    canvas.paste(item, ((STANDARD_EDGE - size[0]) // 2, (STANDARD_EDGE - size[1]) // 2))
    return canvas


def save_photo(item, raw: bytes, *, role: str = ROLE_FRONT) -> dict:
    """Save one photo of ``item`` (the photo, its thumbnail, and for a front photo the standard copy).
    Returns the entry added to ``item.photos``. The caller saves the item."""
    from apps.inventory.services.receiving_photos import (
        HIGH_RES_MAX_EDGE,
        HIGH_RES_QUALITY,
        _resize_max_edge,
        encode_jpeg,
        encode_thumbnail,
    )

    if len(item.photos or []) >= MAX_PHOTOS:
        raise PhotoError(f'An item keeps {MAX_PHOTOS} photos at most.')
    role = role if role in ROLES else ROLE_ANGLE
    img = _open(raw)
    high = _resize_max_edge(img, HIGH_RES_MAX_EDGE)
    data = encode_jpeg(high, quality=HIGH_RES_QUALITY)
    stem = f'{FOLDER}/{item.purchase_order_id}/{item.pk}-{uuid.uuid4().hex}'
    entry = {
        'key': default_storage.save(f'{stem}.jpg', ContentFile(data)),
        'thumb': default_storage.save(f'{stem}_thumb.jpg', ContentFile(encode_thumbnail(high))),
        'standard': '',
        'role': role,
        'width': high.size[0],
        'height': high.size[1],
        'bytes': len(data),
        'at': timezone.now().isoformat(),
    }
    if role == ROLE_FRONT:
        try:
            square = encode_jpeg(standard_photo(high), quality=HIGH_RES_QUALITY)
            entry['standard'] = default_storage.save(f'{stem}_standard.jpg', ContentFile(square))
        except Exception:  # noqa: BLE001 - the standard copy never stops a photo from saving
            logger.exception('Light box: standard copy for item %s not made', item.pk)
    item.photos = [*(item.photos or []), entry]
    return entry


def url(name: str) -> str | None:
    """A signed link to a stored photo, for the Light box page only."""
    if not name:
        return None
    try:
        return default_storage.url(name)
    except Exception:  # noqa: BLE001 - storage without links (tests)
        return None


def image_blocks(item, limit: int = 4) -> list[dict]:
    """The item's photos as image blocks for the AI router, the front photo first, the newest angles after it."""
    from apps.inventory.services.receiving_photos import _resize_max_edge, encode_jpeg

    photos = list(item.photos or [])
    fronts = [p for p in photos if p.get('role') == ROLE_FRONT]
    rest = [p for p in photos if p.get('role') != ROLE_FRONT]
    chosen = (fronts[:1] + list(reversed(rest)) + fronts[1:])[:limit]
    blocks = []
    for p in chosen:
        try:
            with default_storage.open(p['key'], 'rb') as fh:
                img = _resize_max_edge(_open(fh.read()), AI_EDGE)
        except Exception:  # noqa: BLE001 - one unreadable photo never stops the question
            logger.exception('Light box: photo %s of item %s not read', p.get('key'), item.pk)
            continue
        data = base64.b64encode(encode_jpeg(img, quality=85)).decode('ascii')
        blocks.append({'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': data}})
    return blocks


def jpeg_bytes(img, quality: int = 85) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality)
    return buf.getvalue()
