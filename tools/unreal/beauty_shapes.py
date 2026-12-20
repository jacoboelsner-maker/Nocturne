# Shapes for the art-direction pass (tools/unreal/beauty_pass.py, docs/BEAUTY.md). Pure numbers, no Unreal in it,
# like prop_shapes.py: the editor script writes these as OBJ files and imports them, and the tests and a simple
# renderer outside Unreal read the same numbers. Prepend it after villa_kit.py.
#
# Every shape is (V, UV, F): points in Unreal centimetres (+X east, +Y south, +Z up), one UV per point, and
# triangles as point indices. Thin things (cloth, petals, pictures) carry each triangle twice, once each way
# round, so they show from both sides with the ordinary one-sided materials.
import math
import random as _random


def _both(F):
    return F + [(c, b, a) for a, b, c in F]


def _grid(nx, ny, fn, both=False):
    V = [fn(i / (nx - 1.0), j / (ny - 1.0)) for j in range(ny) for i in range(nx)]
    UV = [(i / (nx - 1.0), j / (ny - 1.0)) for j in range(ny) for i in range(nx)]
    F = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            F.append((a, a + 1, a + nx + 1)); F.append((a, a + nx + 1, a + nx))
    return V, UV, _both(F) if both else F


def _lathe(profile, seg=24, axis='z'):
    # profile: (radius, height) pairs from one end to the other, turned round the axis. Winding faces outward
    # when the profile runs bottom to top with the surface on its right (the way a potter sees it).
    V, UV, F = [], [], []
    n = len(profile)
    for s in range(seg + 1):
        a = 2 * math.pi * s / seg
        for k, (r, h) in enumerate(profile):
            if axis == 'z':
                V.append((r * math.cos(a), r * math.sin(a), h))
            else:                                   # round x: the thing faces +X
                V.append((h, r * math.cos(a), r * math.sin(a)))
            UV.append((s / float(seg), k / (n - 1.0)))
    for s in range(seg):
        for k in range(n - 1):
            a = s * n + k
            b = a + n
            F.append((a, b, b + 1)); F.append((a, b + 1, a + 1))
    return V, UV, F


# ---------- a curtain, drawn back and held at the waist ----------
CURTAIN_W, CURTAIN_H, CURTAIN_WAIST = 44.0, 300.0, 115.0


def curtain():
    # Hangs in the x-z plane from z = CURTAIN_H down to the floor, centred on x = 0, its folds going in and
    # out along y. A tie-back gathers it at CURTAIN_WAIST. Origin: the middle of its foot.
    def pt(u, v):
        z = v * CURTAIN_H
        waist = math.exp(-((z - CURTAIN_WAIST) / 46.0) ** 2)
        head = math.exp(-((CURTAIN_H - z) / 30.0) ** 2)                # gathered on the rod as well
        g = 1.0 - 0.52 * waist - 0.18 * head
        flare = 1.0 + 0.10 * max(0.0, 1.0 - z / 60.0)                  # the hem spreads a little on the floor
        x = (u - 0.5) * CURTAIN_W * g * flare
        fold = math.sin(u * 5.5 * 2 * math.pi + 0.6 * math.sin(v * 5.0))
        y = (2.6 + 2.2 * waist) * fold * (0.55 + 0.45 * g)
        return (x, y, z)
    return _grid(34, 26, pt, both=True)


# ---------- a terracotta oil jar (orcio), as on every terrace of that coast ----------
JAR_H, JAR_SOIL = 70.0, 60.0
JAR_PROFILE = [(0.0, 0.0), (12.5, 0.0), (14.0, 1.5), (19.5, 10.0), (25.0, 22.0), (27.5, 34.0), (26.5, 44.0), (22.0, 54.0), (16.5, 60.5),
               (14.0, 63.5), (14.5, 66.0), (17.5, 68.5), (18.0, 70.0), (16.0, 70.0), (13.5, 68.0), (12.5, 64.0), (12.5, JAR_SOIL), (0.0, JAR_SOIL)]


def jar():
    return _lathe(JAR_PROFILE, 28, 'z')


# ---------- a wall plate, 32 cm across, facing +X ----------
PLATE_R = 16.0
PLATE_PROFILE = [(0.0, 0.0), (9.0, 0.0), (PLATE_R, 2.2), (PLATE_R, 3.0), (11.0, 1.4), (8.5, 1.0), (0.0, 1.0)]


def plate():
    V, UV, F = _lathe(PLATE_PROFILE, 32, 'x')
    # the painted face is seen from +X, where the viewer's right is -Y: u runs with -y, v with z
    UV = [(0.5 - y / (2 * PLATE_R), 0.5 + z / (2 * PLATE_R)) for (x, y, z) in V]
    return V, UV, F


# ---------- a flat picture, 1 cm by 1 cm, facing +X: scale y and z to size it ----------
def card():
    V = [(0.0, 0.5, -0.5), (0.0, -0.5, -0.5), (0.0, -0.5, 0.5), (0.0, 0.5, 0.5)]
    UV = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    return V, UV, _both([(0, 1, 2), (0, 2, 3)])


# ---------- a brass fan screen for the summer hearth: a pleated half circle on a foot, facing -X ----------
FAN_R, FAN_HUB = 46.0, 7.0


