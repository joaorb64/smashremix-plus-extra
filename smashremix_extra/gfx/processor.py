"""Extra GFX (particle effects) built from PNG frames.

A GFX lives in its own folder with a config.yaml:

- extra_graphics/<Name>/                     -> GFX.<Name>
- extra_characters/<Char>/gfx/<Name>/         -> GFX.<Char>_<Name>
  (only for the characters being built)

A GFX is a list of particles under `emit`, or (without `emit`) a single
particle whose fields sit at the top level. Each particle is fully
self-contained -- it declares its own frames (inline sprite), velocity,
lifetime, size, color/fades and animation:

    emit:
      - frames:                     # inline sprite: each frame is an image + how long to show it
          - image: orb_0.png
            duration: 3
          - image: orb_1.png
            duration: 3
        format: rgba5551             # optional: rgba5551 | rgba32 | ia8 | i8 (default rgba5551)
        width: 16                    # optional: default = largest frame rounded up to a power of 2
        height: 16
        velocity: [45, 0, 0]         # 1..3 components
        lifetime: 90                 # frames
        lifetime_rand: 15            # lifetime += rand()*[0..15)
        size: 200.0                  # world units
        size_to: 300.0               # scale to this over size_duration frames
        size_duration: 30            # default: lifetime
        gravity: 0.0                 # subtracted from vel y every frame
        friction: 1.0                # velocity multiplier every frame
        color: [255, 255, 255, 255]  # prim color the texture is multiplied by (instant)
        color_to: [255, 255, 255, 0] # fade prim color (incl. alpha) to this over color_duration
        color_duration: 30           # default: lifetime
        loop: true                   # false: the particle dies after the last frame
      - frames: [orb_0.png, orb_1.png, orb_2.png, orb_3.png]   # bare paths -> duration 1 each
        velocity: [0, 45, 0]
        lifetime: 90
        size: 200.0
    base_gfx: 0x1C                   # optional, see below

A frame image resolves against the GFX folder first, then the character's gfx/
directory, so shared sprites can just sit directly in gfx/ and be referenced by
a bare name. Each frame may also be a [path, duration] pair or an
{image, duration} mapping. Several particles -- even across different GFX --
can share a sprite; identical (format, width, height, unique images) sprites
are deduplicated into one texture block.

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

With emit, each particle is its own self-contained script; the GFX is a burst
script that spawns each one with MAKESCRIPT (bytecode MAKESCRIPT * N + END),
then dies before drawing. MAKESCRIPT copies only the spawn position, so each
particle keeps the velocity/size/lifetime/color declared in its own header.

Each frame is centered on a width x height canvas. The build writes the
textures + particle scripts to src/gfx/, registers them in src/GFX.asm and
generates, inside scope GFX:

    scope <Name> {
        constant ID(..)                 // moveset GFX command id
        constant INSTRUCTION_ID(..)
    }
"""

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

# Particle bytecode (lbparticle.c). Opcode values and encoding are from the
# SSB64 decomp: src/lb/lbdef.h + src/lb/lbparticle_script.h.
OP_SETPOS = 0x80
OP_ADDPOS = 0x88
OP_SETVEL = 0x90
OP_ADDVEL = 0x98
OP_SETSIZELERP = 0xA0   # interpolate size to target over N frames
OP_SETGRAVITY = 0xA2
OP_SETFRICTION = 0xA3
OP_SETLIFERAND = 0xA6   # lifetime = base + rand()*range (u16 base, u16 range)
OP_MULVELUFORM = 0xAB   # multiply velocity (all axes) by one f32
OP_SETSIZERAND = 0xAC   # like SETSIZELERP but target += rand()*amount
OP_MAKESCRIPT = 0xA4    # spawn child from script, copying only position
OP_MAKEID = 0xB9        # spawn child from script, copying position AND velocity
OP_SETVELMAG = 0xBD     # velocity magnitude = base + rand()*range, keeping direction
OP_MULVELAXIS = 0xBE    # multiply each velocity axis by its own f32
OP_SETPRIMBLEND = 0xC0  # interpolate prim color (RGBA) to target over N frames
OP_SETENVBLEND = 0xD0   # interpolate env color (RGBA) to target over N frames
OP_SETLOOP = 0xFA
OP_LOOP = 0xFB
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


