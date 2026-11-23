# Gengar deliverable recovery plan

Prepared 2026-09-19. This is a plan based on the current files and historical
runtime evidence. No gameplay assets were changed or new ROM built during planning.

The target is a recognizable, playable Gengar with working normal match behavior,
no reproduced crashes in the release checks, and no major visible defects. Try
the remaining authored animations, keep the ones that work, and finish with a
clearly identified build. A complete custom animation set is optional.

## What the inspection established

- The current working tree contains useful, uncommitted special-animation repairs.
  Preserve the source blend, exporter, attachment assets, action flags, animation
  binaries and tests together before making changes.
- The earlier neutral/down-special crash has a concrete explanation: the exporter
  supplied 32 animation pointers while those actions could instantiate a 33rd
  runtime part. The current repair reserves the extra slot and preserves its
  native attachment track. It also releases cached limb transforms and resets
  otherwise unanimated limbs. This does not explain every reported issue.
- The current `ssb64asm_extra.z64` matches the later repair build exactly:
  SHA-256 `eab94bb839692904521af05b571a1d6cf6a9d20c30bb32665b8b8b175b61983c`.
  Its historical 180-second training telemetry covers some grounded and aerial
  specials; it does not establish complete lifecycle or visual correctness.
- `SPECIAL_ANIMATIONS.md` and `special-animation-progress.json` describe an older
  offline-only checkpoint. Later evidence is in
  `artifacts/gengar-model-v1/special-moves/crash-fix/`. All twelve installed special
  animation hashes match that folder's final code review.
- Fresh verification: `python -B -m unittest discover -s tests -p 'test_gengar_*.py'`
  passed 77 tests. `src/InputDelay.asm` matches the canonical source.
- Two concrete release concerns: taunt still invokes `ARTICULATION_TEST` in
  `main.asm`; the historical neutral-charge screenshot shows Shadow Ball behind
  Gengar's head while he faces right. Reproduce and correct the attachment position.
- The authored laugh, run, jump, double jump and tongue actions remain available.
  Their presence in Blender is not proof they work in game. Existing special
  derivatives restrict some of the authored movement, especially grounded legs.

## 1. Preserve the repaired state and establish the baseline

Checkpoint all current tracked and untracked Gengar work, including the authored
blend and auxiliary tracks. Keep an immutable copy of the current ROM and its
hash under ignored artifacts. Record which source state produced each candidate;
the three differently named root ROMs have different hashes.

Build only Gengar with the skill's `build-character.ps1 -Character Gengar`
wrapper. Read the fighter ID from that fresh build. Restart Project64 on the
explicit ROM path, then check CSS, spawn, idle, movement and a complete match.
Record reproducible failures as crash, gameplay defect, or visible defect.

Use the current repaired state as the first candidate. If it fails, change one
package component at a time. The `gengar-rigid-pre-cleanup` tag is a historical
comparison and last-resort fallback; rebuild and retest it before using it.
Restore complete compatible package sets when comparing models, never a lone
old model binary mixed with new animations and metadata.

Exit: a reproducible baseline and a short ordered defect list, with each failure
tied to a particular ROM and action. Preserve a playable fallback as soon as one
passes; do not overwrite it with the next experiment.

## 2. Resolve the defects that prevent a modest release

Fix crashes, stuck states, missing limbs, severe distortion, incorrect facing or
scale, buried/floating idle poses, and effects or attacks visibly detached from
the character. Check Shadow Ball attachment and release in both directions, on
ground and in air. Check teleport disappearance, movement, reappearance and
landing. Check tongue visibility resets after forward air, landing and damage.

Retain the pointer-table repair, necessary gameplay parts, matched binary
metadata, and bind resets. Keep changes inside the Gengar package where possible.
A small package-specific attachment or action fix is appropriate; changing the
shared engine or rebuilding the rig is outside the initial recovery scope.

Remove the diagnostic taunt from the deliverable. Use the laugh trial below or a
compatible, verified ordinary taunt. For a broken animation, a simple readable
pose or previously verified animation is an acceptable temporary fallback.

Exit: no known crash in ordinary match behavior and no obvious broken pose,
diagnostic action, persistent invisibility, or misplaced principal attack effect.

