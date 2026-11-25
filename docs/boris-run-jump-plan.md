# Boris run and jump animation plan

Prepared 2026-09-20. Planning only; no fighter source, gameplay values or generated package files were changed. Work belongs on `codex/boris-foundation` and must preserve the current uncommitted weapon/knife work.

Implementation update, 2026-09-20: this plan has now been implemented and verified offline. See `docs/boris-validation.md`, section "Supplied run/jump and movement tuning", for the final build. The native timing audit required separate backward jump clips. Visual inspection shortened the held fall to source frames 40–56 so landing anticipation cannot play while airborne. The full supplied jump Action remains intact. Manual gameplay acceptance remains pending.

Add the supplied `BORIS_RUN` and `BORIS_JUMP` to the current Boris character, with an initial **20% reduction in run and dash speed**. Keep existing jump responsiveness and physics. The authoritative source remains `extra_characters/Boris/boris.blend`.

## Findings from the attachment and current source

The inspected archive is `E:/boris-smash-handoff.zip`, SHA-256 `8BD02BEAF172DD54E11069C4E3FBFD774AD77D939641910000E6FECB7DFEABE3`. Its `.blend` contains both requested Actions at 60 FPS:

| Action | Source frames | Relevant properties |
| --- | --- | --- |
| `BORIS_RUN` | 0–46 | Loop; frame 46 repeats frame 0; armed upper-body pose. |
| `BORIS_JUMP` | 0–84 | One-shot; `TAKEOFF` 14, `APEX` 40, `LAND` 75; in-place movement. |

The incoming and current rigs have the same 26 bone names, parent relationships and exactly matching rest matrices. Retargeting is unnecessary.

A read-only Blender audit found one required correction: the run keys a constant rotation on `item_light`, an immutable compatibility joint. Direct export rejects it. Removing that joint's three rotation curves from an **in-memory copy** allows the complete run to export successfully: 46 ticks, 47 samples, 5,560 bytes, closed loop. The unmodified full jump passes export: 84 ticks, 85 samples, 9,768 bytes. These checks establish source compatibility, not game integration or gameplay acceptance.

The archive's return instructions and two-slot `animation_sources.json` describe an older Humanoid project. Treat them as historical reference, not the current build procedure. Import only the two requested Actions; retain Boris's current mesh, ten weapons, weapon attachments, bindings and other Actions. The archive's walk, draw/fire, creation scripts and preview-only jump trajectory are outside this change.

Local inspection evidence: `artifacts/boris/run-jump-plan/animation-audit.json`, `inspection.log` and `inspect_actions.py`. The inspection did not save either `.blend` or run the attachment's scripts. The current Boris source hash remained `9F5776F1E06BC66F54513B7B9E5C14672514681D8240059DC3F01FEA3455D8FB`; `profile.json` remained unchanged.

## Proposed movement tuning

| Setting | Current Falcon-derived value | Proposed first pass |
| --- | ---: | ---: |
| Sustained `run_speed` | 75 | **60** |
| Initial `dash_speed` | 80 | **64** |

Use the existing `attributes` overrides in `extra_characters/Boris/config.yaml`. Both values drop by 20%, preserving their relative feel. Run speed 60 matches the native Fox value in the inspected roster, so this still makes Boris fairly quick. Treat it as the initial gameplay candidate, with further tuning based on the user's manual test.

Retain walking speed, traction, dash deceleration, the existing 16-frame dash-to-run threshold, four-tick jump squat, jump velocity, gravity and air control. The speed reduction must come from movement attributes; animation playback alone does not slow travel.

## Implementation sequence

1. **Preserve the current source and append the Actions.** Save an ignored local backup and capture `scripts/boris/source_snapshot.py` fingerprints before importing. Append only `BORIS_RUN` and `BORIS_JUMP` into the current `boris.blend`. Remove the unsupported `item_light` rotation curves from the imported run; the current weapon system attaches its meshes to `hand.R`. Keep all visible body/hand curves. Confirm that every pre-existing authored block is unchanged. Do not alter the rig or weaken `profile.json` to accept the attachment channel.

2. **Extend the package's animation contract.** Add a looping `RUN` binding and the jump-phase bindings below in `animation_sources.json` and `scripts/humanoid/bindings.py`. Extend the validated binding schema to express source ranges and explicit output durations. `export_action()` already crops with `start/end`, but needs independent target-duration sampling for retiming. Forward those fields through `export_package.py` and include every new resource in the existing complete-output validation and installation process. Preserve the imported full Actions as the editable source of the derived clips.

