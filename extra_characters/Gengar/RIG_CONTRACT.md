# Captain-derived Gengar rig proposal — superseded research

> **Superseded research (2026-08-18):** This mapping was designed for the
> abandoned Captain-derived articulation approach. It is not Gengar's
> authoritative production rig and must not be carried into the structural
> Mewtwo clone without a new audit and contract.

Date: 2026-08-18

Status: **human direction recorded; topology extension selected**
Basis: accepted `RUNTIME_RIG_AUDIT.md`

This document freezes the smallest conflict-free control mapping that can be
made inside the inspected 26-part hierarchy. It does not modify or authorize
modification of `main.bin`, `character.bin`, dependency lists, configuration,
animations, action tables, callbacks, move scripts, or gameplay.

## Decision summary

- `body_upper` is **omitted**. Gengar's torso is a single deforming mass; a
  second authored torso control adds manual animation work and risks pulling
  the head, arms, shield pose, and hurtboxes apart. Part 2 remains a structural
  chest/effect anchor, not a visible upper-body control.
- Part 0 becomes an empty `root_world` control. Authored body motion begins at
  part 1. This keeps gameplay/world translation distinct from squash, recoil,
  breathing, floating, and anticipation.
- The short arms use one visible arm control and one visible hand control per
  side. Captain's extra elbow/end joints remain structural or reserved.
- Parts 5 and 11 are the hand controls. This deliberately leaves part 12 fixed
  relative to the chest chain so the existing eyelid overlay does not follow
  the right hand during attacks.
- Parts 17 and 22 are the visible foot controls. Their existing lower-leg
  hurtboxes remain attached to the same transforms.
- Part 14 is the only inspected unreferenced leaf and is proposed as `jaw`.
- The existing blink remains part 12, variants 0/1, with the current command
  values and open-eye ownership unchanged.
- No conflict-free `tongue_base -> tongue_tip` chain exists. The contract is
  therefore completed by a deliberate topology extension: two dedicated,
  mouth-parented tongue joints will be added in a later explicitly assigned
  compatibility step. Their runtime indices are not assigned in this document
  because no existing index passed the safety audit.

## Human checkpoint decision

The project owner selected the dedicated-joint option on 2026-08-18:

- keep independent `tongue_base` and `tongue_tip` controls;
- do not consume or alias any current engine-owned index;
- add both controls as new joints in a later scoped compatibility step;
- parent `tongue_base` to the jaw/mouth frame and `tongue_tip` to
  `tongue_base`;
- treat the extended skeleton, hidden/skipped metadata, shield pose,
  animations, main/character resources, dependency lists, and configuration
  offsets as a new matched candidate set;
- preserve the current runtime-verified 26-part package as the rollback
  baseline until the extended candidate passes every technical gate.

This approval chooses the contract direction only. It does not authorize this
Step 2 task to edit binaries, repartition geometry, import a model, or activate
animations or gameplay code.

## Frozen conflict-free mapping

Pivots are authoring-space requirements. Exact coordinates will be measured
from the approved Blender reference during a later model-authoring step; this
step does not guess numeric coordinates.