def _ushort(length):
    """Variable-length ushort as read by lbParticleReadUShort (returns value + 1)."""
    if not 1 <= length <= 0x8000:
        raise ValueError(f"ushort length {length} must be 1..32768")
    length -= 1
    if length <= 0x7F:
        return bytes((length,))
    return bytes((0x80 | ((length >> 8) & 0x7F), length & 0xFF))


def _prim_blend(color, duration):
    """SETPRIMBLEND: interpolate RGBA to `color` over `duration` frames (1 = instant)."""
    return bytes((OP_SETPRIMBLEND | 0xF,)) + _ushort(duration) + bytes(int(c) for c in color)


def _size_lerp(size, duration):
    """SETSIZELERP: interpolate size to `size` over `duration` frames."""
    return bytes((OP_SETSIZELERP,)) + _ushort(duration) + struct.pack(">f", float(size))


def _particle_setup(part, lifetime):
    """Bytecode prologue: color/opacity and size tweaks before the animation loop."""
    code = bytearray()
    color = part.get("color")
    if color is not None:
        code += _prim_blend(color, 1)
    color_to = part.get("color_to")
    if color_to is not None:
        code += _prim_blend(color_to, int(part.get("color_duration", lifetime)))
    size_to = part.get("size_to")
    if size_to is not None:
        code += _size_lerp(size_to, int(part.get("size_duration", lifetime)))
    lifetime_rand = part.get("lifetime_rand")
    if lifetime_rand is not None:
        code += bytes((OP_SETLIFERAND,)) + struct.pack(">HH", lifetime, int(lifetime_rand))
    return code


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


def _vector(velocity, folder):
    """Coerce a 1..3 component velocity to an (x, y, z) tuple."""
    if not isinstance(velocity, (list, tuple)) or not 1 <= len(velocity) <= 3:
        raise ValueError(f"{folder}: velocity must have 1, 2, or 3 components")
    values = [float(component) for component in velocity]
    return tuple(values + [0.0] * (3 - len(values)))


def _collect_particles(cfg, folder):
    """Return the fully-declared particle dicts a GFX config defines.

    A GFX is a list of particles under `emit`, or (without `emit`) a single
    particle whose fields sit at the top level. Each particle is self-contained:
    its frames, velocity, lifetime, size, color and animation are all its own.
    """
    emit = cfg.get("emit")
    if emit is not None:
        if not isinstance(emit, list) or not emit:
            raise ValueError(f"{folder}: emit must be a non-empty list of particles")
        return list(emit)
    return [{k: v for k, v in cfg.items() if k != "base_gfx"}]


def _resolve_frame(frame, folder, gfx_root):
    """Resolve a frame path: GFX-local first, then the shared gfx directory.

    A bare name picks up a sprite placed directly in the character's gfx/
    directory; a ``../Other/name.png`` (or any explicit subpath) still works
    and resolves relative to the GFX folder.
    """
    frame = str(frame)
    local = os.path.normpath(os.path.join(folder, frame))
    if os.path.isfile(local):
        return local
    return os.path.normpath(os.path.join(gfx_root, frame))


def _parse_frames(frames, folder):
    """Split a particle's frames into (unique images, animation steps).

    Each frame entry is a bare path, a [path, duration] pair, or an
    {image, duration} mapping. The sprite (texture block) is the unique images
    in first-seen order; the animation is the sequence of (image index, duration).
    """
    if not isinstance(frames, list) or not frames:
        raise ValueError(f"{folder}: particle needs a non-empty frames list")
    gfx_root = os.path.dirname(folder)
    images = []
    image_index = {}
    steps = []
    for entry in frames:
        if isinstance(entry, str):
            image, duration = entry, 1
        elif isinstance(entry, (list, tuple)) and 1 <= len(entry) <= 2:
            image, duration = entry[0], (int(entry[1]) if len(entry) == 2 else 1)
        elif isinstance(entry, dict):
            image, duration = entry.get("image"), int(entry.get("duration", 1))
        else:
            raise ValueError(
                f"{folder}: each frame must be a path, [path, duration], or {{image, duration}}"
            )
        resolved = _resolve_frame(image, folder, gfx_root)
        if resolved not in image_index:
            image_index[resolved] = len(images)
            images.append(resolved)
        steps.append((image_index[resolved], duration))
    return images, steps


