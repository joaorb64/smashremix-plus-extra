# Bomberman native implementation notes

Read-only implementation research, December 6, 2026. This is a proposed
implementation route, not a built or gameplay-qualified package. The coordinator
owns all Bomberman source, scene, export and build changes.

## Donor and import route

Use **Mario's native ABI** with Bomberman's supplied segmented source mesh.
Mario offers a compact biped hierarchy, native punches/kicks for a temporary
baseline, item attachment joints, facial texture switching and shield support.
Do not fit Bomberman to Falcon's proportions just to reuse a humanoid exporter.
The existing `scripts/*_humanoid/profile.py` implementations are character-specific
26-joint Falcon contracts; retain those implementations unchanged.

The generic route already exists:

1. `scripts/ssb64_model/ssb64_model.py new MARIO extra_characters/Bomberman`
2. Export that package to an ignored working directory, preserving its manifest.
3. Replace donor geometry with the supplied OBJ, UVs and textures. Assign each
   segmented source object to its native anatomical joint with rigid weight 1.
4. Save a self-contained authored scene in Bomberman's package. Author dedicated
   motion Actions. Import model, expressions, hurtboxes, shield pose and changed
   animations together through the generic importer.
5. Retain both source and fitted front/side preview evidence before advancing.

The local `original.z64` FTData table was read without mutation to confirm:

| Resource | Mario file ID |
| --- | --- |
| Main | `0xCB` |
| Moveset | `0xCA` |
| Character/model | `0x128` |
| Shield pose | `0x12A` |
| Special files 6..9 | `0xCC`, `0x164`, `0x129`, `0` |

The same bounded read found Main internal/external heads `0x114/0`, character
heads `0x8/0x5724`, FTAttributes offset `0x428`, and **25 body descriptors**.
Fresh export/import output must supply the final heads; these are donor values.
`new_character.py` reads the native table and counts costumes rather than
hardcoding those values. It also preserves actual character dependencies,
including the electric skeleton's external data.

The descriptor indices below were identified from native hierarchy and bind
positions. Runtime joint ID is descriptor index plus four.

| Source role | Descriptor index |
| --- | --- |
| Torso/body | 2 |
| Head/face/helmet/knob | 8 |
| First arm: upper, forearm, hand | 4, 5, 6 |
| Other arm: upper, forearm, hand | 10, 11, 12 |
| First leg: thigh, shin, foot | 15, 16, 18 |
| Other leg: thigh, shin, foot | 20, 21, 23 |
| Light-item attachment | 13, runtime 17 |
| Heavy-item attachment | 24, runtime 28 |

Keep the whole hierarchy and compatibility joints, including roots 0/1,
shoulders 3/9, neck 7, hips 14/19, ankles 17/22 and attachment joints. Inspect
the exported source orientation before labeling these sides left/right. The
rig and model can be fitted together while preserving native joint order and
hidden/setup contracts; keeping the old bind positions would force bad anatomy.
All inherited motion and shield poses then need fitting review.

The importer writes own edited animations with `anim_import.apply` and
`figatree.encode_animation`; inherited animations remain inherited when unchanged.
Its README introduction has stale limitations: the current later sections and
code support new alternate texture images and added model-part variants.

## Expressions and jetpack presentation

Mario has a native texture-part entry on descriptor8/runtime12, material0.
Bind the Bomberman face material to that slot, give it the source image list,
and author expression changes deliberately. Preserve neutral image0 for reset.
The actual supplied Scared/Death/Knocked pictures should be selected by observed
game-state intent, not random blinking or a constant facial loop.

Current generic editor support is documented in
`scripts/ssb64_model/README.md`, lines712–761: **Make Alternate Texture**, image
**Add**, model-part **Add (copy body)**. Expressions use moveset event `0x2B`;
model parts use `0xA0` events. `model_files.py` reads the two available texture
parts from FTAttributes+`0x330`. Avoid costume scripts that select a different
face image; palette-only costumes preserve expression switching.

A torso/back variant can show the jetpack during Up B. Variant0 must match the
ordinary body; variant1 contains body plus the pack. Clean it up on interruption,
landing, capture, KO and respawn. The supplied character ZIP does not establish
that jetpack geometry exists; source acquisition/authoring remains separate.

## Specials and action integration

Mario's existing six slots can be fully overridden without adding actions:

| Input | Ground | Air |
| --- | --- | --- |
| Neutral B | `0xDF` Fireball | `0xE0` FireballAir |
| Up B | `0xE1` SuperJumpPunch | `0xE2` SuperJumpPunchAir |
| Down B | `0xE3` MarioTornado | `0xE4` MarioTornadoAir |

Bind owned animations/movesets and replace **all callbacks**, then patch
`ground_nsp`, `air_nsp`, `ground_usp`, `air_usp`, `ground_dsp`, `air_dsp` through
`Character.table_patch_start`. Never transplant Falcon's special IDs into Mario.

Neutral and Down B can share one finite action driver with different release
position/velocity records. A consumed release marker prevents duplicate bombs
on held/skipped frames and keeps ground/air transitions from repeating release.
Neutral B throws forward in a short arc; Down B places a low stationary bomb
when grounded and releases downward when airborne. These are reversible
first-pass recommendations, not accepted final timing/balance.

## Bomb implementation

Prefer a package-owned **Item** implementation for ground collision, fuse and
slide behavior. This can remain character-scoped: `SnakeSpecial.asm:16–19`
includes `Grenade.asm` under an item scope and calls `Item.add_item(...)`.
`smashremix_extra/character/processor.py:1384` counts those registrations and
`character_appender.py:1200` reserves the shared table capacity automatically.
No manual increase to the shared `Item.asm` constant is required.

Relevant existing code:

