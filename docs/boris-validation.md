# Boris foundation, walk, GoldenEye mesh and RC-P90 — 2026-09-19

The foundation, first-walk and initial mesh sections below are historical
evidence. The neutral-B implementation and animation handoff start under
**RC-P90 neutral special**; the latest build is recorded under
**GoldenEye-style pointed muzzle flash** at the end of this document.

## Repository and source ownership

This independent repository starts at the reusable Humanoid checkpoint
`16aeaa2`, tagged `humanoid-foundation-checkpoint-2026-09-19`. The original
checkout remains at `C:/Users/jack/smashremix-humanoid`. Boris uses branch
`codex/boris-foundation` at `C:/Users/jack/smashremix-boris`. Both the repository
and pinned Smash Remix submodule have independent Git objects, without
alternates, shared hardlinks or linked-worktree storage.

The +EXTRA baseline remains `43776c4192250bf6bec875c6d6e9949eddc9dc77`, with
Smash Remix `5e04fe7fcd023cd43c71f25f89bb6e810d254d55`. No dependency versions
changed. The new local virtual environment was installed from `Pipfile.lock`.
The `foundation` remote points to the local saved base and `upstream` to
+EXTRA. There is no published Boris repository or configured Boris remote.

`extra_characters/Boris/boris.blend` is the authored source, copied unchanged
from the returned `humanoid-boris.blend`. The supplied creation/validation
scripts were inspected but not executed; the `.blend` owns the Action. The
rig and mesh keep their `HumanoidRig` / `HumanoidMesh` names deliberately, so
the established authoring contract is unchanged. There is one active character
package for this project, Boris; the generic base is preserved in its tag and
separate checkout.

| Input | SHA-256 |
| --- | --- |
| Incoming `boris-walk-smash-handoff.zip` | `3EEFFF9FE12757B4B808B9C6FD0E40C88949CF09B55627FA85B9E1B2B3017F6C` |
| Authoritative `boris.blend` | `B95F3A77922D5B9919F3D96DED56BC1421D9A4D8F32BF5F18B149B7D80EC0F59` |
| Unchanged skeleton `profile.json` | `1AB900B6D35774F0093397F865258220F903FDDEDE22909DA2AD7E89D2A690AF` |
| Exported `animations/WALK.bin` | `A75A95BB3CDB649AC749979BF96E4B74FFE376BE8C6AC3797F0474B6DE8E6038` |

The archive and validation diagnostics are retained locally under
`artifacts/boris/handoff/`; only the actual authored source and reproducible
package inputs/outputs are tracked. The preview video is not a build input.

## Walking integration

`animation_sources.json` now binds `WALK` to `BORIS_WALK`, alongside the original
idle and taunt. The exporter stages and validates all five generated binaries
together. All three native walking actions use this file, with their existing
physics and slope-contour scripts intact. Joint-unlock flags match the proven
custom-animation path.

The Action spans frames 0–43 at 60 FPS: 43 intervals, 44 sampled poses, 26 joint
streams, 4,784 bytes. Every stream's packed final pose matches its start.
All three native walk-cycle length fields are derived from the exported
duration. This keeps phase changes between slow, medium and fast walking
consistent when the authored duration changes; no duplicated duration setting
or runtime timing patch is needed. Native cargo-walk fields are unchanged.

Falcon's walk scripts contain only slope contouring and end commands, with no
timed footsteps to adjust. Native playback remains 1.0x for all three states,
while stick input changes ground speed. Some foot sliding may therefore remain
in this initial animation test. Run/dash and other gameplay Actions remain
native placeholders. Boris's appearance is still the humanoid mannequin.

The inherited special-move repair is registered under Boris's own character
identity and resource slots. The original five package-local dispatch hooks,
native hand mapping and Tag Team resource preloads remain in place.

## Verified offline

- Strict Blender validation passes for BORIS_WALK, including evaluated poses,
  immutable attachments, hierarchy, scale and loop closure.
- Handoff mesh and skeleton exactly match the saved base. Main/model and both
  original Actions export identically before applying the three derived walk
  length fields. The visible model is still 534 vertices and 1,004 triangles.
- All 28 Python format/profile/model/pipeline tests pass. Missing or mismatched
  WALK staging leaves the installed package untouched. Different loop durations
  update only the three intended native length fields.
- Blender animation and model integration checks pass in this repository:
  source edits change the intended outputs, invalid inputs fail, and the
  source scene is preserved.
- Full source export, append, assembly and CRC generation pass. A second fresh
  export reproduces all five package outputs.
- Four compiled-ROM walk checks pass: exact animation resources, flags,
  cycle lengths, inherited scripts/physics, and separate idle/taunt bindings.
- Five compiled-ROM special-move checks pass, including resource ownership,
  the right-hand selector, Tag Team preloads and other-fighter comparisons
  against the saved repaired Humanoid ROM.

## First Boris test build

Build directory: `artifacts/boris/builds/20260919-194719-459-Boris/`.
Use its `Boris.z64`, `build.json` and matching `symbols.log` together.
Fighter ID is `0x4D` for this build.

ROM SHA-256:
`AFB995F33EE593E7CAEABBC1F2C637A17412CB68FCA4EB9BADC50FAF510FE9CF`.

The build manifest records package hashes and links to the exact Blender
export manifest. `walk-tests.txt` and `runtime-tests.txt` record the compiled
checks. Generated ROMs, symbols, logs and local diagnostics are ignored.

## User-run emulator test

Select the left bonus-character strip, then cycle to the entry after Piano
with R/Z. From initial Dark Samus, one Z wraps to Boris. The current portrait
is still the Mario placeholder with `BONUS CHAR.` nameplate.

1. Gently tilt the analog stick to walk. Try both directions and gradually
   vary the tilt through all three walking speeds. Check looping and phase
   transitions; a full flick can enter native dash/run instead.
2. Release to idle, turn, walk again, and use L for the articulation taunt.
3. Check slopes and foot sliding at actual movement speeds.
4. Retest neutral B and down-B on ground and in air, up-B with and without a
   catch, entry/respawn, and specials after Tag Team swaps.

This ROM has not been run in the emulator by the agent. The inherited profile
remains `candidate`; the full lifecycle and edited-mesh/Action live acceptance
checklist in the authoring guide is still pending user validation.

## GoldenEye mesh conversion

The user supplied `Nintendo 64 - GoldenEye 007 - Characters - Boris
Grishenko.zip`. It contains one OBJ/MTL mesh and 20 texture maps. The archive
contains no executable authoring workflow; only mesh/material/image data was
imported. Original files remain under `artifacts/boris/mesh-import/source/`.
The previous authored mannequin is preserved locally as
`artifacts/boris/mesh-import/before-boris-mesh.blend`.

| Input/output | SHA-256 |
| --- | --- |
| Supplied GoldenEye ZIP | `E07CC7755A161869C10E00C362F9F6C46BD158CCDB27BE89E5C1D3A126CE76B9` |
| Supplied `boris.obj` | `CAFBA7EEA997B39F178D55C5804FCA5D5954220A91FF380471AA8DD773E9CDF9` |
| Current authored `boris.blend` | `1FA2EBA5C9FDFE9AF4E2B292980DC7AD9875ACDFCC30801EF44EEFCEE4FEBFBD` |
| Generated `character.bin` | `174839EEB2F82397BCF65C5A99F66F60846B7F3896576210FE93AB13D706C6DB` |
| Generated `main.bin` | `DC4253041A6C7AC32EDC04A9005E729A58CF82DFEBD2AD0FA9CA51F8544BB6BA` |

`scripts/boris/import_goldeneye.py` records the one-time fit. It maps measured
source limb landmarks to the existing native rest skeleton, splits the shirt
at the pelvis/spine pivot while interpolating UVs, assigns one full-weight
bone per triangle, and adds 177 cap triangles to close rigid joint ends. The
result has 385 vertices, 685 triangles and 16 visible owners. All textures are
packed into the authored `.blend`; the Downloads folder is not a build input.
Source geometry and UVs are retained through fitting, with native dimensions
for all texture maps. The original skeleton profile, rig rest matrices and
IDLE/TAUNT/WALK animation binaries are unchanged.

The model exporter now supports direct single-image Principled materials in
addition to the prior solid-color contract. It generates RGBA16 texture loads,
per-corner UV coordinates and relocated image pointers in the model resource.
It deduplicates image bytes, checks TMEM and LoadBlock DXT limits, disables
inherited texture-coordinate generation and restores alpha comparison/filter
state on exit. Existing flat-only model output remains byte-identical.
The implementation used Gengar's relocated texture loads as reference; its
skeleton or gameplay integration was not copied.

The seven 32x32, six 32x48, three 32x64 and four 48x32 images occupy 57,344
bytes as RGBA16. The generated model is 153,928 bytes, below the 262,140-byte
relocation limit. Non-power-of-two maps use EXTEND; power-of-two maps use
REPEAT. Closest sampling retains the source's low-resolution appearance.
The glasses' separate packed copy thresholds 37 antialiased edge pixels to
binary alpha at 0.5, with the original PNG preserved in local source evidence.
This is a cutout, not translucent blending.

## Textured Boris offline verification

- All 36 Python format/profile/model/pipeline and texture checks pass.
  Artifact-based compiled-ROM checks are run separately with the exact
  ROM/symbol pair.
- Blender animation, actual-model and packed-image/UV integration checks pass:
  ordinary edits reach the exported bytes, restoration is deterministic,
  unsupported inputs fail, and the rig/source remain unchanged by export.
- A fresh Blender re-export reproduces all five generated package binaries.
- Full source export, append, assembly and CRC generation pass through
  `scripts/build-boris.ps1`, using the existing dependency lock.
- Five compiled-ROM special-move checks pass, including comparisons with the
  earlier Boris ROM. Four compiled-ROM walk checks pass. The native InputDelay
  source remains unchanged.
- Four compiled-ROM model checks pass: the ROM contains the exact exported
  main/model bytes, resolved dependencies, both detail-level skeletons, native
  visual variants and relocated RGBA16 texture loads. All 13 compiled checks
  pass against the same ROM and matching symbols.
- Blender idle, walk and bent articulation images are retained under
  `artifacts/boris/mesh-import/preview/`. These inspect the authored geometry;
  they are not emulator screenshots or evidence of live RDP rendering.

Current build directory: `artifacts/boris/builds/20260919-202812-007-Boris/`.
Use `Boris.z64`, `build.json` and its matching `symbols.log` together.
Fighter ID is `0x4D`.

ROM SHA-256:
`0D024DB3D2BB6861184D8CF882F7F35AB165B500BD7AC85DCE28CB85FBCBD7B4`.

## Remaining live and character work

The emulator has not been operated. Test this exact ROM manually: select the
bonus entry after Piano, inspect both facings and the glasses/face/shirt UVs,
then test idle, walk, taunt, native specials, damage, respawn and Tag Team swaps.
Assess the angular shoulder/knee seams and the modified proportions during
real gameplay. This first pass retains native Falcon gameplay and most Actions;
Boris-specific moves, portraits and the selection nameplate remain future
character work. The portrait is still Mario and the nameplate is `BONUS CHAR.`.

## RC-P90 neutral special

Implemented on `codex/boris-foundation` after approval of
`docs/boris-neutral-b-plan.md`. Boris now owns neutral B on ground and in air:
show the supplied gun, fire three rounds, holster, and recover. Falcon Punch's
action behavior, hitboxes, voice and effect script are replaced for Boris.
Other specials retain the established native registrations. Native InputDelay
matches the pinned submodule byte for byte.

The incoming RC-P90 OBJ/MTL/PNG archive was treated as asset data. Its SHA-256
is `2EE53F28602999B6682A99464E5F46094BB1B81B2ABB378124326703154BA04B`.
Original data, the pre-edit `.blend`, fitting report and previews remain under
ignored `artifacts/boris/rcp90-import/`. Builds do not depend on Downloads or
rerun the one-time `scripts/boris/import_rcp90.py` operation.

The authored gun is `BorisRCP90`, with 157 unique positions and 252 triangles,
rigidly weighted to `hand.R`. Four 32x32 textures retain their UVs and packed
pixels; the supplied opaque 1x1 swatch becomes a flat color. The body remains
385 vertices / 685 triangles. The matched model has 937 total triangles and
177,136 bytes, below its relocation limit. The profile, rest skeleton, native
hand-form references and original IDLE/TAUNT/WALK binaries are unchanged from
the prior textured build. The initial RC-P90 candidate also kept `main.bin`
unchanged; the first-shot correction below adds its missing bullet dependency.
`profile.json` retains SHA-256
`1AB900B6D35774F0093397F865258220F903FDDEDE22909DA2AD7E89D2A690AF`.

The new display is separate from all normal hand forms. The move invalidates
the current hand form, assigns the generated hand-plus-gun display, and uses
the native model reset and status callback for restoration. Primary native
code inspection corrected Piano's old comment: `0x800091F4` removes materials;
it is not a saved-display stack. The engine's detail-switch routine skips the
invalidated form, so the override persists until holster/exit. No shared hook
or skeleton change is needed, and the gun does not consume a held-item slot.

`BORIS_NSP_GROUND` and `BORIS_NSP_AIR` are clearly marked placeholder Actions
for the user's final animation. They currently share a 42-tick timeline:
show 5, shots 12/17/22, hide 33. Their Action markers generate `nsp_data.asm`.
The runtime consumes each elapsed event once and preserves the cursor/frame
across ground/air transitions. A forced exit restores the normal hand and
cancels pending rounds. See the authoring guide for replacing or retiming the
Actions; matching schedules do not require identical ground/air poses.

Initial round tuning: 3% damage, speed 200 native units/tick, 18-tick lifetime,
low knockback, reflection enabled, absorption disabled, and deletion on
stage/shield/hurtbox/clash contact. A small gold tracer, existing GoldenEye
shot sound and Peppy muzzle/impact effect provide test feedback. Bullet data
is generated from declared source in `scripts/boris/projectile.py`, with no
external resource dependencies. Boris owns its slot and Tag Team preload.

## Initial RC-P90 offline evidence (superseded after live crash)

- 43 Python tests pass; artifact-dependent compiled suites are intentionally
  skipped by ordinary discovery and run separately below.
- Four Blender integration scripts pass: native animation format/poses,
  actual-model editing, packed texture/UV editing, and RC-P90 separation,
  Action/event binding, decoded poses and deterministic source restoration.
- 27 compiled-ROM checks pass against the final matching ROM/symbols:
  5 native-effect regressions, 4 walk checks, 4 model checks and 14 RC-P90 checks.
  Existing-fighter selector comparisons use the preceding textured Boris ROM.
- RC-P90 tests execute bounded compiled MIPS, including native model-form,
  detail-switch, status-reset/callback, lifetime and reflector instructions.
  They check default-hidden geometry, all three native hand forms at both LODs,
  cleanup, repeated/skipped frames, transitions, both firing directions,
  projectile allocation exhaustion, resource ownership and Tag Team loading.
  Constructors and collision services remain explicit test boundaries; this
  is not a gameplay simulation or evidence of live rendering/collision feel.
