# Boris Down B weapon switch and Klobb — implementation handoff

Status: implemented on `codex/boris-foundation`. Down B switching, Klobb assets,
smaller flash and deterministic spread are complete. See the "Klobb and Down B
weapon switch" section of `docs/boris-validation.md` for the immutable build,
offline evidence and remaining user-operated live acceptance. The original
handoff below records the approved scope and implementation constraints.

User-requested refinement supersedes the original visibility and tuning scope:
the Klobb is now twice its initial size, its spray angles are −18°, +18°, −6°,
and the selected weapon stays visible during ordinary actions. The inherited
Captain landing reset is disabled for Boris so platform landings preserve the
selection. See "Weapon size, spread, landing persistence and continuous display"
in `docs/boris-validation.md` for the updated build and regression evidence.

## 1. Task and scope

Implement Down B to cycle **RC-P90 → Klobb → RC-P90**, and make neutral B fire
the selected gun. This is the first additional weapon; adding another later
should mostly mean another asset/configuration entry, not another copy of the
move implementation.

User requirements:

- Use the supplied GoldenEye Klobb model archive.
- The Klobb's muzzle flash must be visibly smaller than the accepted RC-P90 flash.
- Prefer a more scattered bullet trajectory for Klobb. The user explicitly
  permits omitting spread if it becomes disproportionately difficult.
- Preserve the accepted larger RC-P90, right-hand-only pose and pointed flash.

Recommended first-version defaults, rather than additional user requirements:

| Behavior | Proposed implementation |
| --- | --- |
| Default weapon | RC-P90, stable ID 0; Klobb ID 1. |
| Down B | One switch per move activation, both grounded and airborne. |
| Switch timing | Commit and show new gun at tick 6; hide at 14; end at 20. |
| Switch feedback | Brief right-hand presentation of the newly selected model, plus an existing appropriate equip/click sound. No shot or flash. |
| Interruption | Before commit: keep old selection. After commit: keep new selection. Always restore normal hand on exit. |
| Selection lifetime | Survive ordinary action changes, damage and landing. Reset to RC-P90 on fresh spawn/stock respawn and Boris re-entry through Tag Team. |
| Neutral B | Keep the existing three-round burst and shared firing animation for both guns initially. |
| Klobb tuning | Start with 2% per round; preserve speed 200 and lifetime 18 while introducing spread. These are tuning defaults. |
| Klobb flash | About 60% of RC-P90's flash dimensions, scaled around Klobb's own barrel tip; retain the three-tick duration. |
| Klobb spread | Deterministic per-burst angles of -6°, +6°, -2° in the gameplay X/Y plane. |

No ammo/reload system, hold-to-fire loop, weapon wheel, new HUD, persistent
idle/walk weapon stance, additional guns or Up B redesign in this task. Keep
the draw/fire/holster behavior; always holding a weapon was discussed as a
possible later project, not approved as part of this increment. Up B and
ordinary attacks must retain their current behavior.

## 2. Repository and accepted baseline

- Workspace: `C:/Users/jack/smashremix-boris`.
- Branch: `codex/boris-foundation`.
- Starting commit: **`e5823e7` — Add Boris RC-P90 neutral special and muzzle flash**.
- The user accepted the final result and requested that commit. The repository
  was clean before this plan was added. Inspect current status before editing;
  preserve any later user work.
- Read root `AGENTS.md`, `extra_characters/Boris/README.md`, and the latest
  sections of `docs/boris-validation.md` before implementing.
- Do not modify `C:/Users/jack/smashremix-humanoid` or the native skeleton profile.
- Author geometry and Actions in `extra_characters/Boris/boris.blend`.
  `HumanoidRig` is intentionally named; preserve all names, rest transforms and
  native joints. Do not add a gun bone or use armature scale to resize a gun.
- Build through `scripts/build-boris.ps1`. Use the existing dependency lock;
  routine builds must not install/upgrade packages.
- Keep integration in the Boris package and its `additions/`. Generated
  `src/` is not an authored integration location. Preserve native InputDelay.
