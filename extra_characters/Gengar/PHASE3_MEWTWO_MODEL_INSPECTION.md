# Focused Mewtwo body/jab-arm native contract

Date: 2026-08-18
Scope: body/root and the arm visibly driven by native Jab 1 only
Result: native mapping proven; no model or ROM was modified

## Reproducible evidence

Run `python scripts/inspect_mewtwo_jab_slice.py`. The inspector is read-only,
asserts the immutable Phase 2 hashes, resolves native relocation words, walks
the native `DObjDesc` array, extracts native file `0xBEE` from `original.z64`,
and decodes its `AObjEvent16` track table.

- `main.bin` SHA-256:
  `8306E10A1AA1619B6F28F78868E7B8887D8B918E990917F60BC883C31EE259B8`
- `character.bin` SHA-256:
  `CB44CF23A4DBD4BB3F2B2EAD1D2CE7E2552A8703D4B46150F8745E97053C0C9F`
- native Mewtwo Jab 1 file ID: `0xBEE`
- extracted Jab 1 length / SHA-256: `0xCC0` bytes /
  `8CCCA28B8CE06B56D7F1778521DCF2F6D8730F2B92BE651372D2E2837C338E2E`

GoldenEditor was not retried. Its already-bounded native-Mewtwo load attempt
had failed without producing an inspectable hierarchy, so the read-only binary
path was used as directed.

## Joint count and parent order

The active setup mask at `main+0x7C` is `FFFFFFFF 00000000`. It creates native
descriptor indices `0..31`: **32 model joints, beneath the engine-created TopN
root**. Descriptor 32 is present but disabled by the second mask word.

The descriptor depth is the low 12 bits of its ID. Native setup code parents a
depth-0 descriptor to TopN and a depth-N descriptor to the most recent prior
depth-(N-1) descriptor. Applying that rule gives this exact order:

```text
index:parent
0:TopN  1:0   2:1   3:2   4:3   5:4   6:5   7:2
8:7     9:8  10:9  11:2  12:11 13:12 14:13 15:1
16:15  17:16 18:17 19:1  20:19 21:20 22:21 23:22
24:23  25:1  26:25 27:26 28:27 29:28 30:29 31:0
```

## Proven body/root owner

Part 0 is the model root under TopN and has no display list. Part 1 is its first
child, owns the first visible display list, and is the common ancestor of the
central joint 2, both symmetric arm branches, and both lower branches. Thus the
native body/root geometry replacement slot is **part 1**, while part 0 remains
the untouched transform root.

```text
part 1 DObjDesc character+0x42FC
  -> DObjDLLink character+0x41E8
  -> display list character+0x2588
```

## Proven Jab 1 striking arm

Native transforms expose two symmetric arm chains under joint 2:

```text
opposite/recoil arm: 3 -> 4 -> 5 -> 6    (root X = +90)
striking jab arm:    11 -> 12 -> 13 -> 14 (root X = -90)
```

The native `0xBEE` file begins with exactly 32 animation pointers in model-joint
order. The striking chain uses tracks **11, 12, 13, 14**. Track 11 is null;
the animated descendants are:

```text
joint 12 -> track +0x4E8: RotX 185..1005, RotY -86..357,
                         RotZ 174..906; uniform scale 4096..4915
joint 13 -> track +0x5CC: RotZ -1094..0
joint 14 -> track +0x680: RotX -1146..0, RotY 0..618, RotZ -801..0
```

Rotation values divide by 512, so the distal striking chain reaches about
2.24 radians. The opposite branch tracks 4/5/6 have materially smaller ranges
(largest magnitude 763, about 1.49 radians) and no scale punch. This native
binary contrast identifies `11 -> 12 -> 13 -> 14` as the visibly extending jab
arm rather than merely guessing from left/right orientation.

Its display-list ownership is:

```text
part 11: DObjDesc +0x44B4 -> link +0x4238 -> DL +0x3360
part 12: DObjDesc +0x44E0 -> link +0x4240 -> DL +0x3368
part 13: DObjDesc +0x450C -> link +0x4248 -> DL +0x3458
part 14: DObjDesc +0x4538 -> link +0x4250 -> DL +0x34F0
```

All offsets in those two blocks are relative to `character.bin`.

## Specific disposable two-piece import plan

1. Copy the unchanged Phase 2 `main.bin` and `character.bin` to a disposable
   candidate; never edit the rollback pair in place.
