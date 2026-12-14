"""Burn timed text + logo onto a 9:16 clip. Silent output (no audio track), 1080x1920.

Text is centred, inside the reels safe area (>=140 px from the sides, below the top UI band),
and always ends above the character's head (detected per segment with rembg on a frame
from the middle of that segment).

python tools/design/reel_text.py in.mp4 out.mp4 brand "0-1.5:hook text" "1.5-4:second line" "4-8:last line|small sub line"
"""
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
VW, VH = 1080, 1920
SAFE_X, TOP_MIN = 140, 340
_S = None


def _font(brand, size):
    if brand == "factyeap":
        return ImageFont.truetype(str(ROOT / "brand/fonts/ComicNeue-Bold.ttf"), size)
    f = ImageFont.truetype(str(ROOT / "brand/fonts/Caveat[wght].ttf"), size)
    try:
        f.set_variation_by_axes([700])
    except Exception:
        pass
    return f


def _subject_top(png):
    global _S
    from rembg import new_session, remove
    if _S is None:
        _S = new_session("u2net")
    im = Image.open(png).convert("RGB").resize((VW // 3, VH // 3))
    m = np.asarray(remove(im, session=_S, only_mask=True)) > 128
    cols = m[:, int(m.shape[1] * 0.2): int(m.shape[1] * 0.8)]
    rows = np.where(cols.sum(axis=1) > 4)[0]
    return int(rows[0] * 3) if len(rows) else VH


def _layer(text, brand, top):
    bottom = text.startswith("^")   # "^text": put it in the lower band (over the table/body, never a face)
    right = text.startswith(">")    # ">text": short line in the upper-right empty area (close-ups)
    text = text.lstrip("^>")
    main, _, sub = text.partition("|")
    size = 170 if brand == "tinynotes" else 124
    d0 = ImageDraw.Draw(Image.new("RGBA", (VW, VH)))
    while True:
        f = _font(brand, size)
        lines = []
        for para in main.split("\n"):
            cur = ""
            for w in para.split():
                t = (cur + " " + w).strip()
                if d0.textlength(t, font=f) <= VW - 2 * SAFE_X or not cur:
                    cur = t
                else:
                    lines.append(cur)
                    cur = w
            lines.append(cur)
        lh = int(size * 1.1)
        fs = _font(brand, int(size * 0.62))
        sub_lines = textwrap.wrap(sub, 30) if sub else []
        bh = lh * len(lines) + (18 + int(fs.size * 1.15) * len(sub_lines) if sub_lines else 0)
        y = 420 if right else (min(560, top - 90 - bh) if not bottom else 1490 - bh)
        if right or bottom or y >= TOP_MIN or size <= 70:
            y = max(TOP_MIN, y)
            break
        size -= 6
    lay = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ln in lines:
        x = (VW - d.textlength(ln, font=f)) / 2 if not right else min(VW - SAFE_X - d.textlength(ln, font=f), VW * 0.72 - d.textlength(ln, font=f) / 2)
        if brand == "factyeap":
            d.text((x, y), ln, font=f, fill="white", stroke_width=7, stroke_fill=(20, 16, 14))
        else:
            d.text((x, y), ln, font=f, fill=(255, 250, 242, 255))
        y += lh
    y += 18
    for ln in sub_lines:
        x = (VW - d.textlength(ln, font=fs)) / 2
        d.text((x, y), ln, font=fs, fill=(255, 250, 242, 255))
        y += int(fs.size * 1.15)
    if brand != "factyeap":
        halo = Image.new("RGBA", (VW, VH), (15, 10, 8, 0))
        halo.putalpha(lay.split()[3].filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.85)))
        halo.alpha_composite(lay)
        lay = halo
    return lay