| Runtime index | Runtime parent | Authoring name | Purpose | Geometry ownership | Required pivot | Attachment use | Status |
| ---: | ---: | --- | --- | --- | --- | --- | --- |
| 00 | root | `root_world` | Engine/world-facing root; facing and whole-rig transform | None after partition; keeper only | Existing fighter origin/ground reference | Fallback projectile origin only | **Core; never use for authored body bob/squash** |
| 01 | 00 | `body_main` | Main animated body: float, walk compression, jump anticipation, recoil, hit reactions, taunts | Main body mass excluding arms, hands, feet, jaw, tongue, and eyelid overlay | Visual center of mass, positioned so local animation cannot translate gameplay root | Primary body-effect anchor | **Core**; owns hurtbox 0 |
| 02 | 01 | `chest_anchor` | Structural child and upper attachment frame; not an animator-facing torso control | No visible geometry | Upper-center body/chest | Stable body/Teleport effect anchor | **Reserved structural**; owns hurtbox 1 and parents head/arms |
| 03 | 02 | `arm_l_socket` | Left-arm socket/orientation frame | None | Left arm emergence point | Optional left-arm effect anchor | **Reserved structural**; preserve slope/shoulder consumer |
| 04 | 03 | `arm_l` | Entire short left arm; no humanoid elbow control | Left arm | Left shoulder/arm base | Punch trail/effect origin if needed | **Core**; owns upper-arm hurtbox |
| 05 | 04 | `hand_l` | Left hand/fist articulation | Left hand | Wrist/hand center | Left grab, throw contact, and projectile-hand pose anchor | **Core**; owns lower-arm hurtbox and damage/effect-cycle reference |
| 06 | 05 | `hand_l_variant_reserved` | Preserve existing special-part machinery; no core animation control until decoded | Keeper unless a later cosmetic hand variant is approved | Existing bind pivot | None in core contract | **Reserved**; non-null special-part slot, semantics partly unknown |
| 07 | 02 | `neck_anchor` | Stable head parent | None | Base of head/neck | Mouth/head effects may inherit through jaw instead | **Reserved structural**; moving it moves head hurtbox |
| 08 | 07 | `head_anchor` | Head orientation and head hurtbox anchor; not a separate facial-expression control | Upper head/body geometry may remain with `body_main`; no independently deforming face required | Head center | Head/body damage effects | **Reserved semantic**; owns head hurtbox and damage/effect-cycle reference |
| 09 | 02 | `arm_r_socket` | Right-arm socket/orientation frame | None | Right arm emergence point | Optional right-arm effect anchor | **Reserved structural**; preserve slope/shoulder consumer |
| 10 | 09 | `arm_r` | Entire short right arm; no humanoid elbow control | Right arm | Right shoulder/arm base | Punch trail/effect origin if needed | **Core**; owns upper-arm hurtbox |
| 11 | 10 | `hand_r` | Right hand/fist articulation | Right hand | Wrist/hand center | Right grab, throw contact, and Shadow Ball hand pose anchor | **Core**; owns lower-arm hurtbox and damage/effect-cycle reference |
| 12 | 11 | `eyes_blink_variant` | Existing open/closed eyelid overlay selector | Variant 0 empty; variant 1 closed lids | Must remain coincident with face in all poses | None | **Core special part**; not a hand control; see invariant about compensating tracks |
| 13 | 12 | `item_light_attach` | Native light-item attachment | No visible anatomy | Item grip point | Light item hold/use | **Engine-reserved**; attributes `+0x33C` |
| 14 | 01 | `jaw` | Jaw open/close and mouth cavity presentation | Lower jaw/teeth geometry only | Jaw hinge at rear corners of mouth | Primary mouth-effect and root-compatible Shadow Ball spawn anchor | **Core, conditional on human approval**; only audited unreferenced leaf |
| 15 | 01 | `foot_l_socket` | Left/A-side foot socket and slope frame | None | Foot/body junction | None | **Reserved structural**; preserve slope reference |
| 16 | 15 | `foot_l_hurt_anchor` | Upper leg-A hurtbox carrier; structural spacer | None | Preserve audited bind relationship | Body/leg hit effect only | **Engine-reserved**; owns hurtbox 8 |
| 17 | 16 | `foot_l` | Entire left/A-side foot control | Left foot | Foot root where it meets body | Kick contact/effect anchor | **Core**; owns hurtbox 10 and damage/effect-cycle reference |
| 18 | 17 | `foot_l_end` | Preserve inherited chain/animation compatibility | Keeper only | Existing ankle/end pivot | None | **Reserved structural** |
| 19 | 18 | `foot_l_tip` | Preserve inherited chain endpoint | Keeper only | Existing end pivot | None | **Reserved structural** |
| 20 | 01 | `foot_r_socket` | Right/B-side foot socket and slope frame | None | Foot/body junction | None | **Reserved structural**; preserve slope reference |
| 21 | 20 | `foot_r_hurt_anchor` | Upper leg-B hurtbox carrier; structural spacer | None | Preserve audited bind relationship | Body/leg hit effect only | **Engine-reserved**; owns hurtbox 7 |
| 22 | 21 | `foot_r` | Entire right/B-side foot control | Right foot | Foot root where it meets body | Kick contact/effect anchor | **Core**; owns hurtbox 9 and damage/effect-cycle reference |
| 23 | 22 | `foot_r_end` | Preserve inherited chain/animation compatibility | Keeper only | Existing ankle/end pivot | None | **Reserved structural** |
| 24 | 23 | `foot_r_tip` | Preserve inherited chain endpoint | Keeper only | Existing end pivot | None | **Reserved structural** |
| 25 | 00 | `item_heavy_attach` | Native heavy-item attachment | No visible anatomy | Heavy-item carry point | Heavy item hold/carry | **Engine-reserved**; attributes `+0x334` |

