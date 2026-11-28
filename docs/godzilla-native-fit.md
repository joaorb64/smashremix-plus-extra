# Godzilla native fit study

The selected body is the supplied *Godzilla Unleashed: Double Smash* DS
model. The original editable source preserves all 32 source joints, 1,094
vertices, 600 faces, rigid source weights, UVs and the original 64×64 diffuse.
It is not yet an installed fighter. Mechagodzilla still needs its own source;
[the separate skin scout](godzilla-mechagodzilla-source.md) records the checked
DS listing and current acquisition blocker.

The original DAE SHA256 is
`8e42dd6db213df294277944054cf264b0f4e0fd68b8418a31831793fff46ae8a`;
the diffuse SHA256 is
`95ecd6b37a7de721f1b209387bd69bf906cba989b4453affe02174f4a381dacc`.
Source import and provenance are in `scripts/godzilla/import_source.py` and
`docs/giant-fighter-source-scout.md`.

## Native contract and corrected fit

The matched native Giga Bowser donor is File A80/A81, 28 body joints and the
Yoshi engine ABI. The donor is a reference for native structure and inherited
motion; it does not replace the selected DS body. Godzilla's original32 rig
remains an untouched reference beside a separate native duplicate.

The first rest-fit study preserved the neutral silhouette but put the knee
translations 35.7% off the native positive X axis. The native slope solver
requires a coincident thigh/hip pair and knees/ankles along positive X. The
translation-only V1 bank/shield helpers are retained studies and must not be
used with the corrected fit.

`prepare_axis_fit.py` changes only the world axes of joints17/18/19 and
22/23/24. It preserves all neutral joint pivots, the complete source surface,
original32 reference and the previous fit's helper transforms. The later
native-donor comparison exposed a helper precision error, described below.
Actual V2 proof
in `artifacts/godzilla/native-axis-fit-v2/native-fit-study.json` reports:

- 600 faces/1,094 source vertices preserved; neutral vertex error1.54e-5 source units.
- Knee/ankle off-axis residual at most7.11e-15 native units.
- Existing native leg detector accepts game joint IDs26/21. Own shin lengths
  are82.4344/82.4347; the documented0.925 default gives76.252 for both attributes.
- Candidate SHA256
  `722cecbfe775c0cbc8bbacd58e0ba88eef1ca2b7ed8f09cb9de5bcee5bfb214e`.

The coordinator inspected the corrected front and side. This accepts the
neutral fit for motion retargeting; native animation, source Action and
gameplay acceptance remain pending.

## Native helper precision revision

The first axis-bank attempt stopped before writing output: helpers 5 and 14
had inherited local translation errors of about 0.0000303 and 0.0000237 native
units. The original 0.00002 guard remained unchanged. These were already small
world/inverse-world roundtrip losses in the first fit, not a missing resource.

`repair_native_helpers.py` produced a separate V3 scene/profile. It copies
the original native 36 stored TRS bytes for helpers 5, 14 and 27 directly,
recomputing only their own world frames beneath their preserved parents.
These helpers have no children or source-owned surfaces. All other 25 native
profile rows and Blender bones, the source32 reference, all600 faces/1,094
vertices, UVs, materials and weights remain exact against V2. Candidate SHA256
is `339ebbd0af2425db057273ef821dfb6d4ce594b9b68e60d509433772abfc6f15`;
profile SHA256 is
`58cf86f343cdf0dd9c87217328e06b129997b198a32c1747f08ea0b8eb99b424`.
The coordinator inspected V3 front/side and retained the selected DS silhouette.

The executed repair helper's reported126 discrepancy was a **measurement-unit
error**, not Float32 loss. Its measurement multiplied the whole Blender bone
frame by the fourfold point conversion, leaving basis columns length4. A rigid
native frame transforms origins by C and axes by C/4. The separate read-only
`measure_native_frames.py` receipt reproduces the wrong measurement and checks
all28 corrected frames and all25 unchanged nonhelpers. Correct helper scene
differences are 0.00000854, 0.00003488 and 0.00000575 native units for 5/14/27.
Helper14's Blender representation remains above the native guard and is
explicitly reported. Its authoritative stored native TRS is exact, with guard
error zero for all three helpers; native export must use those fields rather
than rederive them from Blender world matrices.

