# Tuning values for build_study.py (prepend after villa_kit.py). Defaults are untested in the editor:
# nothing here has been seen in Unreal yet. Tune by eye against Look A, then commit the numbers.
SAVE = True                 # save the level at the end
STAND_INS = True            # simple stand-ins for the body and the clue objects (folder Study/StandIns)
STUDY_DOORS_OPEN = False    # False: before reveal R1 (doors shut but unlatched, Gate_Study_R1 blocks). True: after R1.
STUDY_DOOR_AJAR = 5.0       # degrees the east leaf stands off its frame while "shut" (clue C11: unlatched)
EXPOSURE_STUDY = -2.4       # locked exposure in the study (parlor is -2.6, terrace -2.2)
STUDY_LAMP_SCALE = 1.0      # multiplies both study lights
USE_FAB_DESK = True         # use the free Antique Desk when installed; False keeps the walnut desk built from shapes
USE_FAB_BOOKCASE = True     # same for the Antique Bookcase
DESK_H = 78.0               # height the Fab desk is scaled to
YAW_DESK = 0.0              # turn the Fab desk until the sitter's side faces north
YAW_BOOKCASE = 0.0          # turn the Fab bookcase until its front faces west
YAW_CARD_CHAIR = 0.0        # same value as YAW_CHAIR in dress_parlor_values.py
YAW_DESK_LAMP = 0.0
YAW_MANTEL_CLOCK = 0.0      # front to the south
# Full asset path of a see-through glass material from the installed Advanced Glass Material Pack.
# None leaves the door frames empty, which reads as clean glass at night and lets the moon in.
GLASS_MATERIAL = None
FAB_YAW.update({})
