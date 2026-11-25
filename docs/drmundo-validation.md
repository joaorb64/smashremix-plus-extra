# Dr. Mundo first-pass validation

November 25, 2026. Actual Riot League of Legends 15.8 source geometry and diffuse
textures were fitted to the unchanged native26 skeleton. No procedural fighter
proxy or original source-game animation is claimed.

## Source and model checks

- Pinned source SKN: 985,472 bytes, 16,153 vertices, 24,052 total source triangles.
- Source visibility data retains BodyNormal, Body, Weapon and Bag; hidden Ult,
  tongue, clipboard and capacitor alternatives are excluded from the baseline.
- Reduced 15,506 visible source triangles to 2,130 native triangles after native
  UV-tile clipping and quantization-degenerate removal.
- Final character resource: 169,816 bytes, below the 256,000-byte working budget.
- Original diffuse pixels are represented by 20 packed 32x32 tiles, derived from
  the pinned body and weapon atlases. The raw source images remain untouched.
- Six targeted tests passed: source pin/format/weight/owner coverage, malformed
  input rejection, resource/dependency chains, anatomical vertex streams,
  visual variant pointers, and complete source/export hash agreement.
- The source SKL reference returned 404; the first-pass native fit uses an
  explicit recorded influence/anatomy map and limb calibration. It does not
  claim the original bone names or full source rig.

Canonical scene SHA-256:
`d883969510abd64d731250f0d65a27b672044433a888a2dffb16c343ab67aa60`.

Model SHA-256:
`738a773ba364546ba7885bd9113739f293937420bde4e89b11493250d9df57ec`.

Import/export evidence: `artifacts/drmundo/exports/20261125-220913-820476/`.
The CPU source preview `artifacts/drmundo/preview/first-pass.png` was inspected;
it shows the imported purple face/body, torn outfit, and bonesaw. Previewing
left the canonical source hash unchanged. It is not live gameplay evidence.

## Build and acceptance

The scoped build completed successfully, including a fresh append and assembly.
The captured unit log records all six targeted tests passing in 0.222 seconds.
Current single-character build fighter ID: `0x4D`.

Candidate:
`artifacts/drmundo/builds/20261125-221028-750154/DrMundo-baseline.z64`.

ROM SHA-256:
`1881951f0d3f4b90612c13457907f7ff0b39413056ca0370179536ac78e35557`.

Matching symbols:
`artifacts/drmundo/builds/20261125-221028-750154/symbols.log`.

Symbols SHA-256:
`60f17241e1bbfbb8ca17b3aca317505f3009d0e07dd27fd125c0572432d991c5`.

The captured SHA hashes, recorded source-manifest hash, CIC6103 header checksum,
and canonical InputDelay match were independently checked and recorded in that
build's `verification.json`. The matching append/assembler logs and build.json
remain alongside the capture outside Git. No emulator was operated.

Remaining: user-run selection/spawn/movement/combat and articulation checks;
anatomy, rigid-seam, foot and clothing-fidelity review (angular reduction and
asymmetric lower legs are visible in the source preview); required custom Infected Bonesaw
projectile and regeneration mechanics; character-specific attacks, acting,
taunt, audio, identity art and presentation. Existing donor combat is a baseline,
and the held source bonesaw is not yet a working projectile or custom hitbox.
