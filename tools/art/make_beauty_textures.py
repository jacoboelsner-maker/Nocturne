"""Draws the pictures the art-direction pass needs (docs/BEAUTY.md, tools/unreal/beauty_pass.py):

    python -m tools.art.make_beauty_textures          writes art/textures/T_Beauty_*.png

    T_Beauty_Rug_Parlor       the parlor rug: ultramarine field, ivory and ochre border, one long medallion
    T_Beauty_Majolica_Tile    one 20 cm floor tile in majolica colours; it joins its neighbours at the corners
    T_Beauty_Plate_A / _B     two hand-painted wall plates
    T_Beauty_Print_Lemon      two framed botanical plates (a perfumer's plants), frame and mount drawn in
    T_Beauty_Print_Lavender
    T_Beauty_Painting_Sea     the painting on the parlor's west wall: the sea stacks off Capri by day
    T_Beauty_Stars            the night sky's upper half, as a latitude and longitude map
    T_Beauty_Damp             a soft damp stain with a see-through edge, for wall feet and under pots

Everything is drawn from nothing with a fixed seed: no photograph, no scan, no other person's picture, so
there is nothing to credit. Look A's rule on red holds: there is no red in any of them (STYLE.md section 1).

Needs Pillow and numpy. Like tools/art/make_dressing_textures.py it is a tool for whoever changes the
pictures, not part of the game or of the tests' requirements: the PNGs are committed, and a test only checks
that they are there.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS, OUT = ROOT / "art" / "fonts", ROOT / "art" / "textures"

NAVY, DEEP, IVORY, OCHRE, LEMON = "#1C2B5E", "#131E45", "#E6DAC0", "#B98F2E", "#E8C547"
COBALT, GLAZE, LEAF, WALNUT = "#1F4E9C", "#EFE9DA", "#3E7A4B", "#3B2A1E"
NAMES = ("Rug_Parlor", "Majolica_Tile", "Plate_A", "Plate_B", "Print_Lemon", "Print_Lavender", "Painting_Sea", "Stars", "Damp")


def rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def noise(w: int, h: int, cell: int, seed: int) -> np.ndarray:
    """Smooth noise in 0..1: a coarse random grid, enlarged."""
    r = np.random.default_rng(seed)
    small = Image.fromarray((r.random((max(2, h // cell + 2), max(2, w // cell + 2))) * 255).astype("uint8"))
    return np.asarray(small.resize((w, h), Image.BICUBIC), dtype="float32") / 255.0


def grain(img: Image.Image, seed: int, amount: float, cell: int = 1, thread: bool = False) -> Image.Image:
    """Breaks flat colour up: fine speckle, and for cloth a faint weave of crossing threads."""
    w, h = img.size
    a = np.asarray(img.convert("RGB"), dtype="float32")
    n = noise(w, h, cell, seed) - 0.5 if cell > 1 else np.random.default_rng(seed).random((h, w), dtype="float32") - 0.5
    if thread:
        yy, xx = np.mgrid[0:h, 0:w]
        n = n + 0.35 * (np.sin(xx * math.pi / 1.5) * np.sin(yy * math.pi / 2.0))
    a = np.clip(a * (1.0 + amount * n[..., None]), 0, 255)
    return Image.fromarray(a.astype("uint8"))


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


# ---------------------------------------------------------------------------------------------------
def rug() -> Image.Image:
    W, H = 1984, 1280                                   # 6.2 m by 4.0 m, 3.2 px to the centimetre
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    # the border, from the edge inward: a dark selvedge, an ivory band carrying ochre lozenges, two key lines
    d.rectangle((0, 0, W - 1, H - 1), fill=DEEP)
    d.rectangle((26, 26, W - 27, H - 27), fill=IVORY)
    d.rectangle((150, 150, W - 151, H - 151), fill=OCHRE)
    d.rectangle((162, 162, W - 163, H - 163), fill=DEEP)
    d.rectangle((182, 182, W - 183, H - 183), fill=IVORY)
    d.rectangle((190, 190, W - 191, H - 191), fill=NAVY)

    def lozenge(cx, cy, rx, ry, fill, outline=None):
        d.polygon([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)], fill=fill, outline=outline)
    # lozenges along the ivory band, with a navy eye; a square knot at each corner
    n_long, n_short = 22, 14
    for k in range(n_long):
        x = 150 + (W - 300) * (k + 0.5) / n_long
        for y in (88, H - 88):
            lozenge(x, y, 30, 40, OCHRE); lozenge(x, y, 13, 18, NAVY)
    for k in range(n_short):
        y = 150 + (H - 300) * (k + 0.5) / n_short
        for x in (88, W - 88):
            lozenge(x, y, 40, 30, OCHRE); lozenge(x, y, 18, 13, NAVY)
    for x in (88, W - 88):
        for y in (88, H - 88):
            d.rectangle((x - 40, y - 40, x + 40, y + 40), fill=NAVY); lozenge(x, y, 34, 34, IVORY); lozenge(x, y, 14, 14, OCHRE)
    # the field: a quiet lattice a shade lighter than the ground, small ochre knots where it crosses
    lat = (36, 54, 104)
    step = 150
    field = Image.new("RGB", (W - 380, H - 380), NAVY)       # drawn apart, so no line strays onto the border
    fd = ImageDraw.Draw(field)
    for k in range(-12, 26):
        fd.line((k * step, 0, k * step + (H - 380), H - 380), fill=lat, width=5)
        fd.line((k * step, H - 380, k * step + (H - 380), 0), fill=lat, width=5)
    im.paste(field, (190, 190))
    for i in range(0, 14):
        for j in range(0, 14):
            x, y = 190 + i * step + (step / 2.0 if j % 2 else 0), 190 + j * step / 2.0
            if 215 < x < W - 215 and 215 < y < H - 215:
                lozenge(x, y, 8, 8, OCHRE)
    d.rectangle((182, 182, W - 183, 189), fill=IVORY); d.rectangle((182, H - 190, W - 183, H - 183), fill=IVORY)
    d.rectangle((182, 182, 189, H - 183), fill=IVORY); d.rectangle((W - 190, 182, W - 183, H - 183), fill=IVORY)
    # the medallion: three nested long lozenges and a pendant at each end
    cx, cy = W / 2.0, H / 2.0
    lozenge(cx, cy, 560, 300, DEEP); lozenge(cx, cy, 540, 284, IVORY); lozenge(cx, cy, 500, 258, NAVY)
    lozenge(cx, cy, 380, 190, OCHRE); lozenge(cx, cy, 362, 178, DEEP); lozenge(cx, cy, 250, 120, IVORY); lozenge(cx, cy, 226, 106, NAVY)
    lozenge(cx, cy, 90, 46, LEMON); lozenge(cx, cy, 60, 28, DEEP)
    for s in (-1, 1):
        lozenge(cx + s * 660, cy, 70, 48, IVORY); lozenge(cx + s * 660, cy, 44, 28, OCHRE)
        for t in (-1, 1):
            lozenge(cx + s * 300, cy + t * 232, 26, 26, IVORY)
    im = im.filter(ImageFilter.GaussianBlur(1.1))        # wool does not hold a hard edge
    wear = noise(W, H, 260, 11)                          # the pile is lighter where feet have crossed it
    a = np.asarray(im, dtype="float32")
    a = a * (0.90 + 0.16 * wear[..., None])
    im = grain(Image.fromarray(np.clip(a, 0, 255).astype("uint8")), 12, 0.16, thread=True)
    return im.resize((1488, 960), Image.LANCZOS)


def majolica_tile() -> Image.Image:
    S = 512
    im = Image.new("RGB", (S, S), GLAZE)
    d = ImageDraw.Draw(im)
    c = S / 2.0
    # quarter rosettes in the corners: four tiles make one whole flower
    for cx, cy in ((0, 0), (S, 0), (0, S), (S, S)):
        d.ellipse((cx - 150, cy - 150, cx + 150, cy + 150), fill=COBALT)
        d.ellipse((cx - 118, cy - 118, cx + 118, cy + 118), fill=GLAZE)
        d.ellipse((cx - 92, cy - 92, cx + 92, cy + 92), fill=LEMON)
        d.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), fill=COBALT)
    # the star in the middle: eight petals, alternately blue and green, round a yellow boss
    for k in range(8):
        a = k * math.pi / 4.0
        tip = (c + 178 * math.cos(a), c + 178 * math.sin(a))
        l = (c + 62 * math.cos(a + 0.42), c + 62 * math.sin(a + 0.42))
        r = (c + 62 * math.cos(a - 0.42), c + 62 * math.sin(a - 0.42))
        d.polygon([(c, c), l, tip, r], fill=COBALT if k % 2 == 0 else LEAF)
    d.ellipse((c - 44, c - 44, c + 44, c + 44), fill=LEMON, outline=COBALT, width=8)
    d.ellipse((c - 12, c - 12, c + 12, c + 12), fill=COBALT)
    # a thin blue line a finger in from the edge, broken by the corner flowers
    for a0, a1 in ((166, S - 166),):
        d.line((a0, 14, a1, 14), fill=COBALT, width=6); d.line((a0, S - 14, a1, S - 14), fill=COBALT, width=6)
        d.line((14, a0, 14, a1), fill=COBALT, width=6); d.line((S - 14, a0, S - 14, a1), fill=COBALT, width=6)
    im = im.filter(ImageFilter.GaussianBlur(1.4))        # the brush, not the ruler
    wob = noise(S, S, 40, 21)
    a = np.asarray(im, dtype="float32") * (0.93 + 0.12 * wob[..., None])
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, S - 1, S - 1), outline=(150, 140, 122), width=3)      # the joint
    return grain(im, 22, 0.06)


def plate(variant: str) -> Image.Image:
    S = 512
    c = S / 2.0
    rim, field, motif, dot = (COBALT, GLAZE, LEMON, GLAZE) if variant == "A" else (LEMON, GLAZE, COBALT, COBALT)
    im = Image.new("RGB", (S, S), rim)
    d = ImageDraw.Draw(im)
    d.ellipse((6, 6, S - 6, S - 6), fill=rim)
    for k in range(24):                                   # dots round the rim
        a = k * 2 * math.pi / 24
        x, y = c + 222 * math.cos(a), c + 222 * math.sin(a)
        d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=dot)
    d.ellipse((c - 196, c - 196, c + 196, c + 196), fill=GLAZE)
    d.ellipse((c - 184, c - 184, c + 184, c + 184), outline=COBALT, width=5)
    d.ellipse((c - 170, c - 170, c + 170, c + 170), fill=field)
    n = 12 if variant == "A" else 8
    for k in range(n):                                    # leaves round the well
        a = k * 2 * math.pi / n
        tip = (c + 160 * math.cos(a), c + 160 * math.sin(a))
        l = (c + 96 * math.cos(a + 0.2), c + 96 * math.sin(a + 0.2))
        r = (c + 96 * math.cos(a - 0.2), c + 96 * math.sin(a - 0.2))
        base = (c + 70 * math.cos(a), c + 70 * math.sin(a))
        d.polygon([base, l, tip, r], fill=LEAF if k % 2 else COBALT)
    d.ellipse((c - 64, c - 64, c + 64, c + 64), fill=motif, outline=COBALT, width=6)
    if variant == "A":                                    # a lemon in the well
        d.ellipse((c - 40, c - 28, c + 40, c + 28), fill=LEMON, outline=OCHRE, width=4)
        d.polygon([(c + 36, c - 6), (c + 54, c), (c + 36, c + 6)], fill=LEMON)
    else:                                                 # a small star
        for k in range(8):
            a = k * math.pi / 4
            d.line((c, c, c + 44 * math.cos(a), c + 44 * math.sin(a)), fill=GLAZE, width=7)
    im = im.filter(ImageFilter.GaussianBlur(1.3))
    wob = noise(S, S, 36, 31 if variant == "A" else 32)
    a = np.asarray(im, dtype="float32") * (0.93 + 0.12 * wob[..., None])
    return grain(Image.fromarray(np.clip(a, 0, 255).astype("uint8")), 33, 0.05)


def _framed(seed: int) -> tuple[Image.Image, ImageDraw.ImageDraw, tuple[int, int, int, int]]:
    """A walnut frame, an ivory mount and a sheet of old paper. Returns the picture and the paper's box."""
    W, H = 768, 1024
    im = Image.new("RGB", (W, H), WALNUT)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, H - 1), outline=(28, 19, 13), width=6)
    d.rectangle((40, 40, W - 41, H - 41), fill=(70, 50, 34))
    d.rectangle((46, 46, W - 47, H - 47), fill=OCHRE)                       # a gilt slip
    d.rectangle((54, 54, W - 55, H - 55), fill=(226, 219, 201))             # the mount
    box = (132, 140, W - 133, H - 170)
    d.rectangle((box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3), fill=(190, 180, 158))
    d.rectangle(box, fill=(234, 224, 198))
    return im, d, box