2. Keep the complete native container, relocation chains, 32-entry descriptor
   order, transforms, parent depths, setup masks, model-part tables, textures,
   and native animation files unchanged.
3. Partition the Stadium Gengar mesh into exactly two imports: the jab-side arm
   and everything else. Bake all remaining visible geometry, including the
   other arm, into the body piece.
4. Replace only the geometry/display-list payload owned by part 1 with the body
   piece. Preserve part 1's `DObjDesc` and `DObjDLLink` identity.
5. Replace only the striking-arm display-list payloads owned by chain
   `11 -> 12 -> 13 -> 14` with the one arm piece, partitioned across those
   existing native joints as needed. Do not add joints or redirect animation
   tracks. Tracks 12/13/14 remain the articulation proof.
6. Before any runtime attempt, reparse the disposable candidate and require the
   same joint count/order, links, bounded display lists, terminating relocation
   chains, and unchanged Jab 1 hash. A practical importer should build new
   payloads in disposable free space and update only the five relevant native
   link targets (part 1 plus parts 11..14), avoiding shifts to every untouched
   model part.

No disposable model candidate was created in this focused inspection task. No
face, tail, hurtbox, shield, item, grab, projectile, effect, physics, gameplay,
presentation, or animation semantics were decoded or changed.

## Phase 3B baseline reproduction stop (2026-08-22)

### Resume attempt

The resolved decomp target was
`C:\Users\jack\smashremix-plus-extra\build\ssb-decomp-re`, and a strict prefix
check confirmed it is beneath (and is not equal to) the disposable workspace
`build` directory. Process inspection found no active Git, Python appender,
Project64, GoldenEditor, or other command line associated with the target.
Phase 2 model hashes and both `InputDelay.asm` hashes still matched before the
single authorized unchanged-build retry.

That retry reproduced the identical `WinError 5` on
`pack-e96df310763fddcfc0a34ee98be7332d3be40a74.idx`. Windows Restart Manager,
queried for that exact absolute file, returned no lock holder.
`openfiles.exe /query` reported that local handle inspection is unavailable
because the system global `maintain objects list` flag is disabled. The file's
attributes were `ReadOnly, Archive`; its ACL reported full control for user
`jack` and read/execute for `CodexSandboxUsers`. No process could therefore be
identified safely as a stale lock holder, no process was terminated, and the
conditional post-release retry was not performed.

The rollback hashes remained unchanged after the retry. No model file,
candidate, ROM, pointer, animation, gameplay resource, or runtime state was
modified or tested. This is an environment blocker and consumes zero entries
from the Phase 3 model/runtime crash budget. Phase 4 was not started.

## Phase 3B candidate 1 runtime evidence (2026-08-22)

After build cleanup commit `b8bfd72`, the unchanged baseline rebuilt as fighter
ID `0x4D`, ROM SHA-256
`4E14809111571B1D642980BE63965AD4B1645D95A4EAB358361A5E8261CB80FC`.
Live Project64 evidence reproduced the unchanged-Mewtwo CSS slot, clean VS
spawn, ten responsive jabs, CPU damage interaction, and visible Shadow Ball
charge. The host remained responsive.

Candidate 1 was generated from native file `0xB7C` and the Stadium SMD/PNGs by
`scripts/build_gengar_mewtwo_jab_slice.py`. Static audit passed with 630 body
triangles on part 1, 50 jab-arm triangles split `13 / 12 / 13 / 12` across
parts `11 / 12 / 13 / 14`, 83 appended relocation fields, and these five link
targets:

```text
part 1  -> 0x22B00
part 11 -> 0x23B30
part 12 -> 0x23E50
part 13 -> 0x24198
part 14 -> 0x244B8
```

Candidate 1 `character.bin` SHA-256 was
`6D5FB2AADBF94207AD99A240A8E873A0682A00FE73093AE480A50F0BBD752B9D`;
its focused ROM SHA-256 was
`EDCE071582F5A3701C37EBEF97CCFBCF6BC65367FB85AB8B7146E7121D25F1EA`.
The automated cursor route initially captured an empty non-Gengar panel. The
owner then selected the correct slot, proving that candidate 1 did load and
render without an exception. The visible result was malformed: unchanged
Mewtwo pieces surrounded a compact, fragmented bright-green imported payload
instead of a coherent purple Gengar. Exact evidence is
`build/emulator-control/phase3b-user-selected-candidate1.png`. Project64
remained responsive. This is a visible render failure, not a crash, and does
not consume the model/runtime crash budget.

