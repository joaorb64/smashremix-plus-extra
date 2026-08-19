# Gengar structural Mewtwo-clone contract

Date: 2026-08-18  
Phase: 1 only — repository inventory and unchanged-clone design  
Status: ready for Phase 2 implementation, subject to the resource-extraction question under **Unresolved questions**

## Scope and evidence

The production baseline is a new fighter in Gengar's slot that is visually and mechanically unchanged Mewtwo. The Captain-derived package and rig are rollback/asset-recovery material only. This document was derived from the actual repository implementation, principally:

- `smashremix/src/Character.asm` and `smashremix/src/File.asm`;
- `smashremix/src/Mewtwo/Mewtwo.asm`, `MewtwoSpecial.asm`, `AI/Attacks.asm`, all 62 files under `Mewtwo/Moveset`, and Mewtwo's sound directory;
- global character-indexed tables and patches under `smashremix/src`;
- `smashremix/src/NMewtwo/NMewtwo.asm` as the closest working same-behavior/different-ID precedent;
- Bowser/Giga Bowser definitions and overrides as a broader variant precedent;
- `smashremix_extra/constants.py` and `smashremix_extra/character/processor.py` for the actual +EXTRA limitations.

No runtime binary, configuration, assembly, moveset, Mewtwo source, shared runtime, appender, or Blender asset was changed. No ROM was built and Project64 was not launched. `src/InputDelay.asm` and `smashremix/src/InputDelay.asm` had identical SHA-256 values at the start of the audit.

## Executive decision

Use a **Gengar-specific copy of Mewtwo's override layer**, with Yoshi as the declared primary/base fighter and with direct references to Mewtwo's immutable file resources. Put the clone declarations and Gengar-ID table entries in Gengar-owned assembly wherever the existing macros permit arbitrary character IDs. Make only the smallest unavoidable shared-source edits: add a Gengar alternative to the handful of hard-coded executable ID comparisons and add generated/preload registrations that cannot be emitted from a package today.

Do **not** add a general “secondary/custom parent” concept to the appender in Phase 2. Such support would need to represent action-parameter overlays, added actions, global ID branches, AI, Kirby copy, presentation tables, resource ownership/preloads, and special per-player state; a single `secondary_parent: MTWO` option would conceal rather than enforce that contract. The Gengar-owned copy is explicit, auditable, easy to delete, leaves Mewtwo unchanged, and has the smallest shared-runtime surface and easiest rollback.

`NMewtwo.asm` proves the important architectural point: a second ID can reuse Mewtwo's animations, movesets, callbacks, and Teleport states, but it still enumerates the complete action layer and ID-indexed tables. It is a closer precedent than Giga Bowser. Giga Bowser likewise has its own definition and overrides rather than inheriting an opaque secondary-parent object.

## Base character and resource contract

Mewtwo is defined in `smashremix/src/Character.asm` as:

```text
define_character(MTWO, YOSHI, File.MTWO_MAIN, 0x0F6, 0,
  File.MTWO_CHARACTER, File.MTWO_SHIELD_POSE, 0,
  File.MTWO_USMASH_GRAPHIC, File.MTWO_SBALL_PROJECTILE_HITBOX, 0,
  0x548, 6, FALSE, TRUE, BTT_MTWO, BTP_MTWO, BTT_DS, BTP_SAMUS,
  sound_type.U, variant_type.NA)
```

The unchanged Gengar clone therefore requires all of these semantic fields, not merely `base_character: YOSHI`:

- Yoshi primary moveset file `0x0F6`; secondary moveset is `0`.
- Mewtwo main file and its attribute block at `main + 0x548`.
- Mewtwo character/model file and its relocation/resource list.
- Mewtwo shield-pose file.
- file 6 = `0`.
- file 7 = Mewtwo's unfinished/available up-smash graphics resource (`MTWO_USMASH_GRAPHIC`).
- file 8 = Shadow Ball projectile hitbox/graphics dependency (`MTWO_SBALL_PROJECTILE_HITBOX`); its resource file depends on the separate Shadow Ball graphics file.
- file 9 = `0`.
- six jumps and the character-definition booleans/flags above.
- Mewtwo BTT/BTP and Remix bonus-stage choices for a mechanically unchanged baseline (presentation can be deliberately changed later).
- Mewtwo sound type and the non-variant character classification.

### File/resource families

The `File.MTWO_*` constants cover the following loaded families:

| Family | Contract | Phase-2 decision |
|---|---|---|
| Main/attributes | Model-facing fighter header, attributes at `0x548`, action animation references, sprite/resource pointers | Directly reuse an extracted, byte-identical Mewtwo main file as Gengar's package `main.bin`; do not reuse the current Captain-derived main. |
| Character/model | Mewtwo skeleton, parts, costumes, hurtboxes/attachments and character resource list | Directly reuse byte-identical Mewtwo character data for the unchanged baseline. |
| Shield | `File.MTWO_SHIELD_POSE` rather than Yoshi's default shield pose | Directly reusable by file ID, or package as an exact copy if the appender requires an owned file. |
| Standard animations | The complete `MTWO_*` animation series from idle through capture/throws, combat, specials and menu poses | Directly reference existing `File.MTWO_*` constants from Gengar's action table. Do not duplicate hundreds of animation files. |
| Projectile | `MTWO_SBALL_PROJECTILE_HITBOX` (definition file 8) plus `MTWO_SBALL_PROJECTILE_GRAPHIC` dependency | Directly reusable, but Gengar needs a tag-team preload/file-8 registration and the dependency must be present even when Mewtwo is absent. |
| Graphics | Mewtwo jab GFX instructions/textures and `GFXRoutine.KIRBY_MTWO_CHARGE`; up-smash resource is present though the executable up-smash patch is commented out | Gengar-ID branch for jab/end-of-routine cleanup; direct reuse for graphics data. Up-smash custom GFX remains inactive exactly as for Mewtwo. |
| Auxiliary/menu | entry, victory 1–3, clap, continue fall/up, 1P pose, CPU pose, team pose, duo pose, ending images, CSS/model/portrait/name data | Gameplay/menu animations directly reusable. Gengar presentation rows are optional/deferred after the unchanged-clone behavior gate unless needed to select the slot. |
| Sound | announcer, attack/damage/death/star-KO/sleep/stun/taunt/victory, Teleport/Disable/Shadow Ball/double-jump/charge sounds and charge microcode | Existing global Mewtwo SFX IDs and routines are directly reusable for the unchanged clone; validate ID-gated entry/crowd/charge behavior. No Gengar sound replacement in Phase 2. |

The resource list is a matched ABI. Main, character, shield, file-7, file-8, file-8's graphics dependency, offsets, and relocation lists must be kept together. A compile can succeed while an absent cross-file resource fails only on shield, projectile creation, a menu pose, or tag-team swap.

## Action and moveset contract

### Standard actions

`Mewtwo.asm` contains **209** `Character.edit_action_parameters(MTWO, ...)` rows. Phase 2 must reproduce all 209 for Gengar, including the exact animation, moveset pointer, and flag word. They cover:

- death, screen KO, entry, revive and idle;
- walk/dash/run/turn, jumps, crouch, landing, platform drop and teeter;
- every damage class, tumble, wall bounce, special fall, tornado and ceiling bonk;
- pipes, downed states, getups, techs and unknown standard action `0x053`;
- all ledge catch/wait/climb/attack/escape variants;
- light/heavy pickup, all grounded/aerial/smash item throws, beam sword, bat, fan, Star Rod, Ray Gun, Fire Flower and hammer states;
- shield on/off, rolls, shield break/fall, stun and sleep;
- grab/pull, forward/back throw, capture/inhale/egg/Falcon Dive states, DK/Mario Bros/general thrown states;
- taunt, jab, dash attack, tilts, smashes, aerials and aerial landings;
- entry actions `0xDC`/`0xDD`, Shadow Ball `0xDE`–`0xE4` (with `0xE3` intentionally unused), Disable `0xE5`/`0xE6`, and rapid jab `0xE7`–`0xE9`.

The standard layer also has **13** `edit_action` callback rows: the six Shadow Ball actions, two Disable actions (duplicated declarations in source but the same two IDs), and three rapid-jab actions. Preserve the exact callback, interrupt, physics, and collision pointers.

### Added Mewtwo states

Teleport is not contained in Yoshi's standard action table. Mewtwo adds **four action-parameter records** and **six action states**:

| State | Parameter record | Main/physics/collision behavior |
|---|---|---|
| `USP_Ground_Begin` | `MTWO_USPG_BEGIN` + `USP_BEGIN` | Mewtwo begin main, standard grounded physics, ground-begin collision |
| `USP_Ground_Move` | none | invisible directed movement, custom physics and ground-move collision |
| `USP_Ground_End` | `MTWO_USPG_END` + `USP_END` | ground end main and end collision |
| `USP_Air_Begin` | `MTWO_USPA_BEGIN` + `USP_BEGIN` | aerial begin and air-begin collision |
| `USP_Air_Move` | none | invisible directed movement, custom physics and air-move collision |
| `USP_Air_End` | `MTWO_USPA_END` + `USP_END` | aerial end/special-fall path and end collision |

The character definition's added-action count must therefore be six. The numeric IDs are allocated by `Character.add_new_action`; Phase 2 must use the generated Gengar action constants consistently rather than assuming a historical numeric value.

### Movesets

The source has **80 insert directives** composing **62 physical `.bin` files**. Some inserts create labels and append `GO_TO`, `THROW_DATA`, or `CONCURRENT_STREAM` commands, so copying only the physical files is insufficient. Phase 2 should copy the Mewtwo insertion block verbatim into a Gengar-owned scope while retaining Mewtwo file references.

Physical files are grouped as follows:

- locomotion/utility: `RUN_LOOP`, `RUN_TURN`, `JUMP_1`, `JUMP_2`, `DOWN_BOUNCE`, down attacks, edge grab/wait/attacks, sparkle, shield break, stun, asleep, tech and tech roll;
- grab/throw: grab release data, grab, grab pull, concurrent throw stream, forward/back throw data and scripts;
- item: `ITEM_SHOOT`;
- normals: taunt, jab 1, rapid-jab start/loop, dash attack, three forward tilts, up/down tilt, three forward smashes, up/down smash, five aerials and neutral/forward landing scripts;
- specials: ground/air Shadow Ball begin/charge/shoot, shared charge loop, Teleport begin/end, Disable;
- presentation: entry and three victories.

Direct reuse of the assembled Mewtwo moveset labels is technically possible and is demonstrated by `NMewtwo.asm`. Prefer that for the unchanged clone when symbol visibility/order permits; otherwise duplicate only the assembly label/insertion block into Gengar-owned source. Do not fork the binary contents in Phase 2 unless the extra-character build cannot address Mewtwo's labels.

## Special-move lifecycle

### Shadow Ball

Entry is through the character-indexed `ground_nsp` and `air_nsp` tables to `MewtwoNSP.ground_begin_initial_` / `air_begin_initial_`. The begin actions select charge versus shoot from stored charge state. Ground/air transitions preserve animation frame, charge state, hitbox/projectile state and kinetic conversion.

State is stored in fighter extension fields used by the Samus charge-shot implementation: Mewtwo normally uses `0x0ADC` for charge, Kirby/J Kirby copy uses `0x0AE0`, with transition/projectile bookkeeping at `0x0B18`, `0x0B1C`, and `0x0B20`. Begin initializes state; charge attaches a projectile; charge main updates its position and destroys it on animation/action termination; interrupts shoot or cancel; ground/air collision transitions retain it; shoot activates/releases it and common Samus cleanup completes the lifecycle.

The projectile uses `MewtwoNSP.projectile_struct`, Mewtwo's eight-entry `charge_level_array`, custom main, clipping, hurtbox, shield/clang/reflect/absorb callbacks, the file-8 hitbox resource and Shadow Ball graphics dependency. The code wraps Samus charge-shot routines but changes position, scale, damage, velocity and FGM behavior.

Four executable patches are ID-sensitive and must recognize Gengar:

1. charge FGM selection (`charge_fgm_fix_`);
2. fighter shoot recoil/velocity (`shoot_velocity_patch_`);
3. Kirby copied-power shoot recoil (`kirby_shoot_velocity_patch_`, keyed by copied character ID — this should remain MTWO for copying Mewtwo and gain GENGAR if copying Gengar is to be identical);
4. attached-ball position (`ball_position_fix_`).

Cleanup also depends on the character-indexed `gfx_routine_end` hook and initial/entry scripts in `Mewtwo.asm`, plus Samus-shared branches that reserve/use the charge-shot state area. Missing any one can leave an attached object, wrong charge memory, wrong recoil, or a stale graphic after interruption.

### Teleport

Entry is through `ground_usp`/`air_usp`. Begin chooses ground/air action, normalizes momentum, and later selects an angle from stick input. The move state stores the angle at `0x0B20`; begin/move/end transitions manage kinetic state, invisibility, velocity, collision, landing and special fall. `move_physics_`, ground/air collision and transitions are mandatory even though the move actions have no animation parameter records. End cleanup restores visibility according to temp variable 3 and uses the Mewtwo landing FSM.

