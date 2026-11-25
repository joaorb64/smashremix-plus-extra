# Boris selection animation plan

Prepared 2026-09-20. Planning only, on `codex/boris-foundation`. The proposed
animation and menu integration have not been implemented or tested. Preserve
the current uncommitted movement, weapons, Slapper and other work.

## Recommended placeholder: a quiet "ready" gesture

Boris squares his shoulders, turns his head slightly toward the menu camera,
gives one small confident nod, and settles into his starting stance. Aim for
compact, slightly stiff, deliberately posed movement with a hint of smugness.
This is an original GoldenEye-inspired interpretation, not a reconstruction
of a specific animation from that game.

Use **72 game ticks / 1.20 seconds**, authored at **frames 0–72, 60 FPS**.
Keep both feet planted and the silhouette readable in the small selection
preview. Let the head lead the shoulders by a few frames. Arms make a small
natural adjustment near the body; the gesture works without a prop.

| Frames | Beat | Pose direction |
| --- | --- | --- |
| 0–12 | Notice the selection | Begin in the menu's ready pose. Lift the chest slightly; start the head turn. |
| 12–30 | Square up | Turn the upper torso about 8–12 degrees toward the camera; shoulders settle back. Keep hips and feet stable. |
| 30–42 | Acknowledge | Hold the clear silhouette briefly, chin slightly raised. |
| 42–54 | Nod | One restrained down-and-up head nod, roughly 5–8 degrees. |
| 54–72 | Settle | Ease back to the exact starting ready pose, with a small shoulder drop. |

Treat the angles as posing guides, adjusted after seeing the actual menu
camera. Use a few clear keys and short holds with controlled interpolation.
Keep motion continuous at 60 Hz; the intended stiffness comes from timing and
poses. The first pass uses ordinary hands and needs no new mesh, facial rig,
audio, firing effect or weapon manipulation. Its personality comes from the
shoulder/head rhythm. Mark the Action `boris_placeholder` so replacing it later
is straightforward.

## Current integration findings

- `config.yaml` inherits `CAPTAIN`. Boris's `main.asm` replaces gameplay
  animation records but currently has no `edit_menu_action_parameters` calls.
- The generated `src/CharacterSelect.asm` routes Boris selection through
  `0x00010001`, which selects **menu slot 0x1**. Gameplay `Action.Idle` and
  `Action.Taunt` are separate records. Menu slot 0x1 also serves victory use,
  so simply replacing that slot would broaden this change.
- `scripts/humanoid/bindings.py` requires an exact set of source bindings;
  `SELECT` is not currently supported. The package exporter already iterates
  those bindings and supports ordinary one-shot clips.
- The current rig supports pose rotations and pelvis translation, with its
  existing names, hierarchy and rest transforms fixed by `profile.json`.
  This animation needs no skeleton changes or new export format.

## Implementation sequence

1. **Audit the menu lifecycle and capture the baseline.** Confirm the native
   select start, playback rate, end/hold behavior, deselection and reselection
   paths. Inspect the menu's idle pose, camera orientation, hand forms and
   weapon display separately from gameplay. Record source fingerprints and
   an ignored backup before editing `boris.blend`.

2. **Author `BORIS_SELECT` in the current source.** Add only this Action to
   `extra_characters/Boris/boris.blend`, retaining all previous Actions and
   assets. Start and finish at the same menu-ready pose, preferably based on
   `USER_IDLE` frame 0. Keep world position/facing fixed and check foot contact
   throughout. Save the Action with a fake user. Record any scripted creation
   as a one-time authoring helper; routine builds export the saved source.

3. **Add the explicit export binding.** Extend `ANIMATION_SLOTS` with
   `SELECT: False` and add `"SELECT": {"action": "BORIS_SELECT", "loop": false}`
   to `animation_sources.json`. Include `animations/SELECT.bin` in the existing
   complete-package validation and installation transaction. Export model and
   animations together; do not hand-edit generated binary resources.

4. **Give selection its own menu record.** Use menu slot **0x4**, the
   established dedicated CSS slot. Set `definitions.select_pose: 4` in
   Boris's `config.yaml` to generate the CSS route `0x00010004`; this is
   already supported by `smashremix_extra/character/processor.py`. Bind
   `File.BORIS_ANIM_SELECT` using `Character.edit_menu_action_parameters`,
   full-track flags `0x00000001`, and an explicit empty Boris-owned moveset
   so Falcon's pose events are not inherited. Validate those flags in the
   menu path; generated `src/` files are build output.
   Preserve the victory records and the existing selection announcer.

5. **Resolve the menu joins and presentation.** The target behavior is one
   gesture per confirmation, then a stable ready pose. Determine from native
   playback whether that is an endpoint hold or return to menu idle; do not
   assume `loop: false` alone specifies the menu transition. If the menu idle
   is still Falcon's, bind menu slot 0x0 to Boris's existing `IDLE` resource
   with compatible flags and a clean moveset, and match `BORIS_SELECT` to it.
   Keep any required display adjustment limited to Boris's menu context;
   avoid changing gameplay weapon state. Check that repeated selection
   restarts cleanly and never repeats the nod continuously.

6. **Preview, build and document.** Render the complete motion and key poses
   using the current Boris mesh at the observed menu framing. Review it at
   actual thumbnail size, then build with `scripts/build-boris.ps1` and the
   existing locked dependencies. Update Boris's README and validation record
   with the binding, final duration and remaining live checks.

## Acceptance checks

- **Source and export:** Preserve rig/rest transforms and existing authored
  data. Verify the new binding, 72-tick duration, 73 sampled poses, endpoint
  equality, planted feet and valid decoded tracks. Check missing/invalid
  selection resources fail before partial package installation.
- **Compiled ROM:** Use one immutable ROM and its matching symbols. Verify
  Boris's CSS selector, dedicated menu record, resource bytes, flags and empty
  pose script; exercise menu initialization/completion where the offline
  harness supports it. Confirm victory records, other fighters, gameplay
  bindings and native InputDelay are unchanged. Run the Python checks and
  existing compiled-ROM regressions required by the project.
- **User-run emulator:** Select Boris, let the clip finish, deselect/reselect
  quickly, cycle costumes, select two Boris players, and enter a match. Check
  the supported VS/training/1P selection screens, clear head/shoulder motion,
  foot stability, hands/weapon presentation and no Falcon pose or pose sounds.
  The agent does not operate the emulator.

Implementation delivery should include the editable Action, synchronized
package, motion preview, ROM with matching symbols/hash and verification
results. Report offline verification separately from live acceptance. This
planning pass creates only this document and produces no ROM.
