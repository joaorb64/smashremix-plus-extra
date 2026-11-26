# Blitz authoring guide

The full first-pass candidate is committed as baseline `7241fe4`. The later
jump, throw and catch polish build has also passed offline qualification:
58 tests with no skips or failures. See [VALIDATION.md](VALIDATION.md) for both
captures and the limits of those checks. After the user authorized emulator
diagnosis, a full saved-source rebuild passed 67 tests and booted in two fresh
Project64 processes. Native screenshots show the Remix startup notice and
running tutorial. The rebuild reproduces the delivered ROM exactly; the
reported black startup did not recur after clearing the old emulator session.
See [VALIDATION.md](VALIDATION.md) for the captured build and live evidence.
Blitz selection, match play and individual moves still need live acceptance.

**Blitz** is the NFL Blitz football player package. Its working appearance is a
four saved team uniforms, with broad pads and helmet: Chicago Bears, Miami
Dolphins, San Francisco 49ers and Dallas Cowboys. The default remains Bears. The
model and original motions come from the locally archived Blitz 2000 arcade
source kit; this is not a claim that the original N64 player mesh was extracted.
The supplied N64 ROM contributes locally inventoried textures, an unnamed
209-record motion bank and audio-bank candidates.

The editable native source is `blitz.blend`, using Blender **5.2.x**. The
`HumanoidRig` retains the native 26-joint Captain Falcon contract. Source
`SOURCE_*` Actions retain the imported Blitz motions; saved `BLITZ_*` Actions
own the fitted game animation. The research scene in ignored
`artifacts/blitz/authoring/blitz_player_first_pass.blend` remains separate.

## Edit and build

1. Open `blitz.blend`, select `HumanoidRig` and choose a saved `BLITZ_*` Action.
2. Edit allowed bone rotations and pelvis motion at 60 FPS. Keep bone names,
   hierarchy, rest transforms, object transforms and scale unchanged. Runtime
   compatibility bones and item attachments are part of the native contract.
3. Preserve pose marker names. `HIT_1_ON/OFF`, `BALL_SHOW/RELEASE`, `LAUNCH` and
   throw-release markers supply compiled event timing. The exact saved Action
   and active binding file own the current ranges, not this prose.
4. Save the source, then run the ordinary build wrapper below. It exports the
   saved scene, validates complete outputs and captures a matched ROM/symbol
   set. It does not regenerate the scene or overwrite authored Actions.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build-blitz.ps1
