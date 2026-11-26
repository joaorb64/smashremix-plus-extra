# Cú Chulainn visual redesign

Requested November 26, 2026, in two passes: establish the design, then apply it.
The three user-supplied JPGs are appearance references, not supplied meshes.

## Ownership and integration

**User feedback reopens visual work after `364c71e`.** The user finds the
figure nutcracker-like: odd arms, stiff/unappealing skirt, blockiness, and
boots that read as shin guards. The bounded visual task again owns the full
Cú source/export set; the queue coordinator reserved it while other workers
continue Mises/Rodman. Shared Git staging/commits stay with the coordinator.

Second study: natural curved/slimmer arms and wrists, softer head/jaw/eyes,
loose grey trousers with a short asymmetric green wrap inspired by photo3,
mid-calf leather boots without the long iron plates, and native interpolated
corner-color shading instead of broad face-color bands. The actual Blender
study and front/side/posed renders come before installation. All12Action bytes,
rest rig/profile, callbacks and separate weapon/shield/vehicle sources remain
protected. Candidate evidence: `artifacts/cu_chulainn/visual-anatomy-20261126/`.

The `364c71e` evidence below remains the previous accepted offline checkpoint;
the user's visual acceptance was withheld and its visual polish is reopened.

### Applied anatomy/costume refinement

The reviewed second pass is now installed. Source scene:
`a218122e4730e38770f965576856f2ac0dac820b49c33cf6ec6b075662e397d3`;
native model `08e9eda3cbc28861aacba95919cced7167feb6dd29d15301361fe31e990e0958`,
246040 bytes /6908 triangles, with a4174-triangle actor/spear/shield base.
The scene is `visual-anatomy-20261126/anatomy-v6.blend`; accepted stage is
`exports/20261126-201327-696640/staged` under Cu artifacts.

Arm/wrist/hand contours are slimmer and curved; clavicle sockets and cloth knee
joins were repaired in posed review. The head/eyes/jaw and hair are reshaped.
Loose stone-grey breeches replace the stiff skirt, with a short asymmetric
green hip cloth. Rounded mid-calf leather boots replace the long iron plates;
the hard shoulder cap is removed. Separate shield/weapon/vehicle meshes,
all12Action binaries/markers, source prop motion, rest rig/profile and runtime
callbacks remain exact.

