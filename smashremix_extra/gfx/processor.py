"""Extra GFX (particle effects) built from PNG frames.

A GFX lives in its own folder with a config.yaml and its frame PNGs:

- extra_graphics/<Name>/                     -> GFX.<Name>
- extra_characters/<Char>/gfx/<Name>/         -> GFX.<Char>_<Name>
  (only for the characters being built)

config.yaml (every key optional):

    frames: [orb_0.png, orb_1.png]   # default: every *.png in the folder, sorted
    texture:
      format: rgba5551               # rgba5551 | rgba32 | ia8 | i8
      width: 32                      # default: the largest frame, rounded up to a power of 2
      height: 32
    particle:
      lifetime: 60                   # frames
      size: 100.0                    # world units
      velocity: [0, 0, 0]
      gravity: 0.0                   # subtracted from vel y every frame
      friction: 1.0                  # velocity multiplier every frame
      color: [255, 255, 255, 255]    # prim color the texture is multiplied by
    animation:
      frame_duration: 3              # used for frames without their own duration
      sequence: [0, 1, [2, 6], 3]    # frame index or [index, duration]; default: every frame in order
      loop: true                     # false: the particle dies after the last frame
    emit:                            # spawn particles instead of a single one
      fast_ring:
        speed: 45                    # units per frame
        angles: [0, 45, 90, 135, 180, 225, 270, 315]  # degrees, counter-clockwise from right
      slow_cardinals:
        speed: 22.5
        angles: [0, 90, 180, 270]
    base_gfx: 0x1C                   # see below

The GFX is used from a moveset GFX command with GFX.<Name>.ID. A character's
movesets can use a placeholder id instead, mapped in its config.yaml like sounds:

    gfx:
      "1FF": DeathOrb                # GFX commands with id 0x1FF -> GFX.<Char>_DeathOrb.ID
 Remix runs the
ftParamMakeEffect (0x800EABDC) case of the vanilla effect kind base_gfx, with
the particle script it loads swapped for ours (GFX.current_gfx_id). The
default 0x1C (SparkleWhite, Remix's id.EXPLOSION) just plays the script at the
command's joint. Others add their own behaviour, e.g. 0x06 (FlameLR, id.FIRE) =
random offset, velocity away from the facing direction and 1-2x scale.

With emit, the GFX is a burst script that sets each velocity and spawns a copy
of the particle script (bytecode SETVEL + MAKEID), then dies before drawing.

Each frame is centered on a width x height canvas. The build writes the
textures + particle scripts to src/gfx/, registers them in src/GFX.asm and
generates, inside scope GFX:

    scope <Name> {
        constant ID(..)                 // moveset GFX command id
        constant INSTRUCTION_ID(..)
        constant TEXTURE_BLOCK_ID(..)
    }
"""

import glob
import math
import os
import re
import struct

import yaml
from PIL import Image

from smashremix_extra.logger import logger

GFX_ASM = "src/GFX.asm"
GFX_DIR = "src/gfx"

# First ids Remix hands out (see GFX.asm add_gfx / add_gfx_texture_block)
FIRST_GFX_ID = 0x5B
FIRST_INSTRUCTION_ID = 0x76
FIRST_TEXTURE_BLOCK_ID = 0x2E

# format -> (file extension, tile_format, texel size, bytes per texel)
FORMATS = {
    "rgba5551": ("rgba5551", 0, 2, 2),
    "rgba32": ("rgba8888", 0, 3, 4),
    "ia8": ("ia8", 3, 1, 1),
    "i8": ("i8", 4, 1, 1),
}

# Particle bytecode (lbparticle.c)
OP_SETVEL_XYZ = 0x97
OP_MAKEID = 0xB9
OP_SETPRIMBLEND = 0xC0
OP_SETRETURN = 0xFC
OP_RETURN = 0xFD
OP_END = 0xFF
FLAG_GRAVITY = 0x1
FLAG_FRICTION = 0x2

def _pow2(n):
    p = 1
    while p < n:
        p <<= 1
    return p