Teleport also depends on global character-ID accommodations in `samusshared.asm` and `captainshared.asm` (special-state allocation/reset/transition exclusions) and on the Mewtwo Teleport sound. These are easy compile-success/runtime-failure sites.

### Disable

Entry is through `ground_dsp`/`air_dsp`; each calls `PokemonAnnouncer.disable_announcement_`, changes to `0xE5`/`0xE6`, and aerial entry clears vertical velocity. Ground/air collision transitions preserve frame/hitbox and convert kinetic state. The hitbox/effect itself is in `DSP.bin` and the Disable SFX/global effect resources. Gengar needs DSP table entries and identical action callbacks; no new added action is involved.

## Rapid jab

Mewtwo maps rapid-jab start/loop/end to `0xE7`, `0xE8`, `0xE9` through the three rapid-jab action tables. The start/loop/end movesets and callback rows are all required. A global patch at `0x8014EAD8` diverts Jab 1 to rapid jab for MTWO and NMTWO; it must include GENGAR. Without that ID branch the actions may exist but normal input will never enter them.

## ID-specific integration inventory

For counting, an “integration” is one independently actionable table row or executable decision site, not every textual occurrence and not each of the 209 action rows. The audit found **57 required ID-specific integrations**, grouped as follows:

| Category | Count | Required sites |
|---|---:|---|
| Core definition/action dispatch | 12 | character definition; six ground/air special entry tables; three rapid-jab action tables; global rapid-jab initiation branch; added-action count/ID namespace |
| Fighter lifecycle/effects/sound | 12 | menu zoom; entry script; grounded script; crowd chant; fighter GFX-end cleanup; initial script; 1P end BGM; action-string table; magnifying-glass zoom; Ness-style multi-jump byte; two `CharEnvColor` Mewtwo display-list/cleanup decisions |
| Shadow Ball/Teleport shared executable branches | 10 | four `MewtwoSpecial.asm` patches; four `samusshared.asm` decisions; two `captainshared.asm` decisions |
| AI | 10 | four Mewtwo AI tables (`ai_behaviour`, prevent, long range, post-process) and six meaningful Mewtwo decisions in global `AI.asm` (recovery/charge/action recognition and special selection) |
| Kirby copy | 4 | Kirby ground NSP table; Kirby air NSP table; inhale/copy struct; Mewtwo-hat/copy metadata row (the copied-character velocity patch is counted in specials above) |
| Mode/UI/preload | 7 | data-screen row; data-screen order; results-screen row; CSS row/model requirement; single-player registration/ending behavior; Shadow Ball tag-team preload; Yoshi primary-moveset tag-team preload |
| Combat-system tables | 2 | charged-smash table and DK-mode table |
| **Total** | **57** | |

Additionally, **11 optional/deferred presentation or mode registrations** were found: default/team costume and shield-color rows; bonus roster/gallery/training/name ordering; 12-character defeat pose; team pose; duo pose; ending image; single-player opponent/series placement; and stage/hazard tuning rows. They do not change the unchanged VS mechanics, but Phase 2 should either register an intentional Mewtwo-equivalent value or explicitly leave the Gengar presentation value in place. Inactive/commented Mewtwo up-smash GFX code and commented AI checks are not counted.

Important details by file:

- `Mewtwo.asm`: special entry, rapid jab, menu/lifecycle, costumes, Kirby inhale, GFX cleanup, action text/zoom/jump, and rapid-jab executable branch.
- `MewtwoSpecial.asm`: four executable MTWO checks described above.
- `Mewtwo/AI/Attacks.asm` and global `AI.asm`: attack lists, DSP avoidance, long-range Shadow Ball, charge action recognition, recovery/action checks.
- `samusshared.asm`: state offset/allocation and transition paths that explicitly admit MTWO.
- `captainshared.asm`: exclusions for MTWO from Captain-derived shared special behavior.
- `CharEnvColor.asm`: Mewtwo custom display-list selection/clear behavior.
- `Kirby/Kirby.asm`: copied Shadow Ball ground/air entry and Mewtwo copy metadata.
- `CharacterDataScreen.asm`, `resultsscreen.asm`, `CharacterSelect.asm`, `SinglePlayer.asm`, `SinglePlayerModes.asm`, `TwelveCharBattle.asm`, `TagTeam.asm`, `ChargeSmashAttacks.asm`, and `DKMode.asm`: indexed support rows.