- Two complete fresh export/build runs reproduce all ten generated outputs
  and the exact same ROM hash. The final export records current executable
  exporter-source hashes. The build records every generated resource and
  runtime assembly/config input. No dependency installation or upgrade occurred.
- Blender draw/fire/recoil/recovery images are saved under
  `artifacts/boris/rcp90-import/preview/`. These show the placeholder motion and
  asset alignment, not emulator output. The underlying body has the previously
  documented first-pass rigid joint seams; final hand/recoil posing remains
  user-authored work.

Initial build: `artifacts/boris/builds/20260919-222450-812-Boris/`.
Use its `Boris.z64`, `build.json` and matching `symbols.log` together.
Fighter ID: `0x4D`.

ROM SHA-256:
`EC2E1CD9CB7150324C53D6D05F058241A233B1DDFEE0100F7A8C952D014EE96B`.

| Authored/generated input | SHA-256 |
| --- | --- |
| `boris.blend` | `A8317D48AF497074A71EF4E58928ABF35493E665002AE7E7500F3951FE6349CC` |
| `character.bin` | `AA3150302C56C4110286C723C5B696DA8AEA752990667A949DD039253063F122` |
| `bullet.bin` | `8593662F3616B3720C650B43D472AA051A6869E7F17B93DCBE880510D3E336FE` |
| Each initial neutral-B animation | `B25389EA9022D9C6CE640DFBA639406800C9E2E2117AA1E39669023C6448F3FD` |

The agent has not operated the emulator. The user's subsequent test exposed
the first-shot crash documented below. Manual acceptance remains: select Boris
(bonus entry after Piano), check grounded/airborne three-shot bursts, both
facings and muzzle alignment, landing/edge transitions, damage/grabs, held
items, death/respawn, multiple Borises, reflection/shields/terrain, and Tag Team.
Tune game feel after the user's final animation arrives. Until those checks
pass, gameplay remains unqualified, with placeholder neutral-B motion.

## First-shot exception correction

The user reported that the gun appeared and the game then raised a load
exception at PC `0x801658E8`, virtual address `0x00000028`. The screenshot is
preserved locally as `artifacts/boris/rcp90-crash/first-shot-exception.png`.
That instruction loads damage at attributes offset `0x28` in the native weapon
constructor. The attributes pointer was zero: registering Boris's bullet file
slot did not cause a normal match to load the resource. Native fighter setup
loads the main resource and its dependencies, then only looks up special slots.

The exporter now appends one external relocation at main offset `0x7D0`,
targeting bullet offset zero, and generates `${FILE_6}` in `main_reqlist.txt`.
The main resource grows from 2,000 to 2,004 bytes and from 77 to 78 dependencies.
All original dependency targets, native structures and internal relocations
remain intact. The manifest validates and installs all eleven matched outputs.
No shared engine null check or handwritten binary patch is used.

The shot function also explicitly sets and preserves `s1` around projectile
creation, satisfying the existing Remix Pikachu constructor hook's player-
structure convention regardless of the caller's saved register value.

The earlier tests supplied the resource pointer and stopped at the constructor
boundary, so they missed this loading failure. The expanded tests derive
residency from the compiled main dependency closure, execute native file-slot
setup and the actual compiled weapon constructor, and exercise the full shot
with a hostile incoming `s1`. The old ROM reproduces the screenshot's exact
PC/address; removing the dependency deliberately remains a regression case.
Only allocation, rendering and collision services remain mocked boundaries.
The old-ROM reproduction log is under `artifacts/boris/nsp-native-audit/`.

Corrected build: `artifacts/boris/builds/20260919-224237-500-Boris/`.
Use its `Boris.z64`, `build.json` and matching `symbols.log` together.
Fighter ID remains `0x4D`. ROM SHA-256:
`4D483B67E7EAC7DFB4E4C739976874D368EF5EABA474B628C0DFEC9BBC239E5C`.

Verification of this exact corrected build:

- Full source export, assembly and CRC generation pass using the existing lock.
- 45 Python checks pass; discovery skips 31 compiled checks that require ROMs.
- All 31 compiled checks pass with matching symbols: 5 native-effect checks,
  4 walk checks, 4 model checks and 18 neutral-B checks, including actual native
  projectile construction and the explicit missing-dependency regression.
- Package comparison with the crashing candidate changes only `BorisNSP.asm`,
  generated `main.bin` and generated `main_reqlist.txt`. The authored `.blend`,
  skeleton profile, model, bullet and all five animations retain their hashes.
- Native InputDelay remains identical to the pinned submodule. Test/build logs
  are preserved under `artifacts/boris/rcp90-crash/`.

This is offline verification. The agent did not operate the emulator. The user
must start a fresh session with the corrected ROM and retry grounded/airborne
neutral B; the broader live acceptance checklist above still applies.

## One-handed RC-P90 visual refinement

The user reported that the corrected move worked well and requested a larger
gun held only in the right hand, with a small flame at the tip instead of the
red blast. This feedback confirms the reported first-shot exception no longer
blocks that user's test; it does not establish every live checklist case.

The authored `BorisRCP90` mesh is now 1.35 times the initial size, scaled around
the rest `hand.R` origin to preserve its grip. Its native hand-local muzzle
offset scales by the same amount. Both placeholder neutral-B Actions lower
the left arm throughout the move; only their nine left-arm rotation curves
change. The right-arm motion, event markers, original idle/taunt/walk Actions,
body geometry and complete rest skeleton remain unchanged. The gun remains
rigidly weighted only to `hand.R`.

The previous authored source, one-time edit script/report and six new Blender
previews are preserved under `artifacts/boris/rcp90-refinement/`. The previews
were visually inspected from three-quarter and side views. They show the
authored pose and scale, not the runtime particle effect or emulator rendering.

Boris's own `muzzle_flash_` now uses the native common FlameStatic particle,
scaled to 0.35 with a yellow core and orange edge. It stays at the actual muzzle
position (including visual depth), faces along the shot direction, has no
drift or child particles, and expires after four ticks. The native effect
allocator retains ownership and cleanup. Projectile hits no longer add the
Peppy red blast; native hurtbox/shield feedback remains. The actual bullet,
resource dependency and previously corrected constructor convention are intact.

Independent Blender comparison against the saved prior source confirms every
gun vertex has the exact requested 1.35 enlargement about the grip; the muzzle
matches that transform within 0.00004 native units. Quarter-frame sampling
across both Actions confirms the left arm remains lowered. Rest skeleton,
body/material/UV data, unrelated Actions, event timing and all non-left-arm
motion curves are unchanged. Evidence is `independent-qa.json` in the same
local refinement directory. The actual-source Blender RC-P90 integration
checks also pass after the edit.

Refined build: `artifacts/boris/builds/20260920-005504-415-Boris/`.
Use `Boris.z64`, `build.json` and its matching `symbols.log` together.
Fighter ID remains `0x4D`. ROM SHA-256:
`A34B90891D74472BB3733C4E79C03D3EC1B4B922C50DB61DDE18ACDFE8C713D4`.

The full source export/build passes. All 45 Python checks pass, with 32
artifact-dependent checks run separately against this exact ROM/symbol pair:
5 native-effect, 4 walk, 4 model and 19 neutral-B checks, all passing. The
neutral-B suite now executes the native FlameStatic constructor as well as the
weapon constructor. It checks the true three-dimensional muzzle location,
mirrored rotation, scale, lifetime, colors, absence of drift, allocator failure
paths and intact cleanup callbacks. Native InputDelay remains unchanged.

Only the two neutral-B animation binaries, model resource, generated muzzle
metadata and Boris runtime assembly differ from the preceding corrected
package. Main/bullet resources and original idle/taunt/walk binaries retain
their hashes. The new `.blend` SHA-256 is
`526A07EE6D0191B6C40832B50253628314C81DBF1FE7D1199665703DF0639C75`.

This verification is offline; the emulator was not operated. The revised
size, one-handed pose and muzzle flame still need the user's visual acceptance
in a fresh session with this ROM.

## GoldenEye-style pointed muzzle flash

The user accepted the gun scale and one-handed pose but reported a yellow
square at the muzzle, providing a GoldenEye first-person reference. The native
particle renderer interpolates alpha between primitive and environment colors;
both overrides were fully opaque, making the whole sprite rectangle visible.
The earlier effect tests checked allocation and setup, but not rendered alpha.
The reference screenshot and prior source are preserved locally under
`artifacts/boris/muzzle-flash/`.

The new effect is an authored `BorisMuzzleFlash` mesh in `boris.blend`: two
crossed, irregular pointed silhouettes with orange edges, yellow middle bands
and a pale white core. Its 50 vertices / 80 triangles are rigidly owned by
`hand.R`, anchored to the existing muzzle and extend 78 native units forward.
The surface has no rectangular background or texture-alpha dependency. The
Blender previews show the actual new geometry and were inspected from the side
and three-quarter view; they are not emulator screenshots.

Export appends the flash geometry and a separate hand+gun+flash display while
preserving normal hand and gun-only display offsets. Flash-only drawing disables
culling for the crossed planes, then restores native backface culling and
lighting. The same eleven generated outputs and existing model resource carry
the flash, with no new resource slots or particle allocations.

Each shot selects the flash display for three animation ticks. Its expiry uses
Boris's fourth native motion flag, survives ground/air transitions without
restarting, pauses with the animation, and clears on holster or interruption.
The native particle constructor/color override has been removed. Bullet
residency, damage, speed, ownership and the earlier constructor fix remain.

Build: `artifacts/boris/builds/20260920-011049-341-Boris/`.
Use `Boris.z64`, `build.json` and its matching `symbols.log` together.
Fighter ID is `0x4D`; ROM SHA-256:
`7364CE8A54237ABC892394476F8FABB4E0417DC9865C08F93A428B7C30A592EB`.

Verification: 48 Python checks pass, plus all 33 checks against the compiled
ROM and matching symbols (5 native-effect, 4 walk, 4 model, 20 neutral-B).
The flash tests cover actual relocated geometry, distinct normal/gun/flash
displays, expiry at repeated or skipped frames, a transition partway through
the flash, both detail levels and forced cleanup. Native projectile creation
and its previous crash regression still pass. Actual-source Blender integration
checks and the full export/assembly/CRC build pass; InputDelay is unchanged.

Independent source comparison confirms that only the flash object and three
materials were added. The body, larger gun, all Actions, existing materials,
rest skeleton and muzzle property are unchanged. The flash starts at the
barrel tip within 0.00003 native units and extends forward. The resulting
model is 181,784 bytes / 1,017 triangles. Only `BorisNSP.asm`, generated
`character.bin` and `nsp_data.asm` differ from the preceding package; all five
animation binaries, main and bullet resources retain their hashes.
Authored `.blend` SHA-256:
`C4297EFAD581002325AC0B166E345DF6D3304BDE02C84A31C213F88496A8349F`.

Logs, independent comparison and previews are under
`artifacts/boris/muzzle-flash/`. This is offline verification. The agent did
not operate the emulator; visual acceptance remains the user's fresh-ROM test.

The user subsequently approved this result ("this is excellent") and requested
that the changes be committed. This records acceptance of the current move
and visual iteration; the broader unreported gameplay checklist and final
custom animation remain separate follow-up work.

## Klobb and Down B weapon switch

Implemented `docs/boris-klobb-weapon-switch-plan.md` on `codex/boris-foundation`.
Down B cycles RC-P90 → Klobb → RC-P90 on ground and in air. Neutral B fires
the selected weapon through the existing three-round timeline. Klobb spray is
implemented: deterministic −6°, +6°, −2° trajectories, with facing applied only
to horizontal velocity. RC-P90 remains straight, 3% per round; Klobb is 2%.
Both retain speed 200, lifetime 18 and the original collision/ownership rules.

Selection is per-fighter passive state at `0xADC`, owned by Boris's initializer
and switch commit. Ordinary actions, damage, landing and cleanup preserve it;
fresh spawn, stock respawn and Tag Team re-entry reset to RC-P90. Switch Actions
commit/present at 6, hide at 14 and finish at 20, with an existing GoldenEye
empty-gun click and no shot/flash. Interrupted and repeated/skipped frames and
ground/air transitions preserve the committed choice without a second cycle.
Both Down B dispatch entries now use Boris's E6/E7 pair. Native Falcon Dive
entry/action data, inherited entry resources and InputDelay remain intact.

The supplied Klobb archive has SHA-256
`20C4F08F09E6FF353D103599146AB46EEDB0C2E84175918681EFEAF09FF55385`.
Its copied archive, extracted data and pre-edit source are retained under
`artifacts/boris/klobb-import/`. `BorisKlobb` has 215 vertices/350 triangles,
five packed image maps and three opaque flat-color swatches. The new flash is
the accepted pointed shape at exactly 60% dimensions, translated to Klobb's
own muzzle. Its forward extent is 46.8 native units versus RC-P90's 78.
Both new meshes use only `hand.R` with identity object transforms.

Three narrow source triangles initially collapsed under signed-16 vertex
quantization. Moving two new Klobb vertices by −0.18/+0.08 native local-X units
preserves all 350 triangles and UVs. The final model is 219,464 bytes and 1,447
triangles, below the 262,140-byte relocation boundary; maximum local rounding
error is 0.803566 native units, within nearest-integer XYZ quantization bounds.
Every texture fits 4 KiB TMEM. Independent source comparison confirms all old
mesh geometry/UVs/weights, materials, Actions and rest skeleton are unchanged.
Only RC-P90 role/identity properties migrated to the generalized metadata.
The accepted RC-P90 display addresses, muzzle, larger scale and one-handed
motion are preserved. Side/three-quarter and switch previews were inspected.

`weapons.json` now owns the stable IDs/cycle order and projectile tuning.
The matched export generates two DSP animations, `dsp_data.asm` and
`weapons_data.asm` along with all prior outputs: fifteen files total. Model
offsets, muzzle vectors, immutable descriptors and shot unit vectors come from
the same registry/source. A 264-byte slot-6 bullet resource holds independent
attributes at offsets 0/64 and shared tracer geometry. The main `${FILE_6}`
dependency and Tag Team preload are preserved. The native constructor's `s1`
contract and deliberate missing-residency regression still pass. Export input
hashes include the registry and generators; complete installation now prepares
backups/replacements and rolls back on I/O failure, with fault-injection checks.

Immutable build: `artifacts/boris/builds/20260920-030427-294-Boris/`.
Use its `Boris.z64`, `build.json` and matching `symbols.log` together.
Fighter ID read from this build: `0x4D`.

ROM SHA-256:
`8D731088A089FF706BE21DDA2E91932BFFE8CE018C4C8B6AB78AA694A5AB67C7`.

