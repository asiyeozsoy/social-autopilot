"""TinyNotes carousel (swipe) posts, 1080x1350, text always inside the safe area.

story_slide(art, out, text, crop=(zoom, fx, fy), size=96, pos="top")  art + handwritten line(s)
hook_card(out, text, sub="swipe →")                                    cream card with a big hook
frame_crop(frame, out, y0)                                             4:5 crop from a 9:16 frame
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
W, H = 1080, 1350
SAFE_X = 120         # left/right margin for text (safe area)
TEXT_W = W - 2 * SAFE_X
CREAM = (246, 241, 232)
MAROON = (120, 30, 34)


def _font(name, size, wght=None):
    f = ImageFont.truetype(str(ROOT / "brand/fonts" / name), size)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def caveat(size):
    return _font("Caveat[wght].ttf", size, 700)


def _cover(im, zoom=1.0, fx=0.5, fy=0.5):
    s = max(W / im.width, H / im.height) * zoom
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = int(min(max(fx * im.width - W / 2, 0), im.width - W))
    y = int(min(max(fy * im.height - H / 2, 0), im.height - H))
    return im.crop((x, y, x + W, y + H))


def _wrap(d, text, font, maxw):
    out = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=font) <= maxw or not cur:
                cur = t
            else:
                out.append(cur)
                cur = w
        out.append(cur)
    return out


def _fit(d, text, size, fontf, maxw=TEXT_W, min_size=64, max_lines=3):
    """Largest size (<= size) whose wrapped lines fit maxw within max_lines."""
    s = size
    while True:
        f = fontf(s)
        lines = _wrap(d, text, f, maxw)
        if (len(lines) <= max_lines and all(d.textlength(l, font=f) <= maxw for l in lines)) or s <= min_size:
            return f, lines, s
        s -= 4


def _ink(im, box):
    a = np.asarray(im.convert("L").crop(tuple(int(v) for v in box))).astype(float)
    return ((44, 32, 26), (255, 250, 242), 0.6) if a.mean() > 140 else ((255, 248, 236), (18, 12, 8), 0.8)


def _logo(img, dark_bg):
    tone = "white" if dark_bg else "maroon"
    lg = Image.open(ROOT / f"brand/tinynotes_wm_{tone}.png").convert("RGBA")
    lw = 120
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    lg.putalpha(lg.split()[3].point(lambda v: int(v * 0.85)))
    img.alpha_composite(lg, (W - lw - 48, H - lg.height - 40))


def story_slide(art, out, text, crop=(1.0, 0.5, 0.5), size=96, pos="top", y=None):
    im = _cover(Image.open(art).convert("RGB"), *crop).convert("RGBA")
    d = ImageDraw.Draw(im)
    f, lines, s = _fit(d, text, size, caveat)
    lh = int(s * 1.12)
    th = lh * len(lines)
    y0 = y if y is not None else (80 if pos == "top" else (H - th - 170 if pos == "bottom" else (H - th) // 2))
    ink, halo_col, strength = _ink(im, (SAFE_X, y0, W - SAFE_X, y0 + th))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    yy = y0
    for ln in lines:
        ld.text(((W - ld.textlength(ln, font=f)) / 2, yy), ln, font=f, fill=ink + (255,))
        yy += lh
    a = layer.split()[3]
    halo = Image.new("RGBA", im.size, halo_col + (0,))
    halo.putalpha(a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * strength)))
    im.alpha_composite(halo)
    im.alpha_composite(layer)
    lum = np.asarray(im.convert("L").crop((W - 200, H - 160, W, H))).mean()
    _logo(im, lum < 120)
    im.convert("RGB").save(out, quality=93)
    return out


def hook_card(out, text, sub="swipe for your note →", label=None):
    img = Image.new("RGBA", (W, H), CREAM + (255,))
    rng = np.random.default_rng(3)
    grain = Image.fromarray(np.clip(rng.normal(0, 3, (H, W)) + 128, 0, 255).astype("uint8")).convert("RGBA")
    grain.putalpha(18)
    img.alpha_composite(grain)
    d = ImageDraw.Draw(img)
    f, lines, s = _fit(d, text, 104, lambda z: _font("Lora-Italic.ttf", z, 500), maxw=W - 2 * 130, max_lines=4)
    lh = int(s * 1.22)
    y = (H - lh * len(lines)) // 2 - 40
    if label:
        fl = _font("Lora.ttf", 30, 600)
        lw = d.textlength(label.upper(), font=fl)
        d.text(((W - lw) / 2, y - 110), label.upper(), font=fl, fill=MAROON)
    for ln in lines:
        d.text(((W - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=(52, 38, 32))
        y += lh
    fs = _font("Lora-Italic.ttf", 36, 400)
    d.text(((W - d.textlength(sub, font=fs)) / 2, y + 50), sub, font=fs, fill=MAROON)
    _logo(img, False)
    img.convert("RGB").save(out, quality=93)
    return out


def frame_crop(frame, out, y0):
    im = Image.open(frame).convert("RGB")
    s = W / im.width
    if s != 1:
        im = im.resize((W, round(im.height * s)), Image.LANCZOS)
    y0 = int(min(max(0, y0), im.height - H))
    im.crop((0, y0, W, y0 + H)).save(out, quality=93)
    return out
