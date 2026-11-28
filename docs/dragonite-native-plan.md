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
