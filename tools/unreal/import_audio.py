# Sourced sound and music for Nocturne: fetch, import, sound classes, mixes, attenuation.
# Everything it does is listed in tools/unreal/audio_manifest.json (people read docs/AUDIO_MAP.md).
#
# In the Nocturne editor (Output Log, "Cmd" box) or through unreal-mcp execute_python:
#     py "C:/Users/jacob/nocturne/tools/unreal/import_audio.py"
# Outside Unreal, with any Python 3:
#     python tools/unreal/import_audio.py --check     validate the manifest, touch nothing
#     python tools/unreal/import_audio.py --fetch     only download the free files into audio_src/
#
# What it does, in order. Safe to run again: existing assets are reused and re-imported in place.
#   1. Downloads each sound's first reachable source into <repo>/audio_src/ (git-ignored).
#      Freesound's full-quality originals need a free account, so the script takes the public
#      MP3 preview instead. If <repo>/audio_src/originals/<Name>.wav (or .flac/.aif/.ogg/.mp3)
#      exists, that file wins: drop better files there and run again.
#   2. Imports them to /Game/Nocturne/Audio/<folder>/<Name>, with the studio's own cues and stingers
#      from art/audio/original/.
#   3. Creates the sound classes, the three sound mixes (interview ducking is automatic: it rides
#      on SC_Voice) and the attenuation presets.
#   4. Sets class, looping, level and attenuation on every imported sound, and the class on the
#      free Fab packs it can find.
#   5. Only if NOCTURNE_AUDIO_PLACE is True: places AmbientSound actors for sounds with a "place"
#      rule next to the first level actor whose label matches, in the outliner folder Audio/Sourced.
#   6. Writes audio_src/import_report.json and returns the same text.
#
# Not proven: this file has never been run inside Unreal. The manifest check, the downloader and the
# level maths are tested in tests/test_audio_manifest.py; every Unreal call is wrapped so that one
# wrong property name is reported and skipped rather than stopping the run.
import json, os, re, sys

try:
    import unreal
except ImportError:
    unreal = None

if 'NOCTURNE_REPO' in globals():
    REPO = globals()['NOCTURNE_REPO']
elif '__file__' in globals():
    REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
else:
    REPO = r'C:\Users\jacob\nocturne'
PLACE = bool(globals().get('NOCTURNE_AUDIO_PLACE', False))
SRC = os.path.join(REPO, 'audio_src')
EXTS = ('.wav', '.flac', '.aif', '.aiff', '.ogg', '.mp3')       # what the UE 5 importer accepts
REPORT = {'fetched': [], 'reused': [], 'manual': [], 'imported': [], 'problems': [], 'classes': [], 'packs': {}, 'placed': []}


def load_manifest():
    with open(os.path.join(REPO, 'tools', 'unreal', 'audio_manifest.json'), encoding='utf-8') as f:
        return json.load(f)


def db_to_linear(db):
    return round(10 ** (db / 20.0), 4)


def wave_volume(sound, manifest):
    """Plan level (relative to dialogue) plus the manifest's offset, as a SoundWave volume, never above 1."""
    return min(1.0, db_to_linear(sound['level_db'] + manifest.get('level_offset_db', 0)))