3. **Bind the run and match its cadence.** Replace Boris's actual `Action.Run` animation in `main.asm`, using the profile's custom-animation flags (`0x1`). Keep native running input, physics and collision callbacks. Inspect native playback speed and the transition from Dash before choosing any visual retiming. Falcon's run moveset has timed footstep sounds/effects; give Boris a package-owned script whose footstep timing agrees with the new loop, preserving slope contouring. The imported cycle's contact poses are at source frames 0 and 23. Check them in rendered previews before setting event timing. Dash, braking and turning remain native animation states in this first pass; check their visual transitions into and out of the new Run.

4. **Integrate the jump as state-specific clips.** Audit the current native animation durations and light/heavy landing playback rates before assigning output durations. Keep native callbacks and action timing. Use the phase table below, exporting the forward/backward states separately only where timing requires it. Apply the normal 26-track custom flags (`0x1`); inherited backward animations' hidden-joint flags are incompatible with this export format. Native gameplay still chooses facing and direction.

5. **Apply the two movement overrides and rebuild.** Export the model and all animations together with `scripts/build-boris.ps1`, using the existing locked environment. Do not hand-patch generated binaries or edit generated `src/` files. Keep all gameplay additions in Boris's package. Update the README and validation record to explain the added slots, retiming, proposed speed values and remaining live checks.

| Derived clip | Source section | Native actions and timing rule |
| --- | --- | --- |
| `JUMP_SQUAT` | 0–13 | `JumpSquat`, `ShieldJumpSquat`; resample to the current **four-tick** squat. Inspect the takeoff seam against frame 14. |
| `JUMP` | 14–40 | `JumpF`, `JumpB`; preserve each native state's animation duration. |
| `JUMP_AERIAL` | 14–40 | `JumpAerialF`, `JumpAerialB`; audit and preserve aerial timing independently. No ground squat. |
| `FALL` | 40–74 | `Fall`, `FallAerial`; nonlooping descent ending in a held airborne pose, excluding landing recovery. |
| `LANDING` | 75–84 | `LandingLight`, `LandingHeavy`; retain native recovery timing and start only on actual ground contact. |

The game advances ordinary Jump to Fall when its animation ends; that is not necessarily the physical apex. The source `APEX` marker is a pose boundary, not a new gameplay trigger. Preserve native transitions rather than adding an apex hook. Similarly, never trigger landing because source frame 75 has elapsed. The engine owns jump trajectory, short-hop behavior, fast fall, platforms and collisions. Inspect fall/landing and takeoff seams, making only minimal pose adjustments if needed; leave the original imported jump intact and derive any adjusted clips reproducibly. Attack landings, special landings, damage, ledge and hammer states retain their existing behavior.

## Verification and acceptance

- **Source/export:** Compare before/after authored fingerprints; verify the run correction, loop closure, phase boundaries, retimed duration and held fall pose. Add meaningful range/duration validation tests and Blender tests for sampled phase endpoints, rig invariants, and no accumulated world translation. Render run and jump phases with Boris's actual selected weapons, including a long gun and the knife, to check grip and clipping.
- **Pipeline:** Check that missing or mismatched new clips fail without partially installing a package. Update `tests/test_humanoid_pipeline.py`, whose malformed-binding cases currently treat `RUN` as invalid. Preserve all existing weapon and animation export checks.
- **Compiled ROM:** Use the captured ROM and matching symbols from the same build. Verify exact new animation resources, custom flags, run-loop events, jump-state callbacks and recovery timing. Assert run speed 60 and dash speed 64 while checking unchanged movement attributes individually. Update `tests/test_boris_walk_runtime.py:93–98`, whose broad Falcon-equality assertion currently includes both speed fields. Run the existing model, walk, neutral-B, Down-B, weapon display, projectile, knife and inherited-runtime checks; preserve native InputDelay.
- **Manual gameplay, performed by the user:** Compare sustained running and initial dash with the prior build; check walk-to-dash-to-run, stop, reverse and slopes. Check short/full hops, both directions, double jump, run-to-jump, fast fall, platform drops, ceilings and landings at different heights. Confirm no foot sliding that spoils the intended cadence, no premature landing pose, normal action interruption, and continuous weapon presentation.

Delivery after implementation: the updated authored source and reproducible package, rendered previews, an immutable test ROM with matching symbols/hash, offline results, and a short manual checklist. Offline passing results and user-observed gameplay acceptance must be reported separately. This planning pass produced no new ROM and did not operate the emulator.
