# Dragonite original-source and native plan

The selected Wii U stage source is preserved in
`artifacts/giants/supplied-20261127/Dragonite`. Actual source import passed in
24.0 seconds and saved `source-rig-v1/dragonite-source-rig.blend` (SHA256
`1e3995915b75b33c5c36f10d5702c80d234e616c39aa83dbf65f98790623d8cb`).
Its saved/read-back proof retains all27 source joints,24 weighted owners,
785 vertices,1554 faces, original normals, UVs, rigid weights and the original
512-pixel diffuse. Source rest-vertex error is1.9661e-6; oriented triangle
positions match the supplied OBJ at1e-4. Source units remain unchanged.

The coordinator personally reviewed front, side and both quarter views.
The selected orange body, cream belly, green wing membranes, face, antennae,
claws and long tail remain connected. The explicit source-only review is at
`source-rig-v1/root-source-visual-review-v1.json`. Native fitting, motion,
cache/GPU behavior and gameplay have not been accepted.

The proposed native carrier uses the actual Giga Bowser/Yoshi ABI with an
own32-joint mapping. Removing two unweighted clavicle frames could make room
for the neck, two antennae, two wings and third tail frame. All27 original
source joints remain in the editable reference. Any runtime frame removal
requires transported motion and measured geometry; hard-coded Bowser special
joint callbacks cannot be copied unchanged.

`scripts/dragonite/plan_native_textures.py` is prepared for an exact native
pixel/TMEM/file-budget measurement. Its masked global-ST route uses64x32
storage with62x30 content and a transparent border, repeating complete source
triangles across intersected tiles without inventing skin vertices. The
original512 image and UVs remain authoritative. The262140-byte native model
cap,32-slot vertex cache and full-motion wing/tail surface checks remain
requirements. If the measured exact route cannot fit, a separate explicitly
labeled lower-resolution native candidate is authorized for visual review,
with changed pixels quantified and the original source untouched.

The first actual exact-texture plan failed because neighboring repeat islands
plus its positive tile bias exceeded signed16 ST. V2 preserves each complete
triangle's original UVs and1/32-texel quantization, subtracting one common
integer512 period from that triangle. All1554 triangles retain their exact
ST deltas and fit the measured[4,508] normalized island; vertices are never
wrapped independently. The original failed helper and evidence are preserved.

Actual `plan_native_textures_v2.py` passed in6.6 seconds:177751 exact original
native5551 cell comparisons,152 tiles (79 CI4/73 CI8),239232 texture/palette
bytes and3339 complete-triangle passes. Plan SHA256:
`53e6a4261bda49c41fe1cc9b21f525bc92e952e09d5adc59ce50c6d06fbd6804`.
This is material/TMEM evidence; the complete model does not fit this route.
Even deduplicating identical payloads leaves239104 bytes. Its1127 distinct
quantized global-ST pairs require at least18032 vertex bytes, and3339 passes
need at least13360 triangle-command bytes. The resulting lower bound270496
exceeds262140 by8356 bytes before load/setup/descriptor/carrier costs.

That bound applies to this measured masked/global-ST route. A separate
source-derived lower-resolution runtime texture study is next; its altered
native pixels require quantified error and front/side/full-motion review.
The original512 texture, source UVs and editable27-joint reference stay intact.

The separate `plan_runtime_texture256.py` candidate passed in 2.7 seconds.
It applies a deterministic 2×2 BOX average, then native5551 conversion. Its
44 tiles (33 CI8, 11 CI4) use 83168 texture/palette bytes and 2343 complete
triangle passes. The original geometry, UVs and rigid source skin are exact.
Against 177751 reachable original512 texel centers, 23571 native pixels change
(13.26%); alpha never changes. Mean RGB5 errors are 0.166/0.174/0.166 and
maximum errors are 14/14/14. These are explicit source-resolution changes,
not a claim of exact original pixels.

`preview_runtime_texture256.py` passed in 24.5 seconds and saved a separate
candidate scene retaining the packed original512 reference. The coordinator
personally inspected front, side and both quarter images; face, wings,
antennae, claws and tail remain readable. Color banding on the body and leg
gradient is recorded. Review receipt `84f1a2400066ac024b3a94d0f2b9a4027bd86fc1967b6d87cc32c8bcc37940f2`
permits preparing native fit/cache studies only. The candidate is not adopted;
full native file size, moving surfaces, UV edges, lighting and GPU/gameplay
review remain pending. Evidence is in `artifacts/dragonite/runtime-texture256-v1`
and `runtime-texture256-preview-v1`.

The actual native32 neutral fit passed in25.2 seconds, keeping all24 weighted
source owners,785 vertices and1554 faces. Only the two unweighted clavicle
carriers are removed from the separate runtime mapping; the full27-joint
authoring reference stays intact. Saved neutral vertex error is1.91572e-6
source units. Native helpers5/14/27 retain their authoritative local contract;
Blender Float32 readback is reported separately. The actual selected body
height supplies a reversible default Size2.5, without adopting Bowser limb
callbacks or historical absolute motion. Proof31e2ece6 and all four newly
rendered views were reviewed by the coordinator. This accepts bounded motion
and cache studies only; the separate candidate is uninstalled and has no
exported/native fighter, animation bank, full-file budget or GPU acceptance.
Evidence: `artifacts/dragonite/native32-fit-v1`.

The next unexecuted source pass is an original96-tick Idle and48-tick grounded
Walk. It relaxes the supplied outstretched arms, keeps the source's open finger
geometry and adds restrained breathing, wing/antenna/tail motion. The Walk uses
the actual own hip/knee/ankle pivots and measured rigid two-link lengths, with
24-native-unit stride and8-unit swing lift. A proposed1-native-unit-per-tick
world travel is used only to measure support-foot planting; no game physics or
walk callback has been installed. All27 original reference joints,24 separate
weighted owners,785 vertices,1554 faces, UVs, original512 image and separately
reviewed256 candidate remain protected.

The32-frame descriptor and its ordinary animation array are different counts.
The actual unchanged setup/hidden masks give30 ordinary flags0 entries. Carrier
helpers5/runtime8 and27/runtime31 are absent from that ordinary traversal;
helper14/runtime15 is an exact-rest NULL slot. All three authoritative local
contracts remain unchanged. No Bowser absolute animation or callback is used.

Light target preparation covers578 quarter poses with exact model-local loop
closure and no unreachable leg target. A source-position measurement gives a
1.9597426-native maximum for the int16 position grid alone at default Size2.5;
pose/codec/sole/plant error is still unproved. The planned linear clips are8908
and7836 bytes. Their original native first-linear-block loops match two complete
periods in the existing FigaTree simulator. The earlier strict-decoder mismatch
is preserved under `motion-ready-v1`; the stored native BIN control flow is not
rewritten. A control-only analysis copy represents the equivalent initial-STEP
loop after proving identical original scalar timelines.

New character-local author, full578 audit and front/side full-loop renderer are
prepared. The audit independently compares the saved skinned source to decoded
ordinary30 animation and an int16 fitted-position study: TOTAL/motion/grounded
sole/plant/loop bounds remain2 native at Size2.5, with float rigid skin error
limited to.003. Every failed row is retained. Native-position reconstruction is
not an emitted display/cache/material/File or CPU/GPU fighter pass. Source and
decoded full previews retain every integer pose and loop endpoint; the existing
60Hz encoder omits only the duplicate loop endpoint with no extra pause.