def _leaf(d, x, y, ang, length, width, fill, rib):
    pts = []
    for k in range(13):
        t = k / 12.0
        w = width * math.sin(math.pi * t) ** 0.8
        px, py = t * length, w
        pts.append((x + px * math.cos(ang) - py * math.sin(ang), y + px * math.sin(ang) + py * math.cos(ang)))
    for k in range(12, -1, -1):
        t = k / 12.0
        w = -width * math.sin(math.pi * t) ** 0.8
        px, py = t * length, w
        pts.append((x + px * math.cos(ang) - py * math.sin(ang), y + px * math.sin(ang) + py * math.cos(ang)))
    d.polygon(pts, fill=fill)
    d.line((x, y, x + length * math.cos(ang), y + length * math.sin(ang)), fill=rib, width=2)


def _finish_print(im: Image.Image, d: ImageDraw.ImageDraw, box, latin: str, plate_no: str, seed: int) -> Image.Image:
    f = font("BodoniModa-Italic.ttf", 30) if (FONTS / "BodoniModa-Italic.ttf").exists() else font(sorted(p.name for p in FONTS.glob("Bodoni*.ttf"))[0], 30)
    w = d.textlength(latin, font=f)
    d.text(((box[0] + box[2] - w) / 2.0, box[3] - 62), latin, font=f, fill=(58, 46, 36))
    f2 = font(sorted(p.name for p in FONTS.glob("Bodoni*.ttf"))[0], 18)
    d.text((box[2] - 78, box[1] + 14), plate_no, font=f2, fill=(96, 82, 66))
    fox = noise(im.size[0], im.size[1], 70, seed)                               # foxing on the paper
    a = np.asarray(im, dtype="float32")
    m = np.zeros(a.shape[:2], dtype="float32"); m[box[1]:box[3], box[0]:box[2]] = 1.0
    a = a * (1.0 - 0.10 * m[..., None] * np.clip(fox[..., None] - 0.45, 0, 1) * 2.0)
    return grain(Image.fromarray(np.clip(a, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.6)), seed + 1, 0.05)