| Input/output | SHA-256 |
| --- | --- |
| `boris.blend` | `3533AEF3FB7608794386D1D6381E8282C4C227CB902894BAE6FCE6CF1EFBCBDB` |
| `weapons.json` | `72FEBFA0FCD49C27A1C19AA8C69B99776683070EC5C7509DBB9FF7803A3A667E` |
| `character.bin` | `641314D24C29534D9AD79C4CDA9C140C966F47BA4489158388D3531CECE4545C` |
| `bullet.bin` | `76E815A29FF611DFC383417F76664106004D4C09163588C7CB809F728CD8A4E5` |
| Each DSP animation | `7FE26EB30C0A0477B498F612CAA0F6C43ECC85EB8FF581BA73D6DA23867F008E` |

Offline verification:

- All 58 Python checks pass. Ordinary discovery explicitly skips the 48
  artifact-dependent compiled checks, which are run separately below.
- All 48 matching-ROM checks pass: 5 inherited-effect, 4 walk, 4 model,
  24 neutral-B and 11 Down-B/lifecycle checks. Existing-fighter comparisons
  use the accepted `20260920-011049-341-Boris` ROM and matching symbols.
- Bounded compiled MIPS covers actual native projectile construction for both
  attribute blocks, resource residency, hostile incoming `s1`, pool exhaustion,
  every spread ordinal/facing, native nonzero-Y reflection, bullet independence,
  both LODs, forced cleanup, skipped/repeated frames, transitions, per-fighter
  selection, native initialization dispatch, Tag Team reset and native Up B
  entry/status initialization. Up B performs no access to Boris's passive word
  in the executed paths; native action records and dispatch remain unchanged.
- Five Blender integration scripts pass: animation, actual model, textures,
  accepted NSP and the new weapon/switch contract. Source/rig stay unchanged by
  export, unsupported input fails, and restored edits reproduce original bytes.
- Full source export, append, assembly and CRC generation pass through
  `scripts/build-boris.ps1` using the existing lock, without dependency changes.
  A second fresh Blender process reproduces all fifteen output hashes and all
  input hashes. Main, existing five animations, NSP metadata, profile and native
  resource registrations retain their accepted hashes. Generated InputDelay
  equals the pinned native source byte for byte.

Build/export logs are in the immutable build and its linked export directory.
Additional check logs and `reproducibility.json` are under
`artifacts/boris/weapon-switch/`; source comparison, quantization evidence and
previews are under `artifacts/boris/klobb-import/`. The README documents new
Actions/markers, tuning, lifecycle, previews and adding another registry entry.

This is offline verification. The agent did not operate the emulator. Rendering,
collision feel and manual acceptance still require a fresh session using this
exact ROM: RC-P90 → Down B Klobb → neutral B smaller-flash spray → Down B RC-P90.
Repeat in air, around landing/platform departure, after interruption, respawn
and Tag Team, and with two Borises. Check held items, shields/reflection,
terrain, both facings/detail levels and retained Up B. The new switch Actions
and existing firing Actions remain clearly labeled placeholders for final art.

## Weapon size, spread, landing persistence and continuous display

The user tested the first switching build and reported that Klobb reverted to
RC-P90 after jumping onto a platform. They requested a larger Klobb, wider spray
and a selected gun that stays visible. These refinements supersede the earlier
draw/holster-only scope.

The reset was real: Boris inherited Captain's grounded-script entry. Its native
instruction at `0x800DE444` clears passive word `+0xADC` in a branch delay slot.
The earlier bounded move-transition checks did not execute this native landing
path, so their claimed landing coverage was incomplete. Boris now uses the
existing `Character.grounded_script.DISABLED` entry at `0x800DE44C`; Captain and
the shared landing routine remain unchanged. Full native landing execution now
proves that Boris preserves selection while Captain still clears the word and
the per-port AirDodge reset still runs. Old-ROM reproduction and the table-only
fix comparison are saved in `artifacts/boris/always-visible/grounded-reset-reproduction.json`.

`BorisWeaponVisuals.asm` wraps Boris's native fighter display callback. For each
synchronous draw it selects the current gun's combined hand display, calls the
native renderer, then restores the exact prior hand pointer. This keeps the
selected gun visible through idle, walk, jump, landing and ordinary attacks,
including native hand-form and detail changes. Muzzle flashes require a current
neutral-B action and an unexpired shot window; other moves' scratch flags cannot
produce flashes. Native whole-fighter visibility/effects remain authoritative.
Initialization installs the wrapper only over the normal native callback;
existing custom callbacks are preserved. No shared hook, new joint or additional
per-fighter storage was introduced. Spawn, stock respawn and Tag Team re-entry
still reset selection to RC-P90.

The Klobb was scaled exactly 2× around its existing right-hand grip. Its forward
barrel reach is now 164.93 native units versus RC-P90's 158.40. Its muzzle moved
with the geometry; the flash translated to that muzzle and retains its smaller
60% dimensions. Independent source comparison confirms every pre-existing
Action, the body, RC-P90, rig/rest transforms, materials, UVs and weights remain
unchanged. The model remains 219,464 bytes / 1,447 triangles and passes vertex
quantization without further corrections. Both guns were inspected in twenty
Blender preview frames covering normal poses and firing. Klobb's deterministic
shot angles are now −18°, +18°, −6°; damage, speed and lifetime are unchanged.

Immutable build: `artifacts/boris/builds/20260920-032430-110-Boris/`.
Use its `Boris.z64`, `build.json` and matching `symbols.log` together.
Fighter ID is `0x4D`. ROM SHA-256:
`42B3A3821AEBAEC96831C01EAA195E642E7C2CE4FE1A332D8C3C2EB4E7FE7581`.

| Input/output | SHA-256 |
| --- | --- |
| `boris.blend` | `FE553DFB60B7AB0539D425628DCA4ABD1CCA53988664F18C3E59055D84BD2DC0` |
| `weapons.json` | `EAAF7968B668E6343486DF84002DBE8FE8B0D2BA58356855580F1230BE693551` |
| `character.bin` | `9A4CEC56910471A53EE17C6EE3422BA98635C1EE8445589CEE8A242743B502E2` |
| `symbols.log` | `1C094E2EEB7D8F50FD84C314E8ADC0C686166DA13E09836DEB74A67DB1CF1FB1` |

Offline verification:

- 58 Python checks pass; compiled suites are skipped during ordinary discovery
  and executed separately against this exact ROM/symbol pair.
- All 58 compiled checks pass: 5 inherited-effect, 4 walk, 4 model, 24 neutral-B,
  12 Down-B/lifecycle and 9 persistent-display checks. Existing-fighter effect
  comparisons use the preceding `20260920-030427-294-Boris` build.
- New regressions execute the full native grounded reset, native display
  registration, native hand-form/LOD changes and actual native hand traversal.
  The latter checks emitted `DE000000` commands for both guns and flashes across
  all six hand variants, with matrix/material setup as explicit boundaries.
  Drawing restores prior hand state and callee-saved registers; repeated draws,
  unrelated move flags, interruptions and two independent fighters are covered.
- All five Blender integration scripts pass on the refined source: animation,
  actual model, textures, NSP and weapon/switch contract.
- Export, assembly and CRC build pass with the existing dependency lock. A
  second fresh Blender export reproduces all fifteen outputs and every input
  hash. Package inputs, authored source, ROM and symbols match the captured
  build. All seven animations, main resources and bullet resource are unchanged
  from the preceding switching build. Generated InputDelay equals the pinned
  native source byte for byte.

Logs, source comparison, preview frames and `reproducibility.json` are under
`artifacts/boris/weapon-refinement/`. The source backup is retained locally.
This is offline verification; the agent did not operate the emulator. Load this
new ROM in a fresh session and check Klobb selection through jumping onto a
platform, both guns remaining visible, the larger Klobb and wider firing spray.

The user subsequently approved this iteration ("ok this is good stuff") and
requested committing it before adding PP7. This records acceptance of the
weapon-switch refinement; it does not imply completion of unreported items in
the broader manual gameplay checklist.

## Silenced PP7 and single-round firing

The accepted Klobb/switch/persistent-display work was committed first as
`e988650` (`Add Klobb weapon switching and persistent gun display`). The user's
next request adds PP7 to the rotation using their two visual references, with
Klobb's muzzle flash and one bullet per press.

Down B now cycles RC-P90 (0) → Klobb (1) → PP7 (2) → RC-P90. PP7 fires one
straight 2% round at tick 12, using Klobb's speed 200, lifetime 18, shot sound
and three-tick flash. RC-P90 and Klobb retain their exact three-round tuning.
The shared placeholder firing Actions and recovery remain unchanged. Later
shot markers are consumed without any PP7 muzzle transform, projectile
allocation, sound or flash. Repeated/skipped frames, ground/air transitions
and interruption do not produce extra rounds. Fresh spawn, stock respawn and
Tag Team still reset to RC-P90; ordinary landing preserves the selected gun.

`weapons.json` now accepts one to three angles; list length owns shot count.
Generated records have a 0x50-byte stride and `SHOT_COUNT` at 0x40, with unused
vector slots zero-padded. Runtime checks count before accessing those vectors
or triggering effects. Both ordinary rendering and flash lookup use the new
stride. No additional action slots, passive words, shared hooks or bones were
introduced. Slot-6 `bullet.bin` is now 328 bytes, containing three independent
64-byte attribute records at 0/64/128 and shared tracer geometry.

`BorisPP7` is an editable low-poly model authored from the supplied images,
not an imported original game mesh. Its angular dark slide, slanted grip, open
trigger guard and long octagonal suppressor use 70 vertices / 124 triangles
and six untextured material swatches. `BorisPP7MuzzleFlash` copies Klobb's
50-vertex / 80-triangle pointed flash at identical dimensions and colors,
translated to the PP7 suppressor tip. Its native hand-local muzzle is
`[-36.5907593, -159.5945435, -54.1821289]`. Both meshes use only `hand.R` with
identity object transforms. The complete exported model is 231,264 bytes /
1,651 triangles, below the 262,140-byte boundary; maximum local quantization
error is 0.837432 native units. Independent comparison verifies every prior
object, material, Action and rig/rest transform remains unchanged.

Normal and firing previews were inspected from side and three-quarter views.
The preview script obeys the registry's shot count and includes explicit
second/third marker samples, which show PP7 without a flash. References,
pre-edit source, comparison evidence and preview frames are retained under
`artifacts/boris/pp7/`. `scripts/boris/create_pp7.py` records one-time authoring;
routine builds read the saved `.blend` and do not rerun it.

Immutable build: `artifacts/boris/builds/20260920-034634-272-Boris/`.
Use its `Boris.z64`, `build.json` and matching `symbols.log` together.
Fighter ID is `0x4D`. ROM SHA-256:
`30F90D97CA63AF4B3641F8C47DFF4B63FDFF2D8070FAC6A4553BDE20697509EE`.

| Input/output | SHA-256 |
| --- | --- |
| `boris.blend` | `D1DDE171E06654BE92FDD61297C513D53AEF9308920D313388CE1DE9555B696E` |
| `weapons.json` | `2B930E57F1195006F01BA9A8BCA5EAB360E8196065AE640CB34612660FB4EB77` |
| `character.bin` | `AA3823EA8166D11720DFCE47F60A4C3F635C846639949797D70E8CA5E2A9672A` |
| `bullet.bin` | `A29009B9B4D513BAED29D536A9BA5CF5E97BE3123CAF9089F4CCA79AC1B47F78` |
| `symbols.log` | `DBD8C7D3D6CB6CDBE1ED2BE7B669A3765C5665ED9BBB588F1EB894D0ABE4C8B6` |

Offline verification:

- 58 Python checks pass. Ordinary discovery skips the 62 compiled checks,
  which are executed separately against this exact ROM/symbol pair.
- All 62 compiled checks pass: 5 inherited-effect, 4 walk, 4 model, 28 neutral-B,
  12 Down-B/lifecycle and 9 persistent-display. Existing-fighter comparisons
  use the accepted `20260920-032430-110-Boris` ROM and matching symbols.
- New bounded MIPS regressions execute actual PP7 native construction and
  allocation failure, the real event dispatcher for all three weapons,
  skipped/repeated frames, a second distinct activation, ground/air transitions,
  interruptions and suppressed ordinals. All three guns are covered by native
  Gfx emission across hand forms/detail levels and selection lifecycle checks.
- All five Blender integration scripts pass: animation, actual model, textures,
  NSP and the expanded weapon/switch contract.
- Full export, assembly and CRC build pass through `scripts/build-boris.ps1`
  using existing dependencies. A second fresh export reproduces all fifteen
  outputs and all input hashes. Source and package hashes match the captured
  build; only `BorisNSP.asm`, `character.bin`, `bullet.bin`, `weapons.json` and
  generated `weapons_data.asm` changed among captured package inputs. All seven
  animations, native skeleton profile, main resources, DSP and persistent-draw
  implementations retain their accepted hashes. InputDelay is byte-identical
  to the pinned native source.

Check logs and `reproducibility.json` are under `artifacts/boris/pp7/`. This is
offline verification; the agent did not operate the emulator. In a fresh
session with this ROM, cycle through all three guns, confirm one PP7 bullet per
B press on ground and in air, and check selection/visibility through platform
landings. RC-P90 and Klobb should still emit three rounds per activation.

## GoldenEye nine-gun arsenal

Implemented `docs/boris-goldeneye-arsenal-plan.md` in the existing dirty PP7
working tree, preserving that implementation and the accepted Klobb baseline.
Down B cycles RC-P90 (0), Klobb (1), silenced PP7 (2), AR33 (3), KF7 (4),
Sniper Rifle (5), Moonraker (6), Rocket Launcher (7), Golden Gun (8), then wraps.
All guns remain visible through ordinary actions; firing and switching use the
existing ground/air timelines, Actions and passive selection lifecycle.

RC-P90/Klobb/PP7 retain their exact tuning and projectile geometry. AR33 fires
three 3% rounds at 0/−1.5/+1.5 degrees, speed 240/lifetime 18. KF7 fires three
2% rounds at 0/−4/+4 degrees, speed 210/lifetime 18. Sniper fires one 8% thin
tracer at 320/20; Moonraker one 5% blue/white bolt at 260/18; Rocket Launcher
one 12% rocket at 70/60; Golden Gun one 12% narrow bright gold shot at 280/16.
AR33/KF7 flashes last three ticks; the four other additions last two. The
common firing path suppresses unused shot ordinals before any side effect.

The 0x50 record ABI is retained, with its previously reserved word at 0x44
holding the optional successful-launch callback. `weapons.json` validates the
finite projectile family, hitbox and geometry configuration; descriptors select
callbacks at export time. The 1,736-byte slot-6 resource contains nine independent
attributes and five immutable displays. Existing dependency/preload ownership
is preserved. All flights are shieldable/reflectable; only the blue laser is
absorbable. Native absorption requires a return-1 removal callback: a null
callback would leave the absorbed projectile alive. Laser impacts use a compact
two-update blue/white tail with its attack and collision callbacks disabled.