The bright-green result positively localizes the first correction to the new
texture-state stream. Candidate 1 changed tile state without the `E8` tile-sync
commands present in the runtime-proven native and GoldenEditor-emitted streams.
Candidate 2 is limited to inserting those two required tile syncs around
load/render tile setup. No hierarchy, geometry, texture pixels, animation,
gameplay, callback, or five-link ownership decision is changed by that
evidence-supported correction.

## Phase 3B candidate 2 and rollback (2026-08-22)

Candidate 2 retained the 630/50 triangle partition, 83 appended relocations,
and the same five owners, with shifted display-list targets caused only by the
two added `E8` commands per texture setup:

```text
part 1  -> 0x22B00
part 11 -> 0x23B90
part 12 -> 0x23EC0
part 13 -> 0x24218
part 14 -> 0x24548
```

Its static audit passed. Candidate 2 `character.bin` SHA-256 was
`81308BD057C85A424024AC8D26AC7610E44C23FD7B2D835BE77BE8BEF91E88E2`;
focused build fighter ID was `0x4D`; ROM SHA-256 was
`B77997293694258904BF5FA954380BE9693BA6407C93CB5DE87D19494481A4BD`.
The correct GENGAR slot loaded without an exception, but the imported payload
remained compact, fragmented, and bright green among preserved Mewtwo pieces.
Evidence is `artifacts/phase3b-candidate2-css.png`. Thus the sync-only
correction did not resolve the direct-display-list encoding/render problem.

This was the second failed candidate through the same direct display-list
encoder approach. In accordance with the two-failure policy, no third
candidate was produced. The tracked Phase 2 `character.bin` was restored and
verified as
`CB44CF23A4DBD4BB3F2B2EAD1D2CE7E2552A8703D4B46150F8745E97053C0C9F`;
`main.bin` remained
`8306E10A1AA1619B6F28F78868E7B8887D8B918E990917F60BC883C31EE259B8`.
Neither candidate reached VS/jab acceptance, neither produced an exception,
and the model/runtime crash budget remains unconsumed. The Phase 3B gate is
**not passed** and Phase 4 was not started.

## Stage 1 coordinate-space derivation (2026-08-22)

Candidate 3 tests one hypothesis: **the imported vertex coordinate conversion
and Mewtwo bind hierarchy are internally consistent, and flat primitive colors
will expose geometry placement without texture/material state as a confounder.**
Compared with candidate 2, it removes all six texture payloads and every
texture/tile/load command, disables texturing and lighting, and assigns one
self-contained primitive color to each populated destination part. Geometry,
partition, hierarchy, animation, and gameplay data are unchanged. Expected
visible result: contiguous purple body with red/yellow/cyan/magenta arm
sections meeting at the source shoulder and moving as one chain during Jab 1.

The model-space source convention is `(-SMD.x, SMD.z, SMD.y) * 5`. For each
destination part, the script builds the native local descriptor matrix as
`T * Rz * Ry * Rx * S`, accumulates it through the documented native parent
order, removes unchanged part 0 from the accumulated matrix, and applies the
inverse to source vertices. Encoded signed-16 local positions are then
reapplied through the same cumulative bind. Maximum component error must be at
most one model unit; candidate 3 measured at most `0.500000`.

Matrices below are row-major affine matrices. Bounds are `X / Y / Z` min-max:

```text
part 1
 local      [1 0 0 0; 0 1 0 19.582279; 0 0 1 -3.034922; 0 0 0 1]
 cumulative [1 0 0 0; 0 1 0 19.582279; 0 0 1 -3.034922; 0 0 0 1]
 inverse    [1 0 0 0; 0 1 0 -19.582279; 0 0 1 3.034922; 0 0 0 1]
 source     -126.899995..150.622340 / -0.982645..338.168220 / -231.893540..154.011785
 local      -127..151 / -21..319 / -229..157
 rebuilt    -127.000000..151.000000 / -1.417721..338.582279 / -232.034922..153.965078

part 11
 local      [0 0 1 -90; -1 0 0 101.905289; 0 -1 0 -21.405771; 0 0 0 1]
 cumulative [0 0 1 -90; -1 0 0 121.487568; 0 -1 0 -24.440693; 0 0 0 1]
 inverse    [0 -1 0 121.487564; 0 0 -1 -24.440654; 1 0 0 90.000016; 0 0 0 1]
 source     -121.049995..-92.700005 / 118.776195..230.109750 / -61.632130..3.058520
 local      -109..3 / -27..37 / -31..-3
 rebuilt    -121.000008..-92.999980 / 118.487569..230.487568 / -61.440694..2.559302

part 12
 local      [0 0 1 0; 0 1 0 0; -1 0 0 0; 0 0 0 1]
 cumulative [-1 0 0 -90; 0 0 -1 121.487568; 0 -1 0 -24.440693; 0 0 0 1]
 inverse    [-1 0 0 -90.000021; 0 0 -1 -24.440654; 0 -1 0 121.487560; 0 0 0 1]
 source     -142.200005..-102.150000 / 98.579025..216.680755 / -56.575210..3.058520
 local      12..52 / -27..32 / -95..23
 rebuilt    -142.000004..-101.999978 / 98.487571..216.487570 / -56.440698..2.559301

part 13
 local      [1 0 0 100; 0 1 0 0; 0 0 1 -0.000029; 0 0 0 1]
 cumulative [-1 0 0 -190; 0 0 -1 121.487606; 0 -1 0 -24.440736; 0 0 0 1]
 inverse    [-1 0 0 -190.000021; 0 0 -1 -24.440654; 0 -1 0 121.487589; 0 0 0 1]
 source     -150.750000..-104.399995 / 95.873755..182.313195 / -54.667750..3.058520
 local      -86..-39 / -27..30 / -61..26
 rebuilt    -150.999995..-104.000009 / 95.487601..182.487601 / -54.440702..2.559301

part 14
 local      [1 0 0 85; 0 1 0 0; 0 0 1 0; 0 0 0 1]
 cumulative [-1 0 0 -275; 0 0 -1 121.487613; 0 -1 0 -24.440773; 0 0 0 1]
 inverse    [-1 0 0 -275.000021; 0 0 -1 -24.440654; 0 -1 0 121.487589; 0 0 0 1]
 source     -150.750000..-120.600005 / 95.873755..182.313195 / -53.873905..0.884090
 local      -154..-124 / -25..29 / -61..26
 rebuilt    -150.999997..-120.999985 / 95.487601..182.487601 / -53.440707..0.559293
```

The full machine-generated report is
`artifacts/phase3b-coordinate-report.md`. Static reconstruction passed before
any candidate-3 ROM build.

Before any edit, `python scripts/inspect_mewtwo_jab_slice.py` completed
successfully. It reproduced the exact Phase 2 resource hashes and native Jab 1
hash above, asserted 32 created descriptor joints beneath TopN, reproduced the
documented parent order, and resolved the same five intended geometry owners.
`src/InputDelay.asm` and `smashremix/src/InputDelay.asm` also both hashed to
`A7BF31D8878F167F6038B6847D9A2F455515E92D619D2F78A7E4752CFE4F80D6`.

The mandatory fresh focused build then exited 1 before fighter injection. The
appender failed while deleting its disposable build tree:

```text
PermissionError: [WinError 5] Access is denied:
build\ssb-decomp-re\.git\objects\pack\pack-e96df310763fddcfc0a34ee98be7332d3be40a74.idx
```

The complete captured build streams are
`artifacts/agent-workflow/build-Gengar.stdout.log` and
`artifacts/agent-workflow/build-Gengar.stderr.log`. Because this mandatory
baseline failed, no basic VS reproduction was attempted, no current fighter ID
was reported, and the pre-existing ROM was rejected as stale evidence. The
post-failure resource hashes remained:

```text
main.bin      8306E10A1AA1619B6F28F78868E7B8887D8B918E990917F60BC883C31EE259B8
character.bin CB44CF23A4DBD4BB3F2B2EAD1D2CE7E2552A8703D4B46150F8745E97053C0C9F
Jab 1 0xBEE  8CCCA28B8CE06B56D7F1778521DCF2F6D8730F2B92BE651372D2E2837C338E2E
```

