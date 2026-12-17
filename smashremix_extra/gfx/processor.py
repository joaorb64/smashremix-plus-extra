"""Extra GFX (particle effects) built from PNG frames.

A GFX lives in its own folder with a config.yaml:

- extra_gfx/<Name>/                       -> GFX.<Name>
- extra_characters/<Char>/gfx/<Name>/     -> GFX.<Char>_<Name>
- extra_stages/<Stage>/gfx/<Name>/        -> GFX.<Stage>_<Name>  ('/' in a
                                             variant becomes '_')
- extra_items/<Item>/gfx/<Name>/          -> GFX.<Item>_<Name>
- extra_items/<Item>/<Part>/gfx/<Name>/   -> GFX.<Item>_<Part>_<Name>

See appender/gfx_guide.md for the full reference (event types, color/env-color
alpha, flags, and how transparency works). A GFX is a list of particles under
`emit`, or (without `emit`) a single particle whose `script` sits at the top
level. A particle is just a `script` -- a flat list of events that mirrors the
lbParticle bytecode 1:1:

    emit:
      - script:
          - velocity: [45, 0, 0]              # SETVEL
          - lifetime: 90                       # SETLIFERAND (base 90)
          - size: 200.0                        # SETSIZELERP (instant)
          - loop:                              # SETRETURN .. RETURN
              - frame: [orb_0.png, 1]          # show orb_0 for 1 frame
              - frame: [orb_1.png, 1]
              - frame: [orb_2.png, 1]
              - frame: [orb_3.png, 1]
    base_gfx: 0x1C                 # optional, see below

The sprite (texture block) is the unique images used by `frame` events, in
first-seen order. A frame image resolves against the GFX folder first, then the
character/stage's gfx/ directory, so shared sprites can sit directly in gfx/
and be referenced by a bare name. Identical (format, width, height, images)
sprites are deduplicated into one texture block. `format`/`width`/`height` are
the only optional non-event fields (texture config; rgba5551 by default).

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

import hashlib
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
OP_MAKESCRIPT = 0xA4    # spawn child from script, copying only position
OP_SETLIFERAND = 0xA6   # lifetime = base + rand()*range (u16 base, u16 range)
OP_TRYDEADRAND = 0xA7   # % chance to die early (u8 percent)
OP_ADDVELRAND = 0xA8    # add rand()*axis to position (misnamed in lbdef.h)
OP_SETVELANGLE = 0xA9   # rotate velocity by an angle (f32)
OP_MULVELUFORM = 0xAB   # multiply velocity (all axes) by one f32
OP_SETSIZERAND = 0xAC   # like SETSIZELERP but target += rand()*amount
OP_ENVCOLOR = 0xAD      # set the ENVCOLOR flag
OP_NOMASKST = 0xAE      # clear S/T mask flags
OP_MASKS = 0xAF         # set the S mask flag
OP_MASKT = 0xB0         # set the T mask flag
OP_MASKST = 0xB1        # set both S and T mask flags
OP_ALPHABLEND = 0xB2    # set the ALPHABLEND flag
OP_NODITHER = 0xB3      # clear the DITHER flag
OP_DITHER = 0xB4        # set the DITHER flag
OP_NONOISE = 0xB5       # set the NOISE flag (names are inverted in lbdef.h)
OP_NOISE = 0xB6         # clear the NOISE flag
OP_MAKEID = 0xB9        # spawn child from script, copying position AND velocity
OP_PRIMBLENDRAND = 0xBA # add rand()*byte to each prim color channel
OP_ENVBLENDRAND = 0xBB  # add rand()*byte to each env color channel
OP_SETFRAMEIDRAND = 0xBC  # frame = base + rand()*range (u8 base, u8 range)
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
FLAG_MASKS = 0x20       # wrap/clamp texture on the S axis
FLAG_MASKT = 0x40       # wrap/clamp texture on the T axis
FLAG_ENVCOLOR = 0x80    # use env color in the combine
FLAG_NOISE = 0x100      # use noise as the combine source
FLAG_ALPHABLEND = 0x200 # blend using env color's alpha
FLAG_DITHER = 0x400     # alpha-compare dither mode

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


def _pause(duration):
    """Bytecode: wait `duration` frames without changing the shown frame."""
    if not 1 <= duration <= 0x1FFF:
        raise ValueError(f"wait duration {duration} must be 1..8191")
    if duration <= 0x1F:
        return bytes((duration,))
    return bytes((0x20 | (duration >> 8), duration & 0xFF))


def _ushort(length):
    """Variable-length ushort as read by lbParticleReadUShort (returns value + 1)."""
    if not 1 <= length <= 0x8000:
        raise ValueError(f"ushort length {length} must be 1..32768")
    length -= 1
    if length <= 0x7F:
        return bytes((length,))
    return bytes((0x80 | ((length >> 8) & 0x7F), length & 0xFF))


def _size_lerp(size, duration):
    """SETSIZELERP: interpolate size to `size` over `duration` frames."""
    return bytes((OP_SETSIZELERP,)) + _ushort(duration) + struct.pack(">f", float(size))


def _size_rand(target, rand, duration):
    """SETSIZERAND: interpolate size to target + rand()*rand over `duration` frames."""
    return bytes((OP_SETSIZERAND,)) + _ushort(duration) + struct.pack(">ff", float(target), float(rand))


def _script_bytecode(script, folder, index):
    """Compile a particle's script (a flat list of events) to bytecode.

    Each event is one opcode. A `loop` event wraps its nested list of events in
    SETRETURN..RETURN (repeat until the lifetime expires). An implicit END is
    appended after the last event.
    """
    events = list(script) if isinstance(script, list) else []
    code = bytearray()
    for event in events:
        code += _event_bytecode(event, folder, index)
    code.append(OP_END)
    return code


def _event_bytecode(event, folder, index):
    """Compile one script event to bytecode."""
    if isinstance(event, str):
        name, value = event, None
    elif isinstance(event, dict) and len(event) == 1:
        (name, value), = event.items()
    else:
        raise ValueError(f"{folder}: each script event must be a name or a single-key mapping")

    if name == "loop":
        return _loop_bytecode(value, folder, index)
    if name == "frame":
        return _event_frame(value, folder, index)
    if name == "wait":
        return _pause(int(value))
    if name == "velocity":
        vel = _vector(value, folder)
        return bytes((OP_SETVEL | 0x07,)) + b"".join(struct.pack(">f", x) for x in vel)
    if name == "gravity":
        return bytes((OP_SETGRAVITY,)) + struct.pack(">f", float(value))
    if name == "friction":
        return bytes((OP_SETFRICTION,)) + struct.pack(">f", float(value))
    if name == "size":
        return _event_size(value)
    if name == "lifetime":
        return _event_lifetime(value)
    if name == "color":
        return _event_blend(value, OP_SETPRIMBLEND)
    if name == "env_color":
        return bytes((OP_ENVCOLOR,)) + _event_blend(value, OP_SETENVBLEND)
    if name == "color_rand":
        return bytes((OP_PRIMBLENDRAND,)) + bytes(int(c) for c in value)
    if name == "env_color_rand":
        return bytes((OP_ENVBLENDRAND,)) + bytes(int(c) for c in value)
    if name == "size_rand":
        return _event_size_rand(value)
    if name == "frame_rand":
        return bytes((OP_SETFRAMEIDRAND, 0, int(value)))
    if name == "death_chance":
        return bytes((OP_TRYDEADRAND, int(value)))
    if name == "position_rand":
        return bytes((OP_ADDVELRAND,)) + b"".join(struct.pack(">f", float(x)) for x in value)
    if name == "velocity_angle":
        return bytes((OP_SETVELANGLE,)) + struct.pack(">f", float(value))
    if name == "velocity_mag":
        return _event_vel_mag(value)
    if name == "velocity_scale":
        return bytes((OP_MULVELUFORM,)) + struct.pack(">f", float(value))
    if name == "velocity_scale_axis":
        return bytes((OP_MULVELAXIS,)) + b"".join(struct.pack(">f", float(x)) for x in value)
    if name == "alpha_blend":
        return bytes((OP_ALPHABLEND,))
    if name == "dither":
        return bytes((OP_DITHER,))
    if name == "noise":
        return bytes((OP_NONOISE,))
    if name == "mask":
        op = {"s": OP_MASKS, "t": OP_MASKT, "st": OP_MASKST, "ts": OP_MASKST}.get(value)
        if op is None:
            raise ValueError(f"{folder}: mask must be s, t, or st")
        return bytes((op,))
    if name in ("end", "dead"):
        return bytes((OP_END,))
    raise ValueError(f"{folder}: unknown script event '{name}'")


def _loop_bytecode(events, folder, index):
    """Compile a `loop` event: SETRETURN, its nested events, RETURN."""
    if not isinstance(events, list) or not events:
        raise ValueError(f"{folder}: loop event needs a non-empty list of events")
    code = bytearray([OP_SETRETURN])
    for event in events:
        code += _event_bytecode(event, folder, index)
    code.append(OP_RETURN)
    return code


def _event_frame(value, folder, index):
    image = _frame_image(value)
    if not image:
        raise ValueError(f"{folder}: frame event needs an image")
    if isinstance(value, (list, tuple)) and len(value) == 2:
        duration = int(value[1])
    elif isinstance(value, dict):
        duration = int(value.get("for", value.get("duration", 1)))
    else:
        duration = 1
    resolved = _resolve_frame(image, folder, os.path.dirname(folder))
    if resolved not in index:
        raise ValueError(f"{folder}: frame image '{image}' not in the sprite")
    return _wait(duration, index[resolved])


def _event_blend(value, opcode):
    """color / env_color: a plain [r,g,b,a] (instant) or {to, over} (fade)."""
    if isinstance(value, dict):
        to = value.get("to")
        over = int(value.get("over", 1))
        if to is None:
            raise ValueError("blend event needs 'to'")
        return bytes((opcode | 0xF,)) + _ushort(over) + bytes(int(c) for c in to)
    return bytes((opcode | 0xF,)) + _ushort(1) + bytes(int(c) for c in value)


def _event_size(value):
    """size: a plain number (instant) or {to, over} (lerp)."""
    if isinstance(value, dict):
        to = value.get("to")
        over = int(value.get("over", 1))
        if to is None:
            raise ValueError("size event needs 'to'")
        return _size_lerp(to, over)
    return _size_lerp(value, 1)


def _event_lifetime(value):
    """lifetime: a frame count, or {base, rand} (lifetime = base + rand()*rand)."""
    if isinstance(value, dict):
        return bytes((OP_SETLIFERAND,)) + struct.pack(">HH", int(value.get("base", 60)), int(value.get("rand", 0)))
    return bytes((OP_SETLIFERAND,)) + struct.pack(">HH", int(value), 0)


def _event_vel_mag(value):
    """velocity_mag: a number (base) or {base, rand}."""
    if isinstance(value, dict):
        return bytes((OP_SETVELMAG,)) + struct.pack(">ff", float(value["base"]), float(value.get("rand", 0.0)))
    return bytes((OP_SETVELMAG,)) + struct.pack(">ff", float(value), 0.0)


def _event_size_rand(value):
    target = float(value.get("target", 100.0))
    rand = float(value.get("rand", 0.0))
    over = int(value.get("over", 1))
    return _size_rand(target, rand, over)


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
    return [{k: v for k, v in cfg.items() if k not in ("base_gfx", "always_loaded")}]


def _resolve_frame(frame, folder, gfx_root):
    """Resolve a frame path: GFX-local first, then the shared gfx directory.

    A bare name picks up a sprite placed directly in the character's gfx/
    directory; a ``../Other/name.png`` (or any explicit subpath) still works
    and resolves relative to the GFX folder.
    """
    frame = str(frame)
    local = os.path.normpath(os.path.join(folder, frame))
    if os.path.isfile(local):
        return _canonical_image(local)
    return _canonical_image(os.path.normpath(os.path.join(gfx_root, frame)))


_IMAGE_BY_DIGEST = {}      # content digest -> first path seen with it


def _canonical_image(path):
    """Identical image files (a copy in every character's gfx/ folder) resolve to
    one path, so their sprites dedupe into one texture block."""
    if os.environ.get("SMASHREMIX_NO_DEDUPE") or not os.path.isfile(path):
        return path
    with open(path, "rb") as f:
        digest = hashlib.sha1(f.read()).hexdigest()
    return _IMAGE_BY_DIGEST.setdefault(digest, path)


def _frame_image(value):
    """The image path a `frame` event's value references."""
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return value[0]
    if isinstance(value, dict):
        return value.get("image")
    return None


def _parse_frame_images(script, folder):
    """Collect the sprite (unique images) from a script's `frame` events.

    Descends into `loop` blocks. Returns (images, index): the ordered unique
    images (the texture block) and a resolved-path -> index map used to compile
    each `frame` event.
    """
    gfx_root = os.path.dirname(folder)
    images = []
    index = {}

    def scan(events):
        for event in (events or []):
            name = event if isinstance(event, str) else (next(iter(event), None) if isinstance(event, dict) else None)
            if name == "loop":
                scan(list(event.values())[0])
            elif name == "frame":
                value = None if isinstance(event, str) else list(event.values())[0]
                image = _frame_image(value)
                if not image:
                    raise ValueError(f"{folder}: frame event needs an image")
                resolved = _resolve_frame(image, folder, gfx_root)
                if resolved not in index:
                    index[resolved] = len(images)
                    images.append(resolved)

    scan(script)
    if not images:
        raise ValueError(f"{folder}: particle needs at least one frame event")
    return tuple(images), index


def _sprite_key(particle, folder):
    """Resolve a particle's sprite (its frame images) to a dedup key.

    Identical (format, width, height, images) share one texture block, so
    particles -- even in different GFX -- can reuse the same sprite without
    duplicating its textures.
    """
    images, _ = _parse_frame_images(particle.get("script"), folder)
    fmt = str(particle.get("format", "rgba5551")).lower()
    if fmt not in FORMATS:
        raise ValueError(f"{folder}: format must be one of {list(FORMATS)}")
    return (fmt, particle.get("width"), particle.get("height"), images)


def _resolve_particle(particle, texture_block_id, folder):
    """Build a full LBScript (header + bytecode) from a particle."""
    script = particle.get("script")
    _, index = _parse_frame_images(script, folder)
    code = _script_bytecode(script, folder, index)
    # Header uses defaults; the script's events (velocity/size/lifetime/...) set state.
    return _header(texture_block_id, 60, 0, 0.0, 1.0, [0.0] * 3, 100.0) + code


class GFXProcessor:
    def __init__(self, char_folders, stage_folders=None):
        self.entries = []   # (scope name, folder)
        self.owner = {}     # scope -> character folder (character GFX)
        self._scan_gfx_root("extra_gfx", "")
        for char in char_folders:
            self._scan_gfx_root(os.path.join("extra_characters", char, "gfx"), char, owner=char)
        for stage in (stage_folders or []):
            self._scan_gfx_root(
                os.path.join("extra_stages", stage, "gfx"), stage.replace("/", "_"))
        from smashremix_extra.item.processor import ItemProcessor
        for item, base in ItemProcessor.list_items().items():
            folder = os.path.join(base, item)
            self._scan_gfx_root(os.path.join(folder, "gfx"), item)
            for part in ItemProcessor.parts(folder):
                self._scan_gfx_root(os.path.join(folder, part, "gfx"), f"{item}_{part}")

        for scope, _ in self.entries:
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", scope):
                raise ValueError(f"GFX name '{scope}' must be a valid asm identifier")

        # Ids are assigned now (src/GFX.asm must already be in place) so character movesets
        # can be compiled with them before GFX.asm is patched: GFX.<scope>.ID by scope
        self.ids = {}
        self.sprites = {}   # sprite_key -> texture block id (deduped across all GFX)
        # Character GFX load with their character (unless `always_loaded: true`): their textures go
        # into a file appended to the character's main file (build_character_file), and only the
        # texture block headers stay in GFX.asm; bind_dynamic_gfx_textures_ points the headers at
        # the loaded file whenever a custom GFX spawns. Their sprite keys carry the owner (5th item)
        # so they are never shared with an always-loaded GFX or another character's.
        self.dynamic = {}         # scope -> owner character, for load-with-character GFX
        self.dyn_blocks = {}      # texture block id -> (owner, [texture offsets in its file], info)
        self.char_file_ids = {}   # owner character -> game file id of its GFX texture file
        self.plan = []      # (scope, folder, first gfx number, script count, particles, burst)
        self.alias = {}           # scope -> scope of an identical GFX it reuses
        self.gfx_number = {}      # scope -> its GFX number (INSTRUCTION_ID is FIRST_INSTRUCTION_ID + it)
        by_content = {}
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
            if scope in self.owner and not cfg.get("always_loaded", False):
                self.dynamic[scope] = self.owner[scope]
            for particle in particles:
                key = self._key(scope, particle, folder)
                if key not in self.sprites:
                    block_count += 1
                    texture_block_id = FIRST_TEXTURE_BLOCK_ID + block_count
                    if texture_block_id > 0xFF:
                        raise ValueError("too many GFX texture blocks (particle texture ids are 8-bit)")
                    self.sprites[key] = texture_block_id
            # An identical GFX (same config, same sprites) defined earlier is reused: this
            # name just gets its ids. Load-with-character GFX carry their owner in the sprite
            # keys, so they only merge within one character (the textures load with it).
            content = hashlib.sha1(repr((
                sorted((k, repr(v)) for k, v in cfg.items()),
                [self._key(scope, particle, folder) for particle in particles])).encode()).hexdigest()
            first = by_content.get(content)
            if first is not None and not os.environ.get("SMASHREMIX_NO_DEDUPE"):
                self.alias[scope] = first
                self.ids[scope] = self.ids[first]
                self.gfx_number[scope] = self.gfx_number[first]
                print(f"Dedupe: GFX {scope} = {first}")
                continue
            by_content[content] = scope
            burst = cfg.get("emit") is not None
            scripts = len(particles) + (1 if burst else 0)
            self.plan.append((scope, folder, gfx_count + 1, scripts, particles, burst))
            gfx_count += scripts
            self.gfx_number[scope] = gfx_count
            self.ids[scope] = FIRST_GFX_ID + gfx_count
            if self.ids[scope] > 0x1FF:
                raise ValueError("too many GFX (moveset GFX ids are 9-bit)")

    def _scan_gfx_root(self, gfx_root, prefix, owner=None):
        """Collect GFX folders under `gfx_root`, scoped as `prefix_<name>`."""
        if not os.path.isdir(gfx_root):
            return
        for name in sorted(os.listdir(gfx_root)):
            folder = os.path.join(gfx_root, name)
            if not name.startswith("_") and os.path.isfile(os.path.join(folder, "config.yaml")):
                scope = f"{prefix}_{name}" if prefix else name
                self.entries.append((scope, folder))
                if owner:
                    self.owner[scope] = owner

    def _key(self, scope, particle, folder):
        """A particle's sprite dedup key; load-with-character sprites carry their owner."""
        key = _sprite_key(particle, folder)
        return key + (self.dynamic[scope],) if scope in self.dynamic else key

    def build_character_file(self, char, out_dir):
        """Write the textures of `char`'s load-with-character GFX into OUT_DIR/gfx_textures.bin
        (no relocations; each texture 16-byte aligned) and return its name for the character's
        append_files, or None when it has none. Runs while the character is processed, before
        its main reqlist is compiled, so the file loads with the character's main file."""
        blocks = sorted((bid, key) for key, bid in self.sprites.items() if len(key) == 5 and key[4] == char)
        if not blocks:
            return None
        data = bytearray()
        for bid, key in blocks:
            info, texels = self._texture_data(key)
            offsets = []
            for t in texels:
                data += bytes(-len(data) % 16)
                offsets.append(len(data))
                data += t
            self.dyn_blocks[bid] = (char, offsets, info)
        data += bytes(-len(data) % 16)
        with open(os.path.join(out_dir, "gfx_textures.bin"), "wb") as out:
            out.write(data)
        logger.info(f"GFX textures of {char}: {len(blocks)} blocks, {len(data)} bytes, loaded with the character")
        return "gfx_textures"

    def _build_texture(self, sprite_key, texture_block_id):
        """Build one texture block (a shared sprite) from a dedup key.

        Returns the block info used to register it in GFX.asm and to size the
        particle scripts that reference it.
        """
        info, texels = self._texture_data(sprite_key)
        os.makedirs(GFX_DIR, exist_ok=True)
        texture_files = []
        for i, t in enumerate(texels):
            name = f"extra_texture_{texture_block_id:02X}_{i + 1}.{info['ext']}"
            with open(os.path.join(GFX_DIR, name), "wb") as out:
                out.write(t)
            texture_files.append(f"gfx/{name}")
        return dict(info, texture_files=texture_files)

    def _texture_data(self, sprite_key):
        """A sprite's texture block info + the texels of each frame."""
        fmt, width_cfg, height_cfg, frame_paths = sprite_key[:4]
        frames = [Image.open(p).convert("RGBA") for p in frame_paths]

        ext, tile_format, tile_size, bpp = FORMATS[fmt]
        width = int(width_cfg) if width_cfg is not None else _pow2(max(im.width for im in frames))
        height = int(height_cfg) if height_cfg is not None else _pow2(max(im.height for im in frames))
        if width * height * bpp > 4096:
            raise ValueError(f"{frame_paths[0]}: {width}x{height} {fmt} does not fit in TMEM (4KB)")
        if (width * bpp) % 8:
            raise ValueError(f"{frame_paths[0]}: texture rows must be a multiple of 8 bytes")

        texels = []
        for i, im in enumerate(frames):
            if im.width > width or im.height > height:
                raise ValueError(f"{frame_paths[i]} ({im.width}x{im.height}) "
                                 f"is bigger than the {width}x{height} texture")
            canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            canvas.paste(im, ((width - im.width) // 2, (height - im.height) // 2))
            texels.append(_texels(canvas, fmt))

        return {
            "ext": ext,
            "tile_format": tile_format,
            "tile_size": tile_size,
            "width": width,
            "height": height,
            "size": width * height * bpp,
        }, texels

    def _dynamic_asm(self):
        """Table of load-with-character texture blocks + the routine that binds them.

        dynamic_gfx_texture_table: count, then per block: block address, game file id, texture
        count, texture offsets in that file. bind_dynamic_gfx_textures_ points each block's
        texture pointers at the loaded file (lbRelocGetStatusBufferFile; files load per scene),
        or at a blank texture when the file is not loaded this scene (the character is absent:
        nothing to show, nothing to crash on)."""
        rows = []
        blank = 8
        for bid in sorted(self.dyn_blocks):
            owner, offsets, info = self.dyn_blocks[bid]
            file_id = self.char_file_ids.get(owner)
            if file_id is None:
                raise RuntimeError(f"GFX textures of {owner}: no file id (not added to its append_files)")
            blank = max(blank, info["size"])
            rows.append(f"    dw dynamic_texture_block_{bid:02X}, 0x{file_id:X}, {len(offsets)}\n"
                        + "".join(f"    dw 0x{o:X}\n" for o in offsets))
        return (
            "    // Load-with-character GFX textures (auto generated)\n"
            "    OS.align(16)\n"
            "    dynamic_gfx_texture_table:\n"
            f"    dw {len(rows)}\n" + "".join(rows) +
            "    OS.align(16)\n"
            "    dynamic_gfx_blank_texture:\n"
            f"    fill 0x{blank + (-blank % 16):X}, 0x00\n"
            "\n"
            "    // @ Description\n"
            "    // Points every load-with-character texture block at its character's loaded GFX file\n"
            "    // (or the blank texture). Called when a custom GFX spawns; keeps every register.\n"
            "    scope bind_dynamic_gfx_textures_: {\n"
            "        addiu   sp, sp, -0x0070\n"
            "        sw      ra, 0x0010(sp)\n"
            "        sw      s0, 0x0014(sp)\n"
            "        sw      s1, 0x0018(sp)\n"
            "        sw      a0, 0x001C(sp)\n"
            "        sw      a1, 0x0020(sp)\n"
            "        sw      a2, 0x0024(sp)\n"
            "        sw      a3, 0x0028(sp)\n"
            "        sw      v0, 0x002C(sp)\n"
            "        sw      v1, 0x0030(sp)\n"
            "        sw      t0, 0x0034(sp)\n"
            "        sw      t1, 0x0038(sp)\n"
            "        sw      t2, 0x003C(sp)\n"
            "        sw      t3, 0x0040(sp)\n"
            "        sw      t4, 0x0044(sp)\n"
            "        sw      t5, 0x0048(sp)\n"
            "        sw      t6, 0x004C(sp)\n"
            "        sw      t7, 0x0050(sp)\n"
            "        sw      t8, 0x0054(sp)\n"
            "        sw      t9, 0x0058(sp)\n"
            "        sw      at, 0x005C(sp)\n"
            "        li      s0, dynamic_gfx_texture_table\n"
            "        lw      s1, 0x0000(s0)              // s1 = blocks left\n"
            "        addiu   s0, s0, 0x0004              // s0 = first row\n"
            "        _block:\n"
            "        beqz    s1, _done\n"
            "        nop\n"
            "        jal     0x800CD678                  // lbRelocGetStatusBufferFile(file id)\n"
            "        lw      a0, 0x0004(s0)              // a0 = file id\n"
            "        lw      t0, 0x0000(s0)              // t0 = texture block\n"
            "        lw      t1, 0x0008(s0)              // t1 = textures\n"
            "        addiu   t2, s0, 0x000C              // t2 = offsets\n"
            "        addiu   t3, t0, 0x0018              // t3 = the block's texture pointers\n"
            "        li      t5, dynamic_gfx_blank_texture\n"
            "        _texture:\n"
            "        beqz    t1, _next\n"
            "        lw      t4, 0x0000(t2)              // t4 = offset\n"
            "        addu    t4, v0, t4                  // t4 = file + offset\n"
            "        beqzl   v0, _store                  // file not loaded this scene:\n"
            "        or      t4, t5, r0                  // the blank texture\n"
            "        _store:\n"
            "        sw      t4, 0x0000(t3)\n"
            "        addiu   t2, t2, 0x0004\n"
            "        addiu   t3, t3, 0x0004\n"
            "        b       _texture\n"
            "        addiu   t1, t1, -0x0001\n"
            "        _next:\n"
            "        lw      t1, 0x0008(s0)\n"
            "        sll     t1, t1, 0x0002\n"
            "        addu    s0, s0, t1\n"
            "        addiu   s0, s0, 0x000C              // next row\n"
            "        b       _block\n"
            "        addiu   s1, s1, -0x0001\n"
            "        _done:\n"
            "        lw      ra, 0x0010(sp)\n"
            "        lw      s0, 0x0014(sp)\n"
            "        lw      s1, 0x0018(sp)\n"
            "        lw      a0, 0x001C(sp)\n"
            "        lw      a1, 0x0020(sp)\n"
            "        lw      a2, 0x0024(sp)\n"
            "        lw      a3, 0x0028(sp)\n"
            "        lw      v0, 0x002C(sp)\n"
            "        lw      v1, 0x0030(sp)\n"
            "        lw      t0, 0x0034(sp)\n"
            "        lw      t1, 0x0038(sp)\n"
            "        lw      t2, 0x003C(sp)\n"
            "        lw      t3, 0x0040(sp)\n"
            "        lw      t4, 0x0044(sp)\n"
            "        lw      t5, 0x0048(sp)\n"
            "        lw      t6, 0x004C(sp)\n"
            "        lw      t7, 0x0050(sp)\n"
            "        lw      t8, 0x0054(sp)\n"
            "        lw      t9, 0x0058(sp)\n"
            "        lw      at, 0x005C(sp)\n"
            "        jr      ra\n"
            "        addiu   sp, sp, 0x0070\n"
            "    }\n")

    @staticmethod
    def _hook_dynamic(text):
        """augment_gfx_instructions_loader_ runs for every custom GFX spawn (current_gfx_id set):
        bind the load-with-character textures there, before the particle script is created."""
        anchor = ("        // if we're here, then we have a new gfx_id and need to load the new gfx_instructions_id\n")
        if text.count(anchor) != 1:
            raise RuntimeError(f"{GFX_ASM}: augment_gfx_instructions_loader_ anchor not found")
        return text.replace(anchor, anchor +
                            "        addiu   sp, sp, -0x0018\n"
                            "        sw      ra, 0x0014(sp)\n"
                            "        jal     bind_dynamic_gfx_textures_  // load-with-character GFX textures\n"
                            "        nop\n"
                            "        lw      ra, 0x0014(sp)\n"
                            "        addiu   sp, sp, 0x0018\n"
                            "        li      at, current_gfx_id\n")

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
            if texture_block_id in self.dyn_blocks:
                # load-with-character: header only, its texture pointers are bound at spawn time
                owner, offsets, info = self.dyn_blocks[texture_block_id]
                blocks_asm.append(
                    f"    OS.align(16)\n"
                    f"    dynamic_texture_block_{texture_block_id:02X}:\n"
                    f"    add_gfx_texture_block(texture_{texture_block_id:02X}, {len(offsets)}, "
                    f"{info['tile_format']}, {info['tile_size']}, 0x{info['width']:X}, 0x{info['height']:X})\n"
                    f"    if (0x2E + new_gfx_texture_block_count) != 0x{texture_block_id:X} {{\n"
                    f"        error \"extra GFX: texture block id mismatch\"\n"
                    f"    }}\n")
                continue
            if len(key) == 5:
                raise RuntimeError(f"GFX textures of {key[4]} were not built (build_character_file)")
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
                key = self._key(scope, particle, folder)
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

        for scope, canonical in self.alias.items():
            gfx_asm.append(
                f"    scope {scope} {{                    // same as {canonical}\n"
                f"        constant ID(0x{self.ids[scope]:X})\n"
                f"        constant INSTRUCTION_ID(0x{FIRST_INSTRUCTION_ID + self.gfx_number[scope]:X})\n"
                f"    }}\n")

        blocks_asm.append(self._dynamic_asm())
        text = self._hook_dynamic(text)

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
