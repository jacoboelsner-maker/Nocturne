# Shapes of the parlor props that are modelled by script instead of bought or built from boxes:
# the mantel candelabra, the coffee table and the radio's cabinet (tasks M4-10 and M3-06).
# Plain Python and plain numbers, centimetres. No Unreal calls here, so the dry run and the preview
# renderer read the same shapes that create_prop_meshes.py turns into meshes in the editor.
# Prepend this file to create_prop_meshes.py.
import math

PROPS = '/Game/Nocturne/Props'


def _ellipse(cx, cz, rx, rz, a0, a1, n=28):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _rounded(x0, y0, x1, y1, r, corners=(True, True, True, True), n=6):
    """A rectangle in plan, counter-clockwise, with the chosen corners rounded (order: x0y0, x1y0, x1y1, x0y1)."""
    pts = []
    for on, (cx, cy, a0) in zip(corners, ((x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90))):
        if on:
            pts += [(cx + r * math.cos(math.radians(a0 + 90.0 * i / n)), cy + r * math.sin(math.radians(a0 + 90.0 * i / n))) for i in range(n + 1)]
        else:
            pts.append((cx + r * math.cos(math.radians(a0 + 45)) * math.sqrt(2), cy + r * math.sin(math.radians(a0 + 45)) * math.sqrt(2)))
    return pts


# Turned on a lathe: (radius, height) from the foot up. The axis is local z, the foot at z 0.
REVOLVED = {
    # Brass candelabra stem, 22 tall: stepped foot, baluster, a knop at 12 where the arms cross, a slim neck
    'SM_Parlor_Candelabra_Stem': [(4.6, 0), (4.6, 0.5), (4.0, 1.1), (3.1, 1.5), (1.6, 2.4), (1.0, 3.6), (0.8, 5.0), (1.2, 6.4), (1.75, 7.8),
                                  (1.5, 9.0), (0.85, 10.2), (0.8, 11.0), (1.5, 11.5), (1.6, 12.4), (1.5, 13.3), (0.8, 13.8), (0.65, 17.5),
                                  (0.6, 20.4), (0.95, 21.2), (0.7, 22.0)],
    # Candle cup with its drip pan, 3.4 tall; the candle stands in it from 3.0
    'SM_Parlor_Candle_Cup': [(0.55, 0), (0.7, 0.5), (1.9, 1.0), (2.05, 1.25), (1.2, 1.5), (1.25, 3.2), (1.1, 3.4)],
    # A wax taper, 12 tall, the top burned to a shoulder
    'SM_Parlor_Candle_Taper': [(1.0, 0), (1.0, 0.3), (0.95, 6.0), (0.86, 11.2), (0.7, 11.7), (0.3, 12.0)],
    # A tapered furniture leg, 10 tall; stretched in z to the height wanted
    'SM_Parlor_Leg_Taper': [(1.25, 0), (1.3, 0.1), (2.4, 10.0)],
    # A small knob, 2.2 deep: skirt and grip (the cabinet's door pulls)
    'SM_Parlor_Knob': [(1.7, 0), (1.7, 0.35), (1.3, 0.5), (1.25, 1.8), (1.05, 2.2)],
}

# Cut from a board: an outline in plan (x, y), counter-clockwise, raised by a thickness along local z from z 0.
SLABS = {
    'SM_Parlor_CoffeeTop': (_rounded(-40, -60, 40, 60, 10), 2.4),
    'SM_Parlor_CoffeeApron': (_rounded(-36, -56, 36, 56, 7), 4.4),
    # The radio's cabinet stands against the west wall: local x 0 is the wall side, the front corners are rounded
    'SM_Parlor_Cabinet_Body': (_rounded(0, -58, 44, 58, 6, (False, True, True, False)), 70.5),
    'SM_Parlor_Cabinet_Lid': (_rounded(0, -60, 45.5, 60, 7, (False, True, True, False)), 3.5),
}

# Cut from a plate: an outline in elevation (x, z), counter-clockwise seen from the north, pushed south (local +y) by a depth.
EXTRUDED = {
    # The candelabra's two arms as one half hoop: it leaves the knop level and meets each side cup upright
    'SM_Parlor_Candelabra_Arms': (_ellipse(0, 22, 10.7, 9.7, 180, 360) + _ellipse(0, 22, 9.3, 8.3, 360, 180), 1.4),
}


def bounds(name):
    """(min, max) corners of a shape in its own space, or None for a name this file does not make."""
    if name in REVOLVED:
        r = max(p[0] for p in REVOLVED[name])
        return (-r, -r, min(p[1] for p in REVOLVED[name])), (r, r, max(p[1] for p in REVOLVED[name]))
    if name in SLABS:
        o, t = SLABS[name]
        return (min(p[0] for p in o), min(p[1] for p in o), 0.0), (max(p[0] for p in o), max(p[1] for p in o), t)
    if name in EXTRUDED:
        o, d = EXTRUDED[name]
        return (min(p[0] for p in o), 0.0, min(p[1] for p in o)), (max(p[0] for p in o), d, max(p[1] for p in o))
    return None
