"""Build options set from the command line (see character_appender.py)."""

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
CODECS = ("none", "lz4", "aplib")
ANIM_CODEC = {"vanilla": "none", "remix": "none", "extra": "none"}
OTHER_CODEC = "none"
LZ4_MIN_BYTES = 0          # smallest file that is compressed (1024 when any codec is on)
APLIB = False              # some group uses aPLib


def set_flags(strip_clear_images=False, no_dk_rap=False,
              no_opening_movie=False, half_clear_images=False, rgba32_clear_images=False,
              vanilla_animations="none", remix_animations="none", extra_animations="none",
              other_files="none") -> None:
    global STRIP_CLEAR_IMAGES, NO_DK_RAP, NO_OPENING_MOVIE, LZ4_MIN_BYTES, APLIB, HALF_CLEAR_IMAGES, RGBA32_CLEAR_IMAGES
    global ANIM_CODEC, OTHER_CODEC
    RGBA32_CLEAR_IMAGES = bool(rgba32_clear_images)
    HALF_CLEAR_IMAGES = bool(half_clear_images)
    STRIP_CLEAR_IMAGES = bool(strip_clear_images)
    NO_DK_RAP = bool(no_dk_rap)
    NO_OPENING_MOVIE = bool(no_opening_movie)
    ANIM_CODEC = {"vanilla": vanilla_animations, "remix": remix_animations, "extra": extra_animations}
    OTHER_CODEC = other_files
    used = set(ANIM_CODEC.values()) | {OTHER_CODEC}
    LZ4_MIN_BYTES = 1024 if used - {"none"} else 0
    APLIB = "aplib" in used