def check(manifest):
    """Return a list of problems in the manifest. Empty means it is consistent."""
    bad = []
    classes = {c['name'] for c in manifest['classes']}
    atts = {a['name'] for a in manifest['attenuations']}
    for c in manifest['classes']:
        if c['parent'] and c['parent'] not in classes:
            bad.append('class %s has unknown parent %s' % (c['name'], c['parent']))
    for m in manifest['mixes']:
        for a in m['adjust']:
            if a['class'] not in classes:
                bad.append('mix %s adjusts unknown class %s' % (m['name'], a['class']))
        if m.get('passive_on') and m['passive_on'] not in classes:
            bad.append('mix %s rides on unknown class %s' % (m['name'], m['passive_on']))
    seen = set()
    for s in manifest['sounds']:
        n = s['name']
        if n in seen:
            bad.append('duplicate sound ' + n)
        seen.add(n)
        if not re.fullmatch(r'[A-Za-z0-9_]+', n):
            bad.append('bad asset name ' + n)
        if s['class'] not in classes:
            bad.append('%s: unknown class %s' % (n, s['class']))
        if s['attenuation'] and s['attenuation'] not in atts:
            bad.append('%s: unknown attenuation %s' % (n, s['attenuation']))
        if bool(s.get('local')) == bool(s.get('sources')):
            bad.append('%s: needs exactly one of local or sources' % n)
        if s.get('local') and not os.path.isfile(os.path.join(REPO, s['local'])):
            bad.append('%s: missing file %s' % (n, s['local']))
        for src in s.get('sources', []):
            if src['licence'] not in manifest['allowed_licences']:
                bad.append('%s: licence not allowed: %s' % (n, src['licence']))
            for key in ('page', 'download'):
                if src.get(key) and not src[key].startswith('https://'):
                    bad.append('%s: %s is not https' % (n, key))
            if not src.get('author') or not src.get('title'):
                bad.append('%s: a source lacks author or title' % n)
    for p in manifest['packs']:
        re.compile(p['match'])
        if p['class'] not in classes:
            bad.append('pack %s: unknown class' % p['name'])
    return bad


def candidates(url):
    """Freesound serves a better preview beside the one its pages link: try it first."""
    if url.endswith('-lq.mp3'):
        return [url[:-7] + '-hq.mp3', url]
    return [url]


def local_file(sound):
    """The file to import for a sound, or None. Hand-placed originals win over downloads."""
    if sound.get('local'):
        p = os.path.join(REPO, sound['local'])
        return p if os.path.isfile(p) else None
    for folder in (os.path.join(SRC, 'originals'), SRC):
        for ext in EXTS:
            p = os.path.join(folder, sound['name'] + ext)
            if os.path.isfile(p) and os.path.getsize(p) > 1024:
                return p
    return None


def fetch(manifest, opener=None):
    """Download the first reachable source of every sound that has no file yet."""
    import urllib.request
    os.makedirs(os.path.join(SRC, 'originals'), exist_ok=True)
    get = opener or (lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (audio-import)'}), timeout=60).read())
    for s in manifest['sounds']:
        if s.get('local'):
            continue
        if local_file(s):
            REPORT['reused'].append(s['name'])
            continue
        done = False
        for src in s['sources']:
            if not src.get('download'):
                continue
            for url in candidates(src['download']):
                try:
                    data = get(url)
                    if len(data) < 1024:
                        raise IOError('too small')
                    ext = os.path.splitext(url.split('?')[0])[1].lower()
                    with open(os.path.join(SRC, s['name'] + (ext if ext in EXTS else '.mp3')), 'wb') as f:
                        f.write(data)
                    REPORT['fetched'].append({'name': s['name'], 'from': url, 'author': src['author'], 'licence': src['licence']})
                    done = True
                    break
                except Exception as e:                      # try the next URL or the next source
                    last = '%s: %s' % (url, e)
            if done:
                break
        if not done:
            REPORT['manual'].append({'name': s['name'], 'get_it_from': [x['page'] for x in s['sources']],
                                     'save_as': os.path.join(SRC, 'originals', s['name'] + '.wav')})


# ----------------------------------------------------------------------------------------------
# Unreal side
# ----------------------------------------------------------------------------------------------

def setp(obj, names, value, what):
    """Set the first property name that exists. Engine versions differ on a few of these."""
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        try:
            obj.set_editor_property(n, value)
            return True
        except Exception:
            continue
    REPORT['problems'].append('could not set %s on %s' % (names, what))
    return False


def get_or_create(name, folder, cls_name, factory_name):
    path = folder + '/' + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    cls = getattr(unreal, cls_name, None); fac = getattr(unreal, factory_name, None)
    if cls is None or fac is None:
        REPORT['problems'].append('this engine build has no %s or %s in Python: create %s by hand' % (cls_name, factory_name, path))
        return None
    try:
        return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, fac())
    except Exception as e:
        REPORT['problems'].append('create %s failed: %s' % (path, e))
        return None