- Export model/animation/resource binaries together; never hand-patch them.
- The user operates the emulator. Do not launch or control it.
- Keep ROMs, incoming archives, logs, render evidence and Blender backups in
  ignored local storage. Package binaries already tracked by the repository
  remain part of the matched package.

Accepted local ROM baseline:

```text
artifacts/boris/builds/20260920-011049-341-Boris/Boris.z64
artifacts/boris/builds/20260920-011049-341-Boris/symbols.log
ROM SHA256: 7364CE8A54237ABC892394476F8FABB4E0417DC9865C08F93A428B7C30A592EB
Fighter ID in that build: 0x4D (read the ID from each new build, do not assume it)
```

Baseline verification: 48 Python checks plus 33 matching compiled-ROM checks
(5 inherited-effect, 4 walk, 4 model, 20 neutral-B), and actual-source Blender
integration. User acceptance is not evidence that every broader gameplay case
has been tested. Artifacts are local evidence, not prerequisites for authoring
on another machine; the documented build recreates new outputs.

### Supplied Klobb archive

```text
C:/Users/jack/Downloads/Nintendo 64 - GoldenEye 007 - Weapons - Klobb.zip
SHA256: 20C4F08F09E6FF353D103599146AB46EEDB0C2E84175918681EFEAF09FF55385
```

Read-only inspection found `Klobb/Klobb.obj`, `Klobb/Klobb.mtl` and eight PNGs.
There are 350 triangles and 215 unique positions (the OBJ repeats 1,050 vertex,
UV and normal entries), with eight material assignments. Images are four
32x32, one 64x32 and three 1x1 swatches; all are opaque RGBA with alpha 255.
The real maps fit RGBA16 TMEM: 2,048 bytes per 32x32, 4,096 bytes for 64x32.
Convert the three constant swatches to flat material colors as with RC-P90.

Geometry inspection indicates **+X forward, +Y up, Z thickness**, opposite the
RC-P90 importer's -X barrel direction. The inferred source muzzle center is
approximately `(19.485147, 13.474246, -0.0188135)`; verify visually when fitting.
The source has no grip helper. Its brown grip spans roughly X -18.1..-9.5 and
Y -0.18..8.42. Do not copy RC-P90's raw scale or axis mapping blindly.

The existing 181,784-byte character resource has about 80 KB of relocation
address space left. A rough 35-40 KB addition for Klobb geometry, maps, displays
and smaller flash appears feasible; validate the actual exported size and
quantization. Local inspection evidence: `artifacts/boris/klobb-analysis/archive-report.json`.

## 3. Existing implementation map

| File | Current responsibility / relevant change |
| --- | --- |
| `extra_characters/Boris/BorisNSP.asm` | Ground/air firing, event cursor, gun/flash display selection, transitions, cleanup, bullet descriptor and callbacks. Generalize its weapon-dependent values. |
| `extra_characters/Boris/main.asm` | Registers neutral actions `0xE4/0xE5`, and patches `ground_nsp` / `air_nsp` for Boris. Add own Down B dispatch and actions here. |
| `extra_characters/Boris/config.yaml` | Slot 6 owns `bullet.bin`; slots 7/8 retain Falcon resources. Tag Team preloads include bullet. |
| `extra_characters/Boris/falcon_runtime.asm` and `additions/falcon_runtime.yaml` | Existing inherited resource hooks. Keep entry and other support; do not indiscriminately remove these when replacing Falcon Kick. |
| `extra_characters/Boris/animation_sources.json` | Currently binds IDLE, TAUNT, WALK, NSP_GROUND and NSP_AIR to authored Actions. Add two switch Actions. |
| `scripts/humanoid/bindings.py` | Enforces exact supported slots and matched output list. Update with new Actions/metadata. |
| `scripts/humanoid/export_model.py` | Collects rigid meshes/materials; currently hardcodes `rcp90` / `rcp90_flash` roles and object names. Generalize by weapon identity. |
| `scripts/humanoid/model.py` | Builds normal, hand+gun and hand+gun+flash displays and their relocation chains. Extend to both weapons without putting guns into default hand forms. |
| `scripts/humanoid/neutral_special.py` | Validates shot markers, generates display/muzzle constants and appends the crucial bullet resource dependency. |
| `scripts/boris/projectile.py` | Generates WPAttributes and the tracer display from declared data; currently one 200-byte bullet resource. |
| `scripts/humanoid/export_package.py` | Runs model/Actions/projectile generation together and records the complete output manifest. |
| `scripts/humanoid_pipeline.py` | Stages, validates and installs the complete output set; records source hashes. Include new configuration/generator inputs in provenance. |
| `scripts/boris/render_preview.py` | Offline asset/pose previews, including timed flash visibility. Add explicit weapon selection to previews. |
| `tests/test_boris_nsp_runtime.py` | Bounded MIPS execution of real compiled move, resource-slot lookup, weapon constructor, display cleanup, reflection and transitions. Extend this coverage, do not replace it with pointer-only mocks. |
| `tests/test_boris_neutral_export.py`, `tests/blender_boris_nsp.py` | Pure export contracts and actual-source Blender integration. |

