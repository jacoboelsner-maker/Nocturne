"""Does a lamp burn out the wall beside it? (D52, docs/LIGHTING.md "The shaded lamps")

Jacob's play test of the desktop build: "the room around the lamp looked very overexposed". The cause was
arithmetic, so it is held here by arithmetic. Each parlor light is read from the stand-in level as
dress_parlor.py places it, and the light it lays straight on the walls, the ceiling and the three interview
faces is worked out (inverse square, the angle it lands at, a spot's cone), then put through the room's locked
exposure. A value of 1.0 is a full white before the film curve; plaster above BURN has lost its colour.

What this does not know: bounced light (Lumen adds some everywhere, so the real picture is a little brighter),
shadows, the film curve itself, bloom. It proves the ratio between the wall by a lamp and a face across the
room, which is what was wrong, and nothing about how the room finally looks. Run:
python3 tests/rooms/test_exposure.py   (or through tests/test_scene_dry_runs.py)
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_rooms as rooms  # noqa: E402

BURN = 2.0            # exposed value above which pale plaster reads as a white hole
PLASTER = 0.8         # how much light white plaster gives back
SKIN = 0.45
STEP = 5              # cm between the points tried on each surface
# where each suspect's face is when questioned (docs/CLOSEUPS.md)
FACES = {'Lucia': (330, -60, 115), 'Enzo': (-280, -170, 118), 'Nico': (-420, 330, 165)}
DIMMEST_FACE = 0.06   # Lucia's, before this change, from Lamp_NE alone


def values():
    v = {}
    with open(rooms.T + 'dress_parlor_values.py') as f:
        exec(f.read(), v)
    return v


def exposed(lux, albedo, bias):
    """Lux on a matt surface, as the camera's value before the film curve (manual exposure, no camera body)."""
    return lux * albedo / math.pi * (2.0 ** bias) / 1.2


def lights(w, where):
    out = []
    for a in w.actors:
        if a.kind in ('PointLight', 'SpotLight') and a.folder == 'Lighting' and where(a.loc):
            c = a.light_component
            one = {'label': a.label, 'at': (a.loc.x, a.loc.y, a.loc.z), 'cd': c.intensity}
            if a.kind == 'SpotLight':
                p, y = math.radians(a.rot.pitch), math.radians(a.rot.yaw)
                one['aim'] = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))
                one['cone'] = (c.props['inner_cone_angle'], c.props['outer_cone_angle'])
            out.append(one)
    return out


def lux(ls, p, normal=None):
    """Light landing at p straight from the lights. With no normal: on a face turned 53 degrees from each light."""
    total = 0.0
    for l in ls:
        d = [p[i] - l['at'][i] for i in range(3)]
        r = math.sqrt(sum(c * c for c in d)) / 100.0
        if r < 0.01:
            continue
        u = [c / 100.0 / r for c in d]
        part = 1.0
        if 'aim' in l:
            ci, co = (math.cos(math.radians(x)) for x in l['cone'])
            part = max(0.0, min(1.0, (sum(u[i] * l['aim'][i] for i in range(3)) - co) / (ci - co))) ** 2
        lands = 0.6 if normal is None else max(0.0, -sum(u[i] * normal[i] for i in range(3)))
        total += l['cd'] * part * lands / (r * r)
    return total


def in_parlor(loc):
    return abs(loc.x) <= 600 and abs(loc.y) <= 400


# the parlor's plaster: name: (point from two numbers, the way the surface faces, the two ranges)
PARLOR = {
    'east wall': (lambda u, v: (600, u, v), (-1, 0, 0), (-400, 400), (0, 400)),
    'west wall': (lambda u, v: (-600, u, v), (1, 0, 0), (-400, 400), (0, 400)),
    'north wall': (lambda u, v: (u, -400, v), (0, 1, 0), (-600, 600), (0, 400)),
    'south wall': (lambda u, v: (u, 400, v), (0, -1, 0), (-600, 600), (0, 400)),
    'ceiling': (lambda u, v: (u, v, 400), (0, 0, -1), (-600, 600), (-400, 400)),
}


def brightest(ls, surface):
    point, normal, (u0, u1), (v0, v1) = surface
    best = (0.0, None)
    for u in range(u0, u1 + 1, STEP):
        for v in range(v0, v1 + 1, STEP):
            p = point(u, v)
            e = lux(ls, p, normal)
            if e > best[0]:
                best = (e, p)
    return best


_memo = {}


def parlor():
    if not _memo:
        w, _ = rooms.build('all')
        v = values()
        ls = lights(w, in_parlor)
        _memo.update(w=w, v=v, ls=ls, peaks={n: brightest(ls, s) for n, s in PARLOR.items()})
    return _memo


