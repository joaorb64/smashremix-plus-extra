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


# --lz4[=BYTES]: every still-uncompressed file of at least BYTES (default 1024)
# gets LZ4 (LZ4.asm decodes it in game; fast enough
# for animations). Files are decoded in place in their destination buffer, with
# almost no stack: compressed files loaded from the small game object threads
# (fighter animations) overflowed the stack when VPK0 or a buffered decoder was used.
LZ4_MIN_BYTES = 0
# --aplib: with --lz4, files aPLib packs smaller than LZ4 use aPLib (APL.asm decodes it;
# about 20% smaller than LZ4, ~2.5x its decode time). Needs a C compiler once (tools/apultra).
APLIB = False


def set_flags(strip_clear_images=False, no_dk_rap=False,
              no_opening_movie=False, lz4=0, aplib=False,
              half_clear_images=False, rgba32_clear_images=False) -> None:
    global STRIP_CLEAR_IMAGES, NO_DK_RAP, NO_OPENING_MOVIE, LZ4_MIN_BYTES, APLIB, HALF_CLEAR_IMAGES, RGBA32_CLEAR_IMAGES
    RGBA32_CLEAR_IMAGES = bool(rgba32_clear_images)
    HALF_CLEAR_IMAGES = bool(half_clear_images)
    STRIP_CLEAR_IMAGES = bool(strip_clear_images)
    NO_DK_RAP = bool(no_dk_rap)
    NO_OPENING_MOVIE = bool(no_opening_movie)
    LZ4_MIN_BYTES = int(lz4 or 0)
    APLIB = bool(aplib)