`BorisProjectiles.asm` owns the rocket flight → blast → removed lifecycle. It
executes native in-place bomb helper `0x80168F2C`, retains native owner/team,
current damage (including reflection/staling modifiers) and victim records,
then sets stationary attack state, radius 180 and timer four. Native update
`0x80168F00` removes it on the fourth subsequent update. Contact/expiry paths
converge on an idempotent transition; direct victims cannot be damaged twice
and untouched nearby eligible targets can take the blast. Rehit/hop/reflect/
absorb flags are cleared at the audited WP `+0x148` byte while shieldability
at `+0x149` is preserved. Pending simultaneous reflector/absorb contacts are
cleared too, because native dispatch otherwise transfers ownership even after
the reflection callback has been cleared. No victim history or owner clearing
from unrelated explosion examples was copied.

Rocket launch/trail use common smoke `0x800FF590`, and impact uses common
bright burst `0x801005C8`. Native smoke ignores the caller's scale argument and
sets its own value, so the Boris wrapper sets the returned particle transform
to 0.5 only after successful allocation. Trail cadence derives from remaining
flight lifetime; its rear position uses velocity sign because the native Fox
reflection helper changes velocity without updating WP facing. Native effect
allocation failure leaves damage and lifetime cleanup intact. Sounds are
`0x04C2` for ballistics, native Fox blaster `0x0007` for Moonraker, and native
small explosion `0x0000` for rocket launch/impact. These existing Smash sounds
and effects are deliberate adaptations, with no imported sound bank or shared
Golden Gun item hooks.

Lossless full-16-byte vertex reuse reduced the unchanged PP7 model from
231,264 to 180,496 bytes, recovering 50,768 bytes. Ordered packed triangle,
UV, color, texture and render-state streams match exactly for every existing
body/gun/flash display. Batches use at most 30 unique native cache vertices and
retain material boundaries and winding. Native hand forms/electric/LOD owners
and relocation chains remain valid. The complete arsenal is 223,472 bytes,
leaving 38,668 bytes under the hard sentinel and 32,528 under the enforced
256,000-byte working budget. The staged size progression was 198,448 after
AR33, 202,400 KF7, 207,800 sniper, 215,344 Moonraker, 220,192 rocket and
223,472 Golden Gun.

AR33 imports the supplied original archive (SHA-256
`9C1D70D25578DBE2E50482C5DF94D4483C22EAA091434D1E5D2D13BDA96CC5EE`),
preserving its 172 triangles and UVs. Its 64×64 cutout texture has an authored
packed 32×32 nearest-neighbor derivative; its constant dark texture becomes
an equivalent flat swatch. Repeating UVs remain intact, packed ST values fit,
and every texture fits 4 KiB TMEM. The other five new guns are explicitly
editable low-poly approximations of the original N64 references, not claimed
original ripped meshes. Their source pages, reference images, provenance and
authoring report are retained under `artifacts/boris/arsenal/`.

Fresh source snapshots prove all seven prior meshes, 42 materials, 29 packed
images, seven Actions and the rig are unchanged. New meshes have identity
transforms, one full-weight `hand.R` owner and their own authored tip muzzles.
The final visual correction flipped 20 new Moonraker vent-panel faces to
preserve outward native culling; no accepted geometry changed. Side, opposite
facing and three-quarter previews cover idle/walk, switch, each shot marker,
recovery and close-ups. These inspect authored geometry and visibility, not
the emulator's rasterizer. Existing one-handed Actions remain placeholders.

Immutable build: `artifacts/boris/builds/20260920-145901-993-Boris/`.
Use `Boris.z64`, `build.json` and its matching `symbols.log` together.
Fighter ID read from this build: **0x4D**.

ROM SHA-256:
`BA363860F2C2F0D26B2AF93C55590FC6291322AE0B21BA73543B69AE638B48F4`.

| Input/output | SHA-256 |
| --- | --- |
| `boris.blend` | `98094C4016790548E48876D8254300073B62A5F11BA5C775A3CB828AA929410C` |
| `weapons.json` | `A7E3A784FDB0C02E720C8415A6E150E1EAF2E6406EDF472DA8E6EAA7A626709B` |
| `character.bin` | `2E715365140CBDF692DDCE3CE8AEB05C3460F61CB0267D97FD612204B5742A29` |
| `bullet.bin` | `0B687E73C7D05F0C14D2104070E64549B3FD069BDAE9908B0679BEF1086B2E86` |
| `symbols.log` | `EC52C9F4C1C1CB077B7541C3816810799D8C41C8516C98DA2EE715DF4C36E60A` |

Offline verification:

- **66 Python checks pass.** Discovery reports 149 tests with 83 compiled
  tests explicitly skipped; those 83 were executed separately below.
- **83 matching-ROM checks pass:** 5 inherited effects (compared with the
  matching PP7 baseline), 4 walk, 5 model, 29 NSP, 12 DSP/lifecycle, 9 persistent
  display and 19 dedicated projectile-family checks. All logs record this
  final ROM hash. All nine guns run through actual native construction,
  hostile incoming `s1`, successful/exhausted pools, shot ordinals/facings,
  immutable projectile fields, suppression and temporary native hand drawing.
  Full cycle wrap, platform landing, interruptions, respawn, Tag Team and
  inherited Up B regressions remain covered.
- The projectile suite executes the real native blast helper/timer, weapon
  update, fighter broadphase and swept rectangle overlap, damage queue, victim
  history and team/owner rules. A directly struck victim takes 12 once and a
  previously untouched neighbor takes 12 once. Native shield history prevents
  repeat shield hits. Real weapon-clash search and contact dispatcher cover
  simultaneous hurt/shield/clash/reflect contacts. Reflection transfers native
  owner/team and preserves modified current damage through detonation;
  native laser absorption deletes/heals through the engine path.
- Both pre-search map/expiry and post-search hurt detonation phases execute:
  the exercised fixtures expose four versus three eligible search opportunities,
  respectively, while both remove on the fourth subsequent update. This is
  phase-dependent evidence, not a universal fixed number of collision searches.
  Sniper's native swept rectangle hits between disjoint endpoints; stage
  collision executes native substeps (speed 320 becomes two 160-unit steps)
  against synthetic wall input. Common smoke/explosion constructors and the
  actual common particle-bank initializer/script/texture closure execute.
  Allocation/transform failures still complete cleanup.
- All **five final-source Blender scripts pass**: animation, model, textures,
  NSP and nine-gun weapon/switch contract, including outward Moonraker vent
  culling. Final model has 2,831 triangles, maximum local rounding error
  0.840898 native units, valid nondegenerate signed-16 geometry, cache indices
  and relocated textures within TMEM. Final decoded source preservation passes.
- Full export, append, assembly and CRC build use the existing dependency lock.
  A second fresh Blender export reproduces all **15 outputs** and every source
  and exporter hash. The captured package inputs/ROM/symbols match the final
  files. All seven animation binaries, profile/bindings, existing DSP/display
  runtime and native resource registrations retain their baseline hashes.
  Generated InputDelay is byte-identical to pinned native InputDelay.

Final evidence is under `artifacts/boris/arsenal/`, including
`offline-verification.json`, `reproducibility.json`, final test logs,
`packing/final-preservation.json`, `authoring/asset-authoring.json`,
`provenance.json`, source snapshots, 126 pose renders/contact sheets and exact
packed projectile-geometry previews. The rocket blast diagnostic is explicitly
labeled a state schematic; it is not a native particle rasterization capture.
The inherited one-hand aiming pose overlaps/occludes the rear rifle stocks and
launcher rear with the torso; idle reveals their full silhouettes. These common
Actions remain the planned functional placeholders for later custom animation.

This is **offline verification**, not live gameplay acceptance. Native matrix
updates, synthetic stage data, shield/special sphere overlap, generic allocation,
audio/statistics and final rasterization remain explicit test boundaries. No
emulator was operated. In a fresh session with this exact ROM, cycle all nine
guns, check single/burst shots and all muzzle/projectile visuals, reflect/absorb,
hit terrain and shields, test rocket blasts near multiple fighters, land on
platforms, respawn and use Tag Team. Confirm gameplay feel and final rendering.
Changes remain uncommitted as requested by the implementation plan.

## Throwing knives and mine feasibility plan

The user requested committing the completed arsenal before adding knives.
Commit **`6eb6503`**, `Add PP7 and complete Boris GoldenEye arsenal`, captures
the preceding nine-gun implementation and evidence on `codex/boris-foundation`.
The knife implementation and mine plan are subsequent uncommitted work.

Throwing Knives is stable selection **9**, after Golden Gun and before the
cycle wraps to RC-P90. `BorisThrowingKnife` is an editable low-poly approximation
of the supplied original-game screenshot: ribbed dark/brown handle, gold guard
and broad silver pointed blade. It is held blade-down in a reverse grip, with
a 40-degree forward cant around the actual fist center so the large blade
remains visible beside the thigh from both idle/walk sides. The held knife is
179 native units long; the projectile is 90×24, approximately half the held
length. The release point is the grip center rather than a gun muzzle.

One knife is thrown at the first common shot marker (tick 12) per B activation.
Later markers have no projectile/sound/flash effects. It deals first-pass 6%
damage, speed 110, lifetime 30, collision radius 35, angle 361, growth 30 and
base knockback 20. It uses native light swish `0x0012`, can be reflected and
shielded, cannot be absorbed, and deletes on fighter/shield/clash/terrain
contact. No gun flash, smoke, explosion, gravity, ammo or hold-to-throw behavior
was added. The existing shared one-handed Actions and persistent held display
remain functional placeholders.

`projectile.kind = knife` generates its own immutable callbacks. Launch sets
the broad XY-facing blade to angle zero (handle up/blade down) for both travel
facings. Each native update subtracts 30 degrees of Z rotation, wrapping the
phase within a bounded full turn without changing linear motion. Native
reflection transfers velocity, owner/team and damage normally; the knife's
wrapper restores the independent visual phase so reflecting does not reverse
or restart the clockwise spin. Native lifetime still removes it on expiry.

The registry now supports `flash_mesh: null` paired with `flash_duration: 0`.
No dummy flash object/triangles are authored. The generated flash pointer aliases
the ordinary selected display, and the runtime opens no flash window. The
0x50-byte record ABI is unchanged; the existing launch callback at 0x44 selects
knife initialization. Slot 6 contains ten independent attribute blocks and six
visual families in 2,368 bytes. Rebuilding only the prior nine entries exactly
reproduces their accepted 1,736-byte projectile resource.

The knife adds 161 vertices/282 triangles. Final model size is **230,552 bytes**
and 3,113 triangles: 25,448 bytes below the working budget and 31,588 below the
native sentinel. Fresh source fingerprints preserve all prior 19 meshes,
80 materials, 35 packed images, seven Actions and the rig. Expanded native
streams preserve all 34 prior body/gun/flash displays exactly, including packed
triangles, UVs/colors, texture pixels and render state. The new knife adds one
display; cache indices, native forms/LOD/electric references and relocation
chains remain valid. The source authoring record is
`scripts/boris/create_throwing_knife.py`; ordinary builds never rerun it.

Final immutable knife build, produced with `scripts/build-boris.ps1`:

- ROM: `artifacts/boris/builds/20260920-155319-105-Boris/Boris.z64`
- ROM SHA256: `EB49FE06AAF01C53D640651D1C80EA74B2AE0C62B7DFB171E503084E392B008D`
- Matching symbols: `artifacts/boris/builds/20260920-155319-105-Boris/symbols.log`
- Symbols SHA256: `2AA17A3255004C8E558133E78E190186B20160F42DE51AC13720AF27A72E0DEC`
- Export manifest: `artifacts/boris/exports/20260920-155320-rg4bnqou/export.json`
- Authored blend SHA256: `66B5735041499735F9B9864A187C4BD7E0166FDCEB05F65AAC9C4AED68248D2A`
- Fighter ID: `0x4D`; build dependencies came from the existing lock.

Final offline verification passed:

- Python discovery: 68 passing checks, with 88 compiled checks skipped there
  and then run separately with the matching final ROM and symbols.
- Compiled ROM: 88 checks across selector/resources (5), walk (4), model (5),
  neutral special (29), down special (12), weapon visuals (9) and projectiles
  (24). The five added knife checks exercise bounded clockwise spin in both
  facings, independent selection, native movement/expiry, native reflection,
  ownership/team/damage, fighter hits, non-absorption, shields, clashes and
  terrain deletion. The previous rocket/laser cases still pass.
- Five Blender contract scripts: animation, model, textures, neutral special
  and weapons. Fresh source snapshots and expanded native display audits
  preserve the existing authored and exported assets.
- A second independent export exactly reproduces all 15 generated outputs,
  with matching source/exporter identities. Current package files match the
  captured build. All seven animations, the skeleton profile/bindings,
  neutral/down-special implementations, visual implementation and resource
  registrations remain unchanged from the committed nine-gun build.
- Native `src/InputDelay.asm` remains byte-identical to the upstream copy.

Evidence lives under `artifacts/boris/throwing-knife/`: the final
`offline-verification.json`, `reproducibility.json`,
`model-preservation-final.json`, `*-final.log` test logs, source snapshots and
authoring/provenance records. The `previews/` directory contains 21 held-knife
pose/fit views; `projectile-previews/knife-spin-sheet.jpg` shows the exact packed
projectile geometry at multiple clockwise phases for both travel directions.
These are offline geometry previews, not native rasterization captures.
Earlier wrist-fit builds are diagnostic only; use the immutable ROM above.

This is **offline verification**, not live gameplay acceptance. No emulator
was operated. In a fresh session with this ROM, cycle past Golden Gun to
Throwing Knives, check the reverse grip and blade visibility in both facings,
throw from the ground and air, and confirm the smaller camera-facing blade
spins clockwise while traveling. Check one throw per activation, no muzzle
flash, fighter/shield/terrain contact, reflection without a spin reset, expiry,
weapon switching with a knife in flight, respawn and Tag Team. The shared
one-handed animation remains a placeholder; final rendering and gameplay feel
still need manual acceptance.

The separate [mine feasibility plan](boris-goldeneye-mines-plan.md) inspects
Peppy's actual throw/remote-detonate implementation and proposes a Boris-owned
item lifecycle. Remote mines first, then proximity mines, are feasible as a
medium-scope follow-up with explicit ownership/resource/cleanup gates. Neither
mine is implemented in this build.

## Dedicated knife throwing motion and clearer reverse grip

The user's live feedback on the first knife build was that it looked like a
gun firing a knife, and that the grip appeared to hold the blade. The old build
used the common firing Action and retained its held display throughout. A
native geometry audit of that exact build found no export inversion: the fist
overlapped the brown handle, while the blade began beyond the hand. Only about
three native units of lower handle were visible between the fist and guard,
however, making the grip difficult to read. The audit is retained at
`artifacts/boris/throwing-knife/native-grip-audit.json`; it does not override the
user's observed appearance.

