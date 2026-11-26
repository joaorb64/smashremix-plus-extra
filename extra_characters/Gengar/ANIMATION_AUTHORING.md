# Ghost motion authoring

The installed bank contains 161 authored clips for all 229 gameplay, menu and
12cb bindings, plus the unbound `ARTICULATION_TEST.bin` model diagnostic. Source
resources from before this pass remain hash-checked under
`assets/animation_sources/`; unused installed resources are quarantined there,
outside the appender's flat import directory. Original supplied Blender actions
and the canonical model scene are preserved.

`scripts/gengar_ghost_motion.py` contains the action-specific pose recipes.
`ghost-pose-book.json` records their silhouettes, landmarks, supported rotation
ranges, native helper ownership and moveset provenance. `animation-coverage.json`
lists every binding, including the intentionally disabled Jab2 animation.

The motion uses a 24-unit visual hover, tucked opposing knee axes, torso-led
turns, trailing hands, sharper strike poses and softer recovery. Five separate
air-lift gestures alternate their twist and hand sweep; the last droops into
descent. Slow/medium/fast glides, takeoff, normal drift, exhausted drift, brake,
landings and crouch have separate gestures. The rapid jab alternates hands on
the native 2/10/18/26/34/42-frame beats. Neutral B follows the new torso pose with
its auxiliary charge/projectile joint at every frame.

Taunt adapts the supplied `GENGAR_LAUGH`; entry adapts the emergence half of
`GENGAR_SHADOW_EMERGE`. The entry reaches its settled hover within the runtime's
protected 120 frames. Its animation uses the ordinary model tree, without the
donor's large TransN travel. Support poses for ledges, carried items, captures
and stage interactions retain native structural movement, original body
translations and geometry-free attachment streams, with bounded articulation
and subtle asymmetric accents. These constraints are deliberate exceptions to
free pose authoring.

Regenerate the bank and matched special-attachment manifest with:

```powershell
python scripts/gengar_lick.py
python scripts/build_gengar_ghost_animations.py
python scripts/validate_gengar_ghost_animations.py
python -m unittest tests.test_gengar_ghost_animations tests.test_gengar_animation_pointer_table
```

Down B now follows the dedicated [lick contract](LICK_STATUS.md), rather than
the original Disable pose. `scripts/gengar_lick.py` defines its native attack
stream and bounded tongue scale (local Z 0.125–1.6, positive throughout). This
is a move-specific deformation beyond the base model's rotation qualification;
the canonical character/model contract and original source scenes stay pinned.
Every authored clip keys the tongue's bind translation and unit scale, except
for the lick's extension, so leaving the move restores a normal tongue even
when interrupted. Other limbs still use rotation-only tracks. The preview tool
uses the same frame window as the runtime visibility selector; `--frame-pose
DSPG:14` keeps the entire tongue within a fixed camera framing.

The independent FigaTree interpreter validates actual sparse/cubic/WAIT
playback, all 32 explicit model tracks, range limits, authored landmarks,
retained native root/helper bytes, event bones and timing, loop seams and all
neutral-B attachment positions. `animation-validation.json` is offline evidence.
It does not certify gameplay feel or in-game hitbox/silhouette alignment.

For a small exact-binary pose render, open the original animation scene with
Blender's background mode and run `scripts/preview_gengar_ghost_animations.py`.
It defaults to one transparent 256px hover portrait and uses two CPU threads.
Add `--pose FLIGHT_LIFT_5:3`, for example, for a representative pose. The optional
`--library .../gengar_ghost_polish.blend --no-render` writes editable
`GENGAR_GHOST_*` actions to a derivative scene while retaining the supplied
actions. These sparse editorial actions are a preview/reference; the recipe
generator and packed resources remain the exact playback authority. Never write
that library over `gengar_model_v1.blend` or the supplied animation scene.

The completed derivative is
`Gengar_Stadium2_Assets/gengar_ghost_polish.blend`, containing all 161 new named
actions and the preserved supplied actions. Its source mapping and file hash
are recorded in `animation-actions.json`. Every sampled library key passed the
strict 0.003 maximum matrix-element error gate for all 32 runtime joints.

The bridge assigns native local translation, rotation and scale channels
directly relative to the nonsingular rig rest transforms. It does not recover
child motion by inverting animated parent matrices or decompose animated
zero-scale matrices. Native geometry-free helper tracks can collapse an axis;
both operations lose rotation information at those singular poses. Keeping the
explicit native Euler rotation and scale separately preserves their exact
world matrices in the editable scene, without changing the packed helper
streams or accepting an approximation.

No emulator was used for this pass. Gameplay acceptance remains pending.

## Forward flight follow-up

The November 23 follow-up corrects glide pitch: runtime Y is up and +Z is
forward, so positive torso X rotation leans the face forward. Slow, medium and
fast glides now use roughly 18, 24 and 29 degrees. Air lifts stay in a broad
flight silhouette, peaking at 28–32 degrees and settling into the same posture
as airborne drift instead of resetting upright after each press.

Shoulders mirror their Z angles; both elbow hinges use positive Z angles to
sweep the hands backward. The central kite pose uses right-arm deltas
`(54, 17, -16)` and left-arm deltas `(-52, 31, -22)`. Forearms and wrists breathe
through wider arcs while shoulders stay spread. Shoulder, forearm and wrist
samples have distinct trailing delays, with a small left/right offset; pose
landmarks remain exact. Combat uses the previous timing policy.

Nineteen clips cover the changed flight/glide family and its brake, turn and
hover-landing joins. `LANDING` remains compatible with its shared jumpsquat and
combat-landing bindings. Idle, menus, attacks, specials, physics and the model
ABI are unchanged. Use the preview script's `--view side` to inspect the forward
lean and trailing feet; its default three-quarter view shows arm spread.

The November 26 [fluid leg follow-up](FLUID_LEG_STATUS.md) adds small hip,
knee and ankle arcs to the same nineteen clips. `choreography()` overlays only
the leg angles on the existing keys; the packed bank's other joint streams
remain identical. Separate hip/knee/ankle lag scales down for short segments,
then fades at each gesture landmark and clip boundary. Knees stay tucked,
limb lengths remain rigid, and feet express the motion without a running step.

After changing bank bytes, refresh the checked-in animation inventory with
`scripts/report_gengar_runtime.py --json extra_characters/Gengar/runtime-report.json`
under the existing heavy-resource lease before the full Gengar checks. This
records current byte sizes/hashes without changing the model ABI or baseline.
