# GFX (particle effects)

A GFX is a burst of particles built from PNG frames. Each particle is a
self-contained script — its own sprite (frames), velocity, lifetime, size,
colors and animation. The build compiles these into SSB64 `lbParticle` scripts
and registers them in `src/GFX.asm`.

## Where GFX live

A GFX is a folder with a `config.yaml`. It can live in three places:

- `extra_gfx/<Name>/`           -> `GFX.<Name>`            (global, shared by everyone)
- `extra_characters/<Char>/gfx/<Name>/` -> `GFX.<Char>_<Name>`  (character-specific)
- `extra_stages/<Stage>/gfx/<Name>/` -> `GFX.<Stage>_<Name>`    (stage-specific; `/` in a
  stage variant name becomes `_`, e.g. `<Stage>/dl` -> `GFX.<Stage>_dl_<Name>`)
- `extra_items/<Item>/gfx/<Name>/` -> `GFX.<Item>_<Name>`         (item-specific)
- `extra_items/<Item>/<Part>/gfx/<Name>/` -> `GFX.<Item>_<Part>_<Name>` (a part of an item, e.g.
  one assist of the Assist Trophy: removing the part's folder removes its GFX too)

A folder whose name starts with `_` is ignored (useful for keeping unused
experiments around).

A character GFX's textures are only in memory while that character is loaded: they are
built into the character's own file (`gfx_textures`, loaded with its main file), and a
spawn while the character isn't loaded draws a blank texture. Put `always_loaded: true`
in the GFX's `config.yaml` to keep its textures resident all the time like a global GFX
(e.g. when another character or a stage spawns it).

## Config

A GFX is a list of particles under `emit`, or (without `emit`) a single particle
whose `script` sits at the top level. A particle is just a `script` — a flat
list of events that mirrors the `lbParticle` bytecode 1:1.

```yaml
base_gfx: 0x1C    # optional, see "Referencing a GFX" below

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
```

The **sprite** (texture block) is the unique images used by `frame` events, in
first-seen order. A frame image resolves against the GFX folder first, then the
character/stage's `gfx/` directory, so shared sprites can sit directly in `gfx/`
and be referenced by a bare name. Identical `(format, width, height, images)`
sprites are deduplicated into one texture block — several particles (even in
different GFX) share a sprite without duplicating its textures.

The only non-event fields are the optional texture config:

```yaml
    format: rgba5551    # rgba5551 | rgba32 | ia8 | i8 (default rgba5551)
    width: 16           # default: largest frame rounded up to a power of 2
    height: 16
```

### script (events)

Each event is one bytecode op. `loop` wraps its nested list of events in
SETRETURN..RETURN (repeat until the particle's lifetime expires); without a
`loop`, the script plays once and dies.

```yaml
    script:
      - color: [255, 255, 255, 255]             # prim color (instant)
      - color: {to: [255, 255, 255, 0], over: 30}   # fade prim color (incl. alpha)
      - env_color: [255, 255, 255, 128]         # env color (instant; enables ENVCOLOR)
      - env_color: {to: [255, 255, 255, 0], over: 30}
      - size: {to: 200.0, over: 30}             # scale (lerp)
      - wait: 5                                 # pause 5 frames (no frame change)
      - loop:
          - frame: [orb_0.png, 3]               # show orb_0 for 3 frames
          - frame: [orb_1.png, 3]
```

Full event list (each event compiles to one bytecode op):

| event               | value                     | what it does |
|---------------------|---------------------------|--------------|
| `frame`             | `[image, dur]` or `{image, for}` | show `image` for `dur` frames (advances the animation) |
| `wait`              | frames                    | pause N frames, keeping the current frame |
| `velocity`          | `[x, y, z]`               | set the velocity (direction + speed) |
| `gravity`           | number                    | set gravity — subtracted from vel.y every frame |
| `friction`          | number                    | set friction — velocity is multiplied by it every frame |
| `size`              | `x` or `{to, over}`       | set (or lerp over N frames) the particle's size |
| `lifetime`          | `x` or `{base, rand}`     | set the remaining lifetime; `rand` adds a random amount |
| `color`             | `[r,g,b,a]` or `{to, over}` | set (or fade) the tint color; multiplies the sprite's RGB *and* alpha |
| `env_color`         | `[r,g,b,a]` or `{to, over}` | set (or fade) the secondary color; enables env-color blending |
| `velocity_angle`    | degrees                   | rotate the velocity by N degrees around a (random) axis |
| `velocity_mag`      | `x` or `{base, rand}`     | set the speed (magnitude), keeping the current direction |
| `velocity_scale`    | scalar                    | multiply the whole velocity by a scalar |
| `velocity_scale_axis` | `[x, y, z]`             | multiply each velocity axis by its own scalar |
| `position_rand`     | `[x, y, z]`               | offset the position by up to N units per axis (random) |
| `death_chance`      | percent (0–100)           | % chance each frame to die early |
| `color_rand`        | `[r,g,b,a]`               | add a random amount to each color channel |
| `env_color_rand`    | `[r,g,b,a]`               | add a random amount to each env-color channel |
| `size_rand`         | `{target, rand, over}`    | lerp size toward `target` + a random amount |
| `frame_rand`        | range                     | start on a random frame (0..range) |
| `alpha_blend`       | (none)                    | smooth alpha blending using `env_color`'s alpha |
| `dither`            | (none)                    | enable alpha dithering (soft edges on 1-bit alpha) |
| `noise`             | (none)                    | use noise as the color-combine source |
| `mask`              | `s`, `t`, or `st`         | texture wrap/clamp on the S and/or T axis |
| `loop`              | list of events            | repeat the nested events until the lifetime expires |
| `end` / `dead`      | (none)                    | kill the particle |

## Color and transparency, in detail

Every particle has two RGBA color inputs:

- **prim color** (`color`), default white. Always applied multiplicatively
  (`texture * prim`) for both RGB and alpha. This is the tint/opacity lever.
- **env color** (`env_color`), default black. A second multiplier used only when
  the `ENVCOLOR` flag is set; then the combine is `texture * prim * env`.

Alpha (transparency) is the product of:

1. The **texture's own alpha**, set by `format`: `rgba5551` = 1-bit (on/off),
   `rgba32` = 8-bit, `ia8` = 8-bit alpha + intensity, `i8` = intensity only.
2. The **prim color's alpha** (multiplies the texture alpha).
3. The **alpha compare/blend mode**:
   - default: hard threshold + alpha dithering (`G_AD_PATTERN`) — fakes soft
     edges on 1-bit alpha.
   - `alpha_blend`: smooth blend using `env_color`'s alpha.
   - `dither`: alpha-compare dither mode.

So a `color: {to, over}` alpha fade is a dithered fade; `alpha_blend` +
`env_color` gives smooth env-alpha blending.

## Referencing a GFX

The build generates, for each GFX:

```
scope <Name> {
    constant ID(..)             // moveset GFX command id
    constant INSTRUCTION_ID(..) // the particle script / burst id
}
```

A character's movesets can use a placeholder id mapped in its `config.yaml`:

```yaml
gfx:
  "1FF": DeathOrb     # moveset GFX command 0x1FF -> GFX.<Char>_DeathOrb.ID
```

Otherwise reference `GFX.<Scope>.ID` directly from asm (e.g. a stage or the
Death-orb hook). `base_gfx` (default `0x1C`) picks the vanilla effect routine
(`ftParamMakeEffect`) whose kind the GFX borrows; see the moveset notes in
`extra_characters_guide.md` for the list.

## Templates

Ready-to-copy examples live under `templates/gfx/`:

- `ring_burst/`   — an 8-way radial burst (the simplest "burst" shape)
- `fading_spark/` — a single particle that shrinks and fades out
- `smoke_puff/`   — a particle that grows and fades (size + alpha fade)
- `debris/`       — gravity-affected particles with random velocity