def print_lemon() -> Image.Image:
    im, d, box = _framed(41)
    r = random.Random(41)
    stem = [(box[0] + 70, box[3] - 150), (box[0] + 170, box[3] - 330), (box[0] + 250, box[1] + 330), (box[0] + 330, box[1] + 170), (box[2] - 90, box[1] + 90)]
    d.line(stem, fill=(86, 66, 40), width=9, joint="curve")
    dark, light, rib = (52, 92, 56), (84, 128, 70), (36, 62, 40)
    for k, (x, y) in enumerate(stem[1:], 1):
        for s in (-1, 1):
            for j in range(2):
                ang = -math.pi / 2 + s * (0.7 + 0.5 * j) + r.uniform(-0.2, 0.2)
                _leaf(d, x + r.uniform(-12, 12), y + r.uniform(-20, 20) + j * 46, ang, r.uniform(120, 160), r.uniform(26, 34), dark if (k + j) % 2 else light, rib)
    for (x, y, rx, ry) in ((box[0] + 150, box[3] - 250, 62, 46), (box[0] + 300, box[1] + 420, 58, 44), (box[0] + 392, box[1] + 250, 50, 38)):
        d.line((x, y - ry - 26, x, y - ry + 4), fill=(86, 66, 40), width=5)
        d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=(206, 166, 48))
        d.ellipse((x - rx + 6, y - ry + 4, x + rx - 12, y + ry - 12), fill=LEMON)
        d.ellipse((x - rx * 0.45, y - ry * 0.55, x - rx * 0.05, y - ry * 0.15), fill=(244, 226, 140))
        d.polygon([(x - 10, y + ry - 6), (x, y + ry + 12), (x + 10, y + ry - 6)], fill=(206, 166, 48))
    for (x, y) in ((box[2] - 100, box[1] + 110), (box[2] - 150, box[1] + 150)):       # two blossoms
        for k in range(5):
            a = k * 2 * math.pi / 5 + 0.3
            d.ellipse((x + 17 * math.cos(a) - 13, y + 17 * math.sin(a) - 13, x + 17 * math.cos(a) + 13, y + 17 * math.sin(a) + 13), fill=(246, 240, 226), outline=(190, 180, 158))
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=LEMON)
    return _finish_print(im, d, box, "Citrus limon", "Tav. IV", 42)


