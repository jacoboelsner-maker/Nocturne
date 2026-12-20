# Finds out, for ONE person, whether a finished figure can be had with no texture download from Epic.
# Prepend character_values.py. Set ONLY = 'Lucia' (or Nico, Enzo). Run it only if Jacob has said no to the
# download, or to learn the answer while waiting: docs/CHARACTERS.md section 10.
#
# On 2026-12-20 the PC's build stopped with "The Character is missing textures, use Download Texture
# Sources". The Creator makes face textures on this PC at 1024 (Optional/TextureSynthesis); the download
# fetches larger ones from Epic. This script tries the three ways round that Epic's pages and this engine's
# own classes suggest, and reports what each answered. It is a trial: nothing it makes is used by the game.
#
# It never touches MHC_<Name>. It works on a copy, MHC_<Name>_Trial, made fresh each run, and writes only
# under TRIAL_PATH. To clean up afterwards delete that folder and the copy.
#   1 unbaked   the build with material baking switched off in the character's own pipeline
#               ("unbaked assembly" in Epic's documentation: the figure keeps the Creator's live materials)
#   2 override  the build with the skin's material overrides switched on, so that baking is skipped
#   3 geometry  no build at all: the head and body exported as skeletal meshes (export_geometry), and a
#               count of the textures the Creator has already made here that could be put on them
import json

eal = unreal.EditorAssetLibrary
TRIAL_PATH = CHAR_PATH + '/Trial'
rep = {'who': ONLY, 'state': {}, 'unbaked': {}, 'override': {}, 'geometry': {}, 'warnings': [], 'next': ''}


def names(o):
    return sorted(n for n in dir(o) if not n.startswith('_'))[:80]


def attempt(label, fn):
    try:
        return True, fn()
    except Exception as e:
        rep['warnings'].append('%s: %s' % (label, str(e)[:160]))
        return False, None


def blueprints(folder):
    out = []
    try:
        for d in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(unreal.Name(folder), True):
            out.append('%s (%s)' % (d.package_name, d.asset_class_path.asset_name))
    except Exception as e:
        rep['warnings'].append('asset registry: %s' % str(e)[:80])
    return sorted(out)


def build(ch, sub, where):
    # A refusal may be an exception or only a line in the Output Log, so success is judged by what appears.
    p = unreal.MetaHumanCharacterEditorBuildParameters()
    p.set_editor_property('absolute_build_path', where)
    p.set_editor_property('common_folder_path', where + '/Common')
    p.set_editor_property('name_override', ONLY)
    p.set_editor_property('pipeline_type', unreal.MetaHumanDefaultPipelineType.OPTIMIZED)
    p.set_editor_property('pipeline_quality', unreal.MetaHumanQualityLevel.MEDIUM)
    ok, ready = attempt('can_build_meta_human', lambda: sub.can_build_meta_human(ch, True))
    ran = attempt('build_meta_human', lambda: sub.build_meta_human(ch, p))[0]
    made = blueprints(where)
    return {'ready': ready, 'ran_without_error': ran, 'made': made[:40], 'made_count': len(made),
            'worked': any('(Blueprint)' in m for m in made)}