def build_classes(manifest, root):
    folder = root + '/Classes'
    made = {}
    for c in manifest['classes']:
        sc = get_or_create(c['name'], folder, 'SoundClass', 'SoundClassFactory')
        if sc is None:
            continue
        made[c['name']] = sc
        try:
            props = sc.get_editor_property('properties')
            props.set_editor_property('volume', float(c['volume']))
            sc.set_editor_property('properties', props)
        except Exception as e:
            REPORT['problems'].append('volume on %s: %s' % (c['name'], e))
    for c in manifest['classes']:                               # the tree hangs from each parent's child list
        kids = [made[k['name']] for k in manifest['classes'] if k['parent'] == c['name'] and k['name'] in made]
        if c['name'] in made and kids:
            setp(made[c['name']], 'child_classes', kids, c['name'])
            for k in kids:
                try:
                    k.set_editor_property('parent_class', made[c['name']])
                except Exception:
                    pass                                        # not exposed on every build; the child list is what the mixer reads
    REPORT['classes'] = sorted(made)
    return made


def build_mixes(manifest, root, classes):
    made = {}
    for m in manifest['mixes']:
        mix = get_or_create(m['name'], root + '/Mixes', 'SoundMix', 'SoundMixFactory')
        if mix is None:
            continue
        adj = []
        for a in m['adjust']:
            if a['class'] not in classes:
                continue
            x = unreal.SoundClassAdjuster()
            setp(x, 'sound_class_object', classes[a['class']], m['name'])
            setp(x, 'volume_adjuster', db_to_linear(a['db']), m['name'])
            setp(x, 'pitch_adjuster', 1.0, m['name'])
            setp(x, ['apply_to_children', 'b_apply_to_children'], True, m['name'])
            adj.append(x)
        setp(mix, 'sound_class_effects', adj, m['name'])
        setp(mix, 'fade_in_time', float(m['fade_in']), m['name'])
        setp(mix, 'fade_out_time', float(m['fade_out']), m['name'])
        setp(mix, 'duration', -1.0, m['name'])
        made[m['name']] = mix
        host = classes.get(m.get('passive_on') or '')
        if host is not None:                                    # the mix switches itself on while that class is heard
            try:
                p = unreal.PassiveSoundMixModifier()
                setp(p, 'sound_mix', mix, m['name'])
                setp(p, 'min_volume_threshold', 0.0, m['name'])
                setp(p, 'max_volume_threshold', 10.0, m['name'])
                setp(host, 'passive_sound_mix_modifiers', [p], m['passive_on'])
            except Exception as e:
                REPORT['problems'].append('passive mix %s: %s' % (m['name'], e))
    return made


def build_attenuations(manifest, root):
    made = {}
    for a in manifest['attenuations']:
        att = get_or_create(a['name'], root + '/Attenuation', 'SoundAttenuation', 'SoundAttenuationFactory')
        if att is None:
            continue
        try:
            s = att.get_editor_property('attenuation')
            setp(s, 'falloff_distance', float(a['falloff_cm']), a['name'])
            setp(s, 'attenuation_shape_extents', unreal.Vector(float(a['inner_cm']), 0.0, 0.0), a['name'])
            setp(s, ['spatialize', 'b_spatialize'], True, a['name'])
            setp(s, ['attenuate', 'b_attenuate'], True, a['name'])
            att.set_editor_property('attenuation', s)
        except Exception as e:
            REPORT['problems'].append('attenuation %s: %s' % (a['name'], e))
        made[a['name']] = att
    return made


def import_sounds(manifest, root, classes, atts):
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    out = {}
    for s in manifest['sounds']:
        f = local_file(s)
        if not f:
            continue
        dest = root + '/' + s['folder']
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', f)
        t.set_editor_property('destination_path', dest)
        t.set_editor_property('destination_name', s['name'])
        t.set_editor_property('automated', True)
        t.set_editor_property('replace_existing', True)
        t.set_editor_property('save', True)
        try:
            tools.import_asset_tasks([t])
        except Exception as e:
            REPORT['problems'].append('import %s: %s' % (s['name'], e))
            continue
        w = unreal.load_asset(dest + '/' + s['name'])
        if w is None:
            REPORT['problems'].append('import gave no asset for %s (%s)' % (s['name'], os.path.basename(f)))
            continue
        setp(w, ['looping', 'b_looping'], bool(s['loop']), s['name'])
        setp(w, 'volume', wave_volume(s, manifest), s['name'])
        if s['class'] in classes:
            setp(w, 'sound_class_object', classes[s['class']], s['name'])
        if s['attenuation'] and s['attenuation'] in atts:
            setp(w, 'attenuation_settings', atts[s['attenuation']], s['name'])
        unreal.EditorAssetLibrary.save_loaded_asset(w)
        out[s['name']] = w
        REPORT['imported'].append({'name': s['name'], 'file': os.path.basename(f), 'needs_cut': s.get('cut')})
    return out


