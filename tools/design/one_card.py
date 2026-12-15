"""One stacked text card for the whole clip. Measured: never shrinks, never overlaps the head.
usage: compose.py in out brand "L1|L2|L3" size  [moves: "t0-t1:y" ... ]  (y = top of card)"""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel_text as R
from PIL import Image, ImageDraw, ImageFilter
src, out, brand, text, size = sys.argv[1:6]
size = int(size); lines = text.split('|')
f = R._font(brand, size); lh = int(size * 1.1)
W = R.VW; pad = 40
im = Image.new('RGBA', (W, lh * len(lines) + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
for i, ln in enumerate(lines):
    w = d.textlength(ln, font=f)
    assert w <= W - 2 * R.SAFE_X, f'{ln!r} too wide: {w}'
    x = (W - w) / 2; y = pad + i * lh
    if brand == 'factyeap':
        d.text((x, y), ln, font=f, fill=(20, 16, 14, 255), stroke_width=max(3, round(size * 0.06)), stroke_fill=(20, 16, 14, 255))
    else:
        d.text((x, y), ln, font=f, fill=(255, 250, 242, 255))
if brand == 'factyeap':   # outline at 50 % (was solid black), white fill on top
    a = im.split()[3].point(lambda v: v // 2); im.putalpha(a)
    top = Image.new('RGBA', im.size, (0, 0, 0, 0)); dt = ImageDraw.Draw(top)
    for i, ln in enumerate(lines):
        dt.text(((W - dt.textlength(ln, font=f)) / 2, pad + i * lh), ln, font=f, fill='white')
    im.alpha_composite(top)
else:
    halo = Image.new('RGBA', im.size, (15, 10, 8, 0))
    halo.putalpha(im.split()[3].filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.42)))
    halo.alpha_composite(im); im = halo
im.save('/tmp/card.png'); _lg = R._logo(brand); _lg.putalpha(_lg.split()[3].point(lambda v: int(v * float(os.environ.get('LOGO_ALPHA', '0.4'))))); _lg.save('/tmp/logo.png')  # logo at 40 % so it never competes with the text
moves = [m.split(':') for m in sys.argv[6:]]          # e.g. "0-1.2:260" "1.45-9:1080"
expr = None
for k in range(len(moves) - 1, -1, -1):
    (a, b), y = moves[k][0].split('-'), int(moves[k][1]) - pad
    if expr is None: expr = str(y)
    else:
        y2 = int(moves[k + 1][1]) - pad; a2 = float(moves[k + 1][0].split('-')[0])
        expr = f"if(lt(t,{b}),{y},if(lt(t,{a2}),{y}+({y2}-{y})*(t-{b})/({a2}-{b}),{expr}))"
FO = os.environ.get('FADE_OUT')
FADE = f',fade=out:st={float(FO) - 0.15}:d=0.15:alpha=1' if FO else ''
print('card height', im.height - 2 * pad, 'y expr', expr)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-loop', '1', '-i', '/tmp/card.png', '-i', '/tmp/logo.png', '-filter_complex',
    f"[0:v]scale={W}:{R.VH},setsar=1[v];[1:v]format=rgba{FADE}[cd];[v][cd]overlay=0:'{expr}':shortest=1[c];[c][2:v]overlay=0:0",
    '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
