"""Small RGBA16 surface contract and F3DEX2 texture commands.

The command fields follow the SDK's gDPLoadTextureBlock / gDPSetTile macros.
Pixel data is linear, top row first; the RDP load command performs TMEM's
odd-row transfer. This module has no Blender or image-library dependency.

References: Nintendo gDPLoadTextureBlock and gDPSetAlphaCompare manuals at
https://ultra64.ca/files/documentation/online-manuals/man/n64man/gdp/
and the existing cutout sequence in smashremix/src/Render.asm.
"""
from __future__ import annotations

import hashlib
import math


def validate_texture(texture):
    """Validate one native surface and return its deterministic dedup key."""
    width, height = texture.get("width"), texture.get("height")
    if (type(width) is not int or type(height) is not int or
            not 4 <= width <= 1024 or width % 4 or not 1 <= height <= 1024 or
            width * height * 2 > 4096):
        raise ValueError("RGBA16 texture dimensions need aligned rows and at most 4096 bytes of TMEM")
    line = width // 4
    dxt = (2048 + line - 1) // line
    # SDK Programming Manual 13.9 / Appendix A: rounded reciprocal strides
    # can advance the odd-row swizzle one word early on narrow NPOT images.
    if any(word * dxt // 2048 != word // line for word in range(line * height)):
        raise ValueError("Texture dimensions exceed the native LoadBlock DXT line limit")
    pixels = texture.get("rgba16")
    if not isinstance(pixels, bytes) or len(pixels) != width * height * 2:
        raise ValueError("RGBA16 texture byte count differs from its dimensions")
    extension, filtering = texture.get("extension"), texture.get("filter")
    if extension not in ("EXTEND", "REPEAT"):
        raise ValueError("Texture extension must be EXTEND or REPEAT")
    if extension == "REPEAT" and (width & (width - 1) or height & (height - 1)):
        raise ValueError("Repeating native textures require power-of-two dimensions; use EXTEND")
    if filtering not in ("Closest", "Linear"):
        raise ValueError("Texture filter must be Closest or Linear")
    alpha = texture.get("alpha")
    if type(alpha) is not bool:
        raise ValueError("Texture alpha must declare opaque or binary cutout")
    if not alpha and any(not value & 1 for value in pixels[1::2]):
        raise ValueError("Opaque texture contains transparent RGBA16 pixels")
    return (width, height, extension, filtering, alpha, hashlib.sha256(pixels).hexdigest())


def pack_uv(uv, texture):
    if len(uv) != 2 or not all(math.isfinite(value) for value in uv):
        raise ValueError("Texture UV coordinates must be finite pairs")
    values = (round(uv[0] * texture["width"] * 32),
              round((1 - uv[1]) * texture["height"] * 32))
    if any(not -32768 <= value <= 32767 for value in values):
        raise ValueError("Texture UV coordinate exceeds native signed-16 range")
    return values


def texture_commands(texture, offset):
    """Return a texture load; caller must relocate the FD command operand."""
    width, height, extension, filtering, alpha, _ = validate_texture(texture)
    if type(offset) is not int or offset < 0 or offset % 8:
        raise ValueError("Texture address must be nonnegative and 64-bit aligned")
    line = width // 4  # RGBA16 texels per 64-bit TMEM word
    mask_s = width.bit_length() - 1 if extension == "REPEAT" else 0
    mask_t = height.bit_length() - 1 if extension == "REPEAT" else 0
    clamp = 2 if extension == "EXTEND" else 0
    tile_modes = clamp << 18 | mask_t << 14 | clamp << 8 | mask_s << 4
    size = ((width - 1) * 4) << 12 | (height - 1) * 4
    commands = [
        (0xE7000000, 0),
        (0xE3001001, 0),  # G_TT_NONE, no inherited CI palette interpretation
        (0xE3001201, 0x2000 if filtering == "Linear" else 0),
        (0xE3000F00, 0),  # G_TL_TILE
        (0xE2001E01, 1 if alpha else 0),  # G_AC_THRESHOLD / G_AC_NONE
    ]
    if alpha:
        commands.append((0xF9000000, 128))  # threshold against blend alpha
    commands.extend([
        (0xD7000002, 0xFFFFFFFF),
        (0xFD100000, offset // 4),
        (0xF5100000, 0x07000000 | tile_modes),
        (0xE6000000, 0),
        (0xF3000000, 0x07000000 | (width * height - 1) << 12 | ((2048 + line - 1) // line)),
        (0xE7000000, 0),
        (0xF5100000 | line << 9, tile_modes),
        (0xF2000000, size),
        # In a two-cycle engine pass, TEXEL0 in the last cycle addresses the
        # next tile. Mirror its descriptor so both cycles sample this image.
        (0xF5100000 | line << 9, 0x01000000 | tile_modes),
        (0xF2000000, 0x01000000 | size),
    ])
    return commands
