# T. rex source rig and native preparation

The selected body is the user's **Xbox 360 Avatar Marketplace — Mech Alpha
T-Rex Rideable Prop**. The current five-gun study keeps its forehead gun and
two flank guns, plus the two existing shoulder rotary additions. The source
archive, original body/UV/textures and accepted five-gun scene remain unchanged.
See [source provenance](giant-fighter-source-scout.md).

`scripts/trex/rig_armed_source.py` is a prepared, **unexecuted** source step.
Its frozen arguments and hashes are in the ignored
`artifacts/trex/source-rig-ready-v1/readiness.json`. It reconstructs the complete
original39-joint/886-vertex/1650-face reference with the original blended skin,
then reattaches that skin to an exact clone of the accepted visible1614-face
body. It retains all912 existing shoulder-cannon faces and adds separate
mount/spin authoring bones, making an editable43-bone study. It measures all
five real muzzle surfaces. Native fitting, firing, Actions and installation
remain pending; this script does not replace them with proof metadata.

The visible copy keeps the accepted OBJ-import mesh's original UVs, normals,
materials and world geometry. The complete hidden reference separately retains
the DAE surface. All1650 OBJ/DAE corner vertex IDs match, but the supplied OBJ
UV values differ from the DAE by up to0.000005. Cloning the accepted visible
mesh avoids silently changing those already reviewed pixels.

Only the copied pickup star and two baked bullets are omitted from the visible
body:26 vertices/36 faces. All remain in the complete source reference. The
visible body has860 vertices and31 positive source owners. All31 also have
some dominant vertices. Positive influence counts are235 single,257 double,
238 triple and130 quadruple; the weakest dominant weight is0.3058823.
A future rigid native approximation therefore needs actual motion/surface
comparison, including the limbs, jaw, flank guns and complete tail. A build or
three-owner triangle cache pass cannot establish that approximation's quality.

The current native carrier study is Giga Bowser's giant/Yoshi ABI metadata,
with an entirely own body and properly remapped callbacks, attributes and
animation routes. This is a plan, not a selected working native contract.
Actual body joints are limited to33 after the four engine controllers. Keeping
31 source owners and two independent rotary-spin joints alone reaches33;
that arithmetic does **not** include additional foot-IK duplicate hip frames
or compatibility helpers. Native leg/slope and item/hidden requirements must
be measured before choosing a mapping. A plausible later budget is29 source
roles plus two spin joints and two duplicated hip frames, with any two source
role merges explicitly named and their motion distortion reviewed. Measured candidates are the terminal fingers `Bone_34 -> Bone_32` and
`Bone_35 -> Bone_33`: each touches24 retained faces/10 vertices, compared
with98 faces/43 vertices per toe. Those candidates preserve the complete
foot/toe chain. No source owner merge or native joint removal has been performed. The full43-bone
editable source must remain intact whatever native mapping is accepted.

The original MTL actually uses the256x128 `_0_0.png` body image and64x32
`_3_0.png` transparent detail image. Other supplied images remain preserved.
Their nativeRGBA5551 color counts are280 and156. The whole body atlas cannot
fit a single CI8 palette without changing colors. Its sixteen64x32 tiles each
use only27–121 actual native colors, so exact per-tile CI8 storage is a concrete
lead:32768 body texel bytes and1840 unpadded palette bytes. The detail tile is
2048 CI8 texel bytes. This does not prove native UV routing, transparency,
cache/DL cost or the262140-byte model cap. Preserve all original pixels while
measuring a source-derived tile route; do not silently reduce the palette.

The actual source-rig job passed in21.2 seconds. Its editable scene is
`artifacts/trex/source-rig-v1/trex-armed-source-rig.blend`
(SHA256 `d429d315448d857fe2623502422f8494e4f9a3ac133efe73729e049724e14863`).
The saved/read-back proof preserves all39 original source joints, the complete
1650-face reference, all31 weighted owners and all2526 visible faces, including
the912 unchanged rotary-gun faces. Actual evaluated rest-vertex error is
1.19224e-7. Original visible geometry, UVs, materials and blended weights remain
exact against the accepted five-gun study.

The coordinator personally reviewed all four saved source views and accepted
the connected selected body, head, teeth, tail, legs, three source guns and two
shoulder rotaries to advance native fitting. See
`source-rig-v1/root-source-visual-review-v1.json`. This is source acceptance;
native gun motion, projectiles and gameplay remain unverified.

Next measure an own native rig, the exact material/cache/file budget,
and full-motion blended-versus-native geometry before installing a matched set.
Firing input/timing/projectile choices remain original first-pass design work;
the required five-gun identity remains explicit.

The first explicit33-frame feasibility job stopped at4.3s because its inventory
counted polygons rather than the source author's triangulated faces. The
separate V2 retains that original counting convention and records1950 actual
polygons/2526 triangles across37 visible meshes. It completed all139 finite
source pose probes in11.0s, preserving the entire43-bone source and five guns.
The approximation is rejected under the existing2-native-unit bound: maximum
rigid error20.5043 already occurs with the original35 dominant owners, while
the proposed four merges add up to8.14029 displacement in other probes. The
independent full blended analytic reference differs by at most0.0000957 native
units. Worst original-skin error is an eight-vertex tail/body blend region
(vertex379 under Bone_8 Z12 degrees), not missing gun geometry. Full source
weights, all139 rows and the explicit merge-region ledger are preserved in
`artifacts/trex/native33-feasibility-v2`. No source save, native export, donor
callback adoption or installation occurred. A source-derived segmentation or
bounded native skinning strategy is needed before this mapping can advance.