def print_lavender() -> Image.Image:
    im, d, box = _framed(51)
    r = random.Random(51)
    base = ((box[0] + box[2]) / 2.0, box[3] - 120)
    for k in range(9):
        lean = (k - 4) * 0.085 + r.uniform(-0.03, 0.03)
        length = r.uniform(360, 450)
        pts = [(base[0] + (k - 4) * 6 + math.sin(lean) * length * t + 26 * lean * math.sin(math.pi * t), base[1] - math.cos(lean) * length * t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        d.line(pts, fill=(96, 124, 92), width=4, joint="curve")
        tx, ty = pts[-1]
        for j in range(11):                                # the flower spike: whorls getting smaller to the tip
            t = j / 10.0
            y = ty + 150 * (1 - t) - 150
            x = tx - math.sin(lean) * 150 * (1 - t) * 0.2
            wdt = 15 * (1 - 0.6 * t)
            col = (92, 84, 160) if j % 2 else (124, 110, 188)
            d.ellipse((x - wdt, y - 8, x + wdt, y + 8), fill=col)
        for s in (-1, 1):                                  # narrow grey-green leaves low on the stem
            x, y = pts[1]
            _leaf(d, x, y, -math.pi / 2 + s * 0.5 + lean, r.uniform(90, 130), 8, (120, 146, 118), (84, 108, 84))
    return _finish_print(im, d, box, "Lavandula angustifolia", "Tav. IX", 52)


def painting_sea() -> Image.Image:
    W, H = 1024, 768
    yy = np.linspace(0, 1, H, dtype="float32")[:, None]
    xx = np.linspace(0, 1, W, dtype="float32")[None, :]
    hz = 0.46
    sky_top, sky_low = np.array(rgb("#7FA6C4"), dtype="float32"), np.array(rgb("#E9D9B4"), dtype="float32")
    sea_far, sea_near = np.array(rgb("#2B6C99"), dtype="float32"), np.array(rgb("#16395F"), dtype="float32")
    t_sky = np.clip(yy / hz, 0, 1)[..., None] ** 1.4
    t_sea = np.clip((yy - hz) / (1 - hz), 0, 1)[..., None]
    a = np.where((yy < hz)[..., None], sky_top * (1 - t_sky) + sky_low * t_sky, sea_far * (1 - t_sea) + sea_near * t_sea) + np.zeros((H, W, 3), dtype="float32")
    sun = np.exp(-(((xx - 0.72) / 0.10) ** 2)) * np.clip((yy - hz) / (1 - hz), 0, 1) ** 0.5 * (yy > hz)      # the sun's road on the water
    a = a + sun[..., None] * np.array((70, 62, 30), dtype="float32") * (0.5 + 0.5 * noise(W, H, 6, 61)[..., None])
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    hy = int(hz * H)
    d.polygon([(0, hy - 34), (120, hy - 58), (250, hy - 30), (330, hy - 8), (330, hy), (0, hy)], fill=(120, 132, 150))       # a far headland
    rock, lit, shade = (112, 98, 80), (196, 176, 138), (64, 60, 62)

    def stack(x0, w, h, lean):
        base = hy + 40
        pts = [(x0, base), (x0 + w * 0.12 + lean, base - h * 0.55), (x0 + w * 0.30 + lean, base - h * 0.92), (x0 + w * 0.48 + lean, base - h),
               (x0 + w * 0.66 + lean, base - h * 0.84), (x0 + w * 0.84, base - h * 0.5), (x0 + w, base)]
        d.polygon(pts, fill=rock)
        d.polygon([pts[2], pts[3], pts[4], pts[5], (x0 + w * 0.62, base), (x0 + w * 0.5, base - h * 0.5)], fill=lit)
        d.polygon([pts[0], pts[1], (x0 + w * 0.26, base - h * 0.3), (x0 + w * 0.3, base)], fill=shade)
        d.ellipse((x0 - 10, base - 7, x0 + w + 10, base + 9), fill=(214, 226, 226))                          # surf at its foot
    stack(420, 150, 250, 8); stack(560, 120, 190, -4); stack(300, 90, 120, 4)
    # brush: short strokes of the colour underneath, a little off, laid over the whole canvas
    src = im.copy()
    r = random.Random(62)
    for _ in range(5200):
        x, y = r.randrange(W), r.randrange(H)
        c = src.getpixel((x, y))
        k = r.uniform(0.9, 1.12)
        c = tuple(max(0, min(255, int(v * k + r.uniform(-6, 6)))) for v in c)
        on_rock = sum(c) < 520 and hy - 260 < y < hy + 44 and 290 < x < 700
        L = r.randint(3, 7) if on_rock else r.randint(7, 15)
        ang = r.uniform(1.0, 2.1) if on_rock else r.uniform(-0.18, 0.18)           # rock is laid in with upright dabs
        dx, dy = L * math.cos(ang), L * math.sin(ang)
        d.line((x - dx, y - dy, x + dx, y + dy), fill=c, width=r.randint(4, 7))
    im = im.filter(ImageFilter.GaussianBlur(1.3))
    a = np.asarray(im, dtype="float32") * (0.86 + 0.0 * yy[..., None])                                       # an old varnish, a shade down
    a = a * np.array((1.0, 0.97, 0.88), dtype="float32")
    return grain(Image.fromarray(np.clip(a, 0, 255).astype("uint8")), 63, 0.08, cell=3)


def stars() -> Image.Image:
    W, H = 4096, 1024                                     # the upper half of the sky: longitude across, the zenith at the top, the horizon at the foot
    a = np.zeros((H, W, 3), dtype="float32")
    r = np.random.default_rng(1962)
    n = 3000
    lat = np.arcsin(r.random(n) * 0.93 + 0.07)            # even over the dome, none in the lowest four degrees
    lon = r.random(n) * 2 * math.pi
    mag = r.random(n) ** 7.0                              # nearly all faint, a handful bright
    tint = r.random(n)
    band = np.exp(-((np.sin(lon + 0.6) * 0.9 - (lat - 0.7)) / 0.33) ** 2)       # more of the faint ones along one great band
    keep = r.random(n) < (0.45 + 0.55 * band)
    for la, lo, m, t in zip(lat[keep], lon[keep], mag[keep], tint[keep]):
        y = (1.0 - la / (math.pi / 2)) * H
        x = lo / (2 * math.pi) * W
        rad = 0.8 + 1.5 * m
        stretch = min(1.0 / max(math.cos(la), 0.08), 10.0)      # a round star on the dome is a wide one on the map
        haze = min(1.0, max(0.0, (math.degrees(la) - 4.0) / 14.0))                # the air near the horizon takes them away
        b = 255.0 * (0.18 + 0.82 * m) * haze
        col = np.array((1.0, 0.93, 0.80) if t < 0.15 else (0.82, 0.90, 1.0) if t > 0.75 else (1.0, 1.0, 1.0), dtype="float32") * b
        rx, ry = int(math.ceil(rad * stretch * 2.2)), int(math.ceil(rad * 2.2))
        ys = np.arange(int(y) - ry, int(y) + ry + 1)
        xs = np.arange(int(x) - rx, int(x) + rx + 1)
        ys = ys[(ys >= 0) & (ys < H)]
        g = np.exp(-(((xs[None, :] - x) / (rad * stretch)) ** 2 + ((ys[:, None] - y) / rad) ** 2))
        a[np.ix_(ys, xs % W)] = np.maximum(a[np.ix_(ys, xs % W)], g[..., None] * col)
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def damp() -> Image.Image:
    S = 512
    n = 0.55 * noise(S, S, 150, 71) + 0.30 * noise(S, S, 60, 72) + 0.15 * noise(S, S, 18, 73)
    yy, xx = np.mgrid[0:S, 0:S].astype("float32")
    rr = np.sqrt((xx - S / 2) ** 2 + (yy - S / 2) ** 2) / (S / 2)
    alpha = np.clip((n - 0.30 - 0.42 * rr ** 2.2) * 3.2, 0, 1) * np.clip(1.25 - rr * 1.25, 0, 1) ** 0.6
    alpha = alpha * (0.75 + 0.25 * noise(S, S, 8, 74))
    col = np.zeros((S, S, 4), dtype="float32")
    col[..., 0], col[..., 1], col[..., 2] = 62, 54, 44
    col[..., 3] = alpha * 255
    return Image.fromarray(col.astype("uint8"), "RGBA").filter(ImageFilter.GaussianBlur(2))


MAKERS = {"Rug_Parlor": rug, "Majolica_Tile": majolica_tile, "Plate_A": lambda: plate("A"), "Plate_B": lambda: plate("B"),
          "Print_Lemon": print_lemon, "Print_Lavender": print_lavender, "Painting_Sea": painting_sea, "Stars": stars, "Damp": damp}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        p = OUT / ("T_Beauty_%s.png" % name)
        MAKERS[name]().save(p, optimize=True)
        print("%s  %d KB" % (p.name, p.stat().st_size // 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
