# After run_body.ps1: frames each interview close-up on the face as it is IN PLAY. frame_interviews.py measures the
# figure in the editor, where Lucia and Enzo still stand in their build pose, so with the bodies seated it aims a
# head too high and the face sits behind the words panel. This plays the level, opens each interview, reads the
# eyes and the camera, stops, then levels each InterviewCam and frames it by INTERVIEW_FRAME below (the same rule as
# frame_interviews.py). Run in the editor; safe to run again.
import asyncio
import math
# The interview view (D63), kept equal in frame_interviews.py (a test compares them). The words panel's top sits about
# panel_top down the picture with a two-line answer; show_below cm under the eyes, the hands' line (Enzo's lighter on
# the baize, C14 and his tell; Nico's rubbed fingertips, his tell), must be above it, with head_room cm above the eyes
# and the eyes eyes_down from the top. Every camera stands dist cm from the eyes (CAMERA.md's Close distance), so the
# lens comes out the same for all three (about 50 degrees, 38 mm equivalent) and nobody is framed bigger. Until
# 2026-12-22 the eyes sat a quarter down at a 42 degree lens from 1.2 to 1.7 m: both tells were behind the panel.
# A 21:9 screen shows less height (the lens holds its width): 16:9 is the game's aspect (STYLE.md 5).
INTERVIEW_FRAME = {'dist': 205.0, 'eyes_down': 0.15, 'panel_top': 0.58, 'show_below': 46.0, 'head_room': 16.0, 'aspect': 16.0 / 9.0}


def interview_lens():
    """The interview view (D63): the lens (horizontal degrees) and how far below the eyes the camera sits, the
    camera standing INTERVIEW_FRAME['dist'] cm from the eyes in plan. The same for all three suspects."""
    k = INTERVIEW_FRAME
    dist = k['dist']
    half_v = k['show_below'] / ((k['panel_top'] - k['eyes_down']) * 2.0 * dist)        # tan of half the vertical view
    eyes_down = max(k['eyes_down'], k['head_room'] / (2.0 * dist * half_v))
    if eyes_down > k['eyes_down']:                                                     # the head needs more room: widen to keep the hands
        half_v = k['show_below'] / ((k['panel_top'] - eyes_down) * 2.0 * dist)
    fov = 2.0 * math.degrees(math.atan(half_v * k['aspect']))
    return fov, dist * half_v * (1.0 - 2.0 * eyes_down)


def place_camera(eye_x, eye_y, cam_x, cam_y):
    """The camera moved along its own line to the eyes until it stands INTERVIEW_FRAME['dist'] cm from them (x, y)."""
    d = math.hypot(cam_x - eye_x, cam_y - eye_y) or 1.0
    k = INTERVIEW_FRAME['dist'] / d
    return eye_x + (cam_x - eye_x) * k, eye_y + (cam_y - eye_y) * k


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
    seen[name] = (ez - sus.get_actor_location().z, ((cl.x - ex) ** 2 + (cl.y - ey) ** 2) ** 0.5, ex, ey)
    sus.call_method('EndInterview'); await asyncio.sleep(1.5)
les.editor_request_end_play(); await asyncio.sleep(3.0)
out = {}
for a in eas.get_all_level_actors():
    name = a.get_actor_label()[8:] if a.get_actor_label().startswith('Suspect_') else None
    if name in seen:
        eyes, dist, ex, ey = seen[name]
        cam = [c for c in a.get_components_by_class(unreal.CameraComponent) if str(c.get_name()) == 'InterviewCam'][0]
        rot = cam.get_editor_property('relative_rotation')
        fov, drop = interview_lens()
        here = cam.get_world_location()
        nx, ny = place_camera(ex, ey, here.x, here.y)
        cam.set_editor_property('field_of_view', fov)
        cam.set_world_location(unreal.Vector(nx, ny, a.get_actor_location().z + eyes - drop), False, True)
        cam.set_relative_rotation(unreal.Rotator(roll=0, pitch=0, yaw=rot.yaw), False, True)
        out[name] = {'eyes_cm': round(eyes), 'camera_cm': round(eyes - drop), 'distance_was_cm': round(dist),
                     'distance_cm': INTERVIEW_FRAME['dist'], 'lens_deg': round(fov, 1)}
les.save_current_level()
str(out)
