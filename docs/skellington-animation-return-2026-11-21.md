# Skellington Mac animation return — 2026-11-21

The returned animation pass is integrated into the canonical source on
`codex/skellington-foundation`. Verification below is offline. The user runs the
emulator; the agent has not operated it.

## Inputs and preservation

- Original archive: `E:/skellington-animation-return-2026-11-21.zip`.
- Archive SHA-256: `E0DD6FC9471597B6C5574D82E39C6DB53B04D8510458230C4E78C87BF89CF506`.
- Returned `.blend`: `FFA30C170B405228D59333E3B5A619ED717AC31EB01A5BDCD120579551C7A260`.
- Handoff source: `28ED401BEE199EE8497549DD559E67128D153E0939CA55185DAD54CE7F852859`.
- Integrated source: `FCC122611D691FC5EF7E37ED3D6D18053D856F7610CE467A2655EC7E297FD5C3`.

The archive, all 24 verified checksums, incoming scene, original source backup,
notes, supplied scripts and previews are preserved under ignored
`artifacts/skellington/animation-return/20261121-194857/`.
The supplied documents were read as context. Supplied Python/shell scripts were
not executed; Blender auto-exec was disabled throughout inspection and import.

Independent inspection established exactly 13 changed Actions; the other 35
bound Actions are identical. Rig/rest transforms, mesh/weights, materials,
collections, object transforms and eight packed texture images match the
handoff. `scripts/skellington/import_animation_return.py` appends only those
audited Action datablocks into a fresh source candidate. It proves unchanged
assets and all 37 other Actions, including two legacy diagnostics.

Final inspection established that **all 48 bound Action hashes match the user's
return exactly**. Only the intentionally added scare expression changes assets:
the scare mesh and seven new flat-color materials. Existing materials, normal/
held meshes, packed images, rig and object transforms remain unchanged.

## Integrated animation and game behavior

| Motion | Imported behavior / integration |
| --- | --- |
| Idle | 160-tick loop; native loop playback follows the exported clip. |
| Walk | 44-tick backward planted-foot strut. Source stance travel is about 0.0175 m per animation tick; decoded native playback differs by about 0.7%, with less than 0.8 mm stance-height drift. |
| Neutral B ground/air | 60 ticks, head take 8, release 24, return 46. Generated event timing and endlag follow the source. |
| Up B ground/air | Two body turns preserved through native encoding; launch/hit/clear remain 8/8/23. Existing native flame bursts occur at 8, 12, 16 and 20 within the active window. |
| Down B ground/air | New lunging/claw poses, existing 15–23 hit window and 15–30 scare display. Distinct scary face added. |
| Taunt | 156 ticks; take head at 20 and restore at 112. Display-only head handling never calls the projectile allocator or changes attack state. |
| Forward throw | Ballroom hold, eased full turn and release at 26. Native hand attachment, capture ownership and release are retained. |
| Jabs 1–3 | Returned thrust, backhand sweep and high kick; existing hand.R/hand.L/foot.R-relative hitboxes follow those posed joints. Timings unchanged. |

The head projectile rolls forward 30 degrees per weapon tick, reversing roll
direction after reflection while preserving its current orientation. Its graphics
share the normal head display via a 64-byte centering matrix and 32-byte
push/call/pop wrapper. Geometry/textures are not duplicated. Native map and
attack bounds are centered at zero, radius 55 (encoded diameter 110), so spinning
does not make collision orbit the original neck pivot. Original-owner cleanup
and one-active-head behavior remain intact.

Projectile lifetime remains 36 ticks after release: it expires around action
tick 60, while the visible ordinary head returns at authored tick 46. The exact
returned marker was preserved rather than waiting for projectile destruction.

The new scare-only skull has narrowed sockets, angry brows, an open black mouth,
pointed teeth and profile-visible cheek cavities. Its original back/temple
geometry is retained where useful. Both gameplay facings were inspected with
explicit backface culling; native quantization has no degenerate or reversed
triangles. No extra textures are added.

The final model has 5,168 triangles and is **247,808 bytes**, leaving **8,192 bytes**
under the existing 256,000-byte working cap. No skeleton or shared gameplay code
was changed. Native InputDelay remains canonical.

## Verification and captured build

- 41 Python format/profile/model/texture/pipeline checks pass; five artifact
  tests skipped by discovery are invoked separately with the ROM below.
- Nine move/projectile contract checks pass.
- Both saved-source Blender animation suites pass on the integrated scene.
  Up B preserves 2.0000057 decoded turns; maximum source/native orientation
  error at sampled fractional ticks is 0.0009766 radians. Full-turn throw,
  loops, contacts, run stride and planted-foot direction also pass.
- 18 Skellington compiled checks pass: exact 48 animation resources and revised
  timings, head/taunt displays, once-only release, centered spinning graphics/
  collision, reflection, lifetime/cleanup, native throw/attachment and recovery.
- Five inherited compiled selector checks pass, including comparison with the
  previous immutable Skellington ROM. No prior-ROM comparison was skipped.
- A fresh-process standard export reproduces all 52 outputs exactly; all four
  source hashes and all 69 captured package inputs match the successful build.
  ROM/symbol hashes were checked again; no production content changed.

Current immutable capture:

- Folder: `artifacts/skellington/builds/20261122-020515-467-Skellington/` (UTC name).
- ROM: `Skellington.z64`, fighter ID `0x4D`.
- ROM SHA-256: `6C9DB85A9CE362401E7306301B4716E57BB27CB51BCD59A7C4746C92565CBF22`.
- Matching `symbols.log` SHA-256:
  `A89FC7DCC5C96A53502753DBAA0A5F8F0A82F06A227BA570F83DED1F3FC33B33`.
- Source donor: `CF2E1875A9B136975E03799FEB1EF38D1C351EC153017CE077E3092C72627846`.
- Convenience delivery: `C:/Users/jack/Downloads/Skellington-Animation-Return-20261121.z64`.

Reports are in the return folder's `audit/`, `scare-head/v5/`, and `validation/`.
Build with `scripts/build-skellington.ps1`; routine builds read the saved scene
and never rerun original or supplied animation-generation scripts.

## User-run gameplay checks

Check the slower toss/headless interval, rolling head through reflection and
stage contact, skull-in-hand taunt interruption, full burning-scarecrow rise,
Fright face/reach, jab reach against short and tall opponents, walk cadence at
different stick strengths, and opponent placement during the waltz throw.
Native particles, live rendering and controller feel remain manual acceptance.