```

The build uses the locked Python environment, pinned native submodule, local
`smashremix/roms/original.z64` donor and `smashremix/roms/ssb.rom`. It never
installs/upgrades dependencies. The verified donor SHA-256 is
`CF2E1875A9B136975E03799FEB1EF38D1C351EC153017CE077E3092C72627846`.
Use the fighter ID printed by the current build. Keep `main.bin`,
`character.bin`, dependency lists, generated event data and config offsets
together; never hand-patch a generated binary.

Successful captures now also contain `boot/boot.json` and a CRC-specific
`boot/Project64.rdb` section. The boot report checks the final ROM checksum
and compiled DMA contract. The RDB section supplies the repository's explicit
compatibility settings; after closing Project64, append that section to its
existing `Config/Project64.rdb`. The build never edits an installed emulator.
These artifacts do not establish a successful boot or fix the reported black
screen by themselves.

`animation_sources.json` selects active bindings. The initial Phase 1 capture
exposed the locomotion subset with inherited combat. Later candidate captures
enable the complete combat bindings after offline foundation checks. Those
checks do not complete the live foundation gate. Files or Actions present on
disk are not evidence that a move is enabled or accepted in the current ROM.

## Current polish pass

The pass refines 11 targeted Actions, preserving 75 other Action fingerprints.
Ready stance, jump anticipation, four jump variants and landing have been
reworked. Native full-stick, full-button, short and double-jump checks confirm
an 8% reduction in ordinary launch impulse.

Neutral B has a stronger windup, extension and follow-through, with the held
ball shown at tick 2 and released at tick 12 of a 34-tick Action. Its authored
release point is approximately native Y=400/Z=250 after the 1.05 size factor.
The pass travels at
horizontal speed 140, with initial vertical speed -8 and gravity 0.45.

Up B adds a native jump ring at launch and a hand-centered catch flash with
matching sound cues. Compiled native-call tests verify their marker timing,
once-only dispatch and interruption cleanup. Blender previews show the
authored pose and held football; they do not render these native effects.
Visible in-game effect quality and gameplay feel remain unobserved.

## Required controls and validation gates

| Input | Intended Blitz behavior |
| --- | --- |
| Neutral A | Stiff arm |
| Running A | Grounded shoulder charge with driving footwork |
| Neutral B, ground/air | Once-per-throw football release; owner-aware projectile |
| Down B, ground/air | Forward spear tackle |
| Up B, ground/air | Upward pass-catching attack/recovery, then helpless fall |
| Down air | Falling body drop with collision-owned landing |
| Remaining combat | Football-themed normals, aerials, throws and situational attacks |

Smash 64 has no side-special input. The earlier forward-smash spear/down-B
body-drop proposal is superseded by the controls above. Initial tuning is
editable; source timings and runtime constants must remain matched.

The implementation sequence is Phase 1 native foundation, Phase 2 complete
moves, Phase 3 animation/gameplay/presentation polish, then Phase 4 asset-needs
report. A successful export/build is compilation evidence. A Blender render is
offline geometry/animation evidence. Neither establishes a selectable,
crash-free fighter or accepted gameplay. Captured build artifacts under
`artifacts/blitz/builds/` retain ROM, symbols and input hashes; phase validation
must identify the exact captured ROM it tested.

The baseline passed 56 tests. The new polish capture passed all seven offline
check groups and 58 tests, with no skips or failures. Its matched-ROM audit
covers 76 resources, all 73 animations, 17 texture tiles and Blitz display
routing. Gameplay acceptance remains untested. The checks below describe
future live acceptance. See [VALIDATION.md](VALIDATION.md) for exact results,
boundaries and captures.

Before marking a phase playable, observe the actual Blitz model selecting,
spawning, moving, taking damage, dying and respawning, and finish a stock match.
Full acceptance adds both facings; short/full hops, double jump, turns, slopes,
platforms and fast fall; every A/B move on hit/shield/whiff; interruption;
items, grabs, ledges and defense; short opponents; offstage recovery; two Blitz
fighters; football reflection/expiry/owner cleanup; and Tag Team residency when
supported. Record untested cases explicitly. No live acceptance is implied by
this guide.

## Display assets and previews

The CSS portrait is a model-rendered helmet/bust, with a matching flash. The
stock icon is deliberate 8×10 helmet pixel art. A single original football
mesh supplies the series silhouette, HUD emblem and player-colored rotating
results emblem. The native CSS nameplate is `BLITZ`; single-player and results
use `Blitz`. The four requested costumes use actual archived arcade atlases;
see [UNIFORMS.md](UNIFORMS.md). No specific real player/number is selected.

Render previews explicitly, through the machine-wide heavy-resource lease:

```powershell
.venv/Scripts/python.exe scripts/heavy_resource.py --task 'Blitz model preview' -- 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -t 2 --background --disable-autoexec extra_characters/Blitz/blitz.blend --python-exit-code 1 --python scripts/blitz/render_preview.py -- --output-dir artifacts/blitz/previews --slots IDLE,RUN,JUMP --facings three-quarter,right,left --sheet
```

After combat bindings are installed, use `--slots MELEE --contact-only --sheet`
for all contact poses, or `--slots NSP_GROUND,USP_GROUND,DSP_GROUND` for specials.
Use `--motion-sequence --frame-step 2 --slots RUN` to inspect the loop. These
helpers mute NLA tracks and set materials/displays only in memory; they never
save the canonical source. Game physics, hit effects, particles and opponent
contact are not simulated. The held football follows `BALL_SHOW` through the
exclusive `BALL_RELEASE` marker when the display is present.

To recreate identity assets after a model revision:

```powershell
.venv/Scripts/python.exe scripts/heavy_resource.py --task 'Blitz portrait' -- 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -t 2 --background --disable-autoexec extra_characters/Blitz/blitz.blend --python-exit-code 1 --python scripts/blitz/render_identity.py -- --output artifacts/blitz/identity/portrait-render.png
.venv/Scripts/python.exe scripts/blitz/prepare_identity.py --render artifacts/blitz/identity/portrait-render.png --output-dir artifacts/blitz/identity
.venv/Scripts/python.exe -m unittest discover -s scripts/blitz -p test_presentation.py -v
```

`identity-preview.png` shows each image at its actual native size and enlarged
with nearest-neighbor pixels. `identity-manifest.json` records hashes, sizes,
native logo measurements and the visible single-player name width. The 1P
texture is padded to whole eight-byte rows to prevent native texture shearing;
use its recorded visible width in config when needed. All four saved uniforms
have matching helmet stock palettes, preserved by routine identity generation.

## Provenance and remaining inputs

The source manifest in `artifacts/blitz/source/manifest.json` pins the arcade
source revision `89f840d58d152a2a9f230cb8d0cdffbd554c8ded`, conversion reference
revision and per-file SHA-256 values. The package fits the original 15 rigid
source segments to the native rig without altering its rest skeleton. Atlas
tiles are clipped/remapped to the RGBA16 surface budget. The generated model
report supplies measured triangles, tiles, bytes and headroom.

The original N64 ROM stays local and unmodified. `inventory_audio.py` validates
947 effect/voice-bank samples, 74 instrument-bank samples and 20 sequence
candidates, writing metadata only. Sample names and playback rates remain
unmapped. A custom announcer name, voice clips or victory cue should not be
requested from the user until the available source banks are audited. The
exact missing integrations, fallback behavior and optional identity choices
are itemized in [ASSET_NEEDS.md](ASSET_NEEDS.md).