def trial():
    src = '%s/%s/MHC_%s' % (CHAR_PATH, ONLY, ONLY)
    copy = '%s/%s/MHC_%s_Trial' % (CHAR_PATH, ONLY, ONLY)
    if ONLY not in BUILD_PEOPLE or not eal.does_asset_exist(src):
        rep['warnings'].append('set ONLY to one of %s, after build_characters.py has made MHC_<Name>' % (BUILD_PEOPLE,))
        return
    sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    if eal.does_asset_exist(copy):
        eal.delete_asset(copy)
    if not attempt('copy', lambda: eal.duplicate_asset(src, copy))[0] or not eal.does_asset_exist(copy):
        rep['warnings'].append('the trial copy could not be made; nothing was tried')
        return
    ch = unreal.load_asset(copy)
    if attempt('open for editing', lambda: sub.try_add_object_to_edit(ch)) != (True, True):
        rep['warnings'].append('the trial copy could not be opened for editing; nothing was tried')
        return
    try:
        for key in ('has_high_resolution_textures', 'has_face_dna_blendshapes', 'fixed_body_type'):
            rep['state'][key] = attempt(key, lambda: bool(ch.get_editor_property(key)))[1]
        for key in ('synthesized_face_textures', 'body_textures'):
            rep['state'][key] = attempt(key, lambda: len(ch.get_editor_property(key)))[1]

        # 1. Unbaked: the baking options live on the editor pipeline of the character's collection.
        out = rep['unbaked']
        ok, pipeline = attempt('pipeline', lambda: ch.get_editor_property('internal_collection').get_pipeline())
        editor_pipeline = None
        if pipeline is not None:
            out['pipeline'] = names(pipeline)
            for getter in ('get_editor_pipeline', 'get_mutable_editor_pipeline'):
                if hasattr(pipeline, getter):
                    editor_pipeline = attempt(getter, getattr(pipeline, getter))[1]
                    break
        target = editor_pipeline or pipeline
        switched = []
        for group in ('face_material_baking_options', 'body_material_baking_options'):
            ok, options = attempt(group, lambda: target.get_editor_property(group)) if target is not None else (False, None)
            if options is None:
                continue
            out[group] = names(options)
            for n in out[group]:
                if 'bake' in n.lower():
                    try:
                        if isinstance(options.get_editor_property(n), bool):
                            options.set_editor_property(n, False)
                            switched.append('%s.%s' % (group, n))
                    except Exception:
                        pass
            attempt('write ' + group, lambda: target.set_editor_property(group, options))
        out['switched_off'] = switched
        out['build'] = build(ch, sub, TRIAL_PATH + '/Unbaked') if switched else 'not tried: no bake switch was found; the names above say what there is'

        # 2. Override: Epic's page says custom override materials are applied as they are and baking does not run.
        out = rep['override']
        ok, skin = attempt('skin_settings', lambda: ch.get_editor_property('skin_settings'))
        if skin is not None:
            ok, tmo = attempt('texture_material_overrides', lambda: skin.get_editor_property('texture_material_overrides'))
            if tmo is not None:
                out['offers'] = names(tmo)
                ok, rows = attempt('material_overrides', lambda: tmo.get_editor_property('material_overrides'))
                if rows is not None:
                    out['material_overrides'] = {n: names(attempt(n, lambda: rows.get_editor_property(n))[1] or object())[:30]
                                                 for n in ('skin', 'body', 'teeth_and_eyes') if hasattr(rows, n)}
                done = attempt('switch on', lambda: (tmo.set_editor_property('enable_material_overrides', True),
                                                     tmo.set_editor_property('inherit_ui_params_and_src_textures', True),
                                                     skin.set_editor_property('texture_material_overrides', tmo),
                                                     sub.commit_skin_settings(ch, skin)))[0]
                out['build'] = build(ch, sub, TRIAL_PATH + '/Override') if done else 'not tried: the switch was refused'

        # 3. Geometry: no build. Epic's reference asks only that the character be valid and open for editing.
        out = rep['geometry']

        def export():
            p = unreal.MetaHumanGeometryExportParams()
            p.set_editor_property('project_path', TRIAL_PATH + '/Geometry')
            for n in ('head_skeletal_mesh', 'body_skeletal_mesh', 'full_body_skeletal_mesh'):
                p.set_editor_property(n, True)
            p.set_editor_property('overwrite_existing_assets', True)
            unreal.MetaHumanCharacterExportBlueprintLibrary.export_geometry(ch, p)
        out['ran_without_error'] = attempt('export_geometry', export)[0]
        made = blueprints(TRIAL_PATH + '/Geometry')
        out['made'], out['worked'] = made[:40], any('(SkeletalMesh)' in m for m in made)
        if rep['state'].get('synthesized_face_textures'):
            ok, tex = attempt('face textures', lambda: ch.get_editor_property('synthesized_face_textures'))
            out['face_textures_here'] = sorted(str(k) for k in (tex or {}))
    finally:
        attempt('close', lambda: sub.remove_object_to_edit(ch))
    attempt('save trial folder', lambda: eal.save_directory(TRIAL_PATH, False, True))
    if rep['unbaked'].get('build', {}) and isinstance(rep['unbaked']['build'], dict) and rep['unbaked']['build']['worked']:
        rep['next'] = 'unbaked works: place the trial Blueprint by FIGURES in place_characters.py, take the interview picture and measure the frame (unbaked skin costs GPU time)'
    elif isinstance(rep['override'].get('build'), dict) and rep['override']['build']['worked']:
        rep['next'] = 'override works: look at the trial figure; if the skin is right, the same switch can go into the recipe'
    elif rep['geometry'].get('worked'):
        rep['next'] = 'only bare meshes without the download: hair, clothes and skin materials would all have to be made (docs/CHARACTERS.md section 10)'
    else:
        rep['next'] = 'no route without the download on this engine: the question goes back to Jacob (docs/CHARACTERS.md section 10)'


try:
    trial()
except Exception as e:
    rep['warnings'].append('stopped: %s' % str(e)[:200])
finally:
    globals().pop('ONLY', None)

json.dumps(rep)