### Controls requiring the approved topology extension

| Desired control | Status | Why no inspected-safe index can be assigned |
| --- | --- | --- |
| `tongue_base` | **New index TBD; parent `jaw` (part 14)** | No existing index is safe. The exact new index must be derived from the later candidate's inspected hierarchy, not guessed here. |
| `tongue_tip` | **New index TBD; parent new `tongue_base`** | Must form a true local chain so Blender animation does not require world-space compensation. |

Assigning tongue controls to parts 18/19 or 23/24 would make the tongue follow
a foot. Assigning them to 6/12 would make the tongue or eyelids follow a hand.
Assigning 13/25 would break item behavior. Assigning 7/8 would move the head
and its hurtbox. None is a permanent animation-authoring foundation.

## Attachment contract

Attachment points reuse transform joints and do not own visible geometry
unless stated otherwise:

| Attachment | Runtime part | Contract |
| --- | ---: | --- |
| Body effects | 02 | Stable upper-center body frame; must not contain authored body translation |
| Head/body damage effects | 08 and existing cycle joints | Preserve the audited damage/effect-cycle table |
| Mouth effects | 14 | Jaw-local mouth origin; effects must tolerate jaw rotation or use a compensated local offset |
| Shadow Ball | 14 proposed; 00 fallback | A later runtime step must prove a jaw-local spawn without changing fixed-strength behavior. Until then, retain the verified root-compatible spawn from part 00. |
| Left grab/throw contact | 05 | Left hand transform; does not activate copied grab/throw code |
| Right grab/throw contact | 11 | Right hand transform; does not activate copied grab/throw code |
| Light item | 13 | Preserve native attachment and `+4`-biased reference |
| Heavy item | 25 | Preserve native attachment and `+4`-biased reference |
| Teleport/body vanish effect | 02 | Pose/effect anchor only; Teleport remains inactive until explicitly assigned in a later step |

The presence of an attachment in this design does not activate a move,
projectile, grab, throw, Teleport, or effect callback.

## Motion coverage

- **Idle, taunts, floating:** animate `body_main`; use small counter-rotation on
  arms/feet as desired. `root_world` remains at bind translation.
- **Walk:** body squash/rock on 1, arm swings on 4/10, hand shapes on 5/11,
  foot plants on 17/22. The engine moves the fighter; the animation does not
  translate part 0 through the stage.
- **Jump and multi-jump:** anticipation/recovery on 1, feet on 17/22, arms on
  4/10. World ascent remains physics-driven through part 0.
- **Punches and grabs:** whole short arm on 4 or 10, hand on 5 or 11. Structural
  shoulder parts 3/9 may receive only compatibility/counter-rotation tracks.
- **Kicks:** whole foot on 17 or 22 while preserving hurtbox-bearing ancestors
  16/21 and slope sockets 15/20.
- **Throws:** body rotation/recoil on 1; contact poses on 5/11. No copied throw
  scripts become active as part of this contract.
- **Hit reactions and deaths:** body on 1, compatible secondary motion on
  arms/feet, head orientation on 7/8 only when its hurtbox remains aligned.
- **Shadow Ball:** hand pose on 11 and body anticipation on 1. Projectile spawn
  remains the verified root-compatible implementation until a mouth/jaw
  attachment is separately proven.
- **Teleport poses:** compress/fade pose around 1/2 without translating part 0.
  This only reserves animation behavior; it does not activate Teleport.
- **Facial expressions:** keep open eyes in body geometry and blink on part 12.
  Additional expressions should use texture/model variants where practical.
- **Tongue:** the permanent contract requires the approved new
  `jaw -> tongue_base -> tongue_tip` chain. Tongue curl, extension, recoil, and
  return are authored locally; no hand, foot, item, head-hurtbox, or blink
  transform is reused.

## Invariants

Every future animation, exporter, model patch, and runtime candidate must
preserve these rules:

1. Part 0 is `root_world`. Only engine/world placement, facing, and explicitly
   reviewed root motion may affect it. Ordinary authored animations keep its
   translation at bind values.
2. Part 1 owns visible body motion. Squash/stretch must not alter collision
   position, floor contact, or the fighter object's world coordinates.
