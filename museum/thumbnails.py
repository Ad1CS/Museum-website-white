"""Resized WebP copies of uploaded images, for places that show them smaller than the original.

Each copy is made once, on first request, and stored next to the other media under
``thumbs/<W>x<H>/``. Uploads never overwrite an existing file (Django renames them),
so a source name always maps to the same picture and the copy never goes stale.

The copy is scaled so it still *covers* a W x H box: it is never smaller than the
box in either direction, so ``object-fit: cover`` / ``background-size: cover`` look
the same as with the original. Pass a box at least twice the displayed size to stay
sharp on high-DPI screens.
"""
import hashlib
import logging
import posixpath
from io import BytesIO

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

THUMB_DIR = 'thumbs'
WEBP_QUALITY = 85
# Formats Pillow can't rasterise; their originals are served as-is.
SKIP_EXTENSIONS = ('.svg',)
# Seconds before a failed thumbnail is attempted again (e.g. a file uploaded later).
RETRY_AFTER_FAILURE = 300


def _parse_size(size):
    width, _, height = str(size).lower().partition('x')
    return int(width), int(height or width)


def _thumb_name(source_name, width, height):
    stem = posixpath.splitext(source_name)[0]
    return f'{THUMB_DIR}/{width}x{height}/{stem}.webp'


def _render(source_file, width, height):
    """Return WebP bytes covering width x height, or None when the original should be kept
    (it is already that small, or it is animated)."""
    with Image.open(source_file) as img:
        if getattr(img, 'is_animated', False):
            return None
        # Skip decoding and copying the pixels when the original already fits.
        oriented_width, oriented_height = img.size
        if img.getexif().get(274) in (5, 6, 7, 8):
            oriented_width, oriented_height = oriented_height, oriented_width
        if oriented_width <= width or oriented_height <= height:
            return None
        # Let the JPEG decoder skip detail we'd throw away anyway (much faster on big
        # photos). The request is generous enough to hold for either EXIF orientation.
        reach = max(width, height) / min(img.width, img.height)
        if reach < 1:
            img.draft(img.mode, (round(img.width * reach), round(img.height * reach)))
        img = ImageOps.exif_transpose(img)
        scale = max(width / img.width, height / img.height)
        if scale >= 1:
            return None
        size = (max(1, round(img.width * scale)), max(1, round(img.height * scale)))
        has_alpha = img.mode in ('RGBA', 'LA', 'PA') or 'transparency' in img.info
        img = img.convert('RGBA' if has_alpha else 'RGB').resize(size, Image.Resampling.LANCZOS)
        buffer = BytesIO()
        img.save(buffer, 'WEBP', quality=WEBP_QUALITY, method=4)
        return buffer.getvalue()


def thumbnail_url(image, size):
    """URL of a copy of ``image`` (an ImageField file) resized to cover ``size`` ("WxH").

    Falls back to the original URL whenever a copy can't or needn't be made, so a
    missing or unusual file never breaks the page.
    """
    if not image:
        return ''
    try:
        original_url = image.url
    except ValueError:
        return ''

    name = image.name
    if name.lower().endswith(SKIP_EXTENSIONS):
        return original_url

    cache_key = 'thumb:' + hashlib.md5(f'{size}:{name}'.encode()).hexdigest()
    url = cache.get(cache_key)
    if url:
        return url

    try:
        width, height = _parse_size(size)
        thumb_name = _thumb_name(name, width, height)
        if default_storage.exists(thumb_name):
            url = default_storage.url(thumb_name)
        else:
            with image.storage.open(name, 'rb') as source:
                data = _render(source, width, height)
            url = (default_storage.url(default_storage.save(thumb_name, ContentFile(data)))
                   if data else original_url)
    except FileNotFoundError:
        logger.warning('Image file is missing: %s', name)
        cache.set(cache_key, original_url, RETRY_AFTER_FAILURE)
        return original_url
    except Exception:  # noqa: BLE001 - any failure just means "serve the original"
        logger.warning('Could not make a %s thumbnail of %s', size, name, exc_info=True)
        cache.set(cache_key, original_url, RETRY_AFTER_FAILURE)
        return original_url

    cache.set(cache_key, url, None)
    return url
