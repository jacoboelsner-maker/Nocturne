# Tuning values for beauty_pass.py (prepend after villa_kit.py and beauty_shapes.py). Nothing here has been seen
# in the editor: every number is a first guess to tune by screenshot (docs/BEAUTY.md, section 5).
SAVE = True
REMAKE = ()                 # names of SM_Beauty_* meshes to write and import again, e.g. ('SM_Beauty_Curtain',)
BUILD_STARS = True          # the star dome, labelled Stars. place_night.py tags it and the night's data hides it at 05:20
STARS_BRIGHT = 1.4          # how bright the stars are; the sky is exposed for a moonlit night, so start low
STARS_FLIP_V = False        # if the stars crowd the horizon instead of the zenith, set True and add 'SM_Beauty_StarDome' to REMAKE
BUILD_DECALS = True         # damp marks on the paving. False if decals look wrong under Lumen
DECAL_OPACITY = 0.45
RUG_TINT = '#C9C4BC'        # multiplies the rug's picture; darker keeps the room's eye on faces
PICTURE_MIRROR = False      # if the pictures come in left to right reversed, set True
PICTURE_FLIP = False        # if they come in upside down, set True
BOUGAINVILLEA = True
# Exact asset paths, when the search by name picks the wrong mesh or finds none. A value of '' switches a piece off.
BEAUTY_ASSETS = {
    'lavender': None,       # Megaplants Lavender (in the project, unused): any StaticMesh with "lavender" in its path
    'agave': None,          # Mediterranean Vegetation: Plant Pack I, if Jacob adds it: any StaticMesh with "agave" in its path
    'palm': 'Potted_Tree/PottedTree',     # the Fab potted tree (reads as bamboo; right for a parlor corner)
    'shrub': '/Game/GV_FreeShrubsPack/Meshes/Shrubs/Wind/Shrub_C/GV_Vol7_Shrub_C_full_type1',
    'lemon': '/Game/Fab/Megascans/3D/Lemon_th5jddwva/Medium/th5jddwva_tier_2/StaticMeshes/th5jddwva_tier_2',
}
FAB_YAW.update({})