No candidate binary or conversion script exists, so there are no candidate
hashes, modified pointers, candidate relocation/display-list audits, runtime
screenshots, or crash attempts to report. The Phase 3B vertical-slice gate is
**not passed**. Model resources were not modified and Phase 4 was not started.
<!-- Runtime note: the Stage 1 flat candidate remained responsive. The body stayed at the fighter root, while the colored arm-chain sections were displaced to the far-left fighter and changed configuration during Jab 1. This rejects the assumed cumulative bind-matrix convention; it does not indicate a material or display-list failure. -->

Candidate 4 corrected that interpretation using the engine's decompiled
`syMatrixTraRotRpyRScaF` formula. The Euler order was already transpose-
equivalent; the actual mismatch was removal of unchanged part 0 from cumulative
binds while Stadium vertices remained in TopN/model space. Including part 0
changed only appended encoded vertices. Character SHA-256 is
`6584B21FDEA609BF6C17CFAE848B57AFF0EA11E84E15997E1110F509A1098E8F`;
ROM SHA-256 is
`96B1A36FB141E0CD5A754B853D57D5FC96B9AFD7BFE5087956445A17536E6434`.
The correct GENGAR slot and VS spawn were responsive, and the purple body moved
to the expected ground-relative location. Preserved Mewtwo descendants still
overdrew it, so continuity and the shoulder seam were not yet visually proven.
## Articulated Phase 3B rejection and retained findings

The body-plus-jab-arm experiment is rejected research as of 2026-08-22. It is
not the active Phase 3B implementation. Retained findings are limited to:

- Mewtwo's native hierarchy has 32 descriptors beneath TopN and the proven Jab
  1 chain is `11 -> 12 -> 13 -> 14`;
- Stadium vertices must be converted against the full cumulative TopN bind,
  including unchanged part 0; removing part 0 double-applies its runtime root
  translation;
- the direct material reconstruction was not self-contained and produced
  bright-green inherited-state rendering;
- all tested visual candidates remained responsive, so no repeated runtime
  crash signature was established.

Those findings do not authorize another articulated candidate. The active
replacement is a rigid complete-body transplant implemented by
`scripts/build_gengar_rigid_visual.py`. Articulation moves to an optional
advanced roadmap milestone after presentation, physics, and a root/body
animation-authoring loop.

## Rigid Phase 3B final audit and runtime result

`scripts/build_gengar_rigid_visual.py` deterministically copies the complete
runtime-proven Stadium payload from commit `29343c0`. The donor binary SHA-256
is `CD8DA768FA24FE76D584DCF909F016EFF080C5754BC8F2D7829D26A884513C2E`.
The complete donor is appended at `0x184E0`; its two relocation chains (616
fields total) are rebased and joined to the native chain. Only the high- and
low-detail part-1 link targets are redirected, both to donor display list
`0x1D8D8`. The first command of each of the 58 native high/low visible Mewtwo
payloads is replaced with a terminating `DF`; their descriptors, joints, and
part/link records remain structurally present.

The static audit proves both 32-entry descriptor arrays and their parent-depth
order are byte-identical, part 0 remains unchanged and display-list-free, all
appended relocation targets are in bounds and ordered, the donor root display
list terminates without cyclic calls, and all 57 reachable vertex,
texture-image, and palette dependencies resolve within the transplanted
closure. The deterministic `character.bin` is 170,384 bytes with SHA-256
`F71304B466A9340F3782F0E717739DE26F6B02BCDFF2C051D0350FB13401FDC5`.
The unchanged `main.bin` remains
`8306E10A1AA1619B6F28F78868E7B8887D8B918E990917F60BC883C31EE259B8`;
native Jab 1 remains
`8CCCA28B8CE06B56D7F1778521DCF2F6D8730F2B92BE651372D2E2837C338E2E`.

The focused build succeeded as fighter `0x4D`; ROM SHA-256 is
`1D5FC1410B624A5760D3D314A835975B541267E2498B2A118B925A2A734C2EE5`.
Project64 runtime evidence showed the correctly textured complete Gengar alone
on CSS and intact in VS. Ten repeated jabs remained responsive and increased
Mario's damage from 28% to 38%, demonstrating that the native hitbox still
connected. CPU damage interruption, movement inputs, four death/respawn
cycles, results rendering, Shadow Ball charge, Up-B, and Down-B completed
without an exception or emulator hang. The user judged the model and texture
application correct and identified only minor orientation issues. The rigid
Phase 3B milestone therefore **passes**; orientation is presentation follow-up
and articulation remains explicitly out of scope.
