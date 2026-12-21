# The player fits through every doorway (Jacob's play test, 2026-12-20: "I can't walk through those doors, they
# are too short"). The cause was a decorative bar across each terrace arch at 177 cm that had come back solid
# after a level reload; the player stands 192 cm. This test sweeps the player's own capsule, standing on the
# floor, through every way the player may walk in the open level, with the collision a walking pawn meets. It
# also checks the things that must stop the player still do, and that there is a floor under each place.
# Runs in the editor without starting play. Shut doors are checked as shut; the study's French doors are swept
# as they are once the reveal has opened them (their two closed pieces are left out).
import unreal, json
OUT_FILE = globals().get('OUT_FILE', '')
res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem); w = ues.get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cdo = unreal.get_default_object(unreal.load_object(None, '/Game/Nocturne/Blueprints/BP_Detective.BP_Detective_C'))
cap = cdo.get_editor_property('capsule_component')
R = cap.get_editor_property('capsule_radius'); HH = cap.get_editor_property('capsule_half_height')
BY = {}
for a in eas.get_all_level_actors():
    BY.setdefault(a.get_actor_label(), a)
def sweep(a, b, ignore=()):
    z = HH + 3.0
    hit = unreal.SystemLibrary.capsule_trace_single_by_profile(w, unreal.Vector(a[0], a[1], z), unreal.Vector(b[0], b[1], z), R, HH,
        'Pawn', False, [BY[x] for x in ignore if x in BY], unreal.DrawDebugTrace.NONE, True)
    if hit is None:
        return None
    t = hit.to_tuple()
    return '%s at (%d, %d, %d)' % (t[9].get_actor_label() if t[9] else '?', t[4].x, t[4].y, t[4].z)
# Ways the player walks: name, from, to (cm on the floor), pieces left out
OPEN = [
    # Nico's interview place is in the west arch, so he is left out: the doorway itself is what is measured
    ('Parlor to terrace by the west arch (Nico stands in it)', (-400, 300), (-400, 560), ('Suspect_Nico',)),
    ('Parlor to terrace by the middle arch', (0, 300), (0, 560), ()),
    ('Parlor to terrace by the east arch', (400, 300), (400, 560), ()),
    ('Along the terrace from the east arch to the study doors', (400, 560), (1010, 560), ()),
    ('Along the terrace from the middle arch to the west arch', (0, 540), (-400, 540), ()),
    ('Terrace to the far end of the lemon walk', (700, 565), (3000, 565), ()),
    ('Terrace into the study by the French doors, once opened', (1010, 560), (1010, 330), ('StudyDoor_Split', 'Door_Study_French_Closed')),
    ('Across the parlor in front of the arches', (-500, 250), (500, 250), ()),
]
# Things that must stop the player: name, from, to
SHUT = [
    ('The parlor north wall', (300, 0), (300, -600)),
    ('The parlor south wall between arches', (200, 300), (200, 560)),
    ('The hall door, shut', (0, -300), (0, -500)),
    ('The service door, shut', (-500, -270), (-700, -270)),
    ('The study French doors, shut until the reveal', (1010, 560), (1010, 330)),
    ('The terrace balustrade to the sea', (-250, 600), (-250, 1300)),
]
FLOORS = [('parlor', 0, 0), ('parlor by the west arch', -400, 300), ('a threshold', 0, 415), ('terrace', 0, 560), ('terrace east', 1200, 600),
          ('lemon walk', 2000, 565), ('lemon walk end', 3000, 565), ('study by its doors', 1010, 330)]
res['player'] = {'radius': round(R, 1), 'height': round(HH * 2, 1)}
for name, a, b, ign in OPEN:
    h = sweep(a, b, ign)
    check(name + ': the player fits', h is None, 'stopped by ' + h if h else 'clear')
for name, a, b in SHUT:
    h = sweep(a, b)
    check(name + ' stops the player', h is not None, h or 'nothing in the way')
for name, x, y in FLOORS:
    h = unreal.SystemLibrary.line_trace_single_by_profile(w, unreal.Vector(x, y, 60), unreal.Vector(x, y, -300), 'Pawn', False, [], unreal.DrawDebugTrace.NONE, True)
    z = h.to_tuple()[4].z if h else None
    check('A floor under the ' + name, z is not None and abs(z) < 6, z)
if OUT_FILE:
    with open(OUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1)
json.dumps(res)
