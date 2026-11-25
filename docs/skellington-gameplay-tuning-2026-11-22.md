# Skellington gameplay tuning, 2026-11-22

This follow-up addresses the user's manual test of the animation-return ROM
`6C9DB85A9CE362401E7306301B4716E57BB27CB51BCD59A7C4746C92565CBF22`.
The model/animation/import plan is complete. These are targeted reach and
jump adjustments on the PC; no additional Mac handoff is needed.

## Changes

- Neutral B: retain the user's original throw animation and release from the
  visible held skull's world center. The projectile descends and bounces from
  the floor rather than flying horizontally above shorter opponents. Keep
  head take/release/return at 8/24/46 and the 60-tick duration. The canonical
  source is byte-identical to the accepted animation-return source; all 48
  bound Actions and all model assets are unchanged.
  Horizontal speed stays 90, initial vertical speed is -52, and gravity is 3
  per tick. Native floor collision reflects the velocity, with the upward
  rebound capped at 28 for a low hop. Walls and ceilings end the projectile.
  Lifetime remains 36 ticks; reflection, roll and original-owner cleanup
  remain native. With a flat floor and the original scaled release height,
  the skull reaches short-fighter body height around tick 4 after release and
  first bounces around tick 8. This preserves a close-range gap under the
  initial high release; test short opponents at several distances.
- Down B: retain the visible head contact sphere and add a short, lower fright
  region relative to native TopN, the fighter's floor/facing origin. The new
  sphere is centered at native `(0, 310, 170)`, radius 130, reaching down to
  height 180. Both spheres share native hit group 0 and the 15–22 active window;
  the move remains one hit per target, with 13 damage, base knockback 45,
  growth 90 and angle 40. Clear occurs at 23. No action flags or hurtboxes change.
- Ordinary ground and aerial jumps: scale jump launch inputs by 0.9, using
  `jump_height_multi: 0.9` and `base_jump_height: 21.6` instead of inherited
  1.0 and 24.0. Keep gravity 3.0, inherited aerial jump multiplier, horizontal
  movement and Up B launch unchanged. Launch speed falls 10%; ballistic apex
  height falls about 19%, subject to native tick integration.

## Diagnosis

Before tuning, the release skull center was native height 532.99, radius 55,
so its bottom was 477.99. Down B's actual head sphere center was about
566.7–570.3 through the active window, bottom 469.7–473.3. Native motion-event
parsing created the Down B hitbox correctly, including its damage, knockback,
ground and air flags. The reported failure was a geometric miss.

The returned jab thrust/backhand/high kick also stay high. Their joint-relative
hitboxes follow the authored hands/foot. High attacks retain that tradeoff;
this pass does not inflate every attack to reach the floor. Down tilt and the
lower forward-tilt variants remain available for low attacks.

## Verification and delivery

- 41 Python format/profile/model/texture/pipeline checks and nine move/projectile
  contracts pass. Five artifact-dependent discovery skips were run explicitly.
- The source is restored exactly to accepted SHA-256
  `FCC122611D691FC5EF7E37ED3D6D18053D856F7610CE467A2655EC7E297FD5C3`,
  previously qualified by both Blender animation suites.
- All 22 Skellington compiled checks pass. The new regressions execute native
  motion timing/parsing, shared hit-victim registration, joint world transforms
  and fighter hurtbox collision. Both ground/air Fright variants, both facings
  and all eight active ticks hit Kirby's resource-derived body with the lower
  sphere. The original head sphere misses it. Shared records persist through
  tick 22; both spheres clear at 23.
- Head trajectory checks execute the native weapon process, gravity, movement,
  floor rebound and vector math, with flat-floor geometry and graphics as
  explicit boundaries. Both facings reach short-body height by tick 4, bounce
  at ticks 8 and 26, retain horizontal speed 90, and expire at 36 while clearing
  the owner. Repeated/separating floor contacts do not rebound; wall/ceiling
  contacts destroy the skull. The actual native reflector handler retains
  vertical velocity while reversing horizontal travel and roll. Slopes and
  real stage geometry still need the user's live test.
- Five inherited compiled checks pass, including comparison with the qualified
  previous ROM and its matching symbols.
- The actual compiled 840-byte FTAttributes differ from the previous ROM only
  at the two jump words, offsets `0x3C` and `0x40`. Every other attribute is
  byte-identical. Approximate native tick integration predicts about 19.3% less
  jump height; this is an offline estimate.
- A fresh process reproduces all 52 export outputs exactly. Four source
  hashes and 69 package inputs match the successful build. Only generated
  moves data differs from the accepted animation-return export; the model and
  all 48 animation binaries are byte-identical. Native
  InputDelay is unchanged.

Immutable capture (UTC folder name):

- `artifacts/skellington/builds/20261122-144221-703-Skellington/Skellington.z64`
- ROM SHA-256: `EB77ED44E6BB86BBC47405F45027B8508BD26CC80A6851BAA24B0D4C79551757`
- Matching `symbols.log` SHA-256:
  `C462A735568DAAF8575922B3F54A21A41B1392952CBB86A12AF938E46B5ABA37`
- Convenience delivery:
  `C:/Users/jack/Downloads/Skellington-Bouncing-Head-20261122.z64`

Detailed local evidence is retained under ignored
`artifacts/skellington/gameplay-tuning/bounce/`. The earlier underarm trial and
its qualified ROM remain preserved separately in the parent directory. The
underarm authoring helper is removed from production; routine builds read the
original saved source. No emulator was operated.

## Manual acceptance

The user runs the emulator. Test Neutral B and Down B against a short grounded
fighter in both facings, check Down B damage/knockback and single-hit behavior,
and compare full hop, short hop and double jump with the previous ROM. Check
airborne throws, floor/slope/platform bounces, walls, shields/reflection,
interruption and ordinary recovery too.
Offline tests establish script/data behavior; live feel and rendering require
this controller-driven check.