## 3. Try the other authored animations, one at a time

Preserve originals and export separately named derivatives. Compare the source
motion with the actual game result before accepting it. Keep existing movement
physics and combat timing unless a specific defect requires a scoped correction.
Use the supplied animation library, not generated starter actions with similar
names. Avoid regenerating the entire gameplay animation bank: its generator can
overwrite the installed specials. Establish the installed idle's provenance
before treating any older idle preview as its source or a verified replacement.

| Order | Animation and destination | Why this order / essential checks |
|---|---|---|
| 1 | `GENGAR_LAUGH` -> taunt | Bounded one-shot; replaces the diagnostic. Adapt grounded limb compensation, preserve the recognizable laugh, verify return to idle and damage interruption. |
| 2 | `GENGAR_RUN` -> run loop | Short authored loop with matching endpoints and mostly body/arm movement. Check facing, loop seam, dash-to-run, brake/turn, speed and footstep effects; retain intentional hovering if it reads well. |
| 3 | `GENGAR_DOUBLE_JUMP` -> aerial jumps | Optional after the first two. Check both directions, local body movement versus actual fighter trajectory, fall transition, landing and damage. |
| Later | `GENGAR_JUMP`, `GENGAR_TONGUE`, idle variants | Jump needs phase/grounding work; tongue needs extension, visibility and hitbox alignment. Revisit idle only if the baseline still looks wrong. |
| Deferred | `GENGAR_SHADOW_EMERGE` | No established gameplay assignment. Do not add entry/teleport behavior solely to use this clip. |

For each trial: check the exported track structure and supported transforms,
build, inspect actual playback and transitions, then checkpoint or restore its
fallback. Allow one focused repair pass for an animation that fails. If it still
requires a rig redesign or a new animation system, defer it and try the next.
A common exporter defect that affects multiple actions should be fixed once and
checked against accepted actions. Do not keep an export whose adaptation removes
the recognizable intended motion merely because its numeric checks pass.

Aim to retain one or two additional authored animations. The release must still
finish if individual trials need to be deferred.

## 4. Validate the exact release candidate

Default supported target: ordinary VS play on the existing Project64 setup.
Use short recordings or sequential captures to judge movement; a still image or
responsive emulator is insufficient. Check the actual action reached by each
test rather than counting attempted button presses.

- Three fresh boots through CSS and match spawn; both facing directions and every
  costume left selectable. Verify name, portrait, stock icon and HUD.
- Walk/run/turn/brake, first and aerial jumps, fall/landing, crouch, shield/roll,
  ledge grab/getup, and the release taunt.
- Jabs, tilts, smashes, dash attack, aerials, grab and throws; taking damage,
  being grabbed/thrown, death, respawn, results and a rematch.
- Neutral/down/up specials on ground and in air, repeated at least ten times per
  variant. Include neutral charge/release/cancel, ground-air transitions,
  interrupted moves, teleport recovery and immediate use after respawn.
- Basic item pickup/use/drop and a mirror match to expose shared-resource or
  attachment problems.
- At least three complete VS matches across two stages and different opponents,
  totaling at least twenty minutes of active play without a reproduced crash,
  freeze, persistent bad pose or detached principal effect.

Rerun affected regression tests after fixes. Restore any temporary harness,
rebuild, and verify the clean final ROM. Broader modes such as Tag Team and original
hardware remain unqualified unless tested; do not silently describe this as an
all-mode or hardware-qualified release.

## 5. Package and stop

Produce one named local release ROM, a distributable patch with the exact base
ROM requirements, and the reproducible Gengar source package. Verify the patch
recreates the tested ROM byte-for-byte. Record the final commit/checkpoint, ROM
hash, included authored animations, test results and any minor known limitations.
Update the stale status docs to distinguish original exports, later repairs and
newly verified release behavior. Keep ROMs, captures and experimental backups out
of source commits. Do not publish externally as part of this plan.

Stop when these release checks pass. Stiff secondary motion, modest clipping,
inherited moves and unfinished optional animations can be listed as limitations.
Crashes, stuck actions, major distortion and visibly misplaced attacks cannot.