Current firing contract to retain for RC-P90:

- Action markers: show 5, shots 12/17/22, hide 33, finish 42; ground/air
  schedules match. Consume events once even on repeated/skipped frames.
- 3% per round, speed 200 native units/tick, lifetime 18; reflectable,
  shieldable, not absorbable. Terrain/hurtbox/shield/clash delete the round.
- `hand.R` is **descriptor 12, engine joint 16**, at fighter offset `0x928`.
- Model resource is `Character.BORIS_file_4_ptr`; projectile resource is
  `Character.BORIS_file_6_ptr`. Resolve generated offsets through these pointers.
- Authored meshes: `BorisRCP90` and `BorisMuzzleFlash`. The gun is already 35%
  larger than its first import; the left arm remains lowered. Preserve them.
- Current flash is actual untextured geometry, with a white/yellow center and
  orange edges, on crossed planes. It lasts three animation ticks and follows
  the hand. It is **not** the earlier native particle effect.
- Move scratch: `0x17C` cursor, `0x180` gun visible, `0x184` saved hand form,
  `0x188` flash expiry. **None is persistent weapon-selection storage.**
- Status cleanup callback is at `0xA0C`. The native form is invalidated with
  `-1` and restored through native model-form handling; the dirty bit is at
  `0x18C & 0x10`. Preserve both detail levels and normal hand variants.

## 4. Known failures that must not return

1. **Unloaded projectile resource.** A registered file slot alone does not load
   a resource in a normal match. Main's external dependency chain must include
   `${FILE_6}`. Missing residency caused the exact fault PC `0x801658E8`,
   address `0x28`, on the first shot. Keep the compiled dependency-closure and
   actual native-constructor regression tests. Tag Team preload alone is not
   sufficient.
2. **Projectile constructor ABI.** `fire_` explicitly sets `s1` to the fighter
   struct before `0x801655C8` and restores the caller's saved `s1`. Remix's
   Pikachu hook inside that native constructor relies on it. Do not remove it.
3. **Wrong model helper assumption.** `0x800091F4` removes materials; it is not
   a display-list stack. Some older source comments and the historical first
   neutral-B plan are misleading. Follow the working Boris implementation.
4. **Opaque square muzzle effect.** The old particle override made both alpha
   endpoints opaque; the entire rectangle showed. Its transform also did not
   rotate the billboard silhouette. Reuse the accepted authored flash approach.
5. **Unchecked resource layout.** Direct projectile display mode uses a Gfx
   pointer, not a DObjDesc. Maintain descriptor/layout agreement and native
   collision, ownership and allocation-exhaustion behavior.

`docs/boris-neutral-b-plan.md` is historical context, not the current code
specification. Several findings in its initial-planning section predate the
accepted implementation. This handoff and the current code take precedence.

## 5. Implementation sequence

### A. Establish persistent weapon state and a small weapon table

Recommended field: **fighter struct + `0xADC`**, the first word of native
character-specific `passive_vars`. This is independent of current-action scratch.
Captain uses that word for his Falcon Punch counter; Boris already replaces
both native punch actions. Source inspection found no passive-field use in the
retained Falcon Dive. Treat this as a source-supported implementation choice,
then prove it with the lifecycle/Up B compiled checks below; never allocate a
field solely because it appears unused in one move.

