# Tuned lighting values for dress_parlor.py (prepend to the script). Tuned by eye against Look A on 2026-12-19.
MOON_LUX = 1.2
SKY_INTENSITY = 1.0
LAMP_SCALE = 0.7
EXPOSURE_PARLOR = -2.6
EXPOSURE_TERRACE = -2.2
WHITE_TEMP = 5000.0
# The shaded lamps (D52, docs/LIGHTING.md "The shaded lamps"). Candelas are before LAMP_SCALE. Angles are the
# light's own: pitch below level is negative, yaw is the way it shines (+x east, +y south).
LAMP_KEYS = {'Lamp_NE': (75.0, -12.0, 140.0),      # name: (candelas, pitch, yaw); into the room, toward Lucia on the sofa
             'Lamp_SW': (36.0, -12.0, -30.0)}      # lower: Nico stands 1.3 m from it
LAMP_KEY_CONE = (50.0, 75.0)                       # inner and outer half angle, degrees
LAMP_GLOW_CD = 10.0                                # the wall beside the shade; 45 cm away, so keep it small
DESK_LAMP_CD = 9.0                                 # 26 cm above the desk: more than this burns a white paper under it
DESK_LAMP_AIM = (-75.0, 90.0)
DESK_LAMP_CONE = (30.0, 60.0)
SCONCE_KEY_CD = 15.7           # was 24: at 239 cm and head height it burnt out Enzo's white hair in his close-up (PC, 2026-12-21); 11 cd after LAMP_SCALE
SCONCE_AIM = (-35.0, 90.0)
SCONCE_CONE = (40.0, 75.0)
SCONCE_GLOW_CD = 1.2                               # 22 cm from the wall
LANTERN_LIGHT_Y = 462.0
BLOOM = 0.45                                       # was 0.6: with no threshold every bright patch spread a haze

# Fab furniture: yaw that turns each mesh's front to +X, and the trolley height
YAW_ARMCHAIR = -90.0
YAW_LOUNGER = 0.0
YAW_CART = 0.0
YAW_LAMP = 0.0
YAW_RADIO = 0.0
TROLLEY_H = 80.0
YAW_SOFA = -90.0
DECANTER_Z = 80.0
YAW_CLOCK = 0.0
FLAME_SCALE = 1.0
TERRACE_POTS = [(-560, 470), (-560, 840), (560, 470), (1000, 860)]
LEMON_SHRUBS = ['A', 'C', 'D', 'B']
LEMON_TREE_H = 190.0
YAW_CHAIR = 0.0
YAW_CARDTABLE = 0.0
YAW_DESK = 0.0
DESK_H = 78.0
YAW_BOOKCASE = 0.0
YAW_MANTELCLOCK = 90.0
BOOK_Y = -372.0
YAW_BOOK = 0.0