def _logo(brand):
    lg = Image.open(ROOT / f"brand/{brand}_wm_white.png").convert("RGBA")
    lw = 120 if brand == "tinynotes" else 230
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    lay = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    sh = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    pos = ((VW - lw) // 2, 205)   # top centre, under the reels top bar, never over the character
    if os.environ.get("LOGO_POS") == "bl":   # close-ups where the head reaches the top: faint, bottom-left
        _al = float(os.environ.get("LOGO_ALPHA", "0.6")); lg.putalpha(lg.split()[3].point(lambda v: int(v * _al)))
        pos = (SAFE_X, int(os.environ.get("LOGO_Y", "1530")))
    sh.alpha_composite(lg, pos)
    shadow = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    shadow.putalpha(sh.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.6)))
    lay.alpha_composite(shadow, (0, 4))
    lay.alpha_composite(sh)
    return lay


MAX_LINE_WORDS, MAX_LINES, MAX_WORDS, MIN_SECS, SECS_PER_WORD = 3, 3, 7, 1.6, 0.35


def check_cards(brand, segments):
    """Asiye's readability rule, measured before rendering: one or two cards per short video,
    lines stacked ("\\n"), each line <=3 words and fitting on one line at full size, <=3 lines,
    <=7 words per card, and the card stays up long enough to read (>=1.6 s, 0.5 s + 0.35 s/word)."""
    bad = []
    f = _font(brand, 170 if brand == "tinynotes" else 124)
    d0 = ImageDraw.Draw(Image.new("RGBA", (VW, VH)))
    for seg in segments:
        span, text = seg.split(":", 1)
        a, b = (float(x) for x in span.split("-"))
        t = text.lstrip("^>").partition("|")[0]
        lines = t.split("\n")
        words = len(t.split())
        need = max(MIN_SECS, 0.5 + SECS_PER_WORD * words)
        if "|" in text:
            bad.append(f"{t!r}: no sub-lines")
        if len(lines) > MAX_LINES:
            bad.append(f"{t!r}: {len(lines)} lines (max {MAX_LINES})")
        if words > MAX_WORDS:
            bad.append(f"{t!r}: {words} words (max {MAX_WORDS})")
        for ln in lines:
            if len(ln.split()) > MAX_LINE_WORDS:
                bad.append(f"{ln!r}: {len(ln.split())} words on one line (max {MAX_LINE_WORDS})")
            if d0.textlength(ln, font=f) > VW - 2 * SAFE_X:
                bad.append(f"{ln!r}: does not fit on one line at full size")
        if b - a < need - 1e-6:
            bad.append(f"{t!r}: on screen {b - a:.2f}s, needs {need:.2f}s")
    if bad:
        raise SystemExit("unreadable cards:\n  " + "\n  ".join(bad))


def build(src, out, brand, segments):
    segments = [g.replace("\\n", "\n") for g in segments]
    check_cards(brand, segments)
    tmp = Path(tempfile.mkdtemp())
    inputs, filters, last = ["-i", src], [f"[0:v]scale={VW}:{VH}:flags=lanczos,setsar=1[v0]"], "v0"
    for i, seg in enumerate(segments):
        span, text = seg.split(":", 1)
        text = text.replace("\\n", "\n")
        a, b = (float(x) for x in span.split("-"))
        fr = tmp / f"f{i}.png"
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", str((a + b) / 2), "-i", src,
                        "-frames:v", "1", "-vf", f"scale={VW}:{VH}", str(fr)], check=True)
        # the head can rise during a segment: check its start and end too, keep the highest
        tops = [_subject_top(fr)]
        for t in (a + 0.1, max(a, b - 0.15)):
            p = tmp / f"f{i}_{t:.2f}.png"
            subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", str(t), "-i", src,
                            "-frames:v", "1", "-vf", f"scale={VW}:{VH}", str(p)], check=True)
            tops.append(_subject_top(p))
        png = tmp / f"t{i}.png"
        _layer(text, brand, min(tops)).save(png)
        inputs += ["-i", str(png)]
        filters.append(f"[{last}][{i + 1}:v]overlay=0:0:enable='between(t,{a},{b})'[v{i + 1}]")
        last = f"v{i + 1}"
    lp = tmp / "logo.png"
    _logo(brand).save(lp)
    inputs += ["-i", str(lp)]
    filters.append(f"[{last}][{len(segments) + 1}:v]overlay=0:0[vout]")
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(filters),
                    "-map", "[vout]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
    return out


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
