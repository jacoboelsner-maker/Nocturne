"""The night sky over the sea, drawn from nothing (numpy only; writes its own PNG, so Pillow is not needed):

    python -m tools.art.make_night_sky        writes art/textures/T_Beauty_Stars.png

It replaces the first star map (tools/art/make_beauty_textures.py, `stars`): the same layout (the upper half of the
sky, longitude across, the zenith at the top, the horizon at the foot), with three times the stars, the Milky Way as
a soft band of light with dark lanes in it, and a faint glow along the horizon. Fixed seed; nothing to credit.
"""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "art" / "textures" / "T_Beauty_Stars.png"
W, H = 4096, 1024


def png(path: Path, a: np.ndarray) -> None:
    h, w, _ = a.shape
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def soft_noise(r, cells_x: int, cells_y: int) -> np.ndarray:
    """Smooth noise over the map that joins itself left to right (the map is a full turn of the compass)."""
    g = r.random((cells_y + 1, cells_x))
    g = np.concatenate([g, g[:, :1]], axis=1)
    ys, xs = np.linspace(0, cells_y, H, endpoint=False), np.linspace(0, cells_x, W, endpoint=False)
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a, b = g[y0][:, x0], g[y0][:, x0 + 1]
    c, d = g[y0 + 1][:, x0], g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def sky() -> np.ndarray:
    r = np.random.default_rng(1962)
    a = np.zeros((H, W, 3), dtype="float32")
    lat_px = (1.0 - (np.arange(H) + 0.5) / H) * (math.pi / 2)             # the height of each row above the horizon
    lon_px = (np.arange(W) + 0.5) / W * 2 * math.pi
    LA, LO = np.meshgrid(lat_px, lon_px, indexing="ij")
    # The Milky Way: a great band that climbs out of the sea in the north-east and crosses near the zenith.
    off = np.sin(LO + 0.6) * 0.9 - (LA - 0.7)
    band = np.exp(-(off / 0.20) ** 2)
    cloud = 0.55 * soft_noise(r, 48, 12) + 0.30 * soft_noise(r, 120, 30) + 0.15 * soft_noise(r, 300, 76)
    lanes = np.clip((soft_noise(r, 70, 18) - 0.42) * 3.0, 0, 1)             # dark lanes of dust through its middle
    glow = band * (0.35 + 0.9 * cloud) * (1.0 - 0.6 * lanes * np.exp(-(off / 0.09) ** 2))
    haze = np.clip((np.degrees(LA) - 3.0) / 16.0, 0, 1)                      # the air near the horizon takes light away
    a += (glow * haze)[..., None] * np.array((62.0, 70.0, 96.0), dtype="float32")
    # A breath of light where the sky meets the sea, a little warmer towards the mainland in the east.
    low = np.exp(-(np.degrees(LA) / 5.0) ** 2)
    east = 0.5 + 0.5 * np.cos(LO - 0.3)
    a += low[..., None] * (np.array((10.0, 14.0, 26.0), dtype="float32") + east[..., None] * np.array((6.0, 4.0, 1.0), dtype="float32"))
    # The stars: nearly all faint, more of them along the band, a handful bright.
    n = 9000
    lat = np.arcsin(r.random(n) * 0.95 + 0.05)
    lon = r.random(n) * 2 * math.pi
    mag = r.random(n) ** 6.0
    tint = r.random(n)
    near = np.exp(-((np.sin(lon + 0.6) * 0.9 - (lat - 0.7)) / 0.30) ** 2)
    keep = r.random(n) < (0.35 + 0.65 * near)
    for la, lo, m, t in zip(lat[keep], lon[keep], mag[keep], tint[keep]):
        y = (1.0 - la / (math.pi / 2)) * H
        x = lo / (2 * math.pi) * W
        rad = 0.7 + 1.6 * m
        stretch = min(1.0 / max(math.cos(la), 0.08), 10.0)                  # a round star on the dome is a wide one on the map
        hz = min(1.0, max(0.0, (math.degrees(la) - 3.0) / 12.0))
        b = 255.0 * (0.16 + 0.84 * m) * hz
        col = np.array((1.0, 0.90, 0.74) if t < 0.15 else (0.80, 0.89, 1.0) if t > 0.72 else (1.0, 1.0, 1.0), dtype="float32") * b
        rx, ry = int(math.ceil(rad * stretch * 2.2)), int(math.ceil(rad * 2.2))
        ys = np.arange(int(y) - ry, int(y) + ry + 1)
        xs = np.arange(int(x) - rx, int(x) + rx + 1)
        ys = ys[(ys >= 0) & (ys < H)]
        if not len(ys):
            continue
        g = np.exp(-(((xs[None, :] - x) / (rad * stretch)) ** 2 + ((ys[:, None] - y) / rad) ** 2))
        a[np.ix_(ys, xs % W)] = np.maximum(a[np.ix_(ys, xs % W)], a[np.ix_(ys, xs % W)] * 0 + g[..., None] * col + a[np.ix_(ys, xs % W)] * 0.5)
    return np.clip(a, 0, 255).astype("uint8")


def main() -> int:
    png(OUT, sky())
    print("wrote", OUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