def _sprite_key(particle, folder):
    """Resolve a particle's frames to a dedup key.

    Identical (format, width, height, unique images) share one texture block,
    so particles -- even in different GFX -- can reuse the same sprite without
    duplicating its textures.
    """
    images, _ = _parse_frames(particle.get("frames"), folder)
    fmt = str(particle.get("format", "rgba5551")).lower()
    if fmt not in FORMATS:
        raise ValueError(f"{folder}: format must be one of {list(FORMATS)}")
    return (fmt, particle.get("width"), particle.get("height"), tuple(images))


def _resolve_particle(particle, texture_block_id, folder):
    """Build a full LBScript (header + bytecode) from a fully-declared particle."""
    lifetime = int(particle.get("lifetime", 60))
    size = float(particle.get("size", 100.0))
    gravity = float(particle.get("gravity", 0.0))
    friction = float(particle.get("friction", 1.0))
    vel = [float(v) for v in _vector(particle.get("velocity", [0, 0, 0]), folder)]
    flags = (FLAG_GRAVITY if gravity != 0.0 else 0) | (FLAG_FRICTION if friction != 1.0 else 0)

    code = _particle_setup(particle, lifetime)

    _, steps = _parse_frames(particle.get("frames"), folder)
    loop = bool(particle.get("loop", True))
    if loop:
        code.append(OP_SETRETURN)
    for idx, duration in steps:
        code += _wait(duration, idx)
    code.append(OP_RETURN if loop else OP_END)

    return _header(texture_block_id, lifetime, flags, gravity, friction, vel, size) + code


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
        self.sprites = {}   # sprite_key -> texture block id (deduped across all GFX)
        self.plan = []      # (scope, folder, first gfx number, script count, particles, burst)
        if not self.entries:
            return
        with open(GFX_ASM, encoding="utf-8") as f:
            active = [l.strip() for l in f.read().splitlines() if not l.strip().startswith("//")]
        block_count = sum(1 for l in active if l.startswith("add_gfx_texture_block("))
        gfx_count = sum(1 for l in active if l.startswith(("add_gfx(", "add_ground_effect_gfx(")))
        for scope, folder in self.entries:
            with open(os.path.join(folder, "config.yaml"), encoding="utf-8") as f:
                cfg = yaml.safe_load(f) or {}
            particles = _collect_particles(cfg, folder)
            for particle in particles:
                key = _sprite_key(particle, folder)
                if key not in self.sprites:
                    block_count += 1
                    texture_block_id = FIRST_TEXTURE_BLOCK_ID + block_count
                    if texture_block_id > 0xFF:
                        raise ValueError("too many GFX texture blocks (particle texture ids are 8-bit)")
                    self.sprites[key] = texture_block_id
            burst = cfg.get("emit") is not None
            scripts = len(particles) + (1 if burst else 0)
            self.plan.append((scope, folder, gfx_count + 1, scripts, particles, burst))
            gfx_count += scripts
            self.ids[scope] = FIRST_GFX_ID + gfx_count
            if self.ids[scope] > 0x1FF:
                raise ValueError("too many GFX (moveset GFX ids are 9-bit)")

    def _build_texture(self, sprite_key, texture_block_id):
        """Build one texture block (a shared sprite) from a dedup key.

        Returns the block info used to register it in GFX.asm and to size the
        particle scripts that reference it.
        """
        fmt, width_cfg, height_cfg, frame_paths = sprite_key
        frames = [Image.open(p).convert("RGBA") for p in frame_paths]

        ext, tile_format, tile_size, bpp = FORMATS[fmt]
        width = int(width_cfg) if width_cfg is not None else _pow2(max(im.width for im in frames))
        height = int(height_cfg) if height_cfg is not None else _pow2(max(im.height for im in frames))
        if width * height * bpp > 4096:
            raise ValueError(f"{frame_paths[0]}: {width}x{height} {fmt} does not fit in TMEM (4KB)")
        if (width * bpp) % 8:
            raise ValueError(f"{frame_paths[0]}: texture rows must be a multiple of 8 bytes")

        os.makedirs(GFX_DIR, exist_ok=True)
        texture_files = []
        for i, im in enumerate(frames):
            if im.width > width or im.height > height:
                raise ValueError(f"{frame_paths[i]} ({im.width}x{im.height}) "
                                 f"is bigger than the {width}x{height} texture")
            canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            canvas.paste(im, ((width - im.width) // 2, (height - im.height) // 2))
            name = f"extra_texture_{texture_block_id:02X}_{i + 1}.{ext}"
            with open(os.path.join(GFX_DIR, name), "wb") as out:
                out.write(_texels(canvas, fmt))
            texture_files.append(f"gfx/{name}")

        return {
            "texture_files": texture_files,
            "tile_format": tile_format,
            "tile_size": tile_size,
            "width": width,
            "height": height,
        }

    def patch_gfx_asm(self):
        """Builds every GFX (textures + scripts) and registers them in src/GFX.asm."""
        if not self.entries:
            return

        with open(GFX_ASM, encoding="utf-8") as f:
            text = f.read()

        # Textures: one block per unique sprite, in texture-block-id order.
        texture_info = {}
        blocks_asm = []
        for key in sorted(self.sprites, key=self.sprites.get):
            texture_block_id = self.sprites[key]
            info = self._build_texture(key, texture_block_id)
            texture_info[key] = info
            blocks_asm.append(
                f"    add_gfx_texture_block(texture_{texture_block_id:02X}, {len(info['texture_files'])}, "
                f"{info['tile_format']}, {info['tile_size']}, 0x{info['width']:X}, 0x{info['height']:X})\n"
                + "".join(f"    add_gfx_texture({t})\n" for t in info["texture_files"])
                + f"    if (0x2E + new_gfx_texture_block_count) != 0x{texture_block_id:X} {{\n"
                f"        error \"extra GFX: texture block id mismatch\"\n"
                f"    }}\n")

        gfx_asm = []
        for scope, folder, first_gfx, script_count, particles, burst in self.plan:
            with open(os.path.join(folder, "config.yaml"), encoding="utf-8") as f:
                cfg = yaml.safe_load(f) or {}

            scripts = []
            for i, particle in enumerate(particles):
                key = _sprite_key(particle, folder)
                texture_block_id = self.sprites[key]
                data = _resolve_particle(particle, texture_block_id, folder)
                suffix = f"_particle{i}" if burst else ""
                name = f"extra_{scope.lower()}{suffix}_instructions.bin"
                with open(os.path.join(GFX_DIR, name), "wb") as out:
                    out.write(data)
                scripts.append(f"gfx/{name}")

            if burst:
                # The burst spawns each particle with MAKESCRIPT, which copies only
                # the position, so each particle's own velocity/size/lifetime apply.
                burst_code = bytearray()
                for i in range(len(particles)):
                    burst_code += bytes((OP_MAKESCRIPT,)) + struct.pack(">H", FIRST_INSTRUCTION_ID + first_gfx + i)
                burst_code.append(OP_END)
                name = f"extra_{scope.lower()}_instructions.bin"
                with open(os.path.join(GFX_DIR, name), "wb") as out:
                    out.write(_header(0, 1, 0, 0.0, 1.0, [0.0] * 3, 0.0) + burst_code)
                scripts.append(f"gfx/{name}")

            base = str(cfg.get("base_gfx", "0x1C"))
            base = base if re.fullmatch(r"(0x)?[0-9A-Fa-f]+", base) else f"id.{base}"

            gfx_number = first_gfx + script_count - 1
            asm = ""
            for i, script in enumerate(scripts):
                if i == script_count - 1:
                    name = scope                       # the GFX itself (burst or single particle)
                elif script_count == 2:
                    name = f"{scope} particle"         # single emitted particle
                else:
                    name = f"{scope} particle {i}"     # one script per emitted particle
                asm += f"    add_gfx({name}, {script}, {base})\n"
            asm += (f"    if new_gfx_count != {gfx_number} {{\n"
                    f"        error \"extra GFX {scope}: gfx id mismatch\"\n"
                    f"    }}\n"
                    f"    scope {scope} {{\n"
                    f"        constant ID(0x{self.ids[scope]:X})\n"
                    f"        constant INSTRUCTION_ID(0x{FIRST_INSTRUCTION_ID + gfx_number:X})\n"
                    f"    }}\n")
            gfx_asm.append(asm)
            logger.info(f"GFX {scope}: id 0x{self.ids[scope]:X}, {len(particles)} particles")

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