`smashremix_overwrite` mirrors several canonical source files. Phase 2 must determine which tree the +EXTRA build actually consumes for each generated patch and change only that authoritative path; do not mechanically edit both trees.

## Dependency matrix

| Component | Classification | Rationale/Phase-2 treatment |
|---|---|---|
| Yoshi primary moveset `0x0F6` | Directly reusable | Declare YOSHI primary, exactly as MTWO/NMTWO. |
| Mewtwo main/character bytes and attributes | Directly reusable | Exact unchanged-clone resource payload; package under Gengar-owned file IDs if direct aliasing is not load-safe. |
| Shield pose, animation files, menu poses | Directly reusable | Reference immutable Mewtwo file constants or exact copies. |
| File 7 up-smash graphic, file 8 Shadow Ball hitbox, projectile graphic dependency | Directly reusable | Must be in the Gengar definition/reqlist and tag-team preload set. |
| 209 standard action parameter rows | Must be duplicated for Gengar | Tables are indexed by fighter ID; Yoshi defaults are wrong. |
| 13 edited callback rows | Must be duplicated for Gengar | Required dispatch for specials and rapid jab. |
| Four Teleport params and six added actions | Must be duplicated for Gengar | Separate action table and generated IDs. |
| 80 assembled inserts / 62 moveset binaries | Directly reusable | Prefer Mewtwo labels; duplicate Gengar-owned insertion declarations only if symbol/build constraints demand it. |
| Special entry tables, rapid-jab tables, lifecycle tables, AI tables | Requires a Gengar-ID branch | Add GENGAR-indexed entries pointing to Mewtwo routines/data. |
| Four MewtwoSpecial executable checks | Requires a Gengar-ID branch | Otherwise wrong charge audio/recoil/position and copied-power behavior. |
| `samusshared`/`captainshared`, global AI, rapid-jab and environment-color comparisons | Requires a Gengar-ID branch | Minimal unavoidable shared-source surface. |
| Kirby copied Shadow Ball actions/data/hat metadata | Requires a Gengar-ID branch | Copying Gengar must select Mewtwo's neutral special and charge behavior. |
| Tag-team Yoshi and projectile preloads | Requires a Gengar-ID branch | Prevent swap-only missing-resource faults. |
| Appender validation of `base_character: MTWO` | Requires appender support | Not needed by recommended design; retain `base_character: YOSHI`. |
| Appender secondary moveset/secondary-parent inheritance | Requires appender support | Current generator hard-codes secondary moveset `0` and has no overlay abstraction. Defer/reject for Phase 2. |
| Appender shield/data/results/12CB/preload defaults | Requires appender support | Existing defaults derive from YOSHI, not MTWO. Use explicit config/Gengar assembly where supported; a future narrow config field may reduce manual rows but is not necessary for clone mechanics. |
| CSS/name/portrait, results branding, costumes, ending/gallery/training | Optional/deferred | Preserve sufficient Gengar slot identity to select/test; do not migrate presentation in unchanged-clone Phase 2. |
| Inactive Mewtwo up-smash GFX patch | Optional/deferred | Remain inactive for behavioral identity with current Mewtwo. |
| BTT/BTP, 1P roster and ending imagery | Optional/deferred | Use Mewtwo-equivalent values only if Phase-2 scope includes those modes; VS clone gate does not require content duplication. |

## Actual +EXTRA limitations

The processor rejects any `base_character` absent from `PRIMARY_MOVESETS`; that dictionary contains the 14 primary fighters and YOSHI but not MTWO. It also:

- derives the primary moveset solely from that dictionary;
- emits secondary moveset `0` unconditionally;
- derives default shield pose, results animation parent, data-screen special/jab parent, 12CB defeat animation and tag-team moveset preload from `base_character`;
- counts package `Character.add_new_action` calls but has no way to import another custom character's action table/parameters;
- can add owned files, append files, shield files, movesets, sounds, attributes and explicit tag-team preloads, but cannot generate the global ID comparisons enumerated above;
- can point data-screen special/jab metadata at a named character, yet this is UI metadata rather than runtime inheritance.

Therefore “allow MTWO in `PRIMARY_MOVESETS`” would be incorrect: MTWO is not a primary moveset file and its behavior is an overlay distributed across assembly and tables. A reusable secondary-parent implementation would need a declared schema and validation for every matrix row, plus resource ownership when the parent is absent. That is broader and riskier than the one-character copy.

