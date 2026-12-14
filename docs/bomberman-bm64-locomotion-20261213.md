# Bomberman 64 locomotion pass (December 13, 2026)

Spec: "Bomberman 64 animation and feel spec" (Claude Doc 83bc9567-4111-454b-9b8c-1d8dfcda8b03, rev 18).
Owner: the Claude Code Bomberman session. It doesn't touch Cú files, Project64 or saves.

## State: candidate-v1, offline only

- `scripts/bomberman/bm64_motion_v1.py` generates the clips procedurally in game space. It uses forward kinematics for the spine, analytic two-bone IK for the limbs, and swing-plane arc interpolation for the hands.
- `scripts/bomberman/bm64_locomotion_v1.py --out artifacts/bomberman/bm64-locomotion/candidate-v1` packs the figatrees, decodes them, measures them, and writes a candidate `package/` plus `metrics.json`.
- Nothing under `extra_characters/Bomberman` has changed. The R8 package is still the playable build.
- Clips: IDLE (90), WALK (64), RUN (24), DASH (16), BRAKE (16), TURN (12), RUN_TURN (18), JUMP_SQUAT (4), JUMP (28), JUMP_AERIAL (24), FALL (30), LAND (12). Only loop lengths changed: IDLE 120→90 and RUN 32→24.

## Offline checks (no visual review yet)

- Walk: root bob 9.1% of height, with the low point on each step. Head yaw ±15.5°. Arm b lags 2 frames.
- Run: bob 13.2%. Idle breath: 1.4%.
- Landing: 3 squash frames at −31…−34, a rise, a +3 overshoot, then the settle.
- The double jump is a 360° somersault. The fists are thrown up over 3 frames at takeoff.
- All loops close exactly. No joint stays still for more than 2 frames. IK misses are 0. Grounded soles never go below the floor.
- Packed versus solved poses differ by at most 0.47 units.
- Every clip exit meets the next clip's entry, except two intentional snaps: JUMP_SQUAT→JUMP (release) and FALL→LAND (impact).
- Fixes in this pass:
  - The elbow and knee flip came from using the bone direction instead of the bend-plane normal.
  - Hands no longer cut through the shoulder.
  - Brake and turn windmills now start from the current hand position.
  - A ground guard was added.
- Fastest remaining single-frame joint turn: about 93° at the jump takeoff throw. It's a deliberate fast swing, and it needs a visual check.

## Next

1. Render candidate-v1 next to R8 under the lease, as one wrapper job:
   - Decode with `scripts/ssb64_model/export_model.py` on the candidate package, using `--no-preview --no-animations --no-reference`.
   - Render with `scripts/bomberman/render_preview.py --package <candidate>/package --model-export <decode> --clips ... --fps 60`.
2. Review the motion artistically, then refine.
3. Import the clips into a copy of finishing80.blend as the matched source, then extract, build and make a Playtest ROM.
4. Later phases from the spec:
   - Antenna spring in BombermanSprites.asm. The ball is a sprite, so it gets a runtime damped offset; the stalk nub won't follow.
   - 150-frame taunt and victory pose.
   - Mario-script up-smash headbutt.
   - Bomb object and states, and the spherical blast.
   - The dash dust GFX is deferred because it would change the moveset.