The original V3 scene/profile and invalid metric are preserved. The proper
measurement receipt is `native-axis-fit-v3/native-frame-measurement-v1.json`,
SHA256 `18e0ffaeef147514162bc18408e1689cc34393b93bbb174755b9356a9d6cd070`.
The V3 bank retry readiness is `axis-v3-ready-v1/readiness.json`, SHA256
`475f6cc6de227e1d611ac17bfcfdd3b49c6cb14f7f5835b4f081e2ff16a43775`.
It pins the corrected receipt, original156 nonzero resources and unchanged
bank guard/writer helpers. Motion retarget, shield and own-model execution
remain pending; the old failed bank attempts remain intact.

A read-only neutral size comparison gives native dimensions
409.313 by408.563 by647.474 for the own DS body, versus
375.879 by544.223 by681.586 for the donor's high-detail body. At the same
provisional Size2.5, own standing height is approximately1,021.41 native world
units, 75.07% of the donor's; length is94.995%. This is a scale reference,
not gameplay, camera, hurtbox or animation acceptance.

## Exact source texture conversion

`prepare_textures.py` uses the existing native material encoder. It assigns
524 faces to a64×64 CI4 body atlas and76 faces to the original lower32-row
CI8 detail crop. Both texel payloads are2,048 bytes; palettes are32/64 bytes.
The detail UV mapping preserves native ST by an exact constant32-row offset.
No face or skin vertex is split, and the original UV layer/PNG remain intact.
The body atlas replaces only pixels outside every body face's conservative,
repeating sampled UV box.

V1 produced its native payloads but could not serialize NumPy palette scalars
in the report. V2 changes report scalars to ordinary integers and keeps every
pixel/palette/UV guard. Actual texture V2 proof passed94,453 native texel
comparisons with no palette reduction or new vertices. Its SHA256 is
`59de8949bdaf4bb9a6ee954f3732e78c52c772eff249d0de46998d80df3d3fb4`.

## Complete inherited bank and visible forms

The actual native bank contains208 parameter rows,234 action rows,15 menu
rows and156 nonzero File/flag resources. One additional File0 descriptor is
used by12 action rows and menu7. Direct captured engine words at800E7584–75B4
prove File0 skips the loader, clears `fp.figatree`, then skips body animation
when NULL. `native-bank-v1/file-zero-engine-proof.json` records the exact rows,
callbacks, native words and local primary source. Those descriptors remain
unchanged; a missing nonzero resource remains a failure.

`retarget_axis_bank.py` retargets body rest-relative rotations and
length-scaled translation displacement using the existing native writers.
Hidden/control/item-helper programs are carried with relocation only; two
actual playback cycles are checked. `retarget_axis_shield.py` separately
handles the actual A77 shield lookup/eight sectors through `shieldpose.py`.
These two jobs are prepared, not qualified by the neutral fit.

The material source/model exporter drafts require the matched axis bank and
shield. The planned native model replaces both detail levels, all four head
variant entries, hidden helper5's old visible DL and every electric table
slot with own source assets. It keeps source-derived hurtboxes/ECB and checks
all600 faces through the actual32-slot cache in body/LOD/electric forms.
Three-owner seams use the explicit existing `max_triangle_joints=3` opt-in;
the normal two-owner importer default remains unchanged.

Giga Bowser's actual entry hook skips the Clown Copter loader
(`GBowser.asm` uses8013DD68). A future Godzilla package must preserve that
role while copying the compatible native callback/bank contract. Raw Yoshi
motions with the fitted giant skeleton are insufficient. Source Actions,
fractional surface review, native special callbacks, sprite presentation,
scoped build and manual gameplay still remain.

