"""Safety checks for pictures the user chooses as a wallpaper.

A file is only used if it is small enough, really is an image (checked by its first bytes,
not its name), and isn't a "decompression bomb" (a tiny file that expands to a giant image
to exhaust memory).
"""

from pathlib import Path

MAX_IMAGE_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 80_000_000


def sniff(head: bytes) -> str | None:
    """The real image type from the file's first bytes, or None."""
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[:2] == b"BM":
        return "bmp"
    return None


def check(path) -> str | None:
    """Return the image type if `path` is a safe-looking picture, else None."""
    try:
        p = Path(path)
        if not p.is_file() or p.stat().st_size > MAX_IMAGE_BYTES:
            return None
        with open(p, "rb") as f:
            return sniff(f.read(16))
    except (OSError, TypeError, ValueError):
        return None


def open_pillow(path):
    """Open with Pillow after the checks above, refusing oversized images. Caller closes it."""
    from PIL import Image
    if not check(path):
        raise ValueError("not a supported picture")
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    img = Image.open(path)
    if img.width * img.height > MAX_PIXELS:
        img.close()
        raise ValueError("picture is too large")
    return img