def test_no_plaster_in_the_parlor_burns_out():
    m = parlor()
    for name, (e, p) in m['peaks'].items():
        x = exposed(e, PLASTER, m['v']['EXPOSURE_PARLOR'])
        assert x <= BURN, '%s: %.0f lux at %s is %.1f times white (limit %.1f). A light is too close to it or too strong' % (name, e, p, x, BURN)


def test_the_faces_keep_their_light():
    m = parlor()
    for who, p in FACES.items():
        x = exposed(lux(m['ls'], p), SKIN, m['v']['EXPOSURE_PARLOR'])
        assert x >= DIMMEST_FACE, '%s: %.3f, dimmer than the dimmest face was before the lamps were changed' % (who, x)


def test_the_wall_by_a_lamp_is_not_far_brighter_than_a_face():
    # it was 500 to 1: no exposure can hold both. 30 to 1 is five stops, a lamp-lit room at night
    m = parlor()
    wall = max(e for e, _ in m['peaks'].values()) * PLASTER
    face = min(lux(m['ls'], p) for p in FACES.values()) * SKIN
    assert wall / face <= 30.0, 'the brightest plaster is %.0f times the dimmest face' % (wall / face)


def test_each_shaded_lamp_is_a_key_and_a_glow():
    m = parlor()
    by = {l['label']: l for l in m['ls']}
    for name in ('Lamp_NE', 'Lamp_SW', 'Sconce_Trolley'):
        key, glow = by[name], by[name + '_Glow']
        assert 'aim' in key and 'aim' not in glow, name
        assert glow['cd'] < key['cd'] / 3.0, name
    assert 'aim' in by['Lamp_Desk'] and by['Lamp_Desk']['aim'][2] < -0.9, 'the desk lamp shines down'
    # a key throws its light into the room: more of it toward the middle than back at its own corner
    for name in ('Lamp_NE', 'Lamp_SW'):
        k = by[name]
        corner = (math.copysign(600, k['at'][0]), math.copysign(400, k['at'][1]), k['at'][2])
        assert lux([k], (0, 0, 120)) > 0 and lux([k], corner) == 0, name


def test_the_check_would_have_caught_the_old_lamps():
    # the parlor as it was: one bare point light in each shade, 42 cd at 45 cm from the plaster
    old = [{'label': 'Lamp_NE', 'at': (555, -345, 140), 'cd': 42.0}, {'label': 'Sconce_Trolley', 'at': (-80, -388, 180), 'cd': 14.0}]
    assert exposed(brightest(old, PARLOR['east wall'])[0], PLASTER, -2.6) > 3 * BURN
    assert exposed(brightest(old, PARLOR['north wall'])[0], PLASTER, -2.6) > 10 * BURN


def test_the_paper_under_the_desk_lamp_can_still_be_read():
    # the galley proof lies on the desk at (150, -358, 78), 26 cm under the lamp (place_dressing.py, PROOF_AT)
    m = parlor()
    x = exposed(lux(m['ls'], (150, -358, 78), (0, 0, 1)), PLASTER, m['v']['EXPOSURE_PARLOR'])
    assert x <= 3.0, 'a white paper under the desk lamp is %.1f times white' % x


def test_the_terrace_wall_behind_the_lanterns_does_not_burn_out():
    w, v = parlor()['w'], parlor()['v']
    ls = [l for l in lights(w, lambda loc: loc.y > 400) if l['label'].startswith('Lantern_')]
    assert len(ls) == 2
    e, p = brightest(ls, (lambda u, z: (u, 430, z), (0, 1, 0), (-600, 600), (0, 400)))
    x = exposed(e, PLASTER, v['EXPOSURE_TERRACE'])
    assert x <= BURN, 'terrace wall: %.0f lux at %s is %.1f times white' % (e, p, x)


if __name__ == '__main__':
    m = parlor()
    for name, (e, p) in m['peaks'].items():
        print('%-11s brightest %5.1f lux at %s: %.2f of white' % (name, e, p, exposed(e, PLASTER, m['v']['EXPOSURE_PARLOR'])))
    for who, p in FACES.items():
        print('%-11s face %.3f of white' % (who, exposed(lux(m['ls'], p), SKIN, m['v']['EXPOSURE_PARLOR'])))
    fails = 0
    for n, f in sorted(globals().items()):
        if n.startswith('test_') and callable(f):
            try:
                f(); print('ok  ', n)
            except AssertionError as e:
                fails += 1; print('FAIL', n, e)
    sys.exit(1 if fails else 0)