The corrected source keeps the knife blade-down and fits a longer visible
brown handle below the fist, with the guard and silver blade clearly beyond
the fingers: about 23.3 native units of exposed lower handle and 31.3 units
from the fingertips to the blade. Its overall length remains 179 units.
Two new editable Actions, `BORIS_KNIFE_GROUND` and
`BORIS_KNIFE_AIR`, wind the arm back, sweep forward to throw, follow through
with an empty hand, then return to ready. They use `KNIFE_RELEASE` at tick 12,
`KNIFE_REARM` at tick 28 and duration 34. The original seven Actions and the
rig's names/rest transforms are preserved.

`animation_sources.json` binds the two additional slots. Export validates
matching ground/air markers and generates `knife_data.asm` with the release,
rearm, duration, selected-weapon ID and bare-hand display. All 18 generated
files are staged, hash-validated and installed together. No binaries are
hand-patched.

Knife neutral-B selects owned action `0xE8` or `0xE9`; the nine guns retain
their existing firing Actions. The release event uses the existing projectile
constructor once and hides the held knife only after successful construction.
The display wrapper draws the authored bare hand until rearm, then restores
the selected knife. It restores native display pointers after each draw and
guards the released state by both weapon and action identity. Repeated/skipped
frames cannot duplicate a release, ground/air transitions preserve its phase,
and interruption clears the move's state. Native InputDelay and Falcon Dive
remain unchanged. The smaller projectile's tuning and clockwise spin are
unchanged.

The matched final export preserves all 34 preexisting body/gun/flash display
streams, all seven prior animation binaries and the complete projectile
resource. Only the held-knife display changes. The model remains 230,552 bytes
and 3,113 triangles, with 25,448 bytes of working-budget headroom. Both new
nonlooping Actions export 35 samples over 34 ticks, at 2,864 bytes each.

Final immutable build from `scripts/build-boris.ps1`:

- ROM: `artifacts/boris/builds/20260920-163205-613-Boris/Boris.z64`
- ROM SHA256: `69F7BFB1ED6F719A2CF32A3927F823E7C3AEF5E9AB2A5702B45EC77CA363D98B`
- Matching symbols: `artifacts/boris/builds/20260920-163205-613-Boris/symbols.log`
- Symbols SHA256: `E413AD8421A3D0803E6244D6BA745B407A3FB89AC5F13B5E4B8E9B504BF21339`
- Export manifest: `artifacts/boris/exports/20260920-163206-3sjev8wn/export.json`
- Authored blend SHA256: `4E21005F7C11E6E2AEF6B6BB9642DD47C5DA655A5FA4CAEAC1B9F8A298F24FA0`
- Fighter ID: `0x4D`.

Final checks passed: **72 Python checks, 100 matching compiled-ROM checks and
six Blender contract scripts**. The 12 new compiled knife-motion checks cover
dedicated action/animation selection, single release through repeated/skipped
frames, both travel facings, native construction and pool exhaustion, bare-hand
rendering/restoration across forms and LODs, ground/air transitions, native
status cleanup and independent state for two Borises. Existing Down-B tests
exercise every weapon selection, including knife. They caught a shared-entry
dispatch conflict in the first diagnostic build; the final implementation
restricts the knife redirect to incoming neutral-B actions `0xE4/0xE5`, leaving
Down-B `0xE6/0xE7` intact. All suites were rerun on the final pair above.

The dedicated Blender check independently verifies the handle/fist overlap,
blade clearance, reverse ready grip, shoulder and elbow movement, forward
release, follow-through, recovery, matching Action exports and immutable source.
A fresh export exactly reproduces all 18 outputs with the same source/exporter
identities. Current package hashes match the captured build, and native
InputDelay remains byte-identical to upstream.

Evidence is under `artifacts/boris/knife-throw-motion/`, including
`offline-verification.json`, `reproducibility.json`,
`model-preservation-final.json`, final test logs, authoring/source fingerprints,
34 still pose/fit views and 70 animation frames across both facings.
`knife-throw-both-sides.gif` is a half-speed source preview with the projectile
omitted; `knife-throw-contact-sheet.jpg` and `knife-grip-contact-sheet.jpg` show
the motion and hand fit. They are offline previews, not native raster captures.

No emulator was operated. Live acceptance remains pending: use the final ROM
above in a fresh session, check the brown-handle grip and downward blade in
idle/walk, then check wind-up, forward release, empty-hand follow-through and
rearm on ground and in air. Test landing mid-throw, damage interruption, two
Borises, Down-B switching from knives and back, respawn and Tag Team. The
previous small projectile and its clockwise spin should remain unchanged.

## GoldenEye blade grip clarification

The user clarified that Boris must deliberately grasp the **silver blade**,
with the brown handle up above his fist. This supersedes the handle-grip
interpretation in the two knife entries above. The accepted throwing motion,
timing and projectile behavior are retained.

`scripts/boris/refit_knife_blade_grip.py` records the one-time placement change
in the authored `.blend`: the existing held mesh moves 100 native units toward
its handle along its own length. Shape, scale, materials, 40-degree cant and
the exact hand-local release point stay unchanged. The silver blade now spans
the fist, with the gold guard and brown handle beyond the top of the hand.
All nine Actions, the rig/rest transforms and every other authored mesh,
material and packed image are preserved. Ordinary builds export the saved
source and never rerun the authoring scripts.

The final export changes only `character.bin`: the other 17 generated files
are byte-identical to the accepted throwing-motion build, including all nine
animations, projectile resource, release/timing data and weapon records. All
34 other body/gun/flash display streams remain exact. Model size stays
230,552 bytes with 3,113 triangles. The grip-specific Blender check now requires
the fist to overlap the blade and the handle/guard to sit above it.

Final immutable build from `scripts/build-boris.ps1`:

- ROM: `artifacts/boris/builds/20260920-164832-648-Boris/Boris.z64`
- ROM SHA256: `5786AE3F43F21CC7C735490E35E46BDDB1FE89EA72FA05C4F57E5280D5B7EAB3`
- Matching symbols: `artifacts/boris/builds/20260920-164832-648-Boris/symbols.log`
- Symbols SHA256: `E413AD8421A3D0803E6244D6BA745B407A3FB89AC5F13B5E4B8E9B504BF21339`
- Export manifest: `artifacts/boris/exports/20260920-164834-gycojw5b/export.json`
- Authored blend SHA256: `3D6C657AB8F47AD79BF552D77B542D7EEAC1CFA6D501D40DEFFF836C47494BA1`
- Fighter ID: `0x4D`.

Offline verification passed: **72 Python checks, 100 compiled-ROM checks on
the exact pair above, and the two relevant Blender weapon/knife checks**.
An independent fresh export reproduces all 18 generated outputs. Current
package hashes match the build; only `character.bin` differs from the accepted
throwing-motion package. Native InputDelay remains identical to upstream.

Evidence is in `artifacts/boris/knife-blade-grip/`: `offline-verification.json`,
`reproducibility.json`, `model-preservation-final.json`, final test logs,
authoring/source fingerprints and 16 focused pose/fit renders.
`blade-grip-contact-sheet.jpg` shows the literal blade grip, handle above the
fist, idle and throw poses from both sides. These are offline source previews.
No emulator was operated. The remaining live check is the corrected hand fit
in this ROM; throwing motion, release/rearm and projectile behavior are
unchanged from the version the user approved.

## Held knife tilt mirrored away from Boris

The user requested reflecting the held knife across the vertical line through
the grip: brown handle up and away from Boris, silver blade still in the fist
and angled down beneath him. `scripts/boris/mirror_knife_grip.py` records this
one-time authored mesh edit. In the ready pose, authoring Y (forward/back) is
reflected about the exact release/grip center while height and depth remain
unchanged. Triangle winding is reversed as well so native backface culling
keeps the exterior surfaces visible. No negative object scale is introduced.

The signed held cant is now -40 degrees. Knife size, blade grip, release
coordinates, all nine Actions, runtime code, projectile spin and tuning remain
unchanged. Source fingerprints preserve the other 19 meshes, 86 materials,
35 packed images and rig/rest transforms. The two Blender grip checks now
require the handle to be above and forward of the fist at ready, with the blade
pointing down and back beneath Boris.

The matched export again changes only `character.bin`; all other 17 outputs,
including all nine animations, remain byte-identical to the previous build.
All 34 non-knife display streams are preserved. An independent packed-geometry
audit confirms the reflection and outward orientation of all 282 knife
triangles after winding reversal. Model size remains 230,552 bytes.

Final immutable build from `scripts/build-boris.ps1`:

- ROM: `artifacts/boris/builds/20260920-170023-148-Boris/Boris.z64`
- ROM SHA256: `ED8B3CE7A30453E4DBF22997DD69A2317161417DCE1947F9D51BE1CA82DEB038`
- Matching symbols: `artifacts/boris/builds/20260920-170023-148-Boris/symbols.log`
- Symbols SHA256: `E413AD8421A3D0803E6244D6BA745B407A3FB89AC5F13B5E4B8E9B504BF21339`
- Export manifest: `artifacts/boris/exports/20260920-170025-dr9phq4b/export.json`
- Authored blend SHA256: `9F5776F1E06BC66F54513B7B9E5C14672514681D8240059DC3F01FEA3455D8FB`
- Fighter ID: `0x4D`.

Offline verification passed: **72 Python checks, 100 compiled-ROM checks with
the matching final symbols, and both Blender weapon/knife checks**. A fresh
export reproduces all 18 outputs; current package hashes match the build.
Native InputDelay remains identical to upstream.

Evidence is under `artifacts/boris/knife-mirror/`, including
`offline-verification.json`, `reproducibility.json`,
`model-preservation-final.json`, `reflection-final.json`, final test logs and
eight focused idle/ready views. `mirrored-grip-contact-sheet.jpg` shows both
camera sides. These are offline source previews; no emulator was operated.
The remaining live check is the reflected held-knife angle in this exact ROM.

The user subsequently accepted the mirrored grip and requested committing the
completed knife work. This acceptance does not claim execution of every live
gameplay regression case listed above.

## Supplied run/jump and movement tuning

Implemented 2026-09-20 on `codex/boris-foundation`, from the approved
`docs/boris-run-jump-plan.md` and `E:/boris-smash-handoff.zip`.
`scripts/boris/import_locomotion.py` appends the supplied `BORIS_RUN` and
`BORIS_JUMP` into the current source. Before/after fingerprints and a fresh
Blender reload preserve all 20 existing meshes, 86 materials, 35 packed images,
nine prior Actions and the rig/rest transforms. The incoming/current skeletons
match exactly; `profile.json` is unchanged. The original archive remains intact.

The supplied run rotated the immutable `item_light` compatibility joint by
four degrees. Removing only its three rotation curves fixes the export
contract; every visible body/hand curve remains intact. Boris's selected
weapon still follows `hand.R`. The 46-tick loop uses Action markers
`RUN_STEP_LEFT=0` and `RUN_STEP_RIGHT=23`; export generates
`locomotion_data.asm`. The package-owned `BorisLocomotion.asm` retains native
slope contouring, footstep sound/dust and the animation-loop pause event, with
cadence derived from those markers. Native Dash, brake and turn-run animations
and callbacks remain in place.

The full supplied jump spans source frames 0–84. Bindings derive eight new
resources in total, including run, while keeping the authored Actions editable:

| Clip | Source range | Exported ticks |
| --- | --- | ---: |
| `RUN` | 0–46 | 46, looping |
| `JUMP_SQUAT` | 0–13 | 4 |
| `JUMP` / `JUMP_BACK` | 14–40 | 35 / 40 |
| `JUMP_AERIAL` / `JUMP_AERIAL_BACK` | 14–40 | 50 / 35 |
| `FALL` | 40–56 | 16, then held |
| `LANDING` | 75–84 | 11 |

Native resource decoding and compiled entry execution establish the independent
forward/backward jump durations. The four-tick squat comes from native gameplay
attributes. Landing keeps the existing 1.0 light and 0.5 heavy playback rates.
Backward clips use the profile's ordinary unlocked 26-track flags, without
native backflip XRotN behavior. The original full jump and its three phase
markers are preserved. Rendered comparison showed frame 74 nearly duplicates
the grounded landing crouch, so the fall holds airborne frame 56 instead.
Actual collision alone starts the landing clip. Jump height, gravity, air
control, short-hop input, interruption and state callbacks remain native.

The existing package attribute mechanism applies `run_speed=60` instead of 75
and `dash_speed=64` instead of 80: both are **20% slower**. Walking, traction,
dash deceleration and the 16-frame dash-to-run threshold remain unchanged.
Native InputDelay remains byte-identical and its compiled zero-delay paths pass.

The binding schema now validates optional source ranges and output durations;
export resamples both endpoints explicitly. Event-driven special slots reject
these options until their marker schedules support retiming. All 27 generated
outputs install as one validated set. Missing/mismatched outputs and interrupted
installation preserve or restore the complete previous package.

Final immutable build from `scripts/build-boris.ps1`, with the existing lock
and no dependency installation or upgrade:

- ROM: `artifacts/boris/builds/20260920-172836-604-Boris/Boris.z64`
- ROM SHA256: `DABDC9585CA80E100093C712D5638CF8FC01951EB484ADEAAEF5F5743AC51B59`
- Matching symbols: `artifacts/boris/builds/20260920-172836-604-Boris/symbols.log`
- Symbols SHA256: `3AB6842714E6C6C924E9038C42B4803DC8E0E6BF2D5CA8D690A7D28D38B90FD6`
- Export manifest: `artifacts/boris/exports/20260920-172837-mxxfi1yz/export.json`
- Authored blend SHA256: `A8182824983E8D09D5F18FDB2F10895477D7EB37C7E7304B1AFDB3D35A097605`
- Fighter ID: `0x4D`.

Offline verification passed: **75 Python checks, 110 compiled-ROM checks and
seven Blender contract scripts**. Python discovery skips the 110 compiled
checks, which are executed explicitly. Compiled coverage includes 10 new
locomotion checks, plus native effects/other-fighter comparison (5), walk (4),
model (5), neutral B (29), Down B (12), persistent weapon display (9), projectiles
(24) and dedicated knife motion (12). Blender checks cover synthetic animation,
model, textures, neutral B, weapons, knife and actual locomotion source/exports.
The model check now applies only the two declared movement float overrides
before comparing the entire compiled main resource; every other byte remains
exact, as does the complete character model.

A second fresh export/build reproduces all 27 outputs and byte-identical ROM
and symbols. Most compiled suites ran on the identical
`20260920-172231-341-Boris` pair; the native other-fighter comparison ran on the
final pair against the prior `20260920-170023-148-Boris` build. Hash equality is
asserted in `artifacts/boris/run-jump/offline-verification.json`. All 18
pre-existing generated outputs remain byte-identical to the prior export;
movement overrides are applied by the package processor during ROM assembly.
Current package inputs and authored source hashes match the final manifests.