def tag_existing(manifest, classes):
    for e in manifest.get('existing_assets', []):
        a = unreal.load_asset(e['path']) if unreal.EditorAssetLibrary.does_asset_exist(e['path']) else None
        if a is not None and e['class'] in classes and setp(a, 'sound_class_object', classes[e['class']], e['path']):
            unreal.EditorAssetLibrary.save_loaded_asset(a)
    try:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        waves = reg.get_assets_by_class(unreal.TopLevelAssetPath('/Script/Engine', 'SoundWave'))
        paths = [str(w.package_name) for w in waves]
    except Exception as e:
        REPORT['problems'].append('could not list sound waves for the Fab packs: %s' % e)
        return
    for p in manifest['packs']:
        rx = re.compile(p['match']); n = 0
        for path in paths:
            if rx.search(path) and p['class'] in classes:
                a = unreal.load_asset(path)
                if a is not None and setp(a, 'sound_class_object', classes[p['class']], path):
                    unreal.EditorAssetLibrary.save_loaded_asset(a); n += 1
        REPORT['packs'][p['name']] = n


def place(manifest, waves):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(eas.get_all_level_actors())
    for a in actors:                                            # only this script's own emitters are rebuilt
        if str(a.get_folder_path()).startswith('Audio/Sourced'):
            eas.destroy_actor(a)
    actors = [a for a in eas.get_all_level_actors() if not str(a.get_folder_path()).startswith('Audio')]
    for s in manifest['sounds']:
        if not s.get('place') or s['name'] not in waves or s.get('cut'):
            continue
        target = next((a for key in s['place'] for a in actors if key.lower() in a.get_actor_label().lower().replace(' ', '')), None)
        if target is None:
            REPORT['problems'].append('%s: no level actor labelled like %s, not placed' % (s['name'], s['place']))
            continue
        e = eas.spawn_actor_from_class(unreal.AmbientSound, target.get_actor_location() + unreal.Vector(0, 0, 60))
        e.set_actor_label(s['name']); e.set_folder_path('Audio/Sourced')
        c = e.audio_component
        c.set_sound(waves[s['name']])
        setp(c, 'auto_activate', bool(s['loop']), s['name'])
        REPORT['placed'].append({'name': s['name'], 'at': target.get_actor_label()})
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()


def run():
    manifest = load_manifest()
    bad = check(manifest)
    if bad:
        raise Exception('audio_manifest.json is inconsistent: ' + '; '.join(bad))
    fetch(manifest)
    if unreal is not None:
        root = manifest['content_root']
        classes = build_classes(manifest, root)
        build_mixes(manifest, root, classes)
        atts = build_attenuations(manifest, root)
        waves = import_sounds(manifest, root, classes, atts)
        tag_existing(manifest, classes)
        for sub in ('Classes', 'Mixes', 'Attenuation'):
            try:
                unreal.EditorAssetLibrary.save_directory(root + '/' + sub, only_if_is_dirty=False, recursive=True)
            except Exception as e:
                REPORT['problems'].append('save %s: %s' % (sub, e))
        if PLACE:
            place(manifest, waves)
    os.makedirs(SRC, exist_ok=True)
    text = json.dumps(REPORT, indent=1)
    with open(os.path.join(SRC, 'import_report.json'), 'w', encoding='utf-8') as f:
        f.write(text)
    return text


if unreal is not None:
    _result = run()
    print(_result)
elif __name__ == '__main__':
    m = load_manifest()
    if '--fetch' in sys.argv:
        fetch(m)
        print(json.dumps({k: REPORT[k] for k in ('fetched', 'reused', 'manual')}, indent=1))
    else:
        problems = check(m)
        print('\n'.join(problems) if problems else 'manifest ok: %d sounds, %d classes, %d mixes' % (len(m['sounds']), len(m['classes']), len(m['mixes'])))
        sys.exit(1 if problems else 0)
