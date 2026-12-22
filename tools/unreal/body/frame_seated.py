# After run_body.ps1: frames each interview close-up on the face as it is IN PLAY. frame_interviews.py measures the
# figure in the editor, where Lucia and Enzo still stand in their build pose, so with the bodies seated it aims a
# head too high and the face sits behind the words panel. This plays the level, opens each interview, reads the
# eyes and the camera, stops, then levels each InterviewCam and sets it so the eyes sit a quarter down the picture
# (the same 0.108 x distance that frame_interviews.py arrives at). Run in the editor; safe to run again.
import asyncio
DROP = 0.108
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if les.is_in_play_in_editor():
    les.editor_request_end_play(); await asyncio.sleep(3.0)
T = unreal.load_asset('/Game/Nocturne/UI/WBP_Title').generated_class()
les.editor_request_begin_play(); w = None
for _ in range(600):
    await asyncio.sleep(0.05); w = ues.get_game_world()
    if w and unreal.GameplayStatics.get_player_pawn(w, 0): break
await asyncio.sleep(2.5)
for t in unreal.WidgetLibrary.get_all_widgets_of_class(w, T, True): t.get_editor_property('BtnBegin').on_clicked.broadcast()
await asyncio.sleep(2.0)
pc = unreal.GameplayStatics.get_player_controller(w, 0); seen = {}
figs = {a.get_actor_label()[3:]: a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_actor_label().startswith('MH_')}
for sus in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class()):
    name = sus.get_actor_label()[8:]
    sus.call_method('BeginInterview', args=(pc,)); await asyncio.sleep(4.0)
    face = [c for c in figs[name].get_components_by_class(unreal.SkeletalMeshComponent) if str(c.get_name()) == 'Face'][0]
    l, r = face.get_socket_location(unreal.Name('FACIAL_L_Eye')), face.get_socket_location(unreal.Name('FACIAL_R_Eye'))
    cam = [c for c in sus.get_components_by_class(unreal.CameraComponent) if str(c.get_name()) == 'InterviewCam'][0]
    cl = cam.get_world_location(); ex, ey, ez = (l.x + r.x) / 2, (l.y + r.y) / 2, (l.z + r.z) / 2
    seen[name] = (ez - sus.get_actor_location().z, ((cl.x - ex) ** 2 + (cl.y - ey) ** 2) ** 0.5)
    sus.call_method('EndInterview'); await asyncio.sleep(1.5)
les.editor_request_end_play(); await asyncio.sleep(3.0)
out = {}
for a in eas.get_all_level_actors():
    name = a.get_actor_label()[8:] if a.get_actor_label().startswith('Suspect_') else None
    if name in seen:
        eyes, dist = seen[name]
        cam = [c for c in a.get_components_by_class(unreal.CameraComponent) if str(c.get_name()) == 'InterviewCam'][0]
        loc = cam.get_editor_property('relative_location'); rot = cam.get_editor_property('relative_rotation')
        cam.set_relative_location(unreal.Vector(loc.x, loc.y, eyes - DROP * dist), False, True)
        cam.set_relative_rotation(unreal.Rotator(roll=0, pitch=0, yaw=rot.yaw), False, True)
        out[name] = {'eyes_cm': round(eyes), 'camera_cm': round(eyes - DROP * dist), 'distance_cm': round(dist)}
les.save_current_level()
str(out)