The preserved V2 snapshots remain at `axis-v2-ready-v1`; current V3 inputs and
sequential job argv are at `artifacts/godzilla/axis-v3-ready-v1/readiness.json`.
Run each job
through the coordinator's existing heavy-resource lease, never nested.

The first actual V3 bank attempt failed after writing42 preserved animation
binaries. The unchanged two-cycle guard rejected File09DA, body1, frame17:
rotation-matrix error0.8663830619096174, translation error0.0000457763671875,
scale error2.954080091654987e-9. The direct stderr is preserved in
`artifacts/godzilla/root-axis-bank-v3-job-v1/child.stderr.log`; the partial
`native-axis-bank-v3` output is not an accepted bank. The frozen executed
retarget helper remains unchanged while its actual encoding/loop behavior
is diagnosed. No rotation tolerance has been widened.

The concrete09DA failure was an Euler loop-entry mismatch. The original
native16 script loops to its initial STEP; the generic linear writer loops
past that STEP. A transported full turn ended on the equivalent -2pi branch,
then interpolated into the next cycle's first key incorrectly. The separate
`retarget_axis_bank_v4.py` resets only closed full-turn loops whose actual
original entry replays its initial STEP. It requires first/final physical
TRS agreement within1e-6 and retains all original two-cycle guards. The shared
writer, executed V3 helper and partial42-file attempt remain unchanged.

The actual V4 bank passed all156 nonzero resources in120.5 seconds. The saved
bank SHA256 is `bbd89be34ce99e2b5cd3bf2c4ab957016b8580f6389d6f6f3a24f60f025c4cfd`.
Maximum two-cycle errors are0.0020600340 rotation-matrix,0.125 translation and
0.0001175492 scale, within the unchanged0.0021/0.131/0.00014 bounds. Independent
read-only review verified all156 output hashes, every normalized original
program blob,114 original helper/control script pointers, all208 parameter,
234 action and15 menu rows and the unchanged File0 descriptor.

`artifacts/godzilla/post-bank-v4-ready-v1/readiness.json` pins the actual bank
and the next unchanged shield, material-source and model jobs. This accepts
the integer inherited-motion bank only. Exact fractional command sampling,
all600-face surface errors, editable inherited Actions, timed source/packed
previews, native callbacks, package/build and manual gameplay remain pending.

The fractional09DA witness then exposed a genuine STEP→LINEAR mismatch at
frame0.75 (rotation error0.2902). Character-local `retarget_step_bank_v5.py`
preserves finite native16 STEP-only programs, plus closed loops that actually
reset their initial STEP. Truly interpolated and native32 programs retain
their existing paths. The witness passed141 quarter samples without changing
bounds; the full156 bank passed in129.2 seconds, receipt
`b6d504e1a56f3af3aa3dc1829f51b6de0f355dfd5a85f67c138693253c74da53`.
All original parameter/action/menu rows, helper programs and File0 remain exact.
This accepts the bank's integer guards and the bounded fractional witness,
not full moving surfaces.

Actual V5 material-source export passed in25.3 seconds, preserving the original
1094 vertices/600 faces,32-joint reference, original UVs and weights. The own
shield job passed in5.1 seconds over81450 observations. Actual native model
export then failed at joint1→2: too many shared vertices. No completed model
or full600-face quarter acceptance is claimed. Read-only cache inventory finds
36 raw corner keys,30 distinct native wedges and17 positions at that boundary;
30 still exceeds the23 retained slots available beside the existing9-slot
scratch minimum. Duplicate elimination alone cannot fix it. The original
reference remains intact while a supported reload or separately labeled local
source-derived seam candidate is investigated. Shared cache limits and the
three protected helper programs remain unchanged.

