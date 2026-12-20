# M5: locked exposure and a light grade for each outdoor space, from one table. Spec: docs/LIGHTING.md.
# The parlor and the global grade belong to dress_parlor.py (PPV_Parlor, PPV_Global); the study's volume
# belongs to whoever builds the study. This script adds the rest, in the outliner folder Post/.
# Run: villa_kit.py + this file, through unreal-mcp execute_python. Idempotent. Adds no light.
# All numbers are first guesses made without the editor: tune them here, by screenshot.
open_level()
clear('Post')
SAVE = globals().get('SAVE', True)
V4 = unreal.Vector4
# name: (x0, y0, z0, x1, y1, z1, exposure bias, blend cm, grade)
# Bias: higher is brighter. Parlor -2.6, terrace -2.2 (global). Darker places open up, as eyes do.
ROOM_POST = {
    # Moonlit only. Opened up by 0.7 stop over the terrace so the lemons and the white path read; shadows pushed to blue.
    'LemonWalk': (1430, 400, -20, 3290, 850, 420, -1.5, 300.0, {
        'color_saturation': V4(0.95, 0.97, 1.05, 1.0), 'color_gain_shadows': V4(0.90, 0.95, 1.12, 1.0), 'vignette_intensity': 0.45}),
    # The steps and landing: no light of their own, a little spill from the parlor behind.
    'GardenSteps': (-1100, 270, -200, -660, 830, 320, -1.8, 200.0, {
        'color_gain_shadows': V4(0.92, 0.96, 1.10, 1.0), 'vignette_intensity': 0.40}),
    # The jetty: one oil lantern and the moon on the water. The widest exposure in the game, so Capri's lights bloom.
    'Jetty': (-10200, 11800, -3100, -7800, 15000, -2200, -1.2, 400.0, {
        'bloom_intensity': 0.9, 'color_gain_shadows': V4(0.90, 0.95, 1.12, 1.0), 'vignette_intensity': 0.50, 'film_grain_intensity': 0.30}),
}
if not globals().get('BUILD_JETTY_SET', False):
    ROOM_POST.pop('Jetty')   # held back with the jetty set: see vista_values.py
for name, (x0, y0, z0, x1, y1, z1, bias, blend, grade) in ROOM_POST.items():
    # priority 0.5: above the global grade (0), below the rooms (PPV_Parlor and PPV_Study are 1), so a
    # blend edge that reaches a room's corner can never pull that room's exposure
    exposure_volume('Post_' + name, x0, y0, z0, x1, y1, z1, bias, 0.5, 'Post', blend, grade)
if SAVE:
    les.save_current_level()
report('post', volumes=sorted(ROOM_POST.keys()), exposure={k: v[6] for k, v in ROOM_POST.items()})