Install a Boris-only `initial_script` table entry following the existing ABI:
`v1` is the fighter struct; store zero to `0xADC(v1)` and tail-jump to the native
continuation `0x800D7F0C`. Preserve the surrounding initialization contract.
Useful exact references are `extra_characters/Snake/main.asm:462`,
`smashremix/src/Dedede/Dedede.asm:697`, and the `initial_script` dispatch in
`smashremix/src/Character.asm:1577`. Native stock rebirth calls the same fighter
initialization. `smashremix/src/TagTeam.asm:1285` creates its replacement fighter
and explicitly clears `0xADC` at line 1294, matching RC-P90 ID zero on re-entry.

Do not reset selection from `grounded_script` (it runs on landing/ledge), NSP
entry, ordinary cleanup, or normal action changes. Do not replace this with a
single global selection or a port-indexed table lacking lifecycle ownership.
Two Boris fighters must remain independent. If subsequent source changes
invalidate the passive-field ownership, stop using that field and establish
another scoped owner; do not conceal collisions with ad hoc resets.

Use one small authored registry, preferably `extra_characters/Boris/weapons.json`,
for stable IDs/cycle order, mesh/flash names, projectile tuning, flash duration
and per-shot angles. Let `.blend` continue to own geometry, muzzle coordinates
and Action timing. Generate the runtime weapon records and projectile attribute
offsets from the same source of truth; do not duplicate magic offsets in assembly.

Suggested runtime record: gun display offset, flash display offset, local muzzle
XYZ, projectile descriptor, speed/lifetime, flash duration, shot sound and three
precomputed X/Y velocity multipliers. Keep this a simple two-entry table and a
count. Cycle by count/wrap rather than XOR, so a third gun does not require a
different state machine.

Freeze the weapon used by an active burst, or prove it cannot change while that
burst owns the action. An already-created projectile retains its own attributes
and velocity after switching. Never rewrite shared WPAttributes in place.

### B. Import and fit Klobb; generalize generated displays

Back up the source and preserve the incoming archive under ignored artifacts.
Parse/import OBJ/MTL/PNGs as asset data; never execute archive contents. Fit the
Klobb grip to the existing right hand using the accepted firing pose; do not
rerun `import_rcp90.py` on the current authored file. That script is a one-time
historical importer and creates the earlier placeholder poses.

Add `BorisKlobb` and `BorisKlobbMuzzleFlash`. Pack the original textures, preserve
UVs, triangulate, apply object transforms and weight each mesh exclusively to
`hand.R`. Set Klobb's own `boris_muzzle_local` at its actual barrel tip. Keep
opaque 1x1 material swatches as flat colors where appropriate.

Generalize the current gun/flash roles to weapon identity: e.g. roles `weapon`
and `weapon_flash` plus a stable `boris_weapon_id` string matching the registry.
Migrate RC-P90's metadata atomically if using this scheme; preserve its object
names, geometry, materials, muzzle, poses and timing. Reject missing/duplicate
weapon/flash meshes, mismatched owners, invalid muzzle data and unknown IDs.

For each weapon export distinct hand+gun and hand+gun+flash displays. Normal
hand forms must contain neither gun. Never show both guns at once. Preserve
the flash's two-sided rendering and graphics-state restoration. Generate every
offset; do not assume the new model retains old addresses. Stay within native
relocation and per-texture TMEM limits and inspect quantized output.

Make Klobb's flash a smaller copy of the accepted shape, scaled around and
placed at **Klobb's** muzzle. Do not scale the whole hand or reuse RC-P90's
muzzle coordinate. Render both weapons from side and three-quarter views.

### C. Generate both projectile configurations in the existing resource

Prefer retaining a single `bullet.bin` in slot 6 containing two WPAttributes
blocks, with shared tracer geometry if desired. RC-P90's first attributes block
can remain at offset zero. Generate the Klobb attributes offset and relocation
chain explicitly; each weapon descriptor references its own attributes within
that same loaded resource.