`CuVertexRGBA` stores authored corner colors in the scene. Cu-owned serialization
adapts only native vertex bytes and explicitly enables F3DEX2 smooth shading;
the uncolored shared path remains byte-identical. The
[SDK geometry-mode definition](https://n64decomp.github.io/mk64/gbi_8h_source.html)
documents the interpolation flag. The same state is set in the colored empty-hand
variant. Actual native decoding proves all4174 base triangles' positions/RGBA
exact; four dedicated native round-trip/default/conflict/opacity checks pass.
The final shading-state correction is byte-proven to alter only17 geometry-mode
words, preserving all geometry, corner colors, clips and prior pose evidence.

Source front/side/head, casts and mounted views are reviewed. Actual packed
per-pixel depth views include walk18/run9/jump15/fall5; they use native matrices
directly, avoiding state-dependent Blender pose replay. Comparison:
`artifacts/cu_chulainn/visual-anatomy-20261126/before-after.png`.
Final ROM/runtime/HUD/CSS checks pass. Capture:
`artifacts/cu_chulainn/builds/20261126-201617-509605/`, fighter0x4D,
ROM SHA`d5a05f3e5a8ef32f4a82884649b2732d828f6c7be88391c861981ae506c07076`,
CRC001CCB2C/AE8277E9. Fifteen installed checks,17 captured checks,15 resource
matches, real constructors, exact model/HUD/six stock palettes and2048 routed
portrait pixel bytes pass. All16colored joint displays and the empty-hand
variant initialize smoothing in the actual ROM. User visual/gameplay acceptance
remains pending; this is the second delivered refinement, not user acceptance.

**Current status: visual task complete, reviewed and committed at `364c71e`.**
The queue coordinator reviewed the before/after and actual native side/cast/
mount depth-buffer views, and saved the complete matched visual checkpoint.
All requested two-pass visual work is complete offline; manual visual/gameplay
acceptance remains with the user. The bounded visual task returns Cu ownership
to the queue. Remaining hurley/shield/spear A groups and presentation are still
open queue work. No Cu worker is currently assigned while Skellington/Achilles
occupy the two rolling slots. Earlier ownership phases below are historical.

**Full Cú Chulainn ownership is released to the bounded visual task.** Root
verified and committed the signature kit at `c8e3348`; `/root/mundo` owns
Achilles and makes no further Cu edits. The visual task now owns the complete
Cu scene/exporter/provenance/tests/matched installation and scoped visual build.
The queue coordinator continues other characters and shared heavy-job turns,
without a duplicate Cu pass.

Leave the shared Git index to the queue coordinator: send the final verified
Cu file list/hash/capture here and it will commit the stable matched result.
This prevents concurrent staging with the continuing character queue.

Verified original-body capture:
`artifacts/cu_chulainn/builds/20261126-181623-377595-assembly/`, ROM SHA256
`de570aaab9e22b2d631d317a3ff5aa4bb235537d6e57367cbd1ae28ba15b460f`,
fighter0x4D, CRC0008F2B6/7BE615E8. Ten installed checks,14 compiled checks,
all15 processed resources and actual native constructor/boot checks pass.
The scene remains5613f38b…; all12Action bytes remain exact. Keep the current
runtime/config fixes from c8e3348, including distinct fighter/projectile callback
names and the full hurtbox-size address load before its native call. The visual
proof branch may now replace the original-model guard while retaining all
profile/Action/functional-prop guards. Refresh identity and capture a new ROM;
keep the original-body evidence immutable. Exact hashes and manual gates are in
`docs/cu-chulainn-validation.md`.

Earlier candidate-only ownership notes below are historical handoff stages.

The visual task owns its new helpers and ignored candidate under
`artifacts/cu_chulainn/visual-redesign-20261126/`. The signature worker has
frozen `authoring/signatures-v2.blend` and moved to Achilles. The queue
coordinator retains canonical installation and mechanics-code ownership while
finishing the original-body signature build/callback checkpoint. Do not
replace the installed package concurrently with that capture. Candidate
authoring, ignored export and review preserve the frozen input, installed
package, rig, Actions, and functional props. Heavy jobs use the existing shared
lease. No additional worker was started by the visual task. The human user
explicitly authorized cross-task coordination.

## Pass one: design target

An original heroic Irish warrior, drawing on all three supplied illustrations:

Concept sheet (built-in ImageGen):
`artifacts/cu_chulainn/visual-redesign-20261126/design-sheet.png`.
Prompt and input identities are retained beside it in `design-inputs.json`.

- Swept golden-blond hair with sculpted locks, a purposeful clean-shaven face,
  cobalt brow paint, and a blue spiral over the exposed chest/shoulder.
- Athletic bare torso with connected contours and readable chest, shoulder,
  arm and leg anatomy rather than primitive capsule assemblies.
- An emerald diagonal sash, bronze edging and round Celtic brooch; layered
  green wrap panels over a short gray underlayer and a brown leather belt.
- An asymmetric bronze shoulder cap, leather bracers, fitted iron greaves with
  bronze ridges, and wrapped brown boots. A short dark shoulder drape stays
  clear of the legs and the existing weapon/vehicle animation.
- Existing spear and round shield retain their ownership and functional
  geometry contracts. Richer shield metalwork can be layered on the unchanged
  shield; changes to projectile/spear geometry require the signature owner's
  matched export and release/hit-volume checks.
- Restrained bold ornament, five main color families, and broad material
  highlights/shadows that survive the native unlit renderer. No long cape,
  giant pauldrons, fine unreadable engraving, or monster transformation.

The generated concept is design evidence only. Inspect the actual candidate's
front/side, close-up, gameplay-distance silhouette, and posed exports before
installation. Native resource size and source/export integrity remain hard
gates. A ROM build does not establish visual or live gameplay acceptance.

## Pass two: implementation and verification

Pass one is complete: concept sheet inspected. `refine_visuals.py` implements
the design as original fitted topology with explicit baked palette shading;
`render_visuals.py` reviews raw exported RGB values without added lighting.
Both requested passes are complete offline. The strict redesign-proof branch,
matched installed source/native set, refreshed identity, scoped build and
captured native/resource/portrait verification pass. The current source and ROM
are recorded in [validation](cu-chulainn-validation.md). Only user-run emulator
and final visual acceptance remain separate.

Final capture: `artifacts/cu_chulainn/builds/20261126-182304-219749/`, fighter
0x4D, ROM SHA256
`0dab8b23ef2036b9754e986e8b744efb871c066d2ee7b38412582591de67b1a6`,
CRC001D10CC/AFF32DEE. All11 installed checks,17 captured checks,15 actual native
resource matches, real spear constructors, exact model/six-stock palette
processing and2048 routed CSS portrait pixel bytes pass. The HUD-processed
native model is244536bytes. New portrait and stock hashes are pinned in
`extra_characters/CuChulainn/visual-review.json` and checked against this scene.

### Reviewed applied candidate, 18:16 UTC

- Source: `artifacts/cu_chulainn/visual-redesign-20261126/visual-v5.blend`, SHA256
  `057af6925707c109bf19fa9803c184f84140f796cd40a9a7d96b8214bbc96ae2`.
- Native stage: `artifacts/cu_chulainn/exports/20261126-181302-158320/staged`.
  Model 244256 bytes / 6216 total triangles, SHA256
  `be50fa6f528ec23aac997b6dc41bd88b3197e04623237b2f297e5d4c748e5e68`.
  Actor/spear/shield base is 3510 triangles (historical baseline was 1416).
- Source front/side/head/three-quarter, spear cast, sword rise, mounted poses
  and 32 actual inherited native samples reviewed. Inherited matrix parity
  error is at most 0.0001526 native units. No new obvious limb gaps.
- Actual packed displays independently decoded and rendered with per-pixel
  depth and raw vertex colors in `v5/native-zbuffer/`. Average-face-depth
  painter plots are superseded for layered costume acceptance.
- All twelve actor Action binaries/markers, the native profile/rest rig,
  functional props, and retained horse/wheel source Actions remain exact.
  Proof: `v5/authoring.json`; strict helper: `validate_visual_revision.py`.
- All eight full-cloud held-to-thrown scale/facing checks pass. Vehicle body
  coverage maximum is -1.2934 native units; floor min is -0.25; worst actual
  mounted boot/deck error is 0.93061 native units (bound 5).
- Comparison: `artifacts/cu_chulainn/visual-redesign-20261126/before-after.png`.
  Motion studies: `spear-study.gif`, `sword-study.gif`. Concept is generated
  design evidence, while all model topology and material shading are authored
  in this repository; no acquired human mesh/game rip is claimed.

## Signature-owner frozen-kit handoff

18:20 UTC: signature checkpoint `c8e3348` is saved. Capture
`builds/20261126-181623-377595-assembly/` passes all 17 compiled/data checks,
resource/constructor checks and boot/CRC. The queue worker is on Achilles,
and no Cú heavy job remains. The visual task now claims the complete Cú
source/export/installation set for its final integration and scoped build;
the queue coordinator was notified. Frozen capture and mechanics ASM remain
unchanged. Canonical ownership returns after the visual checkpoint.

17:59 UTC: the signature worker has stopped Cú edits and is now researching
Achilles. This visual task claims the isolated visual candidate from the exact
frozen scene below; canonical package installation remains reserved for the
queue coordinator's signature build/checkpoint. Candidate authoring changes
only the new ignored file, preserving the frozen input and installed package.

**Candidate-only ownership is released to the bounded visual task now.**
The queue worker has frozen all Cu implementation and stops Cu edits; its slot
refills with Achilles after this source checkpoint. Root owns the installed
frozen kit's captured build/runtime verification and any concrete test fixes.
The visual task may apply its helper only to a fresh ignored candidate based on
the exact scene below while that capture runs. It must preserve all existing
Actions/rest/functional props, and must not install or mutate canonical package,
pipeline or tests until root records the captured result/full ownership release.
This allows candidate authoring and immutable installed-kit verification to
overlap without two character workers editing the matched set.

Final reviewed stage is
`artifacts/cu_chulainn/exports/20261126-175415-791688/staged`; all22 matched
files are installed, and actual packed front/side/horse phases and both-facing
spear views are reviewed. Both strict leading-volume guards, exact eight iron
head-face attribution, full held/thrown cloud parity and native map-diamond
coverage pass. Full canonical ownership remains pending captured runtime tests.

The complete contract and current verification status are recorded in
[cu-chulainn-validation.md](cu-chulainn-validation.md). The coordinator must
finish the exact corrected stage/native review/captured build checkpoint and
explicitly release Cu ownership before this visual task replaces the canonical
matched set. The queue worker then moves to Achilles and stops Cu edits.

Use `artifacts/cu_chulainn/authoring/signatures-v2.blend` (416538bytes), SHA256
`5613f38ba16c4746473aeaf12cfae348ed7618046cf92436219c7d7aebc01e9b`.
The canonical installed copy must match that source at handoff. It contains the
recorded original warrior, original spear/shield, charge-only same-surface lance
axial1.30, original Cruadin sword, actual sourced two-horse/two-wheel prop, source
horse rigs/Run and wheel clips, original idle plus11signature actor Actions.

Keep `HumanoidRig`'s26native rest bones/profile exact. The source horse rigs
are separate retained assets, not compatibility-profile joints. Preserve all12
native Action bytes and markers; exact hashes are in the source-manifest and
`artifacts/cu_chulainn/authoring/signatures-v2/lance-refinement.json`. Native
root engine4 and hand.R engine16 anchor the baked vehicle and weapon variants;
the full hidden-part contract, including engine29, remains unchanged.

The kit has physical NeutralB Gae Bulg, mounted DownB startup/show6/charge/
vulnerable dismount/hide8, and UpB sword launch5/hit7-20/helpless landing.
Source prop visibility is action-timed by `render_signatures.py`. The original
spear, charge lance and sword have distinct hand variants. Do not merge or
discard reference/prop meshes or change their rigid ownership as a side effect
of body authoring. Canonical source output, main/model,12animation binaries,
spear.bin, moves_data, residency request lists and source manifests install as
one complete22file set. Routine export uses the saved source and never reauthors.

The frozen original-body model at handoff was4082triangles/173624bytes, SHA256
`8d709359c47ddb08cbd40a1b464e5e532c5fa522ac44eb0fcfaa4f2ac032da3c`;
working budget256000bytes, hard relocation limit0x3FFFC. Spear attributes and
pointer offsets are generated from actual packed geometry; a redesigned body
must regenerate the entire matched set and re-run held-to-thrown scale/facing,
native map diamond, vehicle coverage, actual decoded boot/deck and callbacks.

The implemented exporter retains the reconstruction guard and adds a strict
redesign proof with historical actor/model lineage. Profile/Action/weapon/vehicle
guards remain hard; body/hand variants and contact bounds are derived from the
actual new mesh. The historical1416triangle baseline and new3510triangle base
are recorded separately. Final source/native ROM status and manual gameplay
gates remain separate in the validation document.
