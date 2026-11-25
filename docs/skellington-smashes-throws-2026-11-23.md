# Skellington smash and reverse-throw pass, 2026-11-23

This pass responds to the forward-smash knee reversal, insufficiently distinct
smash attacks, missing rear down-smash coverage and inherited Falcon back throw.
It builds on the accepted [performance/voice pass](skellington-performance-2026-11-22.md).

## Changes

- All three forward-smash angles have a deliberate chambered windup, long right
  kick, recoil and recovery. The old forward-only IK pole inverted the knee
  when the ankle rose above the hip. These five smash Actions use a local
  up/forward pole; the accepted locomotion and other attacks are untouched.
- Up smash is a low-to-high right uppercut: the hand is about 0.97m high on
  first contact at tick13, then rises above the head by tick17. This supplies
  a grounded pickup before the overhead strike.
- Down smash is a low 360-degree right-foot sweep. The front pass is around
  ticks14–17 and the rear pass22–25. One hitbox/group remains active14–27 and
  clears at28, retaining its victim record so one opponent is not hit twice.
  Native position-based knockback already sends rear targets away; no facing
  or hit-direction override is added.
- Back throw reuses the exact existing forward-throw animation and damage data.
  Its release remains at tick26. The later [direction correction](skellington-throw-direction-2026-11-24.md)
  sets release value2 for backward launch and value1 for forward launch, matching
  the native damage-facing convention. Both use the posed wrapping hand for victim attachment.
  The existing forward/back native update/physics/collision callbacks and all
  12 matching victim-pose entries are retained. No new animation resource or
  skeleton change is needed.

Forward/up/down smash durations remain44/42/46ticks; forward contacts remain
16–21, uppercut13–20. Damage stays15 for smashes and10 for both throws.
Only five Blender Actions change; the other60 Actions, model, rig, materials,
packed textures, voice files and movement attributes remain preserved.
`scripts/skellington/polish_smashes.py` records this one-time authoring pass;
routine builds read the saved `.blend`.

## Offline qualification

The source candidate passes both Blender animation suites, all63 exports and
loop checks, preserved walk contacts, original throw pirouette and two-turn
Up B. Direct geometry checks confirm the knee's bend direction in the source
and native playback, including quarter-tick samples. Native game-tick joint
positions match the source within3.4mm. Blender/native Euler interpolation
can follow different paths between game ticks; exact fractional positional
parity is not claimed. Side/three-quarter renders cover all five smash Actions.

Delivered in `C:/Users/jack/Downloads/`:

- `Skellington-Smashes-Throws-20261123.z64`, SHA-256
  `DDB579B35648D5F10DD4FBF55EC387D34A613F8FC6AED045A398B5F056F794A3`.
- `Skellington-Smashes-Throws-20261123.blend`, SHA-256
  `9DA84ACFF6294BE68C82CD4309FC992A25A5D9002D6C19B397C1DC682822C659`.

The immutable capture is
`artifacts/skellington/builds/20261124-025245-351-Skellington/`; matching symbols
SHA-256 is `FEE83D2105375870285887A50E02293DEFFC3B4BB68C24A8DAE4E7AFF8981F2A`.

All40 compiled checks pass:27 existing runtime,5 back-throw,3 smash and5 inherited
fighter tests. The new tests execute native motion parsing, retained hit records,
actual hurtbox collision against fixed front/rear Kirby targets in both facings,
low uppercut pickup, native backward release and hand attachment. All51 Python
checks pass; discovery skips those40 compiled cases, run separately above.
All six encoded audio samples and compiled portrait/emblem assets pass again.
Fresh-process export reproduces all68 generated outputs exactly. Five animation
exports and generated move data changed; the other62 outputs, all fighter
attributes/voices, model, rig, materials and native InputDelay are preserved.

Detailed local evidence remains under ignored
`artifacts/skellington/smashes-20261123/`.

Heavy jobs use the shared exclusive `smashremix-heavy.lock`, two CPUs/threads
and BelowNormal priority, releasing between phases. Other agents' processes and
checkouts are left untouched. The emulator is never operated by this task.