Keep the existing incoming `${FILE_6}` main dependency and Tag Team preload.
Do not take over Falcon slots 7/8, which still support inherited behavior and
entry. A second bullet file is unnecessary for this increment. If architecture
does require another file, it needs its own verified normal-match dependency
and preload coverage, not merely registration.

Keep RC-P90's existing hit behavior. For Klobb, reuse that collision/lifetime
path with the proposed lower damage and spread. No extra simultaneous pellets
are needed: it remains one projectile at each of the three shot markers.

### D. Make neutral B select the current gun and add modest spray

Refactor hardcoded gun/flash/muzzle/projectile/speed values into weapon-record
lookups. Share show, hide, flash expiry, cleanup and ground/air transition logic.
Reuse the accepted NSP Actions initially unless Klobb grip fit requires a small,
clearly marked placeholder adjustment; do not overwrite user-authored Actions.

The existing event cursor indexes all five events, not just shots. Pass or derive
an explicit shot ordinal 0/1/2 before looking up spread; do not use the raw event
cursor as an angle index.

For angle `theta`, speed `s`, facing `f` in {-1,+1}:

```text
velocity.x = f * s * cos(theta)
velocity.y =     s * sin(theta)
velocity.z = 0
tracer rotation = atan2(velocity.y, velocity.x)
```

Precompute the three sine/cosine pairs (or unit-vector pairs) during generation.
RC-P90 uses angle zero throughout. Klobb starts with -6°, +6°, -2° each burst.
Facing mirrors X only; it must not turn upward spread into downward spread.
This provides visible inaccuracy without RNG, nondeterministic timing, homing
or a shotgun pellet system.

Audit and test the existing reflector `0x80168A14` with nonzero vertical velocity:
the current regression only exercises horizontal rounds. Source inspection shows
native/Remix reflection changes X while preserving Y; the callback already uses
`atan2(vy,vx)` to rotate the tracer. Preserve that behavior rather than forcing
a full 180-degree reversal. References: `smashremix/src/Reflect.asm:765` and
the cached `artifacts/boris/nsp-native-audit/wpfoxblaster.c:91`. Preserve
magnitude, ownership, remaining lifetime and tracer angle. Do not silently zero
Y or reapply the owner's currently selected weapon stats.
If spread cannot be made safe within this increment, retain straight Klobb shots
and explicitly report the user-authorized fallback; finish switching and visuals.

### E. Implement Boris Down B on ground and in air

Add a focused `BorisDSP.asm` (and shared weapon helpers if useful). Patch only
Boris's `ground_dsp` and `air_dsp` table entries. In the inherited Captain action
map, `0xE6..0xEA` are Falcon Kick states, and `0xEB` starts Falcon Dive/Up B.
Native ground Down B starts at E6, but native airborne Down B starts at E9;
E7 is originally a ground-to-air continuation, not the native air entry.
A small implementation can repurpose `0xE6` / `0xE7` as its ground/air pair after
checking the actual dispatch/action records. Both initial entries must go to
the new pair; no route may fall back into old kick launch/landing/recoil behavior.
Do not overwrite `0xEB` or assume all E-series actions are Down B.

Add nonlooping `DSP_GROUND` / `DSP_AIR` bindings to placeholder Actions such as
`BORIS_SWITCH_GROUND` / `BORIS_SWITCH_AIR`. Give both matching schedules and
duration. Proposed markers: `SWITCH_WEAPON` at 6, `GUN_HIDE` at 14, end 20.
Generalize schedule validation by move; do not require dummy SHOT markers for
the switch Actions. The switch event updates selection and presents the new gun
once. The hide event and forced-exit callback restore the normal hand.

Use empty Boris-owned movesets so there are no inherited kick hitboxes, voices,
launch velocity or flame effects. Retain normal friction/gravity and sensible
air control; no stall, invulnerability or recovery reset is intended.

Use threshold/event-cursor handling like NSP: consume the switch event once,
before dispatch, and retain phase across landing/platform departure. Crossing
the event on a skipped frame still switches once. Repeated frames/hitlag do not
switch twice. Held B must not cycle once per update. A ground/air transition
must not invoke a fresh switch activation.