def _texels(img, fmt):
    out = bytearray()
    raw = img.tobytes()
    for i in range(0, len(raw), 4):
        r, g, b, a = raw[i:i + 4]
        if fmt == "rgba5551":
            v = ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | (1 if a >= 128 else 0)
            out += struct.pack(">H", v)
        elif fmt == "rgba32":
            out += bytes((r, g, b, a))
        elif fmt == "ia8":
            i = (r * 299 + g * 587 + b * 114) // 1000
            out.append((i & 0xF0) | (a >> 4))
        elif fmt == "i8":
            out.append((r * 299 + g * 587 + b * 114) // 1000)
    return out


def _wait(duration, frame):
    """Bytecode: show texture `frame` for `duration` frames."""
    if not 1 <= duration <= 0x1FFF:
        raise ValueError(f"frame duration {duration} must be 1..8191")
    if duration <= 0x1F:
        return bytes((0x40 | duration, frame))
    return bytes((0x60 | (duration >> 8), duration & 0xFF, frame))


def _header(texture_block_id, lifetime, flags, gravity, friction, vel, size):
    """LBScriptHeader (0x30 bytes)."""
    return struct.pack(
        ">HHHHIff3fffff",
        0,                  # generator kind
        texture_block_id,
        1,                  # generator lifetime: emit once
        lifetime,
        flags,
        gravity, friction, *vel,
        0.0, 0.0,           # generator spread
        -1.0,               # generator rate: 1 particle per frame
        size)


def _emit_velocities(emit, folder):
        """Return configured emit velocities, accepting named groups or legacy vectors."""
        if isinstance(emit, dict):
            velocities = []
            for group, settings in emit.items():
                if not isinstance(settings, dict):
                    raise ValueError(f"{folder}: emit group '{group}' must be a mapping")
                try:
                    speed = float(settings["speed"])
                    angles = settings["angles"]
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError(
                        f"{folder}: emit group '{group}' needs speed and angles"
                    ) from exc
                if not isinstance(angles, list) or not angles:
                    raise ValueError(
                        f"{folder}: emit group '{group}' angles must be a non-empty list"
                    )
                for angle in angles:
                    radians = math.radians(float(angle))
                    velocities.append((
                        math.cos(radians) * speed,
                        math.sin(radians) * speed,
                        0.0,
                    ))
            return velocities

        velocities = []
        for velocity in emit:
            if not isinstance(velocity, (list, tuple)) or not 1 <= len(velocity) <= 3:
                raise ValueError(f"{folder}: each emit vector must have 1, 2, or 3 components")
            values = [float(component) for component in velocity]
            velocities.append(tuple(values + [0.0] * (3 - len(values))))
        return velocities


class GFXProcessor:
    def __init__(self, char_folders):
        self.entries = []   # (scope name, folder)
        if os.path.isdir("extra_graphics"):
            for name in sorted(os.listdir("extra_graphics")):
                folder = os.path.join("extra_graphics", name)
                if not name.startswith("_") and os.path.isfile(os.path.join(folder, "config.yaml")):
                    self.entries.append((name, folder))
        for char in char_folders:
            gfx_root = os.path.join("extra_characters", char, "gfx")
            if not os.path.isdir(gfx_root):
                continue
            for name in sorted(os.listdir(gfx_root)):
                folder = os.path.join(gfx_root, name)
                if not name.startswith("_") and os.path.isfile(os.path.join(folder, "config.yaml")):
                    self.entries.append((f"{char}_{name}", folder))

        for scope, _ in self.entries:
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", scope):
                raise ValueError(f"GFX name '{scope}' must be a valid asm identifier")

        # Ids are assigned now (src/GFX.asm must already be in place) so character movesets
        # can be compiled with them before GFX.asm is patched: GFX.<scope>.ID by scope
        self.ids = {}
        self.plan = []      # (scope, folder, texture block id, first gfx number, script count)
        if not self.entries:
            return
        with open(GFX_ASM, encoding="utf-8") as f:
            active = [l.strip() for l in f.read().splitlines() if not l.strip().startswith("//")]
        block_count = sum(1 for l in active if l.startswith("add_gfx_texture_block("))
        gfx_count = sum(1 for l in active if l.startswith(("add_gfx(", "add_ground_effect_gfx(")))
        for scope, folder in self.entries:
            with open(os.path.join(folder, "config.yaml"), encoding="utf-8") as f:
                cfg = yaml.safe_load(f) or {}
            block_count += 1
            texture_block_id = FIRST_TEXTURE_BLOCK_ID + block_count
            if texture_block_id > 0xFF:
                raise ValueError("too many GFX texture blocks (particle texture ids are 8-bit)")
            scripts = 2 if cfg.get("emit") else 1
            self.plan.append((scope, folder, texture_block_id, gfx_count + 1, scripts))
            gfx_count += scripts
            self.ids[scope] = FIRST_GFX_ID + gfx_count
            if self.ids[scope] > 0x1FF:
                raise ValueError("too many GFX (moveset GFX ids are 9-bit)")

    def _build(self, scope, folder, texture_block_id, next_instruction_id):
        """Writes the textures and scripts. Returns the texture block info and the
        scripts to register, in order; the last one is the GFX itself."""
        with open(os.path.join(folder, "config.yaml"), encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}

        frame_files = cfg.get("frames") or sorted(
            os.path.basename(p) for p in glob.glob(os.path.join(folder, "*.png")))
        if not frame_files:
            raise ValueError(f"{folder}: no frame PNGs")
        frames = [Image.open(os.path.join(folder, f)).convert("RGBA") for f in frame_files]

        tex = cfg.get("texture", {}) or {}
        fmt = str(tex.get("format", "rgba5551")).lower()
        if fmt not in FORMATS:
            raise ValueError(f"{folder}: texture.format must be one of {list(FORMATS)}")
        ext, tile_format, tile_size, bpp = FORMATS[fmt]
        width = int(tex.get("width", _pow2(max(im.width for im in frames))))
        height = int(tex.get("height", _pow2(max(im.height for im in frames))))
        if width * height * bpp > 4096:
            raise ValueError(f"{folder}: {width}x{height} {fmt} does not fit in TMEM (4KB)")
        if (width * bpp) % 8:
            raise ValueError(f"{folder}: texture rows must be a multiple of 8 bytes")

        os.makedirs(GFX_DIR, exist_ok=True)
        texture_files = []
        for i, im in enumerate(frames):
            if im.width > width or im.height > height:
                raise ValueError(f"{folder}: frame {frame_files[i]} ({im.width}x{im.height}) "
                                 f"is bigger than the {width}x{height} texture")
            canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            canvas.paste(im, ((width - im.width) // 2, (height - im.height) // 2))
            name = f"extra_{scope.lower()}-{i + 1}.{ext}"
            with open(os.path.join(GFX_DIR, name), "wb") as out:
                out.write(_texels(canvas, fmt))
            texture_files.append(f"gfx/{name}")

        # Particle script
        part = cfg.get("particle", {}) or {}
        lifetime = int(part.get("lifetime", 60))
        size = float(part.get("size", 100.0))
        gravity = float(part.get("gravity", 0.0))
        friction = float(part.get("friction", 1.0))
        vel = [float(v) for v in part.get("velocity", [0, 0, 0])]
        flags = (FLAG_GRAVITY if gravity != 0.0 else 0) | (FLAG_FRICTION if friction != 1.0 else 0)

        anim = cfg.get("animation", {}) or {}
        default_duration = int(anim.get("frame_duration", 3))
        sequence = anim.get("sequence", list(range(len(frames))))
        code = bytearray()
        color = part.get("color")
        if color is not None:
            code += bytes((OP_SETPRIMBLEND | 0xF, 0)) + bytes(int(c) for c in color)  # length 0 = 1 frame
        loop = bool(anim.get("loop", True))
        if loop:
            code.append(OP_SETRETURN)
        for step in sequence:
            idx, duration = (step if isinstance(step, (list, tuple)) else (step, default_duration))
            if not 0 <= int(idx) < len(frames):
                raise ValueError(f"{folder}: animation frame {idx} out of range")
            code += _wait(int(duration), int(idx))
        code.append(OP_RETURN if loop else OP_END)

        scripts = []

        def write_script(suffix, data):
            name = f"extra_{scope.lower()}{suffix}_instructions.bin"
            with open(os.path.join(GFX_DIR, name), "wb") as out:
                out.write(data)
            scripts.append(f"gfx/{name}")

        particle = _header(texture_block_id, lifetime, flags, gravity, friction, vel, size) + code

        emit = cfg.get("emit")
        if not emit:
            write_script("", particle)
        else:
            # The particle gets its own instruction id; the GFX is a burst script spawning copies
            write_script("_particle", particle)
            burst = bytearray()
            for velocity in _emit_velocities(emit, folder):
                burst += bytes((OP_SETVEL_XYZ,)) + struct.pack(">3f", *velocity)
                burst += bytes((OP_MAKEID,)) + struct.pack(">H", next_instruction_id)
            burst.append(OP_END)
            write_script("", _header(texture_block_id, 1, 0, 0.0, 1.0, [0.0] * 3, size) + burst)

        return {
            "texture_files": texture_files,
            "tile_format": tile_format,
            "tile_size": tile_size,
            "width": width,
            "height": height,
            "scripts": scripts,
            "base_gfx": str(cfg.get("base_gfx", "0x1C")),
        }

    def patch_gfx_asm(self):
        """Builds every GFX and registers it in src/GFX.asm, with the ids from __init__."""
        if not self.entries:
            return

        with open(GFX_ASM, encoding="utf-8") as f:
            text = f.read()

        blocks_asm = []
        gfx_asm = []
        for scope, folder, texture_block_id, first_gfx, script_count in self.plan:
            info = self._build(scope, folder, texture_block_id, FIRST_INSTRUCTION_ID + first_gfx)
            assert len(info["scripts"]) == script_count
            base = info["base_gfx"]
            base = base if re.fullmatch(r"(0x)?[0-9A-Fa-f]+", base) else f"id.{base}"

            blocks_asm.append(
                f"    add_gfx_texture_block({scope}, {len(info['texture_files'])}, "
                f"{info['tile_format']}, {info['tile_size']}, 0x{info['width']:X}, 0x{info['height']:X})\n"
                + "".join(f"    add_gfx_texture({t})\n" for t in info["texture_files"])
                + f"    if (0x2E + new_gfx_texture_block_count) != 0x{texture_block_id:X} {{\n"
                f"        error \"extra GFX {scope}: texture block id mismatch\"\n"
                f"    }}\n")

            gfx_number = first_gfx + script_count - 1
            asm = ""
            for i, script in enumerate(info["scripts"]):
                last = i == script_count - 1
                asm += f"    add_gfx({scope}{'' if last else ' particle'}, {script}, {base})\n"
            asm += (f"    if new_gfx_count != {gfx_number} {{\n"
                    f"        error \"extra GFX {scope}: gfx id mismatch\"\n"
                    f"    }}\n"
                    f"    scope {scope} {{\n"
                    f"        constant ID(0x{self.ids[scope]:X})\n"
                    f"        constant INSTRUCTION_ID(0x{FIRST_INSTRUCTION_ID + gfx_number:X})\n"
                    f"        constant TEXTURE_BLOCK_ID(0x{texture_block_id:X})\n"
                    f"    }}\n")
            gfx_asm.append(asm)
            logger.info(f"GFX {scope}: id 0x{self.ids[scope]:X}, "
                        f"texture block 0x{texture_block_id:X}, {len(info['texture_files'])} frames")

        marker_blocks = "    // ADD NEW GFX HERE\n"
        marker_gfx = "    // writes new GFX to ROM\n"
        if marker_blocks not in text or marker_gfx not in text:
            raise RuntimeError(f"{GFX_ASM}: insertion markers not found")
        text = text.replace(marker_blocks,
                            "    // Extra GFX textures, auto generated\n" + "\n".join(blocks_asm)
                            + "\n" + marker_blocks, 1)
        text = text.replace(marker_gfx,
                            "    // Extra GFX, auto generated\n" + "\n".join(gfx_asm)
                            + "\n" + marker_gfx, 1)

        with open(GFX_ASM, "w", encoding="utf-8") as f:
            f.write(text)
