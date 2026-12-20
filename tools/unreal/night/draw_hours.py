"""Draws the night at a glance from data/night/atmosphere.json: docs/rooms/night_hours.png.

Plain Python with Pillow, run anywhere (not an Unreal script):  python -m tools.unreal.night.draw_hours
It is a chart of the data, NOT a picture of the game: flat swatches of the colours the game is sent, the
moon's place in the sky, how tall each candle stands and which are out, and the sound levels. How the
villa looks under these values is only known from a screenshot on the PC."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.suspect_brain import atmosphere as air, clock      # noqa: E402

TIMES = ("23:10", "00:00", "01:00", "02:00", "03:00", "04:00", "05:00", "05:15", "05:30", "05:45", "06:00", "06:10")
INK, PAPER, DIM = (233, 220, 195), (14, 26, 58), (120, 130, 160)      # limestone on night sky (STYLE.md, Look A)
CW, LEFT, TOP = 108, 150, 56


def srgb(c):
    return tuple(int(round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))) for x in c)


def font(size):
    for name in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def draw(path):
    rows = [("moon in the sky", 96), ("moon colour", 26), ("sea", 26), ("sky light tint", 26),
            ("small-hours grade", 22), ("grey grade", 22), ("fog density x100", 22), ("candles", 96), ("candle light", 40), ("wind", 22), ("sea sound", 22),
            ("crickets", 22), ("birds", 22), ("moths", 22), ("fishing lamps", 22)]
    W, H = LEFT + CW * len(TIMES) + 20, TOP + sum(h + 8 for _, h in rows) + 34
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    f, small = font(13), font(11)
    d.text((16, 14), "Nocturne: the night at a glance (a chart of the data, not a render)", fill=INK, font=font(16))
    for i, t in enumerate(TIMES):
        d.text((LEFT + i * CW + 30, TOP - 20), t, fill=INK, font=f)
    y = TOP
    specs = air.load()["candles"]["list"]
    full = air.glows(0)
    for name, h in rows:
        d.text((16, y + h / 2 - 7), name, fill=INK, font=f)
        for i, t in enumerate(TIMES):
            m = clock.minutes_at(t)
            x0, x1 = LEFT + i * CW + 4, LEFT + (i + 1) * CW - 4

            def bar(v, top=1.0, colour=INK):
                d.rectangle([x0, y, x1, y + h], outline=DIM)
                d.rectangle([x0, y, x0 + (x1 - x0) * min(v / top, 1.0), y + h], fill=colour)
                if v / top > 0.6:
                    d.text((x0 + 4, y + h / 2 - 6), "%.2f" % v, fill=PAPER, font=small)
                else:
                    d.text((x1 - 30, y + h / 2 - 6), "%.2f" % v, fill=INK, font=small)
            if name == "moon in the sky":
                d.rectangle([x0, y, x1, y + h], fill=(8, 14, 34))
                d.line([x0, y + h - 1, x1, y + h - 1], fill=DIM)
                bearing = (air.at("moon_yaw", m) + 270.0) % 360.0        # compass: 180 is south
                height = -air.at("moon_pitch", m)
                px = x0 + (x1 - x0) * (bearing - 120.0) / 120.0
                py = y + h - (h - 10) * height / 60.0
                lux = air.at("moon_lux", m) / 1.3
                col = tuple(int(c * (0.35 + 0.65 * lux)) for c in srgb(air.at("moon_colour", m)))
                d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=col)
                d.text((x0 + 3, y + 2), "%d° up" % round(height), fill=DIM, font=small)
                d.text((x0 + 3, y + h - 15), "SE" if bearing < 170 else "S" if bearing < 190 else "SW", fill=DIM, font=small)
            elif name in ("moon colour", "sea", "sky light tint"):
                curve = {"moon colour": "moon_colour", "sea": "sea_tint", "sky light tint": "sky_tint"}[name]
                d.rectangle([x0, y, x1, y + h], fill=srgb(air.at(curve, m)), outline=DIM)
            elif name == "candles":
                d.rectangle([x0, y, x1, y + h], fill=(26, 20, 32))
                cs = air.candles(m)
                step = (x1 - x0 - 8) / len(cs)
                for k, (c, spec) in enumerate(zip(cs, specs)):
                    left = spec["length_cm"] * (1.0 - c["burned"])
                    bx, by = x0 + 6 + k * step, y + h - 4
                    d.rectangle([bx, by - left * 6.0, bx + step - 4, by], fill=(233, 226, 208))
                    if c["lit"]:
                        d.ellipse([bx - 1, by - left * 6.0 - 9, bx + step - 3, by - left * 6.0 - 1], fill=(255, 200, 114))
            elif name == "candle light":
                g = air.glows(m)
                bar(sum(g.values()) / sum(full.values()), colour=(242, 163, 58))
            elif name == "fishing lamps":
                on = air.at("fishing_lamps", m) >= 0.5
                d.rectangle([x0, y, x1, y + h], outline=DIM, fill=(255, 241, 208) if on else PAPER)
                d.text((x0 + 4, y + h / 2 - 6), "out" if on else "gone home", fill=PAPER if on else DIM, font=small)
            else:
                crickets, birds, _ = clock.air(m)
                v = {"small-hours grade": lambda: air.at("grade_deep", m), "grey grade": lambda: air.at("grade_grey", m),
                     "fog density x100": lambda: air.at("fog_density", m) * 100, "wind": lambda: air.at("wind", m), "sea sound": lambda: air.at("sea_sound", m), "crickets": lambda: crickets,
                     "birds": lambda: birds, "moths": lambda: air.at("moths", m)}[name]()
                bar(v, top=1.2 if name == "sea sound" else 1.5 if name == "fog density x100" else 1.0)
        y += h + 8
    d.text((16, y + 4), "Candles, left to right: card table, mantel north (3), mantel south (3), dinner table (2). Sky light strength, crickets and birds are the clock's (docs/CLOCK.md).",
           fill=DIM, font=small)
    im.save(path)
    return path


if __name__ == "__main__":
    print(draw(str(ROOT / "docs" / "rooms" / "night_hours.png")))