## Exact Phase-2 modification areas

The preferred implementation should modify only these areas (exact line numbers may move):

### Gengar-owned files

- `extra_characters/Gengar/config.yaml`: switch primary/base to `YOSHI`; point the package to an exact Mewtwo main/character resource pair; set explicit Mewtwo shield pose/files 6–9, six jumps, and exact unchanged attributes/resource/preload settings. Remove Captain-only and custom Gengar gameplay options from the Phase-2 candidate without destroying the committed rollback baseline (use a recoverable branch/candidate copy).
- `extra_characters/Gengar/main.asm`: replace the Captain-derived/custom Shadow Ball layer with the full Gengar-indexed copy of Mewtwo's 209 parameter rows, 13 callbacks, four added params, six added actions, ten menu rows and Gengar-indexed tables. Reference `Mewtwo.*`, `MewtwoNSP.*`, `MewtwoUSP.*`, and `MewtwoDSP.*` routines/data wherever linkage permits.
- `extra_characters/Gengar/main.bin`, `character.bin`, their reqlists, and possibly package copies of shield/projectile resources: create a byte-identical Mewtwo baseline under Gengar ownership. These are Phase-2 changes; they are explicitly forbidden in Phase 1.
- `extra_characters/Gengar/moveset/` only if direct Mewtwo symbol reuse cannot be assembled by the focused build. If needed, copy all 62 files and the exact wrapper semantics, not the existing selective Gengar set.

### Minimal shared-source ID extensions

- `smashremix/src/Mewtwo/Mewtwo.asm`: preferably no modification; put Gengar table rows in Gengar-owned assembly. If macro/scope ordering prevents that, add only the Gengar table entries and rapid-jab branch adjacent to their Mewtwo counterparts.
- `smashremix/src/Mewtwo/MewtwoSpecial.asm`: extend the four executable character/copied-character comparisons to accept GENGAR.
- `smashremix/src/AI.asm`: extend the six meaningful Mewtwo decision sites to GENGAR; Gengar-owned assembly supplies the four character-indexed AI table rows.
- `smashremix/src/samusshared.asm`: extend the four MTWO decision sites.
- `smashremix/src/captainshared.asm`: extend the two MTWO exclusions only if the paths are reached by a Yoshi-primary clone; confirm by disassembly/call use before editing.
- `smashremix/src/CharEnvColor.asm`: extend the two Mewtwo model/display-list cases, required while the candidate uses Mewtwo's model.
- `smashremix/src/Kirby/Kirby.asm`: add GENGAR ground/air copied-NSP rows and inhale/copy metadata. Preserve the existing Mewtwo hat choice for unchanged clone behavior.
- `smashremix/src/ChargeSmashAttacks.asm` and `smashremix/src/DKMode.asm`: add GENGAR rows matching Mewtwo.
- `smashremix/src/TagTeam.asm`: add GENGAR preloads for Yoshi `0x0F6` and Shadow Ball file 8 (prefer processor-generated `tag_team_preloads` if it resolves the actual Gengar file ID).
- generated +EXTRA integration output for `CharacterDataScreen`, results, CSS and other UI tables: configure or add Gengar rows that point to Mewtwo mechanical metadata while retaining Gengar slot identity. Do not edit canonical Mewtwo rows.

Before changing mirrored `smashremix_overwrite/*`, trace the focused build includes. Modify a mirror only when it, rather than `smashremix/src`, is the effective input.

## Phase-2 implementation checklist

### Preparation

- [ ] Work on a recoverable branch/candidate; preserve the committed Captain-derived package.
- [ ] Reconfirm a clean/understood worktree and identical `InputDelay.asm` files.
- [ ] Identify the authoritative generated/shared source tree used by the focused +EXTRA build.
- [ ] Extract/copy the exact Mewtwo main, character, shield and projectile resources with correct offsets and complete reqlists.
- [ ] Record source file IDs/hashes and verify every relocation and cross-file dependency.

### Definition and actions

- [ ] Define GENGAR on YOSHI primary `0x0F6`, secondary `0`, Mewtwo resources, attributes `0x548`, six jumps and six added actions.
- [ ] Reproduce all 209 standard action parameter rows and diff the generated Gengar rows field-for-field against MTWO.
- [ ] Reproduce all 13 existing action callback rows.
- [ ] Add four Teleport parameter rows and all six Teleport action states; verify generated action constants.
- [ ] Reproduce all ten menu action rows.
- [ ] Reuse or exactly assemble all 80 insert labels/62 physical movesets and wrapper commands.

