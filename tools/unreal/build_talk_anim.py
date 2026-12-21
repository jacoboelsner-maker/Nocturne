# The talking mouth, until the voices are in: curve-only animations on the MetaHuman face skeleton.
# The face's own rig (ABP_Face_PostProcess) turns the curves into jaw and lip movement, so nothing here
# touches a bone. Run through unreal-mcp execute_python with the Nocturne project open. Idempotent.
#
#   AS_Talk       12 s loop of speech-like movement: syllables in phrases, lips meeting between words,
#                 rounder and wider shapes mixed in, short breaths between phrases. It is timed to the
#                 answer being shown, not to its sounds: docs/VOICE_PIPELINE.md step 10 replaces it.
#   AS_Listen     11 s loop for a suspect who is being interviewed and not speaking: blinks, a little brow.
#   AS_TalkTest   jaw held open, to prove in a picture that the curve names reach the face.
# BP_Suspect plays AS_Talk on the Face of the figure tagged with the suspect's name (bp_suspect_talk.dsl).
SKEL = '/Game/Nocturne/Characters/Built/Common/Face/Face_Archetype_Skeleton'
DIR = '/Game/Nocturne/Characters/Talk'
FPS = 30
P = globals().get('CURVE_PREFIX', 'CTRL_expressions_')
JAW = [P + 'jawOpen']
ROUND = [P + 'mouthFunnelUL', P + 'mouthFunnelUR', P + 'mouthFunnelDL', P + 'mouthFunnelDR']
WIDE = [P + 'mouthStretchL', P + 'mouthStretchR']
SHUT = [P + 'mouthLipsTogetherUL', P + 'mouthLipsTogetherUR', P + 'mouthLipsTogetherDL', P + 'mouthLipsTogetherDR']
LIFT = [P + 'mouthUpperLipRaiseL', P + 'mouthUpperLipRaiseR']
BROW = [P + 'browRaiseInL', P + 'browRaiseInR']
BLINK = [P + 'eyeBlinkL', P + 'eyeBlinkR']
lib = unreal.AnimationLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
skel = unreal.load_asset(SKEL)


def rnd(seed):
    state = [seed]

    def nxt():
        state[0] = (state[0] * 1103515245 + 12345) % 2147483648
        return state[0] / 2147483648.0
    return nxt


def talk_tracks(seconds):
    r = rnd(1962)
    n = int(seconds * FPS)
    jaw, rou, wid, shut, lift, brow = ([0.0] * (n + 1) for _ in range(6))
    t = 0.25
    while t < seconds - 0.6:
        phrase_end = min(seconds - 0.6, t + 1.2 + r() * 2.2)
        stress = 0.8 + r() * 0.4
        while t < phrase_end:
            length = 0.13 + r() * 0.12
            peak = (0.22 + r() * 0.33) * stress
            shape = r()
            a, b = int(t * FPS), int((t + length) * FPS)
            for f in range(a, min(b, n) + 1):
                x = (f - a) / max(1, b - a)
                bell = 4 * x * (1 - x)
                jaw[f] = max(jaw[f], peak * bell)
                if shape < 0.28:
                    rou[f] = max(rou[f], 0.55 * bell)
                elif shape < 0.5:
                    wid[f] = max(wid[f], 0.35 * bell)
                else:
                    lift[f] = max(lift[f], 0.2 * bell)
            if r() < 0.3 and b + 1 <= n:
                shut[b] = 0.7
                if b + 1 <= n:
                    shut[b + 1] = 0.5
            t += length + 0.02 + r() * 0.04
        for f in range(int(max(0, phrase_end - 1.0) * FPS), int(phrase_end * FPS)):
            brow[f] = max(brow[f], 0.12 * stress)
        t = phrase_end + 0.25 + r() * 0.35
    return {'jaw': jaw, 'round': rou, 'wide': wid, 'shut': shut, 'lift': lift, 'brow': brow}


def make(name, seconds, tracks):
    path = DIR + '/' + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    fac = unreal.AnimSequenceFactory()
    fac.set_editor_property('target_skeleton', skel)
    seq = tools.create_asset(name, DIR, unreal.AnimSequence, fac)
    c = seq.controller
    c.set_frame_rate(unreal.FrameRate(FPS, 1), False)
    c.set_number_of_frames(unreal.FrameNumber(int(seconds * FPS)), False)
    n = int(seconds * FPS)
    times = [f / FPS for f in range(n + 1)]
    made = []
    for names, values in tracks:
        for cn in names:
            lib.add_curve(seq, cn, unreal.RawCurveTrackTypes.RCT_FLOAT, False)
            lib.add_float_curve_keys(seq, cn, times, values)
            made.append(cn)
    unreal.EditorAssetLibrary.save_asset(path)
    return {'asset': path, 'seconds': round(seq.get_play_length(), 2), 'curves': len(made)}


def blink_track(seconds, at):
    # a blink is quick down and a little slower up: about a fifth of a second in all
    n = int(seconds * FPS)
    v = [0.0] * (n + 1)
    for t in at:
        f = int(t * FPS)
        for k, x in enumerate((0.5, 1.0, 1.0, 0.7, 0.35, 0.1)):
            if f + k <= n:
                v[f + k] = x
    return v


def listen_brow(seconds):
    n = int(seconds * FPS)
    return [0.06 + 0.05 * math.sin(2 * math.pi * f / n) for f in range(n + 1)]


tr = talk_tracks(12.0)
out = {'talk': make('AS_Talk', 12.0, [(JAW, tr['jaw']), (ROUND, tr['round']), (WIDE, tr['wide']), (SHUT, tr['shut']), (LIFT, tr['lift']), (BROW, tr['brow']), (BLINK, blink_track(12.0, (0.9, 4.1, 7.6, 7.95, 10.8)))]),
       'listen': make('AS_Listen', 11.0, [(BLINK, blink_track(11.0, (1.4, 4.9, 5.25, 8.7))), (BROW, listen_brow(11.0))]),
       'test': make('AS_TalkTest', 1.0, [(JAW, [0.9] * 31)]),
       'peak_jaw': round(max(tr['jaw']), 2)}
str(out)