Evidence is under `artifacts/boris/run-jump/`: source backup/fingerprints,
import report, native duration/entry audit, Python/Blender/compiled logs,
delivery verification and source previews. The final
`previews/locomotion-contact-sheet.jpg` shows run, takeoff, held fall and
landing with the actual AR33 and throwing knife; full previews include both
gameplay camera sides. These are offline source renders, not emulator captures.

**Manual gameplay acceptance is pending; no emulator was operated.** Use the
final ROM above to check sustained run versus the old speed, initial dash,
walk/run/stop/reverse and slopes; short/full/backward/double jumps and running
jumps; fast fall, platform drops, ceilings and landings at different heights;
interruption and continuous selected-weapon presentation. Judge run foot sliding
and the transitions from retained native dash/brake/turn poses in actual play.

## Boris dash, stop and pivot transitions

Implemented 2026-09-20 after the user's play feedback that the new run/jump
looked good but idle-to-run and pivoting still showed Falcon's poses. Those
states use separate animation resources. Four editable Actions were authored
from the accepted Boris idle/run poses in `boris.blend`; no further animation
file was needed from the user.

| Action / binding | Native duration | Authored join |
| --- | ---: | --- |
| `BORIS_DASH` / `DASH` | 29 ticks | Idle at 0, Run frame 0 at tick 16, Idle at 29 for a released dash. |
| `BORIS_RUN_BRAKE` / `RUN_BRAKE` | 30 ticks | Run contact settles to Idle. |
| `BORIS_TURN` / `TURN` | 12 ticks | Reversed Idle by facing-flip tick 4, then held. |
| `BORIS_TURN_RUN` / `TURN_RUN` | 28 ticks | Reversed Run contact by facing-flip tick 19, then held. |

The repeatable one-time authoring script is
`scripts/boris/create_locomotion_transitions.py`. It writes a fresh candidate,
preserves existing source blocks and verifies export before installation.
Canonical before/after fingerprints preserve all eleven existing Actions,
20 meshes, 86 materials, 35 packed images and the original rig/rest transforms.
`profile.json` remains unchanged. Animation bindings now cover 21 slots and
export installs all 31 outputs together.

Compiled native input execution establishes the dash-to-run window as
`16 <= frame < 17` at normal playback. The new dash approaches that join using
the end of Boris's actual run cycle. Pivots turn the authored pelvis through
180 degrees while the native world heading remains at its entry orientation;
the next state's facing initialization therefore preserves the physical pose.
Pose joins are verified both in Blender world transforms and decoded compiled
animation data. The clips preserve native duration, facing events, sound/dust,
collision, input windows and interruption routes.

Falcon's original TurnRun physics requires a hidden `TransN` joint absent from
Boris's fixed skeleton. A Boris-only `on_action_changed` hook installs the
package's TurnRun physics routine. It evaluates the original resource's cubic
displacement with native floating-point operation order, scale and facing
sign, then calls native ground-to-air transfer. Motion flag 0 holds the prior
sample and resets on every entry; native flags 1/2 remain available for facing
and brake events. Native status changes restore other physics callbacks.
This preserves pivot movement without modifying the skeleton or shared runtime.

Run/dash speeds remain 60/64, the prior 20% reduction. All 17 prior animation
outputs, model/main resources and projectile asset remain byte-identical to
the run/jump export. Of its 27 generated files, 26 are unchanged; the existing
`weapons_data.asm` difference reflects the user's intervening 4-degree downward
gun aim adjustment. This task preserves `weapons.json` byte-for-byte against
its starting snapshot. Native InputDelay remains byte-identical.

Fixed brake/pivot clips start from the run contact pose, so an arbitrary
incoming leg phase can still change at state entry. These edits replace the
Falcon transitions and align their scheduled exits; they do not add a dynamic
crossfade system. Source previews show posed motion without world travel and
cannot establish in-game foot sliding or animation feel.

Immutable build from `scripts/build-boris.ps1`, using the existing lock:

- ROM: `artifacts/boris/builds/20260920-175357-702-Boris/Boris.z64`
- ROM SHA256: `C89F1890922284DAD84131F09807D758E71DECA3888F9B9AC1D160C6605D9C56`
- Matching symbols: `artifacts/boris/builds/20260920-175357-702-Boris/symbols.log`
- Symbols SHA256: `87658EE0AD38FEC6207AF18BAB9755A56EF4DA7CE21D3262202F4FD3B19EAFE7`
- Export manifest: `artifacts/boris/exports/20260920-175358-db_6efat/export.json`
- Authored blend SHA256: `E0499E13D1CF2EBAFE3CEB7F4161BD160899A27B572E414FAD50864CC5FBA90C`
- Fighter ID: `0x4D`.

Evidence is retained under `artifacts/boris/transitions/`, including the original
source backup, before/after fingerprints, native transition audit, final test
logs, artifact integrity report and AR33/knife previews. The contact sheet is
`previews/candidate-transitions-sheet.jpg`; individual motion previews are
`dash.gif`, `run_brake.gif`, `turn.gif` and `turn_run.gif` in that same directory.
The rendered candidate and installed canonical source have identical hashes.

Offline verification passed: **75 Python checks, 121 compiled-ROM checks and
eight Blender contract scripts**. All compiled checks ran against the exact
ROM/symbols pair above. The eleven new transition checks execute native input,
entry, facing, exit and interruption paths; validate exported pose joins; and
compare the scoped pivot physics to native joint-driven physics across both
facings, three scales, regular/repeated/skipped/fractional animation frames.
The 110 existing runtime checks cover locomotion, InputDelay, other fighters,
model, walking, weapons, projectiles and knife motion. Blender verifies both
the preserved source blocks and exact generated package parity.

The regression sweep exposed stale weapon assertions expecting horizontal
RC-P90/PP7 fire and the earlier Klobb spread. The same twelve assertion failures
reproduce on the pre-transition build with identical weapon/runtime resources.
Tests now derive expected velocity and heading independently from authored
weapon angles. The Blender PP7 check explicitly requires the existing single
shot at -4 degrees. All 29 neutral-B checks and the corrected Blender weapon
check pass; original failure logs are retained. No weapon settings were changed.

**Manual gameplay acceptance of this build is pending; no emulator was
operated.** Check idle-to-dash-to-run, a released short dash, running stops,
standing turns and running reversals in both directions. Repeat quick
left/right inputs, interruptions, slopes and platform-edge departures; verify
the selected gun/knife stays in hand and the slower run still feels right.

## Lower jumps and less athletic movement

Implemented 2026-09-20 in response to further play feedback: the 20% run
reduction still felt too fast, and the inherited Falcon jump was too high and
springy for Boris. The package now owns a coordinated ground/air movement
preset through thirteen `config.yaml` attributes:

| Attribute | Prior Boris | Current Boris |
| --- | ---: | ---: |
| `walk_speed_multi` | 0.32 | 0.28 |
| `run_speed` | 60 | 45 |
| `dash_speed` | 64 | 48 |
| `jump_vel_x` | 0.31 | 0.26 |
| `jump_height_multi` | 1.0 | 0.9 |
| `base_jump_height` | 24 | 22 |
| `aerial_jump_vel_x` | 0.35 | 0.28 |
| `aerial_jump_height` | 0.9 | 0.85 |
| `aerial_acceleration` | 0.04 | 0.03 |
| `aerial_speed_max_x` | 31 | 25 |
| `gravity` | 3.4 | 3.6 |
| `max_fall_speed` | 66 | 60 |
| `fast_fall_speed` | 100 | 90 |

Run/dash are another 25% slower than the preceding build, now 40% below
Falcon's original 75/80. Air drift is approximately 19% slower at its limit,
with 25% lower air acceleration. Walking and horizontal jump impulses also
decrease. Ground traction, dash deceleration, air friction, four-tick jump
startup, dash-to-run input timing, landing timing, jump count, collision bounds
and knockback weight are unchanged. This tunes movement without changing
combat weight or introducing delayed input.

The ground-jump attributes are velocity parameters despite their `height`
names. Native button full/short hops at neutral horizontal input use forces
77/45: `force * jump_height_multi + base_jump_height` gives launch velocities
91.3/62.5 instead of 101/69. Stick jump can use force 80 and reaches 94 instead
of 104. Double jump uses
`(80 * jump_height_multi + base_jump_height) * aerial_jump_height`, giving
79.9 instead of 93.6. Gravity rises to 3.6 while descent limits fall to 60/90.
The shorter ascent and reduced lateral reach make Boris less athletic; lower
fall limits keep downward movement controllable.

The running pivot's package-owned physics now scales its native displacement
by the current fighter attribute `run_speed / 75`. Its travel is therefore
60% of the prior native curve at this preset, with native facing and timing
preserved. Reading the actual attributes avoids a separately maintained ratio
and prevents the pivot from retaining Falcon's full travel after speed tuning.
The stored previous sample remains unscaled, so repeated/fractional frames
and an attribute change during the pivot behave consistently.

No animation or mesh was reauthored for this movement tuning. In its isolated
build, `boris.blend`, skeleton/profile, animation bindings, weapon settings and
all 31 exported output files remain identical to the preceding transition
build. The ordinary build still exports and
validates the complete model/animation package before ROM assembly; only the
declared attributes in the compiled main resource and Boris's pivot routine
change. The native shared movement routines consume Boris's own attributes;
InputDelay remains unchanged.

Evidence for this tuning is retained in `artifacts/boris/physics-tuning/`,
including the prior package hashes/build manifest, original configuration and
pivot routine, native physics audit, compiled test logs and verification record.
Offline trajectory measurements are isolated movement calculations, not a
substitute for stage geometry, collision or the user's gameplay evaluation.

The first shared-checkout build (`20260920-181110-091-Boris`) was rejected by
the package-integrity guard because the concurrent Slapper task changed its
weapon display source during compilation. That snapshot is not a deliverable.
The movement build uses `artifacts/boris/physics-tuning/isolated-workspace/`,
with the accepted pre-Slapper package plus the physics changes. Package inputs
were checked against the starting hashes; exporter baseline reconstruction
was independently confirmed by fresh, byte-identical regeneration of all
31 outputs. The normal build script and existing locked virtual environment
were used. No Slapper source was reverted in the main checkout, where the
physics changes remain available to its later combined build.

Accepted isolated movement build:

- ROM: `artifacts/boris/builds/20260920-182850-706-Boris-physics/Boris.z64`
- ROM SHA256: `061A58C6D57D7B1F7F9F95FADF590A6781E8934180B9845916F915CAEAD7EE3D`
- Matching symbols: `artifacts/boris/builds/20260920-182850-706-Boris-physics/symbols.log`
- Symbols SHA256: `EC0BDD6D9227860674CF09AFF20AD3E27E41D7510D3641DDCA2A4D819277315C`
- Original build/export manifests are preserved inside `isolated-workspace/artifacts/boris/`.
- Fighter ID: `0x4D`.

Offline verification passed: **75 Python checks and 127 compiled-ROM checks**.
Python discovery skips the 127 artifact-dependent checks, which were executed
explicitly against the accepted ROM and matching symbols. Seven tests copied
from concurrent Slapper-only hand/ledge modules were excluded from this isolated
movement snapshot; its original mixed-scope failure log remains preserved.
The movement suite now has 15 checks, including actual compiled button/stick
full/short jumps, both double-jump directions, drift acceleration/friction/cap,
gravity and terminal speed, and descending/fresh-input fast-fall gates. The
12 transition checks verify live attribute-based pivot scaling with relocated
attributes and changing speeds, alongside native events, pose joins and
interruptions. Existing model/walk/weapon/projectile/knife/native-fighter checks
pass. Whole-resource comparisons allow only the thirteen declared attribute
words to differ from the exported main resource.

`jump-trajectories.json` measures the actual compiled callbacks in flat-ground
fixtures before and after this build:

| Jump | Apex reduction | Ascent ticks | Estimated same-height return ticks |
| --- | ---: | ---: | ---: |
| Neutral full | 23.28% | 29 to 25 | 61 to 52 |
| Neutral short | 23.17% | 20 to 17 | 40 to 34 |
| Full stick | 23.30% | 30 to 26 | 64 to 54 |
| Neutral double jump | 31.80% | 27 to 22 | 56 to 45 |

**Manual gameplay acceptance remains pending; no emulator was operated.**
Use this movement ROM to judge run speed, short/full/double jumps, air steering,
running reversals and platform reach in both directions. The Slapper work is
separate from this immutable test snapshot.

## Slapper A attacks — 2026-09-20

The final combined build implements the Slapper plan and includes the movement
tuning described above. Boris's normal A attacks replace the selected gun or
knife with **2× hands for non-smashes and 4× hands for smashes**. Both scales
derive from one fitted 1× palm/finger reference; the wrist seam and skin joint
covers remain fitted. Both hands use the action's size through startup, active
frames and recovery. The selected weapon ID is preserved and its ordinary
presentation returns when the action ends or is interrupted.

The authored source adds 33 Actions: jabs 1–3, rapid start/loop/end, dash attack,
five forward-tilt angles, up/down tilt, three forward-smash angles, up/down
smash, all five aerials, three routed aerial landing recoveries, both get-up
attacks and four quick/slow ledge phases. Five unused native action records
remain empty. Item attacks, grabs/throws and specials keep their own routing.
The new moves use hand-centered hitboxes and saved Action markers for events;
hand size does not multiply damage or knockback. The motions contain authored
startup/contact/recovery rather than leaving Falcon's kicks under new hands.

`BorisMelee.asm` composes the existing Boris locomotion hook, scopes jab
continuation to Boris, and replaces the inherited hidden-joint movement in
jab/dash with ordinary ground friction. Ledge attacks preserve native motion:
the exporter extracts the verified donor's TransN curves into
`BorisLedgeData.asm`, and a temporary descriptor supplies those curves to the
native ledge physics. The actual joint pointer is restored afterward. Export
enforces the original quick/slow phase durations. No rig bones or rest
transforms were changed. Native InputDelay is unchanged.

The four Slapper meshes come from the user's GoldenEye archive, credited to
**teh_supar_hackr**. The first-person sleeve was removed, the hands mirrored,
and only the new skin textures reduced to 16-pixel tiles in two shared atlases.
Each variant has 143 triangles: 123 palm/finger/wrist triangles and a 20-triangle
fixed skin cover over the existing forearm end cap. Existing body/weapon
geometry, materials, packed images and Actions were preserved. The final
model is **254,008 bytes**, below the existing 256,000-byte model budget and
the native 262,140-byte pointer limit.

The saved `.blend` is authoritative. Import, wrist fitting and motion authoring
are recorded in `scripts/boris/import_slapper.py`, `refine_slapper_wrist.py` and
`create_melee_actions.py`; routine builds never rerun them. Model, animation,
hitbox and ledge data are generated together as 66 atomic output files from
54 bindings. No generated binary was hand-patched.

Accepted normal build, produced by `scripts/build-boris.ps1` with export enabled:

