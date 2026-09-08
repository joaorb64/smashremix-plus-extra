# Gengar validation

Treat each gate separately. A successful build is not gameplay evidence, and
a single clean pose does not prove that attachment seams stay closed through
an animation.

## Automated gates

1. Confirm `src/InputDelay.asm` matches `smashremix/src/InputDelay.asm` unless
   a temporary test harness is intentionally active.
2. Run `python scripts/build_gengar_articulated_model.py` and require the
   triangle, joint and cut-loop contract listed in `README.md`.
3. Run `python scripts/create_gengar_gameplay_animations.py`; every output must
   pass its FigaTree pointer-chain validation, every animation named by
   `main.asm` must exist, and `main.asm` must contain no `File.MTWO_` reference.
4. Regenerate `gengar_runtime.blend` and require 32 runtime joints, 1,106
   triangles, 3,318 duplicated rigid vertices, eight generated actions, and
   the preserved custom idle action.
5. Run `python scripts/report_gengar_runtime.py`; require the on-disk character
   to match regeneration and inspect both ownership-mismatch lists.
6. Run the focused build documented in `README.md`.
7. Require exit code zero, `Added Character: GENGAR`, the current fighter ID,
   and a newly written 65,536,000-byte ROM.

Do not run `build_gengar_recolors.py` as an articulated-model validation step;
that tool targets the older rigid display-list layout.

The Project64 launchers are navigation aids. The bonus slot contains a Z/R
roster, so a panel showing Dark Samus or another bonus fighter is not Gengar
evidence. Confirm the `GENGAR` name and visible model before entering a match.

## Manual visual checklist

Restart Project64 with the newly built ROM and inspect Gengar at close range:

- Select Gengar and use taunt. Both forearms, hands, lower legs and feet must
  move around their intended pivots, remain attached, and return exactly to
  neutral.
- CSS idle faces forward or three-quarter forward and has a continuous
  head/torso silhouette.
- Both arms enter the body at matching shoulder heights; neither hangs from an
  offset pivot or exposes background at the socket.
- Donor-derived actions retain their native command streams; do not blanket-
  rewrite their child rotations while validating the model. Custom idle keys
  only its authored shoulder motion and leaves unanimated children on the
  descriptor bind.
- Sample every punch family (jab chain, tilts, smashes, aerials, grabs and item
  attacks), plus shield-on/off and all falls. Both shoulder seams must remain
  attached through the full motion; every state now uses a Gengar-owned
  animation with the structural chest spacer normalized.
- Both lengthened complete legs remain closed at their hip interfaces; feet
  stay outside the body through CSS/gameplay idle, jumps, falls, damage,
  attacks, and landings.
- Idle, run, forward/back jump and both double jumps preserve all geometry.
- Neutral-B, down-B and both phases of up-B execute without holes or detached
  anatomical islands.
- Tongue motion does not remove mouth, face or torso triangles.
- Damage, interruption, fall, death, respawn and victory remain responsive and
  exception-free.

Pause or capture multiple frames of each action. A cap can hide a seam in one
frame while an incorrect pivot becomes obvious later in the same motion.

## Gameplay checklist

- Walk, dash/run and braking remain controllable.
- Ground and aerial jumps preserve expected physics.
- Shadow Ball, Teleport and Disable complete their state transitions.
- Normals, aerials, grab and both throws remain responsive.
- Shield, rolls, ledges and item pickup/holding do not crash.
- A completed match reaches results; death and respawn can repeat.
- Test team colors, mirror matches, Kirby copy and tag-team swap separately.

Record failures precisely: screen, action/frame if known, input, exception
PC/address, active binary hashes and whether Project64 remained responsive.

## Current verified baseline

The user accepted the arm-socket appearance after commit `9db0006`. The tested
model retained all 680 source triangles, added 84 seam caps, loaded on CSS and
in VS, executed the requested owned animation states without an exception, and
completed death/respawn/results checks. This is evidence for that checkpoint,
not blanket proof of later animation edits.

## Current unverified articulated candidate

The candidate populates elbows, wrists, knees and ankles and maps taunt to the
Blender-exported `GENGAR_ARTICULATION_TEST` action. Static checks prove both
descriptor sets point every populated child at its generated display, all
interfaces are capped, and the FigaTree targets all eight intended controls.
Runtime behavior remains unverified until the user performs the taunt and
gameplay checklist; Project64 must not be operated by the build agent.