### Runtime integration

- [ ] Add six special entry rows, three rapid-jab rows and the rapid-jab initiation branch.
- [ ] Add entry/initial/grounded/GFX-cleanup, zoom, action-string, crowd/BGM and jump rows.
- [ ] Extend the four Shadow Ball executable checks and audit charge fields `0x0ADC`, `0x0AE0`, `0x0B18`, `0x0B1C`, `0x0B20`.
- [ ] Extend verified `samusshared`, `captainshared`, environment-color and global AI branches.
- [ ] Add four Mewtwo AI table rows for Gengar.
- [ ] Add Kirby-copy action, struct, metadata and copied-character behavior.
- [ ] Add charge-smash, DK-mode and tag-team rows/preloads.
- [ ] Explicitly decide each of the 11 optional/deferred presentation/mode rows; do not accept an accidental Yoshi default.

### Static/build gate

- [ ] Focused build succeeds and reports the current fighter ID; record it instead of reusing `0x4D`.
- [ ] Record ROM timestamp/hash and all packaged resource hashes.
- [ ] Verify definition fields, added-action count, action table length and all file IDs in generated assembly/map output.
- [ ] Verify compiled reqlists contain character, shield, projectile graphic and every referenced animation/resource.
- [ ] Confirm no Mewtwo byte/source behavior was altered and no unrelated shared changes exist.
- [ ] Confirm `InputDelay.asm` still matches canonical Remix.

## Phase-2 live test matrix

| Area | Tests | Failure signals |
|---|---|---|
| Load/presentation | CSS hover repeatedly, select Gengar slot, VS spawn with Mewtwo visuals, pause/unpause | resource-list hang, model heap/TLB fault, wrong skeleton, wrong file ID |
| Movement | idle, all walks, dash/run/brake/turn, crouch, jumps 1–6, fall/fast-fall, platform drop, light/heavy/special land | Yoshi animation, bad added-action count, joint/attribute mismatch |
| Ground attacks | jab into rapid jab start/loop/end, dash attack, all tilt/smash angles | jab never loops, wrong flags/moveset pointers, GFX leak |
| Air attacks | all five aerials and neutral/forward/other landing states | bad landing file or moveset, stale hitbox |
| Defense/damage | shield on/off, rolls, shield break/stun/sleep, every practical damage direction, tumble, wall/ceiling/downed tech/getup | missing animation resource, display-list cleanup fault |
| Ledge/stage | catch/wait, quick/slow climb, attack and escape; pipes if available | wrong standard row or model attachment |
| Items | pickup/drop; all directional throws; beam sword/bat/fan/Star Rod; Ray Gun/Fire Flower ground/air; hammer | Yoshi item animation, hand/attachment crash, missing `ITEM_SHOOT` |
| Grab/throw | grab/pull/release, forward throw, back throw; be grabbed/thrown by DK, Mario Bros, Falcon Dive, Kirby/Yoshi | throw-data/concurrent-stream mismatch, victim-animation crash |
| Shadow Ball | ground/air begin; charge 0–7; hold; ground↔air transition; shoot; cancel/interruption; hit/shield/clank/reflect/absorb/stage clip; repeat; death while attached | wrong charge memory, absent file 8/graphic, stale projectile, wrong recoil/audio, TLB fault |
| Teleport | ground/air entry; cardinal/diagonal/no-input; ground↔air collision; ledge/landing/special fall; repeat; interruption | bad added action ID, invisibility not restored, collision or state-field corruption |
| Disable | ground/air, face-away target, valid hit, miss, landing/edge transition, repeated use | wrong action callback, effect/SFX/resource issue |
| Lifecycle | entry R/L, damage, Star KO/screen KO/death, revive/respawn, repeated stocks | missing entry/initial cleanup, wrong death/revive file |
| AI | Gengar CPU uses normals, Shadow Ball at range, Disable only on valid target, recovery with Teleport; avoids charge/action lock | global AI still MTWO-only, invalid action number |
| Kirby copy | Kirby inhales Gengar; ground/air begin, charge/shoot/cancel/repeat; correct hat and cleanup | copy tables missing, copied ID patch missing, `0x0AE0` corruption |
| Modes/UI | results screen, data screen actions, menu victory/clap/continue/1P pose, magnifier; tag-team swap with Mewtwo absent | wrong parent row, unloaded projectile/animation, menu crash |

