# M3: curved architecture meshes made with Geometry Script, saved under /Game/Nocturne/Environment.
# Each mesh is drawn as a 2D outline (x across, z up) and extruded through the wall thickness (y).
# Local origin: centre of the door opening at floor level, on the wall's north face.
# Idempotent (existing assets are replaced). Run through unreal-mcp execute_python.
import json, math

ENV = '/Game/Nocturne/Environment'
P = unreal.GeometryScript_Primitives
eal = unreal.EditorAssetLibrary
out = {}

def arc(cx, cz, r, a0, a1, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def extrude(name, outline, depth):
    # outline: (x, z) points, counter-clockwise seen from the north (-y) side
    # With a +90 roll the outline's y axis points down and the extrusion runs south (+y),
    # so the outline is fed as (x, -z) in reverse order to stay counter-clockwise.
    dm = unreal.DynamicMesh()
    pts = [unreal.Vector2D(x, -z) for (x, z) in outline]
    pts.reverse()
    t = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(roll=90.0, pitch=0, yaw=0), unreal.Vector(1, 1, 1))
    P.append_simple_extrude_polygon(dm, unreal.GeometryScriptPrimitiveOptions(), t, pts, depth, 0, True, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    box = unreal.GeometryScript_MeshQueries.get_mesh_bounding_box(dm)
    unreal.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
    path = '%s/%s' % (ENV, name)
    if eal.does_asset_exist(path):
        sm = unreal.load_asset(path)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        opts = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        sm, outcome = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
    eal.save_asset(path)
    out[name] = 'x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f' % (box.min.x, box.max.x, box.min.y, box.max.y, box.min.z, box.max.z)

H = 400.0
# Wall above a 160-wide arched opening: spring line at 180, crown at 260
extrude('SM_ArchWall_160', arc(0, 180, 80, 180, 0) + [(80, H), (-80, H)], 30.0)
# The painted wooden frame that lines the arch (6 thick), slightly deeper than the wall
extrude('SM_ArchFrame_160', arc(0, 180, 80, 0, 180) + arc(0, 180, 74, 180, 0), 34.0)
# Fanlight glazing bars: a thin half-ring and three spokes are approximated by a smaller half-ring
extrude('SM_ArchFanlight_Ring', arc(0, 180, 40, 0, 180) + arc(0, 180, 37, 180, 0), 4.0)

# Turned stone baluster, 65 tall, revolved from a profile (radius, height)
def revolve(name, profile, steps=20):
    dm = unreal.DynamicMesh()
    pts = [unreal.Vector2D(r, h) for (r, h) in profile]
    P.append_revolve_path(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), pts, unreal.GeometryScriptRevolveOptions(), steps, True)
    box = unreal.GeometryScript_MeshQueries.get_mesh_bounding_box(dm)
    unreal.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
    path = '%s/%s' % (ENV, name)
    if eal.does_asset_exist(path):
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, unreal.load_asset(path), unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, unreal.GeometryScriptCreateNewStaticMeshAssetOptions())
    eal.save_asset(path)
    out[name] = 'x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f' % (box.min.x, box.max.x, box.min.y, box.max.y, box.min.z, box.max.z)

revolve('SM_Baluster_65', [(5.5, 0), (5.5, 4), (3.6, 6), (3.2, 9), (4.6, 14), (6.0, 20), (6.2, 25), (5.2, 32), (3.6, 42), (3.0, 50), (3.4, 54), (4.6, 57), (3.6, 59), (5.5, 61), (5.5, 65)])
json.dumps(out)