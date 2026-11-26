# Cú Chulainn visual redesign

Requested November 26, 2026, in two passes: establish the design, then apply it.
The three user-supplied JPGs are appearance references, not supplied meshes.

## Ownership and integration

This visual task is preparing its design and implementation under
`artifacts/cu_chulainn/visual-redesign-20261126/` and a separate
`scripts/cu_chulainn/refine_visuals.py`. The active queue's `/root/mundo` owns
the canonical character and complete signature source/export set. Do not
replace that set concurrently. Integrate the visual candidate only against
the signature owner's frozen scene, preserving its rig, Actions, props,
visibility contract, and matched native export. Heavy jobs use the existing
shared lease. No additional worker is being started by the visual task.

Queue coordinator acknowledged this handoff request at17:50UTC. Ownership has
not transferred yet. `/root/mundo` is completing and freezing the signature
candidate at `artifacts/cu_chulainn/authoring/signatures-v2.blend`, including
the actual spear/vehicle/sword native export and compiled lifecycle checks.
The visual task may prepare its isolated helper/design meanwhile; do not apply
body changes or export/install the character until the explicit frozen handoff
below is complete. The signature worker will then refill with Achilles, and
this bounded visual task will own Cú's entire matched source/export set.
The queue's coordinator continues shared review, commits and heavy-job scheduling.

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
Both helpers are isolated and syntax-checked, awaiting the frozen source
handoff before any scene application or export.

Pending: apply on frozen scene, inspect actual front/side/head and motion,
matched export, resource checks, scoped build and current fighter-ID capture.
User-run emulator review remains separate.

## Signature-owner frozen-kit handoff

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

The current model is4082triangles/173624bytes, SHA256
`8d709359c47ddb08cbd40a1b464e5e532c5fa522ac44eb0fcfaa4f2ac032da3c`;
working budget256000bytes, hard relocation limit0x3FFFC. Spear attributes and
pointer offsets are generated from actual packed geometry; a redesigned body
must regenerate the entire matched set and re-run held-to-thrown scale/facing,
native map diamond, vehicle coverage, actual decoded boot/deck and callbacks.

The original-body reconstruction hash guard is intentional. Replace it with a
reviewed new-visual-baseline proof for this authorized redesign, preserving the
historical original actor/model lineage. Keep profile/Action/weapon/vehicle
guards hard and re-derive body/hand variants and contact bounds from the actual
new mesh. Do not simply disable the guard or describe the redesigned actor as
the unchanged1416triangle original baseline. Final source/native ROM status and
manual gameplay gates remain separate in the validation document.