def fire_fan():
    # Stands in the y-z plane with its hub on the floor at the origin; the pleats go in and out along x.
    def pt(u, v):
        ang = math.pi * u                                   # 0 at +y, half a turn round to -y
        rad = FAN_HUB + (FAN_R - FAN_HUB) * v
        scallop = 1.0 + 0.035 * v * math.cos(u * 26 * math.pi)          # a scalloped edge
        x = 1.5 * v * math.sin(u * 26 * math.pi)
        return (x, rad * scallop * math.cos(ang), rad * scallop * math.sin(ang) + 9.0)
    V, UV, F = _grid(105, 6, pt, both=True)
    hub = _lathe([(0.0, -2.2), (FAN_HUB + 1.0, -2.2), (FAN_HUB + 1.0, -1.2), (3.0, 2.2), (0.0, 2.2)], 16, 'x')       # a boss over the hub
    foot = _lathe([(0.0, 0.0), (11.0, 0.0), (11.0, 1.0), (4.0, 2.2), (2.2, 4.0), (0.0, 4.0)], 16, 'z')
    for (V2, UV2, F2), lift in ((hub, 9.0), (foot, 0.0)):
        base = len(V)
        V += [(x, y, z + lift) for x, y, z in V2]; UV += UV2
        F += _both([(a + base, b + base, c + base) for a, b, c in F2])
    return V, UV, F


# ---------- the sky's upper half, seen from inside: radius 100, scaled up by the script ----------
def star_dome(flip_v=False):
    nlon, nlat = 32, 12
    V, UV, F = [], [], []
    for j in range(nlat + 1):
        lat = (math.pi / 2) * j / nlat
        for i in range(nlon + 1):
            lon = 2 * math.pi * i / nlon
            V.append((100 * math.cos(lat) * math.cos(lon), 100 * math.cos(lat) * math.sin(lon), 100 * math.sin(lat)))
            v = j / float(nlat)                              # the horizon at the picture's foot, the zenith at its top
            UV.append((i / float(nlon), 1.0 - v if flip_v else v))
    for j in range(nlat):
        for i in range(nlon):
            a = j * (nlon + 1) + i
            b = a + nlon + 1
            F.append((a, b + 1, b)); F.append((a, a + 1, b + 1))
    return V, UV, _both(F)


# ---------- a spray of bougainvillea: papery bracts in threes, hanging against a wall ----------
SPRAY_W, SPRAY_H, SPRAY_D = 64.0, 54.0, 16.0


def bougainvillea(seed=1962, clusters=120):
    # The wall is the plane y = 0 and the spray stands out toward +y (turn the actor for other walls).
    # Origin: the middle of the top edge, where it hangs from. Each bract is a kite folded along its rib.
    r = _random.Random(seed)
    V, UV, F = [], [], []
    for _ in range(clusters):
        t = r.random() ** 1.6                                # denser at the top
        z = -t * SPRAY_H
        spread = 0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.15 + t * 0.85))
        cx = r.uniform(-0.5, 0.5) * SPRAY_W * spread
        cy = r.uniform(2.0, SPRAY_D) * (0.5 + 0.5 * (1 - t))
        turn = r.uniform(0, 2 * math.pi)
        for k in range(3):
            a = turn + k * 2.094 + r.uniform(-0.25, 0.25)
            L, W = r.uniform(4.6, 6.6), r.uniform(1.9, 2.8)
            droop = r.uniform(0.2, 0.9)
            ux, uy, uz = math.cos(a) * math.cos(droop), math.sin(a) * math.cos(droop), -math.sin(droop)     # along the rib
            sx, sy = -math.sin(a), math.cos(a)                                                           # across it
            base = len(V)
            V.append((cx, cy, z))
            V.append((cx + ux * L * 0.5 + sx * W, cy + uy * L * 0.5 + sy * W, z + uz * L * 0.5 + 0.9))
            V.append((cx + ux * L, cy + uy * L, z + uz * L))
            V.append((cx + ux * L * 0.5 - sx * W, cy + uy * L * 0.5 - sy * W, z + uz * L * 0.5 + 0.9))
            V.append((cx + ux * L * 0.5, cy + uy * L * 0.5, z + uz * L * 0.5))                            # the rib, a little lower: the fold
            UV.extend([(0.5, 0.0), (1.0, 0.5), (0.5, 1.0), (0.0, 0.5), (0.5, 0.5)])
            F.extend([(base, base + 1, base + 4), (base + 1, base + 2, base + 4), (base + 2, base + 3, base + 4), (base + 3, base, base + 4)])
    return V, UV, _both(F)


BEAUTY_SHAPES = {'SM_Beauty_Curtain': curtain, 'SM_Beauty_Jar': jar, 'SM_Beauty_Plate': plate, 'SM_Beauty_Card': card,
                 'SM_Beauty_FireFan': fire_fan, 'SM_Beauty_StarDome': star_dome,
                 'SM_Beauty_Bougainvillea_A': lambda: bougainvillea(1962), 'SM_Beauty_Bougainvillea_B': lambda: bougainvillea(1949, 96)}


def beauty_bounds(name):
    # (lowest corner, highest corner) of a shape, or None for a name that is not one of these
    fn = BEAUTY_SHAPES.get(name)
    if fn is None:
        return None
    V = fn()[0]
    return tuple(min(p[k] for p in V) for k in range(3)), tuple(max(p[k] for p in V) for k in range(3))