The separate read-only reload plan now passes all600 source faces exactly once
over64 parent/current contexts, using156 retained vertex loads and at most23
retained slots beside the unchanged nine scratch slots. Root independently
reconciled actual source geometry and every face multiplicity with the saved
plan `cache-reload-plan-v2/cache-plan.json` SHAef20d80c; executed helper
`plan_native_reload_v2.py` SHAc3e019de is preserved. Four hypothetical aliases
retain the original frame indices rather than reducing the selected mesh.
This accepts a cache schedule only. Actual model emission/independent GBI
decode, procedural TRS, NULL-slot clock parity, part-hide/preload contexts,
matched Main/forms and native constructor/display remain pending. In
particular, hiding a preload-bearing source part can invalidate visible
descendants; the initial alias-only display draft is unqualified for that case.

Actual normal-model emission now passes in 0.9 seconds, using
`emit_cache_context_study_v3.py` SHA513884d7. Its independent GBI decoder
reconciles all 600 source faces, exact positions/normals/ST/material pixels and
semantic owners, 32 descriptors, protected helpers and 23 retained/nine scratch
slots. The file is 113,796 bytes, within the unchanged 262,140-byte cap; it
retains the entire 64,064-byte donor prefix. Actual source cutout state is
present at every triangle and cleaned at drawing-list returns. Proof79217763
and character2508292c are preserved under `cache-context-emitted-v3`.

The failed V1 opaque-material assumption and V2 relocation overflow remain
archived. A bounded size diagnostic records the failed 278,916-byte proposal.
The cause was reading a lowflag1 pre/post pointer table as Gfx: its apparent
4,192-byte prologue was garbage data. V3 resolves the actual post-list first
and validates its real 64-byte state header. No cache, file or relocation bound
was relaxed, and no donor-container rewrite was needed. This is an uninstalled
character-data study. Native visibility testing first stopped at a malformed
BASS harness scope before native execution; its bounded harness retry is next.
Matched Main/forms, full clock/procedural/visibility proofs, moving surfaces,
lighting views, build/heap and gameplay remain pending.

The native visibility diagnostic subsequently passed in1.2 seconds with the
complete600-face normal control and three actual counterexamples: source-part
NULL/NOTEXTURE each lose four visible faces; HIDDEN16 misowns twelve despite
retaining the expected face count. Proof63ad0ba3 under
`visibility-counterexample-v3` keeps `runtime_qualified=false`. The revised
logical-visibility196 study remains unexecuted. It supplies all32 DObjs with
static parents, and therefore cannot establish functional-fighter construction.

Actual donor ABI inspection finds26 setup parts among28 original descriptors:
helper5/gamejoint9 and helper27/gamejoint31 exist only when their respective
hidden-part motion bits are enabled. TransN/XRotN/YRotN alter the root tree;
native SetStatus also detaches TransN after loading its script. The preserved
`native-gbowser-v1/manifest.json` and primary `ftmain.c` define those contracts.
The current full32/static-parent display guard would fall back for absent
helpers or dynamic root parents. Do not force node creation, alter motion flags,
or substitute stock body parts to make that guard pass. Native all156 loading,
original/NULL-alias clock parity and later display integration must use each
actual flag-dependent tree. Foot IK, hurtbox/item/hidden-part behavior, matched
Main/forms and full fractional surfaces remain independent pending gates.

The static32 alias-bank expansion passed in2.0 seconds, proofa08bc0ca. All156
files retain every original program, relative LOOP, parser order and File0
route; each appends four true NULL slots and16 bytes. This is static parity,
not native clock or constructor acceptance. The actual12-resource/628-sample
loader smoke remains queued; full156/14942 samples require smoke review.

Actual constructorV1 stopped at0.8s on nativePC800092A8 reading the unmapped
resident AOBJ_ANIM_NULL literal8003DD74 (FF7FFFFF). Its failure and frozen
helpers are preserved. SeparateV2 readinesse422c7df adds only that four-byte
actual ROM mapping and counts semantic interpreter steps once for observation.
The native constructor, trig/matrix, flags, setup masks, animlock and missing
alias behavior stay intact. V2 is queued through the shared lease, not yet
accepted; it will measure four28/32 hi/lo cases and132 hidden-part transitions.
