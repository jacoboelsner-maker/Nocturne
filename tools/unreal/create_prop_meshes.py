# Makes the modelled parlor props (mantel candelabra, coffee table, radio cabinet) as static meshes
# under /Game/Nocturne/Props, with Geometry Script, from the shapes in prop_shapes.py.
# Run prop_shapes.py + create_prop_meshes.py through unreal-mcp execute_python, then dress_parlor.py.
# Idempotent (existing assets are replaced). dress_parlor.py falls back to the old box props for any mesh missing.
# The revolve and extrude calls are the ones create_meshes.py already uses in the editor (arches, balusters).
# NOT yet run in the editor. The flat extrude along z (slab) is a new use of the extrude call; its outlines run
# counter-clockwise like the ones create_meshes.py feeds, so it should come out right. If a top is inside out,
# set SLAB_REVERSE = True and rerun.
import json

GP = unreal.GeometryScript_Primitives
_eal = unreal.EditorAssetLibrary
SLAB_REVERSE = globals().get('SLAB_REVERSE', False)
made_meshes = {}


def _save(name, dm):
    box = unreal.GeometryScript_MeshQueries.get_mesh_bounding_box(dm)
    unreal.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
    path = '%s/%s' % (PROPS, name)
    if _eal.does_asset_exist(path):
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, unreal.load_asset(path), unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, unreal.GeometryScriptCreateNewStaticMeshAssetOptions())
    _eal.save_asset(path)
    try:
        made_meshes[name] = 'x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % (box.min.x, box.max.x, box.min.y, box.max.y, box.min.z, box.max.z)
    except TypeError:                      # outside the editor there is no real box
        made_meshes[name] = 'made'


for name, profile in REVOLVED.items():
    dm = unreal.DynamicMesh()
    GP.append_revolve_path(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), [unreal.Vector2D(r, h) for (r, h) in profile],
                           unreal.GeometryScriptRevolveOptions(), 28, True)
    _save(name, dm)

for name, (outline, thick) in SLABS.items():
    dm = unreal.DynamicMesh()
    pts = [unreal.Vector2D(x, y) for (x, y) in outline]
    if SLAB_REVERSE:
        pts.reverse()
    GP.append_simple_extrude_polygon(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), pts, thick, 0, True, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    _save(name, dm)

for name, (outline, depth) in EXTRUDED.items():
    # as create_meshes.py: with a +90 roll the outline's y axis points down and the extrusion runs south (+y)
    dm = unreal.DynamicMesh()
    pts = [unreal.Vector2D(x, -z) for (x, z) in outline]
    pts.reverse()
    t = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(roll=90.0, pitch=0, yaw=0), unreal.Vector(1, 1, 1))
    GP.append_simple_extrude_polygon(dm, unreal.GeometryScriptPrimitiveOptions(), t, pts, depth, 0, True, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    _save(name, dm)

json.dumps({'folder': PROPS, 'meshes': made_meshes, 'then_run': 'dress_parlor_values.py + dress_parlor.py, then the room scripts'})
