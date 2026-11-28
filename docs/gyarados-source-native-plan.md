# Gyarados source and native fit study

The selected ordinary male/female source is the supplied Pokémon X/Y model.
The original male reference has2,940 vertices,5,598 faces,62 FBX bones and40
weighted source joints. Preserve its original UVs, normals, normal/shiny PNGs
and weights. The supplied Mega form remains separate and unrequested.
Existing source front/side views are under
`artifacts/giants/supplied-20261127/Gyarados/source-views-v1/`.

Primary native headers allow37 total fighter DObjs, four reserved roots and
thus33 body joints. A separate33-joint rigid-owner study can aggregate actual
source weights and fold eight secondary owners while retaining the original
62-bone/40-weight editable reference untouched. This establishes a study
contract, not native compatibility. The ready recovery helper measures the
original soft skin against the separate rigid study in body-sway, jaw and
whisker poses, retaining original source pixels and all5,598 faces.

The original33 proposal does not fit the unchanged32-slot vertex cache with
its required nine scratch slots. Tail8→Tail9 crosses68 complete wedges at60
actual source positions; the largest seam is not removable by UV/normal
welding. Central Hips branches also require30 simultaneous retained wedges.
Source-weight thresholds reduce some individual rings, but660 combined
whole-pair evaluations still leave five cache violations even after627
owner changes, some onto bones with only0.01 original weight. That proposal
is measured evidence of a failed approach and must not be adopted.

Two current runtime slots, LFeelerA3 and RFeelerA3, own no dominant vertices
or faces. A later separate study may bake each actual source A4 world pose
relative to A2 and reuse those slots as source-coincident reload helpers.
All original A3 source bones and weights remain preserved. This hypothesis
requires actual posed error measurements, native traversal/TRS evidence and
an emitted-cache round trip. It does not solve the large jaw/tail seams by
itself and is not an accepted native rig.

Actual source resolution also exceeds the one-resource texture budget before
geometry. No texture reduction, native carrier/scale, model export, runtime
animation, installed fighter or gameplay acceptance is established yet.
