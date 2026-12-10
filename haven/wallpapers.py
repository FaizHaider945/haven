"""Chat wallpapers. Built-in ones are drawn with shapes (no image files needed).
A user's own picture works too: PNG/GIF always, JPG and others when Pillow is installed."""

import random

try:
    from PIL import Image, ImageOps, ImageTk
    HAS_PIL = True
except ImportError:  # Pillow is optional
    HAS_PIL = False

if HAS_PIL:
    FILETYPES = [("Pictures", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("All files", "*.*")]
else:
    FILETYPES = [("Pictures", "*.png *.gif")]


def _rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a: str, b: str, t: float) -> str:
    """Blend two #rrggbb colors; t=0 gives a, t=1 gives b."""
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(_rgb(a), _rgb(b)))


def _gradient(cv, w, h, top, bottom, tag, bands=40):
    step = h / bands
    for i in range(bands):
        cv.create_rectangle(0, int(i * step), w, int((i + 1) * step) + 1,
                            fill=mix(top, bottom, i / (bands - 1)), outline="", tags=tag)


def _count(w, h, per_px, minimum):
    return int(w * h / per_px) + minimum


def _sage(cv, w, h, tag):
    _gradient(cv, w, h, "#E8F2ED", "#F7F1E8", tag)
    rng = random.Random(3)
    for _ in range(7):
        r = rng.uniform(0.06, 0.16) * max(w, h)
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        cv.create_oval(x - r, y - r, x + r, y + r, fill="#E0EDE6", outline="", tags=tag)


def _ocean(cv, w, h, tag):
    import math
    _gradient(cv, w, h, "#E1F1F9", "#BCDCEC", tag)
    for k in range(1, 8):
        base = h * k / 8
        pts = []
        for x in range(-40, int(w) + 80, 40):
            pts += [x, base + 9 * math.sin(x / 70 + k)]
        cv.create_line(*pts, smooth=True, fill=mix("#E1F1F9", "#BCDCEC", k / 8 - 0.06),
                       width=3, tags=tag)


def _sunset(cv, w, h, tag):
    _gradient(cv, w, h, "#FFE0CB", "#E3D5F3", tag)
    r = 0.12 * max(w, h)
    cx, cy = w * 0.78, h * 0.22
    cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#FFD3B5", outline="", tags=tag)


def _night(cv, w, h, tag):
    top, bottom = "#151A35", "#2B3463"
    _gradient(cv, w, h, top, bottom, tag)
    rng = random.Random(11)
    for _ in range(_count(w, h, 6500, 12)):
        x, y, s = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.8, 2.2)
        cv.create_oval(x - s, y - s, x + s, y + s,
                       fill=rng.choice(["#FFFFFF", "#C9D2FF", "#FFF3C4"]), outline="", tags=tag)
    r = max(10, min(w, h) * 0.04)
    mx, my = w - r * 1.7, r * 1.7
    cv.create_oval(mx - r, my - r, mx + r, my + r, fill="#F4F1DE", outline="", tags=tag)
    sky = mix(top, bottom, my / max(h, 1))
    cv.create_oval(mx - r * 0.55, my - r * 1.15, mx + r * 1.25, my + r * 0.65,
                   fill=sky, outline="", tags=tag)


def _sakura(cv, w, h, tag):
    _gradient(cv, w, h, "#FDE8F0", "#FFF7F9", tag)
    rng = random.Random(5)
    for _ in range(_count(w, h, 9000, 10)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a, b = rng.uniform(3, 6), rng.uniform(2, 4)
        cv.create_oval(x - a, y - b, x + a, y + b,
                       fill=rng.choice(["#F6B6CB", "#F9CBD9", "#F3A5BE"]), outline="", tags=tag)


def _comic(cv, w, h, tag):
    cv.create_rectangle(0, 0, w, h, fill="#E7F0FA", outline="", tags=tag)
    step = 30
    for gy in range(0, int(h) + step, step):
        for gx in range(0, int(w) + step, step):
            ox = step / 2 if (gy // step) % 2 else 0
            r = 1.2 + 4.0 * ((gx / max(w, 1)) + (gy / max(h, 1))) / 2
            x = gx + ox
            cv.create_oval(x - r, gy - r, x + r, gy + r, fill="#CFE0F3", outline="", tags=tag)


def _plain(cv, w, h, tag):
    from . import themes  # plain follows the app color theme
    cv.create_rectangle(0, 0, w, h, fill=themes.current["bg"], outline="", tags=tag)


# id -> (label, draw function)
WALLPAPERS = {
    "sage": ("Calm sage", _sage),
    "ocean": ("Ocean", _ocean),
    "sunset": ("Sunset", _sunset),
    "night": ("Night sky", _night),
    "sakura": ("Sakura", _sakura),
    "comic": ("Comic dots", _comic),
    "plain": ("Plain", _plain),
}


def draw(cv, w, h, wall_id, tag="wall", image=None):
    """Draw a wallpaper on a Tk canvas at (0,0)-(w,h). `image` is a PhotoImage for 'custom'."""
    if wall_id == "custom" and image is not None:
        _plain(cv, w, h, tag)
        cv.create_image(w / 2, h / 2, image=image, anchor="center", tags=tag)
        return
    WALLPAPERS.get(wall_id, WALLPAPERS["sage"])[1](cv, w, h, tag)


_sources: dict = {}


def load_image(path, w, h):
    """A PhotoImage that covers w x h, lightened a little so text stays readable.
    Returns None if the file can't be opened."""
    from . import images
    w, h = max(int(w), 1), max(int(h), 1)
    kind = images.check(path)
    if not kind:
        return None
    try:
        if HAS_PIL:
            src = _sources.get(path)
            if src is None:
                with images.open_pillow(path) as opened:
                    src = opened.convert("RGB")
                src.thumbnail((2400, 2400))
                _sources.clear()
                _sources[path] = src
            img = ImageOps.fit(src, (w, h), Image.LANCZOS)
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.15)
            return ImageTk.PhotoImage(img)
        import tkinter as tk
        if kind not in ("png", "gif"):
            return None
        img = tk.PhotoImage(file=path)
        factor = max(1, int(min(img.width() / w, img.height() / h)))
        return img.subsample(factor) if factor > 1 else img
    except Exception:
        return None
