"""Draws the printed faces of the three pieces of readable dressing (DECISIONS.md D40):

    python -m tools.art.make_dressing_textures            writes art/textures/T_D01_Menu.png, T_D02_Advert.png, T_D03_Proof.png

Same 2048 x 2048 layout as tools/make_paper_texture.ps1, which the examine asset's paper mesh expects:
the back of the sheet in the lower left, the front in the lower right, plain paper above. The words are
read from data/story/evidence.json (the Italian page of each item), so the picture cannot say something
the examine view does not. Typefaces are the game's own (art/fonts, D32): Bodoni Moda for print,
Homemade Apple for Arturo's hand.

Needs Pillow (pip install pillow). It is a tool for whoever changes the text, not part of the game or of
the tests' requirements: the PNGs are committed, and a test only checks that they are there.

The advertisement (D02) should show Lucia's face. Until her MetaHuman exists there is no face to print:
the plate above the bottle is an empty oval in the page's faded ink. Replace it with a still of her once
there is one (the PC session), and run this again with --portrait <png>.
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from tools import story

ROOT = Path(__file__).resolve().parents[2]
FONTS, OUT = ROOT / "art" / "fonts", ROOT / "art" / "textures"
SIZE = 2048
FRONT, BACK = (1070, 1990, 700), (70, 950, 760)          # x0, x1, first line's y: as make_paper_texture.ps1
INK, HAND = "#1B1A17", "#1F2F6B"                          # print; Arturo's blue-black ink
NAMES = {"D01": "T_D01_Menu", "D02": "T_D02_Advert", "D03": "T_D03_Proof"}


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def sheet(paper: str, seed: int) -> Image.Image:
    """Plain paper with a faint tooth, so it is not a flat colour."""
    im = Image.new("RGBA", (SIZE, SIZE), paper)
    tooth = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d, rnd = ImageDraw.Draw(tooth), random.Random(seed)
    for _ in range(9000):
        x, y, w, h = rnd.randrange(SIZE), rnd.randrange(SIZE), rnd.randrange(2, 9), rnd.randrange(2, 9)
        d.ellipse((x, y, x + w, y + h), fill=(90, 70, 40, rnd.randrange(4, 14)))
    return Image.alpha_composite(im, tooth)


def centred(d: ImageDraw.ImageDraw, text: str, f, y: float, x0: int, x1: int, fill: str, spacing: int = 0) -> float:
    """One line centred between x0 and x1, wrapped if it is too long. Returns the y under it."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and d.textlength(trial, font=f) > (x1 - x0):
            lines.append(cur)
            cur = w
        else:
            cur = trial
    lines.append(cur)
    for line in lines:
        width = d.textlength(line, font=f)
        d.text(((x0 + x1 - width) / 2, y), line, font=f, fill=fill)
        y += f.size * 1.25 + spacing
    return y


def lines_of(item: dict) -> list[str]:
    return [l for l in item["pages"][0]["text"].split("\n")]


def menu(item: dict) -> Image.Image:
    im = sheet("#EFE6CF", 1)                               # the programme's cream stock
    d = ImageDraw.Draw(im)
    x0, x1, y = FRONT
    text = lines_of(item)
    hand = text[-1]                                        # "Cinque coperti. ..." in his hand, at the foot
    y -= 40
    for i, line in enumerate(text[:-1]):
        if not line:
            y += 26
        elif i == 0:
            y = centred(d, line, font("BodoniModa-Medium.ttf", 46), y, x0, x1, INK)
        elif line.isupper():
            y = centred(d, line, font("BodoniModa-Medium.ttf", 58), y, x0, x1, HAND)
        elif "1962" in line:
            y = centred(d, line, font("BodoniModa-Italic.ttf", 34), y, x0, x1, INK) + 20
        else:
            y = centred(d, line, font("BodoniModa-Italic.ttf", 40), y, x0, x1, INK)
    d.line((x0 + 330, y + 10, x1 - 330, y + 10), fill=INK, width=2)
    centred(d, hand, font("HomemadeApple-Regular.ttf", 30), y + 40, x0 + 40, x1 - 40, HAND)
    bx0, bx1, by = BACK
    centred(d, "CASA VALE", font("BodoniModa-Medium.ttf", 30), by + 560, bx0, bx1, INK)
    return im


