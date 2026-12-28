"""Build options set from the build profile and the command line (see character_appender.py)."""

# deferred_loading: the character and stage selects load previews in a background thread
# (extra_imports/DeferredLoad.asm). Off = they load the moment the cursor moves.
DEFERRED_LOADING = True

# --no_clear_images: every 1P clear image becomes blank (the 12 vanilla ones, the rest of
# Remix's and the extra characters'). The game still loads the same files, they are
# just empty (about 5.4 MB).
STRIP_CLEAR_IMAGES = False

# --half_clear_images: 1P clear images stored at half width and height (150x55 per half)
# and drawn with scale 2.0: a quarter of the RGBA16 size, a bit softer.
HALF_CLEAR_IMAGES = False

# rgba16_clear_images off: keep the 1P clear images in their original RGBA32 format (about
# 3.5 MB bigger than the default RGBA16).
RGBA32_CLEAR_IMAGES = False

# --no_dk_rap: the DK Rap song loses its voice instrument (88 samples, 1.2 MB);
# the rest of the song plays as before.
NO_DK_RAP = False

# --no_opening_movie: Remix never plays the intro movie (the N64 logo goes to
# the 1P splash, see Boot.asm), so its MVOpening* files (except the zoom background, see below) are emptied.
NO_OPENING_MOVIE = False

# Vanilla ids of the MVOpening* files (decomp src/relocData 53-74 and 90). 75
# (MVOpeningRunCrash, "Intro Fighters Clash Object") is NOT emptied: Remix's
# SpecialZoom.asm loads it (Render.load_file(0x04B)) as the zoom background of the
# KO / special move zoom.
OPENING_MOVIE_FILE_IDS = list(range(53, 75)) + [90]


# Compression of the files that are stored raw (LZ4.asm / APL.asm decode them in place, with
# almost no stack: files loaded from the small game object threads (fighter animations)
# overflowed the stack when VPK0 or a buffered decoder was used).
#   none  leave the file as it is
#   lz4   fast decode (~9 cycles/byte), about 35% smaller
#   aplib slower decode (~25 cycles/byte, like VPK0), about 48% smaller. Needs a C compiler once.
# Fighter animations load mid-match whenever a fighter changes action, so their decode time
# can cost a frame; the other files load on screen/stage changes.
CODECS = ("none", "vpk0", "lz4", "aplib", "shrinkler")
ANIM_CODEC = "none"
OTHER_CODEC = "none"
# Classes of the other files, most specific first (a file with an animation codec keeps it):
#   images      1P clear / victory images (loaded once, any decode time is fine)
#   characters  every fighter's main / model files: vanilla and Remix (ids from the fighter
#               data structs and File.asm *_MAIN / *_CHARACTER) and the extra characters'
#               (loaded on the character select)
#   stage_headers  every stage's header file (the stage select reloads it on each hover: fast)
#   stages      every other stage file: vanilla stage headers (table at 0xA7D20), Remix's
#               STG_*_HEADER / _STAGE / _BG and the extra stages'
#   non_vs      files the VS menus and matches never load (NON_VS_FILE_IDS and the bio overflow files)
#   large       any other file whose stored size is at least LARGE_FILE_BYTES (stage
#               backgrounds, music banks, ...)
# "none" keeps a VPK0 file as it is; a raw file with none stays raw (bigger ROM).
CLASS_CODEC = {"images": "none", "characters": "none", "stage_headers": "none", "stages": "none",
               "non_vs": "none", "large": "none"}
# 1P icons, 1P nameplates, title screen logo, Remix credits, data screen bios, data screen names /
# works / special attacks. Files that are stored as VPK0 in the base ROM are left alone.
NON_VS_FILE_IDS = (0x000B, 0x000C, 0x00A7, 0x0DF1, 0x10F5, 0x10F6)
LARGE_FILE_BYTES = 131072
LZ4_MIN_BYTES = 0          # smallest file that is compressed (1024 when any codec is on)
APLIB = False              # some group uses aPLib


# stage_display_lists: (profiles / --optimize_*_stage_dls) lossless display list cleanup
# (stage/displaylist.py), per group of stages
OPTIMIZE_EXTRA_STAGE_DLS = True
OPTIMIZE_REMIX_STAGE_DLS = True
OPTIMIZE_VANILLA_STAGE_DLS = True


def set_flags(strip_clear_images=False, no_dk_rap=False,
              no_opening_movie=False, half_clear_images=False, rgba32_clear_images=False,
              animations="none",
              other_files="none", image_files="none", character_files="none", stage_files="none", stage_header_files="none",
              large_files="none", large_file_bytes=131072, deferred_loading=True,
              non_vs_files="none", optimize_extra_stage_dls=True,
              optimize_remix_stage_dls=True, optimize_vanilla_stage_dls=True) -> None:
    global OPTIMIZE_EXTRA_STAGE_DLS, OPTIMIZE_REMIX_STAGE_DLS, OPTIMIZE_VANILLA_STAGE_DLS
    OPTIMIZE_EXTRA_STAGE_DLS = bool(optimize_extra_stage_dls)
    OPTIMIZE_REMIX_STAGE_DLS = bool(optimize_remix_stage_dls)
    OPTIMIZE_VANILLA_STAGE_DLS = bool(optimize_vanilla_stage_dls)
    global DEFERRED_LOADING
    global STRIP_CLEAR_IMAGES, NO_DK_RAP, NO_OPENING_MOVIE, LZ4_MIN_BYTES, APLIB, HALF_CLEAR_IMAGES, RGBA32_CLEAR_IMAGES
    global ANIM_CODEC, OTHER_CODEC, CLASS_CODEC, LARGE_FILE_BYTES
    DEFERRED_LOADING = bool(deferred_loading)
    RGBA32_CLEAR_IMAGES = bool(rgba32_clear_images)
    HALF_CLEAR_IMAGES = bool(half_clear_images)
    STRIP_CLEAR_IMAGES = bool(strip_clear_images)
    NO_DK_RAP = bool(no_dk_rap)
    NO_OPENING_MOVIE = bool(no_opening_movie)
    ANIM_CODEC = animations
    OTHER_CODEC = other_files
    CLASS_CODEC = {"images": image_files, "characters": character_files, "stage_headers": stage_header_files,
                   "stages": stage_files, "non_vs": non_vs_files,
                   "large": large_files}
    LARGE_FILE_BYTES = int(large_file_bytes)
    used = {ANIM_CODEC} | {OTHER_CODEC} | set(CLASS_CODEC.values())
    LZ4_MIN_BYTES = 1024 if used - {"none"} else 0
    APLIB = "aplib" in used
