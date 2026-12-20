# The examine view's caption (Inspection System Pro's own menu) did not wrap: a long line ran off both
# sides of the screen. Turns wrapping on, centred, with side padding. Changes a Fab asset in the project.
import json
out = {}
for nm in ('WBP_ItemInspectionMenu', 'WBP_SceneInspectionMenu'):
    path = '/Game/InspectionSystemPro/Blueprints/UI/Menu/' + nm
    wbp = unreal.load_asset(path)
    w = unreal.find_object(None, '%s.%s:WidgetTree.InspectionSubtitle' % (path, nm))
    if w is None:
        out[nm] = 'caption not found'; continue
    w.set_editor_property('auto_wrap_text', True)
    w.set_editor_property('justification', unreal.TextJustify.CENTER)
    f = w.get_editor_property('font'); size = f.get_editor_property('size')
    if size > 20:
        f.set_editor_property('size', 20); w.set_editor_property('font', f)
    s = w.slot
    try:
        s.set_padding(unreal.Margin(160.0, 10.0, 160.0, 10.0))
    except Exception as e:
        out[nm + '_pad'] = str(e)[:80]
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    unreal.EditorAssetLibrary.save_loaded_asset(wbp)
    out[nm] = 'wrap on, font %s -> %s' % (size, min(size, 20))
json.dumps(out)