Run risky cases one gate at a time and capture the exact action, fault PC, file hashes and fighter ID on the first failure. A successful build is not gameplay proof.

## Compile-success/runtime-crash risks

1. **Resource alias not loaded.** Referencing an existing `File.MTWO_*` constant does not guarantee the file is resident when only Gengar is selected; file 8 and its graphics dependency are the clearest examples.
2. **Mismatched resource pair/reqlist.** Main, character, offsets and relocation chains may compile independently but dereference incompatible skeleton, sprite, shield or attachment data.
3. **Added-action count or numeric drift.** Six Teleport states must be allocated for Gengar and every entry/callback/AI reference must use those generated IDs.
4. **One omitted standard row.** An unchanged clone can pass normals and then crash only on an obscure item throw, victim capture, ledge, death or respawn state.
5. **Hard-coded MTWO checks.** Shadow Ball may spawn but use Samus FGM/recoil/position, leak its attached object, or corrupt charge state; rapid jab may be unreachable; AI may issue the wrong action.
6. **Shared per-player memory assumptions.** Samus/Mewtwo charge fields and Teleport angle reuse extension offsets. Missing allocation/reset/exclusion branches can corrupt collision or another subsystem later.
7. **Kirby uses copied-character ID.** Fighter-ID and copied-ID checks are distinct. Adding GENGAR to normal Shadow Ball paths does not make Kirby-copy safe.
8. **Cleanup-only hooks omitted.** Entry, initial, grounded and GFX-routine-end rows can make the first use work and a cancel, hit, death, respawn or second use fail.
9. **Tag-team residency differs from VS.** A normal match can pass while a swap crashes because Yoshi primary or projectile resources were not preloaded for Gengar.
10. **Appender-derived Yoshi defaults.** Shield, results, data screen, 12CB and preload output silently follows `base_character: YOSHI` unless explicitly overridden.
11. **Mirrored source ambiguity.** Editing `smashremix/src` when the focused build consumes `smashremix_overwrite`, or vice versa, produces a plausible patch that is absent at runtime.
12. **Model-specific global graphics path.** While using Mewtwo bytes, the environment-color/display-list cases must recognize Gengar; otherwise damage/cloak/effect transitions can dereference or leave the wrong display list.
13. **Sound/effect resources are event-dependent.** Charge levels, Disable, Teleport, crowd chant, entry and victory can fail independently of ordinary combat.
14. **Direct Mewtwo label reuse may be build-order dependent.** If the +EXTRA package is assembled in a scope/order where the labels are unavailable, duplicate declarations are required; silently substituting package-local selective movesets would break identity.

## Unresolved questions

1. What is the canonical, reproducible extraction source and exact table/resource offsets for byte-identical Mewtwo `main.bin`, `character.bin`, shield, file-7 and file-8 resources in the focused +EXTRA pipeline? Phase 2 must answer this before writing package binaries.
2. Does the focused build make `Mewtwo.*` moveset and callback labels visible to extra-character `main.asm` at the required assembly point? If not, the source declarations must be duplicated without changing their bytes.
3. Which of `smashremix/src` and `smashremix_overwrite` is authoritative for each shared patch in this repository's +EXTRA build? This must be traced, not guessed.
4. Can direct references to Mewtwo animation/shield/projectile file IDs be guaranteed resident for a Gengar-only match and tag-team swap, or must every resource be packaged/aliased under Gengar-owned IDs?
5. Should Phase 2 exercise 1P/bonus/12CB/team/duo modes or preserve their current Gengar-facing presentation until later? This does not block the core VS clone, but each row must be explicitly classified during implementation.

## Phase-2 readiness

The architecture and dependency decisions are complete enough to implement Phase 2. The implementation is **ready with one mandatory first task**: establish and validate the exact Mewtwo resource extraction/ownership plan before modifying Gengar binaries. No design choice about a general appender feature is required. The recommended Gengar-owned overlay can be implemented and rolled back independently, with small, enumerated Gengar-ID additions to shared source.

## Phase-2 implementation outcome

Implemented on 2026-08-18 using the recommended Gengar-owned overlay. The
matched resource extraction, final build hash, evidence, passed gates and
remaining runtime gaps are recorded at the top of `STATUS.md`. The phase stops
with the unchanged Mewtwo model and mechanics; no Phase 3 retargeting or
Gengar presentation migration was performed.
