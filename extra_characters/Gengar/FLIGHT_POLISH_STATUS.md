# Forward flight posture

November 23, 2026. The first repair/flight/presentation pass is committed as
`90b91b4`. This follow-up addresses the user's observation that flying Gengar
still looked stiff and should lean into a slight kite-like posture.

## Changes

- Correct backward glide pitch to a forward lean: approximately 18 degrees at
  slow speed, 24 at medium speed and 29 at fast speed; air lifts reach 28–32.
- Keep the arms broadly spread and hands swept behind the shoulders. Separate
  shoulder, elbow and wrist delays let the hands trail their own arms.
- Retain the flight silhouette between repeated lifts and through drift,
  including the final lift, rather than returning to an upright pose.
- Connect the new posture through takeoff, glide, brake, turn and hover landing.
  Nineteen installed clips change. Shared jumpsquat/combat `LANDING` stays intact.

The six-jump count, impulses, air control, fall speeds, attack timings, specials,
idle, menus, portraits, audio, costume resources and canonical model are
unchanged. All articulation stays inside the existing qualified rig ranges.
The editable Blender library and source manifests are regenerated together.

## Verification

The full Gengar suite passes 127 tests. The animation audit still covers 161
clips, 229 bindings and 42 hitbox/reuse event poses. An additional geometric
check inspects all 105 frames across the five air lifts: the torso leans
forward, feet trail it, hands sweep behind the shoulders and arm spread remains
broad. Non-flight clip hashes and gameplay/runtime sources match `90b91b4`.

Exact packed-pose renders were inspected from three-quarter and side views.
Arms, hands and feet stay attached and no axis flip or contortion was visible.
Source exports, previews, test logs and build evidence are under
`artifacts/gengar-kite-flight-20261123/`. The preview uses visual poses only;
live gameplay and animation feel remain unverified. No emulator was used.

Regeneration uses `scripts/build_gengar_ghost_animations.py`, followed by
`scripts/validate_gengar_ghost_animations.py` and the runtime-report generator.
`ANIMATION_AUTHORING.md` describes the rig axes, timing and Blender library.
Heavy jobs retain the shared exclusive resource lease and two-thread limit.

## Candidate

`artifacts/gengar-kite-flight-20261123/Gengar-kite-flight-candidate.z64`

SHA-256: `e750563b08404f82a2bbee209faca9c59c6932594b3e84f2023ab95319cee0ae`.
The fresh scoped build reports fighter ID `0x4D` and completes without warnings.
`built-package-proof.json` checks all 165 imported Gengar resources and the
compiled flight/presentation hooks against this ROM. The earlier candidate is
preserved in the November 22 artifact directory.