| File / label | Useful contract |
| --- | --- |
| `extra_characters/Snake/Grenade.asm`, `item_info_array`, `flashbang_stage_setting_` | Own data-file pointer, ITAttributes footer and native constructor; handles allocation failure |
| Same, `flashbang_main_` | Fuse and gravity/ground-friction dispatch |
| Same, `flashbang_collision_` | Swept native map collision and bounce |
| Same, `flashbang_begin_resting_`, `flashbang_resting_collision_` | Ground kinetics and platform departure |
| Same, `flashbang_explosion_`, `flashbang_exploding_main_` | Native particle/explosion setup and finite item retirement |
| `smashremix/src/YoungLink/YoungLinkSpecial.asm`, `YoungLinkDSP.begin_moving_`, `moving_main_`, `moving_collision_` | A sliding ground bomb, preserved fuse, falling at an edge, wall handling |
| `extra_characters/Boris/BorisProjectiles.asm`, `rocket_detonate_` | Separate weapon-family blast lifecycle; useful double-detonation and stale-callback controls |

Native Item services and fields verified from these callers:

| Native address / Item field | Meaning in these callers |
| --- | --- |
| `0x8016E174` | Create item from own info array; returns GObj or zero |
| `0x80172EC8` | Bind callbacks from a supplied item state table |
| `0x80172558` | Apply item gravity/terminal speed to Item special struct |
| `0x80173F54`, `0x80173F78` | Ground/air kinetic helpers respectively |
| `0x801735A0` | Grounded map collision with supplied falling callback |
| `0x800DA034` / `0x801736B4` | Map detection used by the Bombchu collision path |
| `0x801737EC` | Collision/bounce response used by that path |
| `GObj+0x84` | Item special struct |
| `GObj+0x74` | First DObj, including world position at+`0x1C` |
| `Item+0x2C/0x30/0x34` | X/Y/Z velocity |
| `Item+0x108` | Kinetic state, zero ground / one air |
| `Item+0x2C0` | Fuse countdown in native Link-derived bomb callers |
| `Item+0x248` | Hurtbox enabled flag |
| `Item+0x10C` | Hitbox enabled state |

Keep BomberBomb's own state table and lifecycle. Several native Link helpers
hardcode Link/Bombchu data or change into native states: audit before reuse.
`LinkShared.create_bomb_` selects known IDs and native file pointers;
`bomb_flash_` / `bomb_explosion_` do the same. Calling the global Link bomb
factory from a new fighter does not automatically use Bomberman's graphics.
Likewise `YoungLinkDSP` is evidence, not a drop-in dependency: its hardcoded
native transitions rely on a shared state-change patch recognizing Young Link.

Use a black Bomberman ball, short fuse and source-compatible highlights in an
owned graphics file; own footer/reqlist entries keep it resident when Link and
Young Link are absent. Ground/air release, fuse, explosion and no-item allocation
are required before claiming the signature specials implemented.

For a minimal kick, a resting bomb can detect a nearby actively moving
Bomberman and switch to a slide state once. Classical run-into-bomb kick is a
reasonable first-pass control; it does not require pickup/holding complexity.
Choose the sign from the kicker-to-bomb direction, keep remaining fuse unchanged,
and apply a short re-kick cooldown. Repeated overlap must not reset fuse or
accelerate every update. Read current live fighters from the native GObj player
list (`0x800466FC`, next at+4), check actual Bomberman ID and action/kinetics,
then require matching height and a bounded forward contact. This avoids relying
on an unvalidated saved creator pointer after deaths or Tag Team replacement.
Any permission for all fighters to kick, instant attacks to detonate, or chain
reactions remains a separate balance/design choice.

Avoid copying Snake's creator grenade counter and raw saved creator struct:
that adds cleanup obligations on blast-zone destruction, owner death and swaps.
An optional cap can count own live bomb items when releasing, using their actual
custom ID, instead of maintaining stale per-player counters.

## Up B implementation

Use Bomber Jet as visual inspiration with a finite rise and small controllable
horizontal drift. Keep the body composed and upright. The clean native movement
template is `extra_characters/Boris/BorisUSP.asm`: package-owned launch event,
ground/air physics, ledge/landing collision and special fall. Do not retain its
keyboard, flips, hitboxes or Falcon-specific action IDs.

Useful services: `0x800E6F24` status change; `0x800DEEC8` fighter to air;
`0x800DEE98` fighter to ground; `0x800D8BB4` ground friction;
`0x800D90E0` ordinary air drift/gravity; `0x800DDDDC` platform departure;
`0x800DE80C` air landing/ledge contact; `0x801438F0` special fall.
The caller-specific register/stack ABI must follow the template.

Use the improved `ScorpionSpecial` frame handling that distinguishes valid
initial frame0 from terminal0, and its wall/ceiling collision check if forcing
velocity during thrust. Consume available jumps on launch and again after
ground-start walk-off, since native SetAir can reset jumps. Restore ordinary
gravity/drift when thrust ends; clean jet visibility and owned scratch on every
status exit. Do not implement recovery by directly writing position.

## Focused acceptance gates

- Source/fitted/packed front and side model, face and prop previews.
- Native dependencies/relocation chains and all six special bindings.
- Single release at marker, skipped/held frames, floor loss/landing before and
  after release, interruption before marker, full Item pool suppression.
- Dropped resting/airborne fuse, kick once, slide off ledges, walls, expiry,
  explosion retirement, ownership/team behavior and foreign items unchanged.
- Thrust start/end, jump consumption, wall/ceiling, ledge grab, special landing,
  interruption, KO and respawn jet/expression reset.
- Scoped append/assembly, fresh fighter ID/CRC, canonical InputDelay and manual
  emulator acceptance remain coordinator/user work. This research ran none.