At interruption, always clean up the temporary display and pending events.
Keep the committed persistent selection. Reuse the native hand-form restoration
contract and audit both detail levels, held items and status changes.

### F. Extend provenance, checks and authoring handoff

Update the complete output manifest for the two DSP animations and any new
generated tables. Include the weapon registry and any new generator modules in
build/export input hashes. Never leave a mixture of newly generated models and
stale animation/weapon metadata after export failure.

Update README with switching, selection reset behavior, placeholder Actions,
markers, registry fields, Klobb tuning and the process for adding a third gun.
Record the incoming archive hash, new source/build hashes and retained evidence
in validation documentation. Distinguish offline checks from manual gameplay.

## 6. Acceptance and validation

Automated checks should cover meaningful failure modes:

- Registry IDs/order/count and cycle wrap; missing model/flash/config rejection.
- Original rig/body and unrelated Actions unchanged; both weapons rigid to
  hand.R; separate default/gun/flash displays; correct local muzzle for each.
- Neither gun appears in idle/normal forms; only the selected gun appears during
  firing or switching; Klobb flash dimensions are smaller at its own tip.
- Per-fighter selection isolation, default initialization, normal-action
  persistence, stock respawn and Tag Team lifecycle behavior.
- Switch commit once at/after marker, interruption before/after commit,
  repeated/skipped frames and ground/air transitions without duplicate cycling.
- No inherited Down B kick hitboxes/velocity/effects; Up B and other fighters
  unchanged. Preserve inherited entry/resource support.
- Both projectile descriptors resolve through the compiled resource dependency
  closure and execute the actual native constructor; preserve hostile-caller
  `s1` regression and safe pool-exhaustion behavior.
- RC-P90 tuning unchanged; Klobb shot-angle order, magnitude, both facings,
  nonzero-Y reflection, collision, lifetime and already-fired bullet independence.
- Hide/flash expiry, forced exit, both detail levels and multiple Borises.

Run using the existing environment; do not install dependencies:

```powershell
Set-Location C:/Users/jack/smashremix-boris
.venv/Scripts/python.exe -m unittest discover -s tests -p 'test_*.py' -v
if ($LASTEXITCODE -ne 0) { throw 'Python checks failed' }
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build-boris.ps1
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
$built = Get-Content artifacts/boris/builds/latest-build.json -Raw | ConvertFrom-Json
foreach ($suite in @('test_humanoid_runtime.py', 'test_boris_walk_runtime.py',
                     'test_boris_model_runtime.py', 'test_boris_nsp_runtime.py')) {
    & .venv/Scripts/python.exe (Join-Path tests $suite) --rom $built.captured_rom --symbols $built.symbols
    if ($LASTEXITCODE -ne 0) { throw "Compiled checks failed: $suite" }
}
```

Run any new DSP/lifecycle compiled suite against the same pair. Use the accepted
baseline ROM/symbols for existing-fighter regression comparisons when available.
Run the actual-source Blender integration and weapon previews described in the
README, expanded for Klobb and switching. The bounded MIPS runner is not an
emulator and does not prove visual rendering or game feel.

Deliver an immutable new ROM link, its matching build/symbol evidence, the
updated `.blend`/authoring instructions, and a concise note stating whether spray
was implemented. Ask the user to start a fresh emulator session and test:
default RC-P90 → Down B Klobb → neutral B smaller-flash spray → Down B RC-P90;
repeat in air, after interruption, landing, respawn and Tag Team, with two Borises.
The implementing agent must not operate the emulator.

## 7. Kickoff prompt for the implementing agent

> Implement `docs/boris-klobb-weapon-switch-plan.md` in
> `C:/Users/jack/smashremix-boris`, starting from the accepted `e5823e7` baseline
> on `codex/boris-foundation` while preserving any later work. Add Down B cycling
> between RC-P90 and the supplied Klobb; neutral B fires the selected gun. Keep
> the accepted right-hand-only RC-P90 and authored pointed flash. Give Klobb a
> smaller flash and preferably the documented deterministic spread. Follow
> AGENTS.md, verify state lifecycle and resource residency, build through the
> scoped script, and run matching-ROM checks. Do not control the emulator.
