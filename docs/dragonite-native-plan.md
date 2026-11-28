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
