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
   pass its FigaTree pointer-chain validation.
4. Regenerate `gengar_runtime.blend` and require 32 runtime joints, 764
   triangles, 2,292 duplicated rigid vertices and seven editable actions.
5. Run the focused build documented in `README.md`.
6. Require exit code zero, `Added Character: GENGAR`, the current fighter ID,
   and a newly written 65,536,000-byte ROM.

Do not run `build_gengar_recolors.py` as an articulated-model validation step;
that tool targets the older rigid display-list layout.

The Project64 launchers are navigation aids. The bonus slot contains a Z/R
roster, so a panel showing Dark Samus or another bonus fighter is not Gengar
evidence. Confirm the `GENGAR` name and visible model before entering a match.

## Manual visual checklist

Restart Project64 with the newly built ROM and inspect Gengar at close range:

- CSS idle faces forward or three-quarter forward and has a continuous
  head/torso silhouette.
- Both arms enter the body at matching shoulder heights; neither hangs from an
  offset pivot or exposes background at the socket.
- Both feet remain closed at their body interfaces.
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