def advert(item: dict, portrait: Path | None) -> Image.Image:
    im = sheet("#E4D6B8", 2)                               # a weekly's page, gone soft and yellow
    d = ImageDraw.Draw(im)
    x0, x1, y = FRONT
    mid = (x0 + x1) // 2
    faded, gold, night = "#3A3340", "#B08A3C", "#1D2140"
    text = [l for l in lines_of(item) if l]                # NOTTURNO / di Casa Vale / slogan / Lucia ... / Firenze / 1949
    y = centred(d, text[0], font("BodoniModa-Medium.ttf", 104), y - 60, x0, x1, night)
    y = centred(d, text[1], font("BodoniModa-Italic.ttf", 40), y - 10, x0, x1, faded) + 26
    # the plate: her face in three-quarter profile goes here (see the module note)
    plate = (mid - 190, int(y), mid + 190, int(y) + 470)
    if portrait and portrait.exists():
        face = Image.open(portrait).convert("L").resize((380, 470))
        tint = Image.merge("RGBA", (face.point(lambda v: 60 + v * 150 // 255), face.point(lambda v: 50 + v * 135 // 255),
                                    face.point(lambda v: 70 + v * 110 // 255), Image.new("L", face.size, 255)))
        mask = Image.new("L", face.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 379, 469), fill=255)
        im.paste(tint, plate[:2], mask.filter(ImageFilter.GaussianBlur(6)))
    else:
        d.ellipse(plate, fill="#CDBD9C", outline=faded, width=3)
        d.ellipse((plate[0] + 14, plate[1] + 14, plate[2] - 14, plate[3] - 14), outline="#B8A888", width=2)
    y = plate[3] + 30
    # the bottle: black glass, square shoulders, a gold stopper shaped like the cufflinks
    bw, bh = 150, 190
    d.rounded_rectangle((mid - bw // 2, y + 70, mid + bw // 2, y + 70 + bh), radius=16, fill="#121116")
    d.rectangle((mid - 26, y + 44, mid + 26, y + 74), fill="#121116")
    d.polygon([(mid - 40, y + 44), (mid + 40, y + 44), (mid + 24, y), (mid - 24, y)], fill=gold)
    d.ellipse((mid - 22, y - 26, mid + 22, y + 10), fill=gold)
    d.rectangle((mid - 50, y + 130, mid + 50, y + 200), outline=gold, width=3)
    centred(d, "N", font("BodoniModa-Medium.ttf", 54), y + 132, mid - 50, mid + 50, gold)
    y += 70 + bh + 40
    y = centred(d, text[2], font("BodoniModa-Italic.ttf", 58), y, x0, x1, night) + 14
    y = centred(d, text[3], font("BodoniModa-Medium.ttf", 36), y, x0, x1, faded) + 26
    centred(d, f"{text[4]}  ·  {text[5]}", font("BodoniModa-Medium.ttf", 28), y, x0, x1, faded)
    return im


def proof(item: dict) -> Image.Image:
    im = sheet("#F1EBDC", 3)                               # a printer's white proofing stock
    d = ImageDraw.Draw(im)
    x0, x1, y = FRONT
    text = lines_of(item)
    hand = text[-1]                                        # "Va bene. Si stampi. A. V."
    card = (x0 + 90, y + 40, x1 - 90, y + 760)             # the invitation card, shown by its crop marks
    for cx, cy, sx, sy in ((card[0], card[1], -1, -1), (card[2], card[1], 1, -1), (card[0], card[3], -1, 1), (card[2], card[3], 1, 1)):
        d.line((cx + sx * 14, cy, cx + sx * 70, cy), fill=INK, width=2)
        d.line((cx, cy + sy * 14, cx, cy + sy * 70), fill=INK, width=2)
    y = card[1] + 110
    for line in text[:-1]:
        if not line:
            y += 30
        elif line == "NOCTURNE":
            y = centred(d, line, font("BodoniModa-Medium.ttf", 96), y, card[0], card[2], INK) + 10
        elif line == "CASA VALE":
            y = centred(d, line, font("BodoniModa-Medium.ttf", 48), y, card[0], card[2], INK)
        else:
            y = centred(d, line, font("BodoniModa-Italic.ttf", 40), y, card[0], card[2], INK)
    # passed for press, in his hand, across the lower right corner
    note = Image.new("RGBA", (620, 120), (0, 0, 0, 0))
    ImageDraw.Draw(note).text((10, 20), hand, font=font("HomemadeApple-Regular.ttf", 36), fill=HAND)
    note = note.rotate(11, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(note, (card[2] - 600, card[3] - 190))
    return im


def render(portrait: Path | None = None) -> dict[str, Image.Image]:
    items = {i["id"]: i for i in story.evidence() if i["status"] == "dressing"}
    return {NAMES["D01"]: menu(items["D01"]), NAMES["D02"]: advert(items["D02"], portrait), NAMES["D03"]: proof(items["D03"])}


def main():
    ap = argparse.ArgumentParser(description="Draw the paper faces of the readable dressing (D01 to D03).")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--portrait", default=None, help="a still of Lucia for the advertisement's plate")
    args = ap.parse_args()
    for name, im in render(Path(args.portrait) if args.portrait else None).items():
        path = Path(args.out) / f"{name}.png"
        im.save(path, optimize=True)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