3. Part 2 remains the chest/body-effect anchor and parent of both arms and the
   head chain. `body_upper` is not added implicitly.
4. Hurtbox-bearing transforms 1, 2, 4, 5, 8, 10, 11, 16, 17, 21, and 22 retain
   their audited semantic regions and usable pivots.
5. Slope/pose roots remain parts 3, 9, 15, and 20, with their current biased
   references unchanged unless a separately scoped matched-data update is
   approved and validated.
6. Part 12 remains the blink special part. Variant 0 is the empty overlay,
   variant 1 is closed lids, open eyes remain in body geometry, and command
   values `A0600000/1` remain valid.
7. Because part 12 is parented below the right-arm chain, every authored
   animation must include a compensating part-12 transform that keeps eyelids
   registered to the face. If that cannot be made deterministic in export,
   this mapping is rejected before production integration.
8. Part 6's existing special-part entry is preserved and treated as unknown;
   it is not reused for core anatomy until decoded.
9. Light/heavy item attachments remain parts 13/25. No visible anatomy or
   unrelated control is assigned to them.
10. Jaw part 14 may rotate locally but may not translate `body_main`, change
    gameplay position, or silently become an item joint.
11. Existing shield-pose file `0x014E` remains a required compatibility input.
    A future rig must either export a matched shield pose or prove that the
    inherited pose safely addresses all tracks.
12. Keeper parts remain present unless a later binary-format step proves that
    removing them preserves all hierarchy, skipped/withheld, animation, and
    relocation consumers.
13. No animation may assume Dedede joint ordering. Extra-jump callbacks do not
    change the Captain-derived animation contract.
14. Facial-expression variants do not alter the core hierarchy or runtime
    indices.
15. Attachment changes do not activate dormant charge, Teleport, grab/throw,
    custom action-state, or copied special code.
16. `main.bin`, `character.bin`, dependency lists, config offsets, shield pose,
    and any promoted animation bank remain a versioned matched set.

## Cosmetic additions allowed later without changing the core contract

These additions are compatible in principle, subject to normal static and
runtime validation:

- additional eye, brow, mouth, cheek, or grin texture/model variants on the
  existing face/blink mechanism;
- hand-shape variants that preserve the decoded behavior of part 6 and do not
  relocate the blink from part 12 accidentally;
- body squash, breathing, ear/spike secondary motion baked into `body_main`;
- alternate closed-eye artwork, expression timing, and blink cadence;
- cosmetic Shadow Ball glow, mouth glow, body aura, Teleport fade, hit sparks,
  and taunt effects attached to the frozen anchors;
- costume palettes and material variants that do not change geometry rooms,
  hierarchy, dependency lists, or relocation structure;
- static mouth/tongue model variants for expressions, provided they are not
  represented as the requested independently animated two-control tongue;
- animation-only counter-rotation tracks on reserved structural joints when
  required to preserve attachment or blink registration.

Not cosmetic: adding/reparenting a tongue joint, moving item attachments,
changing hurtbox joint IDs, moving the blink special part, changing shield
pose semantics, or introducing root motion. Each would change the core
contract and requires a separately assigned compatibility step.

## Acceptance and human checkpoint

What this proposal successfully accounts for:

- distinct root/world and body animation;
- deliberate omission of `body_upper`;
- practical short-arm, hand, and foot controls;
- jaw and stable body/mouth/hand/item attachment proposals;
- walking, floating, jumping, punching, kicking, grabbing, throwing, hit
  reactions, deaths, taunts, Shadow Ball poses, and future Teleport poses;
- preservation of known hurtbox, slope, effect-cycle, special-part, item, and
  shield dependencies;
- preservation of the current blink contract, subject to exported
  counter-rotation proof.

Criterion requiring later technical proof:

- independent `tongue_base` and `tongue_tip` cannot map to existing safe
  indices, so their approved new indices and all expanded-array consumers must
  be validated together before production promotion.

The human design checkpoint is **approved with option 2**: add two dedicated
tongue joints in a later explicitly assigned compatibility step. Step 2 has
successfully selected the permanent design, but its original “every control
maps to an existing inspected-safe runtime part” criterion is structurally
impossible and remains technically unestablished. It is safe to proceed only
to a separately assigned topology-extension step—not directly to production
mesh partitioning or animation integration. No runtime files were changed.

Do not resolve this by silently consuming parts 13 or 25, by making the tongue
follow a hand/foot, or by weakening runtime checks.