- ROM: `artifacts/boris/builds/20260920-184213-784-Boris/Boris.z64`
- ROM SHA256: `E7B9B343003CD079D090874CCDB4792AC55BE4E487619538CE4287EA234B86FA`
- Matching symbols: `artifacts/boris/builds/20260920-184213-784-Boris/symbols.log`
- Symbols SHA256: `E59544BD9F0641CFA3AC6DD244F069BDF745ADD0925996989F3BBA1EF0643629`
- Source SHA256: `2353B096EF220D8DB9C88C1F70A5B1EB2DBCACE0C7B38C16AC398A59D5CB8861`
- Export manifest: `artifacts/boris/exports/20260920-184214-gpsqkqm8/export.json`
- Fighter ID: `0x4D`.

Offline verification passed:

- **89 Python checks** (233 discovered; the 144 artifact-dependent checks were
  skipped by discovery and run explicitly against the final ROM below).
- **144 compiled-ROM checks** against the matching ROM/symbols: 10 melee,
  12 transitions, 16 weapon display, 12 knife motion, 24 projectiles, 29 neutral
  special, 12 down special, 15 locomotion, 4 walking, 5 model and 5 native-fighter
  isolation checks. The baseline comparison uses the pre-Slapper `175357` build.
- **10 Blender suites**: model, animation contract, body textures, weapons,
  neutral special, knife, locomotion, transitions, Slapper and melee. Tests
  verified the canonical source hash, existing-source preservation and parity
  with the final exported model/animations. All 33 new Actions passed; maximum
  decoded hand-vertex error was 1.1894 native units, with no active geometry
  warnings. Exact scale, mirroring, fixed wrist fit, marker/hitbox alignment,
  rapid-loop and ledge-phase joins passed.
- The compiled native moveset interpreter verified hitbox activation/clear,
  joint/radius/damage, jab continuation and aerial landing flags. Display tests
  cover all weapon selections, both hands, action interruptions, both draw
  passes, player isolation and restoration of exact original pointers. Ledge
  tests compare actual native curve execution at integer/fractional times,
  both phases/facings, grounded/air states and moving/missing-floor fixtures.
- **206 source renders** cover startup, contact and recovery from both gameplay
  facings. Contact sheets and the jab/smash comparison were reviewed. These
  are Blender previews, not emulator captures.
- A second fresh export (`20260920-184935-jw3xaiag`) reproduced all **66 output
  files byte-for-byte**. Installed package hashes still match the accepted
  build. Final source, ROM, symbols, profile and InputDelay hashes were checked
  together in `artifacts/boris/slapper/final-verification.json`.

Evidence is retained under `artifacts/boris/slapper/`: source backups and
fingerprints, `python-tests-final.log`, `final-source-check-summary.json`,
`final-melee-report.json`, melee/transition runtime logs,
`final-checks/regression-summary.json`, and `final-previews/`. Initial diagnostic
failures and their corrected fixtures are retained separately; only the final
matching-ROM results above are acceptance evidence.

**Manual gameplay acceptance remains pending; no emulator was operated.**
Load the final combined ROM to judge slap timing/reach, the 2×/4× silhouettes,
both facings, weapon restoration, aerial landings and ledge/get-up behavior.

## Slapper visual refinement — 2026-09-20

This revision supersedes the hand appearance and sizes above. Normal attacks
now use **1.25×** hands and smashes use **2×**, retaining a visible distinction
with substantially smaller proportions. Their hand-centered hitbox center/radius
pairs are now 41/49 and 65/78 native units. Damage, knockback and Action timing
are unchanged.

The original source palm was native **+Z**, despite the first import's -Z
comment. Dorsal thumbnail details and the source fingers' flexion direction
confirmed that error independently. Both hands received a proper 180-degree
rotation around their native X finger axis, aligning the actual palm with the
animations' intended -Z direction. This also places the thumbs correctly while
preserving left/right anatomy, winding and UV corner order.

The hand atlases use a skin target sampled from Boris's forearms, approximately
RGB 163/124/100, with the old texture contrast reduced to 55%. This lightens
the dark brown shading while retaining finger detail. Wrist-cover radius is
22 native units instead of 40. The smaller covers exposed an existing forearm
UV error: terminal faces sampled the texture's colored footer. Exactly 52 UV
corners across 28 audited terminal faces were moved to a skin-safe V=0.20.
No body vertices, weights, original packed images, rig/rest transforms or
Actions were changed. The authoring script reverses those declared UV edits
in memory to verify preservation against the previous source fingerprint.

`scripts/boris/revise_slapper.py` records the one-time correction; it is never
run by routine builds. Actual mesh scales are explicit `boris_hand_scale`
properties and must match `melee.json`'s `hand_scales`. The legacy 2/4 object
names, assembly constants and action table are stable presentation selectors,
not geometric multipliers. Export checks scale consistency across both hands
and rejects missing, nonfinite or mismatched values.

Updated normal build with export enabled:

- ROM: `artifacts/boris/builds/20260920-233256-512-Boris/Boris.z64`
- ROM SHA256: `2F1758806079DE4FD842A65FD2CED078897B2B9812C5A450ED55C1B2CF6F1873`
- Matching symbols: `artifacts/boris/builds/20260920-233256-512-Boris/symbols.log`
- Symbols SHA256: `E59544BD9F0641CFA3AC6DD244F069BDF745ADD0925996989F3BBA1EF0643629`
- Source SHA256: `267CB3637FD6526248AE509697A4608F75A792EF92A770FBBB3A1D9E99C45E59`
- Export manifest: `artifacts/boris/exports/20260920-233257-hgd_k0k6/export.json`

Source evidence and previews are under `artifacts/boris/slapper-refinement/`.
The independent anatomy/color audit, scoped UV changes, preserved-source
fingerprints and eight-pose independent visual review are recorded there.
All 206 preview frames come from the exact installed source. The model remains
254,008 bytes with 143 triangles per variant.

Offline verification passed: **92 Python checks, 144 compiled-ROM checks and
five relevant Blender suites** (model, textures, weapons, Slapper and melee).
Discovery found 236 tests and skipped the 144 artifact-dependent checks, which
were run explicitly against this ROM and matching symbols. All 33 melee
Actions passed source/package parity with no active-geometry warnings; maximum
decoded hand-vertex error was 0.8691 native units. The native display, weapon,
knife, projectile, movement, transition and fighter-isolation regressions pass.

A second fresh export (`20260920-233947-ijsoc19k`) reproduced all 66 outputs
byte-for-byte. All 54 animation binaries are identical to the previous build;
the only changed packaged inputs are `character.bin`, `melee.json` and
`melee_data.asm`. Final package/build hashes, source, unchanged skeleton profile
and native InputDelay were checked together. See
`artifacts/boris/slapper-refinement/final-verification.json` and the matching
logs for the complete verification record.

**Manual gameplay acceptance remains pending; no emulator was operated.**
Use the updated ROM above to judge the corrected thumb/palm orientation,
smaller normal/smash distinction, hand reach and skin/wrist appearance.

## "I am invincible!" taunt — 2026-09-21

`BORIS_TAUNT` is now the installed taunt: the supplied 150-tick handoff Action
with only its speaking section extended by 7 ticks (`VOICE_END` 116 to 123) so
the reviewed 1.50-second recording fits at natural speed. The full action is
157 ticks (about 2.62 seconds). The untouched import is preserved as
`BORIS_TAUNT_ORIGINAL`; endpoint thigh poses were eased to `USER_IDLE` so both
boundaries join idle exactly. `scripts/boris/import_taunt.py` records the
one-time import and refuses changed handoff data; routine builds only export
the saved source. The plan is `docs/boris-taunt-plan.md`.

Timing comes from the Action's pose markers, exported into the generated
`taunt_data.asm` (`VOICE_START` 32, `VOICE_PEAK` 73, `VOICE_END` 123,
`FISTS_DOWN` 131, `TAUNT_DURATION` 157) in the same staging/install
transaction as the model and animations. The dedicated `BorisTaunt.asm`
moveset keeps native taunt entry/physics/collision, plays one
`Boris.FGM.I_AM_INVINCIBLE` voice at tick 32 and opens the native shield/grab
cancel window at tick 123. The voice is mono 16 kHz
`sounds/i_am_invincible.wav` (24,065 samples, 1.504 s, peak -8.6 dBFS, no
clipping; VADPCM round trip 27.4 dB SNR), encoded during export and registered
as placeholder `7FF0` with `fgm_type: VOICE`; the appender allocated FGM
`0x0609`. `scripts/boris/prepare_taunt_audio.py` documents the one-time
conversion with the original M4A and decoded references retained under
`artifacts/boris/taunt/audio/`. During the whole taunt,
`BorisWeaponVisuals.asm` shows the ordinary bare hands with the selected
gun/knife and flash hidden, restoring the prior presentation on completion or
any interruption. Weapon selection itself is never changed.

Build and offline evidence:

- ROM: `artifacts/boris/builds/20260921-141910-804-Boris/Boris.z64`
- ROM SHA256: `D618A45A73364721ECCF0D13ACAC54128F56A21B5223C4A074E134D1749917D6`
- Matching symbols: `artifacts/boris/builds/20260921-141910-804-Boris/symbols.log`
- Symbols SHA256: `F999DA985CBFC506219C074CE50E10921F20485AE869836FC4CD32191C8A81E3`
- Source `.blend` SHA256: `21B2E776DEE08A9A9590FBBD59FED698921C2D9086F365796A832DD47FF4E86C`
  (the pre-import source, SHA256 `267CB363...`, is preserved under
  `artifacts/boris/taunt/install/` and in Git history)
- Export manifest: `artifacts/boris/exports/20260921-141913-dalitt2t/export.json`
- Import report: `artifacts/boris/taunt/authoring/import-report.json`
- Audio report: `artifacts/boris/taunt/audio/preparation-report.json`
- Preview stills and the full 158-frame sequence (voice begins at frame 32):
  `artifacts/boris/taunt/preview/`, `artifacts/boris/taunt/sequence/`

Offline verification passed: the Python discovery suite, the explicit
compiled-ROM suites against the ROM above (walk/taunt, weapon visuals, model,
neutral B, Down B, knife, projectiles, locomotion, transitions and selectors),
and the `tests/blender_boris_taunt.py` source check (marker mapping, exact
idle joins, retimed-curve parity within 1.2e-7, packaged TAUNT.bin byte
match). The compiled taunt moveset was interpreted from the ROM: exactly one
`VOICE_2` at tick 32 carrying the allocated FGM `0x0609`, no inherited Falcon
voice/form events, the cancel flag at tick 123, and a nonlooping 157-tick
resource that returns to idle. Export-level rejection of malformed markers,
looping/fractional timelines, oversize voice and invalid hand displays is
covered by `tests/test_boris_taunt_export.py`.

**Manual gameplay acceptance remains pending; no emulator was operated.**
With a gun and a knife selected, press L and check the fist pose, word/gesture
timing, volume and recovery in both directions. Try a hit before and during
the line, leaving a ledge, shield/grab after the phrase (cancel opens at about
2.05 s; the full taunt is about 2.62 s), repeated taunts and two Boris
players, and confirm the selected weapon returns afterward.

## Taunt revision: earlier voice, unclipped ending, body turn — 2026-09-21

Follow-up review found the 1.50-second edit cut the line's final decay (the
WAV ended at -20 dBFS RMS) and the straight-ahead flex read poorly in the
side-on gameplay view. `scripts/boris/revise_taunt.py` records the one-time
revision of the installed `BORIS_TAUNT`:

- **Voice starts four ticks early**: `VOICE_START` is now 28 (0.467 s), just
  before the fists-up pose at 32. The marker validator in
  `scripts/boris/taunt.py` now orders the voice chain independently of
  `FISTS_UP` for exactly this reason.
- **The ending is no longer clipped**: the voice was re-cut from the
  full-length decode at the measured 1.66-second low-energy valley (-29.7
  dBFS) with a 100 ms fade-out landing in silence, using the new
  `--end-second`/`--fade-out-ms` options of
  `scripts/boris/prepare_taunt_audio.py`. The WAV is 26,560 samples (1.66 s,
  99.6 ticks), so `VOICE_END` extends to 129 (2.15 s) to keep the encoded
  sample inside the voice window. The first 1.50 s of content is identical to
  the previous recording; the v1 file is retained at
  `artifacts/boris/taunt/audio/i_am_invincible-v1-clipped.wav` and the new
  evidence under `artifacts/boris/taunt/audio-v2/`.
- **Boris turns during the taunt**: the pelvis yaws -75 degrees about world-up
  (the same convention as the authored TURN transitions), ramping in over
  ticks 36-66, holding through the spoken line, and returning over 126-152.
  The sign turns the default right-facing Boris's chest toward the camera so
  the flex reads as a three-quarter view; left-facing mirrors it, as with any
  single signed animation. Both endpoints still join `USER_IDLE` exactly.
  Only pelvis transform channels and the two markers changed; every other
  curve, Action and authored block fingerprint-matched before saving.

Revised build and offline evidence:

- ROM: `artifacts/boris/builds/20260922-004451-739-Boris/Boris.z64`
- ROM SHA256: `1D5B17A5F85DB9FE9FDBBCA03B730FFFC7F0C32543354787F0BF294F4D1326B1`
- Matching symbols: `artifacts/boris/builds/20260922-004451-739-Boris/symbols.log`
- Source `.blend` SHA256: `770AD1FA5AA601A1767FFB6BC7E6B222678EF230AE2AFFDF4C1B14736B845F6D`
  (the pre-revision source is preserved under `artifacts/boris/taunt/revision/`)
- Export manifest: `artifacts/boris/exports/20260922-004453-nrfftuik/export.json`
- Revision report: `artifacts/boris/taunt/revision/revision-report.json`
  (yaw composition error 1.6e-7, zero drift in every other bone)
- Regenerated stills/sequence and synced video (voice begins at tick 28):
  `artifacts/boris/taunt/preview/`, `artifacts/boris/taunt/sequence/`,
  `artifacts/boris/taunt/taunt-preview.mp4`

Offline verification passed again on the revised package: the Python discovery
suite, all eleven explicit compiled-ROM suites against the ROM above
(including the taunt moveset check, now expecting `AFTER(28)` voice and the
cancel flag at tick 129), the export-level marker/voice rejection tests with
the new schedule, and `tests/blender_boris_taunt.py` with final markers,
exact idle joins, non-pelvis retimed-curve parity within 1.2e-7, a
world-space 75-degree pelvis yaw check at mid-hold, and packaged TAUNT.bin
byte match.

**Manual gameplay acceptance remains pending; no emulator was operated.** In
addition to the previous checklist, judge the turn direction and angle in both
facings, the earlier voice start against the fists-up pose, and that the line
now plays to its natural end. The cancel window opens at about 2.15 s; the
full taunt remains about 2.62 s.

## Taunt voice restore: original 1.50 s cut — 2026-09-21

Review rejected the re-cut 1.66-second ending, so the installed voice returns
to the original 1.50-second cut while the rest of the revision (earlier start,
75-degree turn) stays:

- **Voice restored**: `extra_characters/Boris/sounds/i_am_invincible.wav` is
  again the original cut (24,065 samples, 1.504 s; SHA256
  `5801E45C97844EC6D57B9209A6DA0F33EB3D575B4BA8B3FC548D3F0957988A00`), copied
  from the retained `artifacts/boris/taunt/audio/i_am_invincible-v1-clipped.wav`.
- **`VOICE_END` 129 to 119**: `VOICE_START` stays 28, so the recording ends at
  tick 118.24 and 119 restores the original window's 0.76-tick end slack.
  `scripts/boris/restore_taunt_voice.py` records the one-time marker move;
  every `BORIS_TAUNT` curve fingerprint-matched before saving, and no other
  Action or authored block changed. The cancel window now opens at about
  1.98 s; the full taunt remains about 2.62 s.

Restored build and offline evidence:

- ROM: `artifacts/boris/builds/20260922-014552-210-Boris/Boris.z64`
- ROM SHA256: `C51A65CF26AAADC69745F387F18315E6D1653AAD54654CF71A6EC87AFFB9CC24`
- Matching symbols: `artifacts/boris/builds/20260922-014552-210-Boris/symbols.log`
- Source `.blend` SHA256: `AC879094F2F693E2C383B786CB0E7939AE75DDD93C15DF1F8FA698950F3C4282`
  (the pre-restore source is preserved under `artifacts/boris/taunt/restore/`)
- Export manifest: `artifacts/boris/exports/20260922-014553-0idwjb_n/export.json`;
  the packaged voice SHA256 `381DFBAA…` matches a local re-encode of the
  restored WAV
- Restore report: `artifacts/boris/taunt/restore/restore-report.json`
- Source check: `artifacts/boris/taunt/restore/source-check.json`
- Synced preview video reassembled with the restored voice at tick 28:
  `artifacts/boris/taunt/taunt-preview.mp4`

Offline verification passed on the restored package: the Python discovery
suite (244 tests), all eleven explicit compiled-ROM suites against the ROM
above (the taunt moveset check reads `taunt_data.asm` and validated
`AFTER(28)` voice with the cancel flag at tick 119), the export-level
marker/voice rejection tests with the 28/119 schedule, and
`tests/blender_boris_taunt.py` with final markers, exact idle joins,
non-pelvis retimed-curve parity within 1.2e-7, the 75-degree mid-hold yaw
check, and packaged TAUNT.bin byte match.

**Manual gameplay acceptance remains pending; no emulator was operated.** In
addition to the previous checklist, confirm the line sounds like the original
take, still starts ahead of the fists-up pose, and that the cancel window at
about 1.98 s feels right against the spoken ending.

## Downward-chop A attacks and lingering neutral air — 2026-09-22

Live feedback found Boris too tall for his own strikes: every A attack except
down tilt and down smash passed over short fighters. All Boris hitboxes ride
the striking hand joint, and the accepted choreography put the hand at 1.48
Blender units (chest height on a tall fighter) for jabs, tilts and mid forward
smash, 1.36 for dash attack and 1.35 for forward air, while the working down
moves contact at 0.72-0.79. `scripts/boris/revise_melee_chop.py` records the
one-time revision; routine builds never rerun it. The plan is
[boris-chop-a-moves-plan.md](boris-chop-a-moves-plan.md).

Eight Actions were rebaked with identical durations and (except NAIR) identical
marker frames, so only the motion changed: `BORIS_JAB1/2/3`,
`BORIS_DASH_ATTACK`, `BORIS_FSMASH`, `BORIS_FSMASH_LOW`, `BORIS_FAIR` and
`BORIS_NAIR`. The strikes are now downward karate chops — deeper forward lean
and knee bend in proportion to the drop, wrist angled down-forward — with
contact heights 0.95 (jabs), 0.90 (dash), 1.00 (mid forward smash and fair),
0.85 (low forward smash) and a 1.10-to-1.02 held extension for neutral air.
`FSMASH_HIGH` stays as the deliberate upward anti-air angle, and the five
forward-tilt angles are untouched pending live review. Damage, angles,
knockback, hitbox offsets/radii and all other Actions, meshes, rig and weapons
are unchanged, verified by source fingerprints before and after the bake.

Neutral air is now a sex kick in the Wolf/Dr. Mario pattern instead of two
4-tick slaps: a 7% right-hand hit at ticks 5-9, then a 5% hitbox re-issued on
the same hand at tick 9 that stays out until tick 34 while the animation holds
the arm extended, so it connects as Boris falls. `LANDING_OFF` moved from 28
to 36 to cover the longer window; duration stays 50 ticks. `melee.json` owns
the revised NAIR hits and marker hints; the generated `melee_data.asm`
regenerates from the saved Action markers and was not hand-edited.
`tests/blender_boris_melee.py` now recognizes a hit re-issued on the same hand
the tick the previous window ends as a held extension: it asserts persistence
(the wrist may sag but not retract) instead of demanding startup-to-contact
motion for that window.

Updated normal build with export enabled:

- ROM: `artifacts/boris/builds/20260922-153805-308-Boris/Boris.z64`
- ROM SHA256: `CA2E822966AAC29E6FCE9D8093520F42C821BB9A0303E63A5B4E1EB5C538E8F3`
- Matching symbols: `artifacts/boris/builds/20260922-153805-308-Boris/symbols.log`
- Symbols SHA256: `F9877F8E492BF48200C90603CF6094A550085DE9DB402CB0EED19870A0D30899`
- Source SHA256: `2F71F66B616C6A1B49A7F96A404C7B655DF58186E31F37A85381E8F1C4660722`
- Export manifest: `artifacts/boris/exports/20260922-153809-k_j2e00n/export.json`

Only the eight intended animation binaries changed in the package, alongside
`melee.json`, `melee_data.asm` and their dependents. A second export
(`20260922-154120-y6l0xqik`) reproduced every output byte-for-byte. Source
evidence, fingerprints, trajectories, checks and rendered motion sequences are
under `artifacts/boris/chop/`; the candidate blend and its promotion hash match
the installed source exactly.

Offline verification passed: **98 Python checks** (discovery found 244 and
skipped the 146 artifact-dependent checks, which were run explicitly against
this ROM and matching symbols), **all 33 melee Actions** with source/package
parity, zero geometric-review warnings and 0.9311-native-unit maximum decoded
hand-vertex error, the Slapper mesh suite, and **145 compiled-ROM checks**
across the melee, weapon-visuals, selector, walk, model, neutral-B, Down-B,
projectile, locomotion, transition and knife-motion suites. The compiled melee
suite executes the native motion interpreter on the built ROM: both NAIR
hitboxes activate and clear at the revised ticks, the landing flag covers the
lingering window, and no stale hitboxes survive repeated or skipped frames.

**Manual gameplay acceptance remains pending; no emulator was operated.** Use
the ROM above to confirm the chops, dash attack and forward air now reach short
fighters, that the held neutral air hits during the fall without feeling
unsafe on landing, and that the forward smash still reads as a smash at normal
camera distance. If reach still falls short, the reserved tuning knobs are
`melee.json` hitbox radius/offset values, not further animation changes.

## Jigglypuff coverage and silhouette polish — 2026-11-22

Standing Jigglypuff feedback prompted another source revision: jabs now contact
at 0.80 authoring units; rapid slaps and level/downward forward tilts use a
matching low band. Neutral B uses a bent-knee hip-fire pose with its firing
hand 0.675 units lower at the unchanged shot markers. Moonraker's muzzle height
falls from 494 to 269 native model units. Actual hand-local muzzles, projectile
radii/angles, move timing, damage and knockback are unchanged. The shirt is up
to 10% narrower and 18% shallower through the waist, with unchanged standing
height, topology, UVs, textures and rig/rest contract.

The one-time authoring operation is `scripts/boris/polish_source.py`; builds
only read the saved source. Unrelated assets, including the keyboard Up-B work
present at audit start, fingerprint-match the preserved input. Full findings,
missing announcer/audio/menu assets, the weapon cadence audit and the live
checklist are in [boris-polish-audit.md](boris-polish-audit.md).

- ROM: `artifacts/boris/builds/20261122-181240-258-Boris/Boris.z64`
- ROM SHA256: `4303B1D7D8E3BA1CF8854E817355E22D94B9B477C1159793067B1CD2466B7143`
- Matching symbols: the same build directory's `symbols.log`
- Source SHA256: `382B7322BFAE6C7C2E9FE254C7554740A0F189F2961A183897FF7BEC24DC7AFD`
- Evidence: `artifacts/boris/polish-audit/`

Offline verification passed: **98 Python checks**, **146 compiled-ROM checks
across 11 suites**, and **seven Blender suites**. All 33 melee Actions match
the package, with no geometric-review warnings and a 0.9311-native-unit maximum
decoded hand-vertex error. `blender_boris_polish.py` checks active low-contact
bands, decoded muzzle/hit-center fidelity, feet, idle joins, package parity and
preservation. The older source/compiled fixtures were updated to include the
existing keyboard prop/dispatch contract. Native InputDelay remains canonical.

**Manual gameplay acceptance remains pending; no emulator was operated.**
Test close/outer-hand jab spacing and Moonraker against standing Jigglypuff in
both facings, then repeated shots, floor/platform clearance and ground/air
transitions. That build retained shared gun cadence; the following pass replaces it.

## Weapon-owned gun cadence and damage — 2026-11-22

All nine guns now own startup, shot spacing and recovery, using 18 phase-matched
ground/air Actions. PP7/Moonraker are quick single-shot options, Klobb has fast
low-damage spread, RC-P90 has rapid bursts, KF7/AR33 offer stronger rifle bursts,
and sniper/rocket/Golden Gun exchange high damage for longer commitment. Full
values, authoring/runtime contracts and the live checklist are in
[boris-gun-balance.md](boris-gun-balance.md).

The source preserves the accepted low firing contacts and all unrelated assets.
The immutable weapon records retain their 0x50-byte stride, using the prior
reserved words for ground/air action IDs and the firing schedule pointer.
Actual shot markers and configured cadence must agree before package installation.
Native action declarations reserve sixteen extra statuses without changing
Captain, InputDelay, the knife or keyboard behavior.

- ROM: `artifacts/boris/builds/20261123-010946-679-Boris/Boris.z64`
- ROM SHA256: `F66FFD9C13E7EF37ECE095202CDCDD4C9D58EF5D5F395813A8DD8ED387D94CAD`
- Matching symbols: the same directory's `symbols.log`
- Source SHA256: `9FB222BE542AA161E0D0D8EBEA926ED27B2E3CF1AD58D6A2DF5CDC37AF2B38A4`
- Evidence: `artifacts/boris/gun-balance/`

Offline verification passed: **101 Python checks**, **150 compiled-ROM checks
across 12 suites**, and **eight Blender suites**. Every gun uses its own exact
compiled animation, follows its declared shot count/timing, returns at its
configured duration and preserves phase/cursor/flash expiry during transitions.
Constructor, interruption, skipped/repeated-frame, exhaustion, display,
reflection and fighter-isolation regressions pass. Both fresh exports match
all 87 outputs, and ROM/symbols reproduce byte-for-byte. The model, melee,
knife, taunt, keyboard and native InputDelay remain unchanged.

**Manual balance and gameplay acceptance remain pending; no emulator was operated.**
Compare quick-gun repeat pressure against rifle burst damage and heavy-gun
punishability. Recheck Jigglypuff coverage, floor/platform clearance, both facings,
interruptions, ground/air transitions and two Boris fighters.

## Standing gun pose restoration — 2026-11-22

The user rejected the hip-fire stance and requested upright firing closer to
the original game. All eighteen gun Actions now derive from the preserved
pre-crouch firing pair. The gun stays at chest height while firing; the pelvis,
torso and legs stay at standing idle throughout startup, shots and recovery.
Rejected hip-fire cadence references were removed from the active source and
remain in the preserved local input. The current standing templates are
`BORIS_NSP_GROUND_UPRIGHT_REFERENCE` and `BORIS_NSP_AIR_UPRIGHT_REFERENCE`.

Gun timing/damage/recovery and Klobb's −22°/+14°/−10° scatter are unchanged.
The mesh, low melee strikes, knife, taunt, locomotion, keyboard and rig/rest
contract are preserved. Full handoff: [boris-upright-firing.md](boris-upright-firing.md).

- ROM: `artifacts/boris/builds/20261123-015822-163-Boris/Boris.z64`
- ROM SHA256: `131F305DCB94D3903576FEB612E397F862397DCDF54575DCDFA985CC3EA480C6`
- Matching symbols: the same directory's `symbols.log`
- Source SHA256: `04E275E0FCEFFC1242A8BCF0FF83551EB3AE887174B54F022118259B4D2A3512`
- Evidence: `artifacts/boris/upright-fire/`

Offline verification passed: **15 targeted Python checks**, **four Blender
suites**, and **150 compiled-ROM checks across twelve suites**. All eighteen
Actions show zero pelvis/torso/leg drift and match the standing reference,
decoded native tracks and installed resources. Exactly those eighteen animation
binaries changed among the 87 exported assets. Native InputDelay is canonical.

Heavy work used the coordinated shared lease, below-normal priority, two CPUs,
one heavy child at a time and releases between individual check suites. Source
renders were reviewed at reduced resolution/samples. **No emulator was
operated; live gameplay acceptance remains unverified.**

## 2026-11-24 — Boris throws and presentation

Boris now owns his low grab/pull, forward shove (9%, release 13 / duration 34)
and rear toss (11%, release 20 / duration 42). Dedicated E0/E1 entry slots run
the glasses entrance without sharing Idle parameters or Falcon vehicle/motion.
Selection, three victories and a loser clap use authored Actions. BORIS name
art, own portrait/flash, 16px CI4 stock/D-pad art and single-player/boss art are
installed. The supplied invincibility line replaces the generic selection call.

Final ROM: `artifacts/boris/builds/20261125-021547-678-Boris/Boris.z64` with
matching symbols. SHA256:
`484507ECA7B5B5E0D2D5350B78ECE96807B5478C33456FE811B3DC9D80F9A4CF`.

Offline: 21 Python checks and 160 compiled-ROM checks across 14 suites pass.
Five Blender suites pass for the identical saved source; lifecycle/firing were
fresh against the final export, and the unchanged polish/melee/model results
were reused with exact source/output-hash proof to conserve shared resources.
Native release directions, one-time release, entry completion, carry
interpolation and exit cleanup, exact CSS pixels and six stock palettes are
covered. All previous animations are byte-identical; model changes are
restricted to the stock sprite. The package of 98 outputs, ROM/symbol hashes,
CIC-6103 checksum and native InputDelay are verified.

Heavy jobs shared the exclusive lease, two CPUs and BelowNormal priority; all
Boris jobs are finished and released. No emulator was operated for Boris.
Live gameplay/UI acceptance remains unverified. See
[the throws/presentation handoff](boris-throws-presentation.md) and ignored
`artifacts/boris/identity-throws/final-verification.json`.
