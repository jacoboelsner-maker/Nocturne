# Tuning values for build_vista.py (prepend after villa_kit.py). Defaults are untested in the editor.
SAVE = True
# The jetty, Capri and the jetty's opening and dawn marks. Kept for reference, not built
# (ROOMS.md section 4, item 7: the jetty is not shown, so this stays False). build_room_post.py reads the same switch for Post_Jetty.
BUILD_JETTY_SET = globals().get('BUILD_JETTY_SET', False)
VISTA_LAMP_SCALE = 1.0      # the one jetty lantern
CAPRI_LIGHTS = 80           # points of light on Capri
CAPRI_LIGHT_SIZE = 420.0    # cm; a pixel or two wide at 2 km on a 1080p screen. Bloom does the rest
BOAT_LAMP_SIZE = 140.0      # cm; oversized on purpose so a lamp a kilometre out does not shimmer below one pixel
FISHING_BOATS = 6           # lampare: night fishing boats with a bright lamp at the bow
