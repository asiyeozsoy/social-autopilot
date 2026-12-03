"""Flipbook carousel slides: the same scene across slides with a small change each time.

Text is centred horizontally, sits in the middle band of the frame (never against an edge)
and stays inside the safe area; the logo sits inside the safe area too. 1080x1350 (4:5).

flip_slide(art, out, text, sub=None, brand="tinynotes", y=300, logo="right")
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
W, H = 1080, 1350
SAFE_X = 140
TEXT_W = W - 2 * SAFE_X


def _font(brand, size, sub=False):
    if brand == "factyeap":
        return ImageFont.truetype(str(ROOT / "brand/fonts/ComicNeue-Bold.ttf"), size)
    f = ImageFont.truetype(str(ROOT / "brand/fonts/Caveat[wght].ttf"), size)
    try:
        f.set_variation_by_axes([700])
    except Exception:
        pass
    return f


def _cover(im):
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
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


def _fit(d, text, size, brand, maxw, max_lines):
    while True:
        f = _font(brand, size)
        lines = _wrap(d, text, f, maxw)
        if (len(lines) <= max_lines and all(d.textlength(l, font=f) <= maxw for l in lines)) or size <= 48:
            return f, lines, size
        size -= 4


def _draw_block(im, lines, f, size, y, brand, ink, halo, strength):
    lh = int(size * (1.1 if brand == "tinynotes" else 1.18))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for ln in lines:
        x = (W - ld.textlength(ln, font=f)) / 2
        if brand == "factyeap":
            ld.text((x, y), ln, font=f, fill=(255, 255, 255, 255), stroke_width=max(6, size // 12), stroke_fill=(24, 18, 14, 255))
        else:
            ld.text((x, y), ln, font=f, fill=ink + (255,))
        y += lh
    if brand != "factyeap":
        a = layer.split()[3]
        h = Image.new("RGBA", im.size, halo + (0,))
        h.putalpha(a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * strength)))
        im.alpha_composite(h)
    im.alpha_composite(layer)
    return y


def _logo(im, brand, side="right"):
    x0 = SAFE_X if side == "left" else W - SAFE_X - 130
    lum = np.asarray(im.convert("L").crop((x0, H - 200, x0 + 130, H - 40))).mean()
    tone = "white" if lum < 125 else ("ink" if brand == "factyeap" else "maroon")
    lg = Image.open(ROOT / f"brand/{brand}_wm_{tone}.png").convert("RGBA")
    lw = 130
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    lg.putalpha(lg.split()[3].point(lambda v: int(v * 0.88)))
    im.alpha_composite(lg, (x0, H - lg.height - 70))


_SESSION = None


def subject_top(im):
    """y (slide pixels) of the top of the main character, from a background-removal mask of the
    central columns. Text must end above this line."""
    global _SESSION
    from rembg import new_session, remove
    if _SESSION is None:
        _SESSION = new_session("u2net")
    small = im.convert("RGB").resize((W // 2, H // 2))
    m = np.asarray(remove(small, session=_SESSION, only_mask=True)) > 128
    cols = m[:, int(W * 0.5 * 0.2): int(W * 0.5 * 0.8)]
    rows = np.where(cols.sum(axis=1) > 6)[0]
    return int(rows[0] * 2) if len(rows) else H


def _make_headroom(im, need):
    k = max(0.62, (H - need) / H)
    fw, fh = int(W * k), int(H * k)
    fg = im.convert("RGB").resize((fw, fh), Image.LANCZOS)
    bg = im.convert("RGB").filter(ImageFilter.GaussianBlur(45))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (0, 0, 0)), 0.18)
    mask = Image.new("L", (fw, fh), 255)
    md = ImageDraw.Draw(mask)
    feather = 60
    for i in range(feather):
        a = int(255 * i / feather)
        md.rectangle((i, i, fw - 1 - i, fh - 1 + feather), outline=a)  # soft top/side edges, hard bottom
    bg.paste(fg, ((W - fw) // 2, H - fh), mask)
    return bg.convert("RGBA")


def _block_h(d, text, size, brand, sub):
    f, lines, s = _fit(d, text, size, brand, TEXT_W, 3)
    h = int(s * (1.1 if brand == "tinynotes" else 1.18)) * len(lines)
    if sub:
        fs, sl, ss = _fit(d, sub, int(s * 0.62), brand, TEXT_W, 2)
        h += 18 + int(ss * (1.1 if brand == "tinynotes" else 1.18)) * len(sl)
    return h


def flip_slide(art, out, text, sub=None, brand="tinynotes", y=300, size=None, logo="right"):
    im = _cover(Image.open(art).convert("RGB")).convert("RGBA")
    d = ImageDraw.Draw(im)
    size = size or (118 if brand == "tinynotes" else 84)
    top = subject_top(im)
    gap, y_min = 50, 130
    # keep the text above the character's head: move it up, then shrink it if it still won't fit
    while True:
        bh = _block_h(d, text, size, brand, sub)
        if y + bh <= top - gap:
            break
        if top - gap - bh >= y_min:
            y = top - gap - bh
            break
        if size <= (84 if brand == "tinynotes" else 60):
            # no room above the head: shrink the picture into the lower part of the slide over a
            # blurred copy of itself, which opens clean space above the head for the text
            need = (y_min + bh + gap) - top + 20
            im = _make_headroom(im, need)
            top = subject_top(im)
            y = max(y_min, top - gap - bh)
            break
        size -= 6
    f, lines, s = _fit(d, text, size, brand, TEXT_W, 3)
    box = np.asarray(im.convert("L").crop((SAFE_X, y, W - SAFE_X, y + 300))).mean()
    ink, halo, strength = ((44, 32, 26), (255, 250, 242), 0.55) if box > 140 else ((255, 248, 236), (18, 12, 8), 0.75)
    yy = _draw_block(im, lines, f, s, y, brand, ink, halo, strength)
    if sub:
        fs, sl, ss = _fit(d, sub, int(s * 0.62), brand, TEXT_W, 2)
        _draw_block(im, sl, fs, ss, yy + 18, brand, ink, halo, strength)
    _logo(im, brand, logo)
    im.convert("RGB").save(out, quality=93)
    return out
