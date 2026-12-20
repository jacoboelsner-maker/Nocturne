# The suspects' bodies: the places their hands can go, where the seated ones sit and put their feet, and
# the empty animation blueprint the graph is wired in. Spec: docs/ANIMATION.md.
# Run: villa_kit.py + camera_values.py + body_values.py + this file, through unreal-mcp execute_python,
# with the parlor open and the people standing on their interview marks. NOT YET RUN IN THE EDITOR.
# Idempotent: deletes and rebuilds the outliner folder Characters/Body. It touches nothing else.
#
# What it makes:
#   Anchor_<Name>_<place>   a target point for every place a hand can go. One that rides a bone (the ear, the mouth)
#                           is attached to that bone of the person's Body mesh, so it is where the bone is. A person who
#                           is not in the level yet gets them at the place a body of that height would have them, unattached.
#   Seat_<Name>, Foot_<Name>_L/R, Knee_<Name>   for Lucia and Enzo: where the hips, the ankles and the knees' aim go
#   Prop_<Name>_<Prop>      a mark where each small prop lies when it is not in a hand
#   ABP_Suspect_Body        an animation blueprint on the body's skeleton, EMPTY. Python cannot wire an animation graph:
#                           the nodes are listed in data/animation/suspect_body.json and docs/ANIMATION.md section 5.
# Blueprints find the pieces by tag: 'BodyAnchor', the person's name and the place's name.
open_level()
FOLDER = 'Characters/Body'
for a_ in list(eas.get_all_level_actors()):
    if str(a_.get_folder_path()).startswith(FOLDER):
        eas.destroy_actor(a_)
ACTOR_LABELS = {n: ['BP_%s' % n, 'MH_%s' % n, n] for n in PLACES}
anchors, seats, props, people, skipped = {}, {}, {}, {}, []


def body_point(p, f, r, z):
    a = math.radians(p['yaw'])
    return (p['x'] + f * math.cos(a) - r * math.sin(a), p['y'] + f * math.sin(a) + r * math.cos(a), p['z'] + z)


def body_of(actor):
    try:
        for c in actor.get_components_by_class(unreal.SkeletalMeshComponent):
            if str(c.get_name()) == 'Body':
                return c
    except Exception:
        pass
    return None


def person(name):
    # Only an actor with a Body mesh can be a person: the interview marks and cameras carry the same name tags.
    for a in eas.get_all_level_actors():
        if body_of(a) and a.get_actor_label() in ACTOR_LABELS[name]:
            return a
    return None


keep = unreal.AttachmentRule.KEEP_WORLD
for name, p in PLACES.items():
    who = person(name)
    comp = body_of(who) if who else None
    people[name] = who.get_actor_label() if who else None
    if who is None:
        warn.append('%s is not in the level as an actor with a Body mesh: the anchors that ride a bone are placed by height and not attached' % name)
    yaw = math.radians(p['yaw'])
    anchors[name] = {}
    for place, spec in BODY_ANCHORS[name].items():
        rides = None
        if spec[0] == 'bone' and comp is not None and comp.does_socket_exist(unreal.Name(spec[1])):
            b = comp.get_socket_location(unreal.Name(spec[1]))
            f, r, up = spec[2]
            pos = (b.x + f * math.cos(yaw) - r * math.sin(yaw), b.y + f * math.sin(yaw) + r * math.cos(yaw), b.z + up)
            rides = spec[1]
        else:
            if spec[0] == 'bone' and comp is not None:
                warn.append('%s %s: no bone %s on the Body mesh; placed by height' % (name, place, spec[1]))
            pos = body_point(p, *anchor_point(name, place, p))
        a = mark('Anchor_%s_%s' % (name, place), pos[0], pos[1], pos[2], p['yaw'], '%s/%s' % (FOLDER, name), ['BodyAnchor', name, place])
        if rides:
            a.attach_to_component(comp, unreal.Name(rides), keep, keep, keep, False)
        anchors[name][place] = {'at': [round(v, 1) for v in pos], 'rides': rides}
    if p['seated']:
        s = SEATS[name]
        hip = body_point(p, 0.0, 0.0, s['seat_z'] + s['hip_up'])
        mark('Seat_%s' % name, hip[0], hip[1], hip[2], p['yaw'], '%s/%s' % (FOLDER, name), ['BodySeat', name])
        seats[name] = {'hip': [round(v, 1) for v in hip], 'feet': {}}
        for side, (f, r) in s['feet'].items():
            pos = body_point(p, f, r, ANKLE_Z)
            mark('Foot_%s_%s' % (name, side), pos[0], pos[1], pos[2], p['yaw'], '%s/%s' % (FOLDER, name), ['BodyFoot', name, side])
            seats[name]['feet'][side] = [round(v, 1) for v in pos]
        knee = body_point(p, KNEE_AHEAD, 0.0, s['seat_z'] + s['hip_up'])
        mark('Knee_%s' % name, knee[0], knee[1], knee[2], p['yaw'], '%s/%s' % (FOLDER, name), ['BodyKnee', name])
    props[name] = {}
    for prop, spec in PROPS.get(name, {}).items():
        if spec['at']:
            pos = body_point(p, *anchor_point(name, spec['at'], p))
            if prop == 'Cigarette' and name in ASHTRAY:
                pos = body_point(p, *ASHTRAY[name])
            mark('Prop_%s_%s' % (name, prop), pos[0], pos[1], pos[2], p['yaw'], '%s/%s' % (FOLDER, name), ['BodyProp', name, prop])
            props[name][prop] = [round(v, 1) for v in pos]

# The animation blueprint, empty, on the skeleton of the first body found. Kept if it is already there.
abp = 'kept'
if not eal.does_asset_exist(ABP_BODY):
    skeleton = None
    for name in PLACES:
        who = person(name)
        if who is not None:
            try:
                skeleton = body_of(who).get_skeletal_mesh_asset().get_editor_property('skeleton')
                break
            except Exception as e:
                warn.append('could not read the skeleton of %s: %r' % (name, e))
    if skeleton is None:
        abp = 'not made: no person in the level to take the skeleton from'
    else:
        try:
            f_ = unreal.AnimBlueprintFactory()
            f_.set_editor_property('target_skeleton', skeleton)
            made_ = unreal.AssetToolsHelpers.get_asset_tools().create_asset(ABP_BODY.split('/')[-1], ANIM_DIR, unreal.AnimBlueprint, f_)
            abp = 'made' if made_ else 'FAILED'
            if made_:
                eal.save_asset(ABP_BODY)
        except Exception as e:
            abp = 'FAILED: %r' % (e,)
base_idle = next((path for path in BASE_IDLE if eal.does_asset_exist(path)), None)
if base_idle is None:
    warn.append('no standing idle found (BASE_IDLE): the bodies will not breathe by themselves until one is retargeted to ' + BASE_IDLE[0])

if SAVE:
    les.save_current_level()
report('suspect_bodies', anchors=anchors, seats=seats, props=props, people=people, animation_blueprint=abp, base_idle=base_idle,
       finger_poses={k: eal.does_directory_exist(v) for k, v in FINGER_POSES.items()})
