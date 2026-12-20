# Tuning values for build_study.py (prepend after dress_parlor_values.py). These are the numbers the study
# in the level was built with on 2026-12-20; build_study.py falls back to the same numbers without this file.
SAVE = True                  # save the level at the end
STUDY_LAMP_CD = 11.0         # the desk lamp, candelas, before LAMP_SCALE (0.7, dress_parlor_values.py)
STUDY_FILL_CD = 5.0          # a soft, shadowless glow so the bookcases read; the only other light in the room
EXPOSURE_STUDY = -2.6        # locked exposure, the same as the parlor
YAW_STUDY_CHAIR = 90.0       # Arturo's chair, north of the desk
YAW_STUDY_ARMCHAIR = 135.0   # the visitor's armchair
YAW_STUDY_LAMP = 180.0
# Move a clue without editing the script: {'C06': (x, y, z)}. Empty: every clue lies where the level has it.
STUDY_PLACES = {}
# Names of the meshes made by the script to write and import again (they are reused when they exist):
# SM_Study_Sheet, SM_Study_Scarf, SM_Study_BrandyGlass, SM_Study_Cufflink, SM_Study_Shell
REMAKE = ()
