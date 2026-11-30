# T. rex own foot, item and collision attribute audit

The read-only audit is
`artifacts/trex/actor-attachment-attribute-audit-v1/attachment-attribute-audit.json`
(`e8f33d8e`). It reads existing source/ownership records and one saved native
Idle0 frame, without a pose sweep, replay, Blender or native execution. The
active100-helper/263-input Size closure remains exact. Original source43,
35 skin roles,1388 vertices,2526 faces, all five guns and packets are untouched.

The current foot selectors are structurally wrong for native slope IK. In
`artifacts/zangief/research/native/mpcommon.c:376`, the right/left attributes
select a chain root. In `artifacts/achilles/research/native/ftparam.c:2497`,
800EBC0C accesses `root->child->child` and samples a point along that joint's
local+X. Native800EBD08 reads the same grandchild's translate.x as thigh length,
rotates the child in XYZ and grandchild in Z, then refreshes their transforms
(lines2551–2553,2617–2638). The root field is not the ankle or foot-end ID, and
the adjacent float is a shin-local length rather than an angle.

| Attribute/role | Current or proposed native game ID | Source role / selected ownership |
| --- | --- | --- |
| Current right foot root |26|Bone_19,26 body/toe vertices; leaf |
| Current left foot root |21|TrexRotaryR_Spin,224 right rotary vertices; leaf |
| Proposed left chain root |22|Unweighted own hip duplicate of Bone_6 |
| Left child/knee/ankle/toes |23/24/25/26|Bone_6/10/14/19;12/49/36/26 vertices |
| Proposed right chain root |27|Unweighted own hip duplicate of Bone_7 |
| Right child/knee/ankle/toes |28/29/30/31|Bone_7/11/15/23;15/46/36/26 vertices |
| Current heavy item anchor |31|Bone_23, right foot/toes |
| Current light item anchor |18|TrexRotaryL_Mount,40 left gun receiver/vent/cap/bracket vertices |
| Left/right claw anchor controls |9/16|Bone_32/33,14/11 body/claw vertices including merged source finger34/35 weights |

Both inherited foot IDs have no child in the actual saved native graph. Under
an enabled contour path they lack the required child chain; this is a static
precondition failure, not a newly executed native crash. The own chains
22→23→24→25 and27→28→29→30 are present. Their duplicate/thigh pivots coincide
and their rest knee/ankle translations follow+X. The source43 ancestry and all
exact local/cache words are in the audit. The earlier profile's full866
mathematical leg-local contract is still FALSE; a single correct saved rest
chain does not override that negative or prove locomotion/slope compatibility.

The smallest proposed foot-only Main change is four typed scalars: right27,
left22 and Float32 shin lengths1028.457275390625/1028.4576416015625 respectively.
Those lengths select the owned ankle along each knee's+X; this is a reversible
source-derived sampling choice. It does not silently adopt the generic.925
recommendation or establish a sole target. The corresponding model distances
become about257.114 world units through native TopN Size.25 once. The existing
Main and profile are not edited by this plan.

Item fields are complete matrix anchors. `ftParamGetJointID` resolves special
joint ID−2 to itemlight (`ftparam.c:534–540`). Sword afterimages use the light
anchor's world translation and matrix Y axis (`ftmain.c:4051–4066`). CapturePulled
uses the heavy anchor's matrix rotation/translation, and CatchPull locates its
swirl there (`ftcommoncapturepulled.c:19–39`, `ftcommoncatch2.c:51`). Thus these
selectors affect grabbing/capture as well as visible carried items. Attribute
338 is the thrown-status-array pointer and340 is the sprites pointer; neither
is a grip offset. No neighboring XYZ writes are safe.

A right-claw light16 and left-claw heavy9 are the smallest separate anchor
controls, not accepted item bindings. Their source Idle0 owned regions lie
around Y555–644/Z628–687, unlike inherited heavy31 at the ground-level right
foot or light18 on the shoulder gun. Existing front/side fit previews were
viewed: broad feet/toes are visible, but gun/arm overlap does not establish
an actual heavy two-hand grip. Native item/capture matrix execution, held
geometry contact/orientation, own carry/catch Actions and ownership behavior
must be measured before either selector can qualify an actor. No spare joint
or render alias is assumed free for an attachment.

ECB and ledge fields use a different unit contract. Native Size's exact compiled
adjust path, mirrored by `smashremix/src/Size.asm:267–285`, copies attribute
9C/A0/A4/A8 to FP B0/B4/B8/BC, and AC/B0 to FP C4/C8. It multiplies these by the
per-port factor1, not by own base Size.25. Primary `ftmanager.c:849–851` copies
the collision/ledge structs directly; `mpcommon.c` and `ftdisplaymain.c` use
those dimensions relative to world root position. Retained values are
top850/center425/bottom0/width400 and ledge900/1000, all unqualified world
lengths. The slope clamp31C is50 world units;320 is the retained tangent angle
30 degrees. Dividing all these values by.25 or multiplying them by.25 would
silently change their meaning. Whole-body bounds alone do not choose a useful
gameplay collision diamond or ledge reach, particularly with the long tail/guns.

The next controls should use a new own Main copy only, retaining source/rig/
packets and every unrelated attribute byte. First require exact child graph,
current local-chain contracts and unchanged native scalar/cache/NULL behavior.
No-floor, airborne, hitlag and contour-off controls should preserve the original
body/source/return bounds. Flat-floor and separately declared real slope/terrain
cases then execute actual800EBC0C/800DDF74/800EBD08 without a slope result trap
or host matrix reset. The world-height clamp and both feet's whole geometry
must be observed, not inferred from ankle points. Any source/stream leg-local
conflict stays negative rather than normalizing rest or widening a bound.
The proposed scalar fields belong in a named source/profile-to-Main writer
recipe before final serialization, using the existing typed attribute/relocation
support. They are not instructions to hand-patch a generated Main or edit the
current frozen profile. Stored source bind matrices in the audit are the
original armature-local records; source mesh bounds use the separately saved
evaluated Idle0 cloud and declared source-to-world conversion.

Light/heavy anchor consumers and collision/ledge decisions follow separately.
Their native dependencies, actual terrain/item resources and own contact/carry
sources must be frozen before execution; this audit approves no numerical
budget or native positive. Own compiled fighter identity, complete GBI/cache/
File set, full MakeFighter/Wait/damage/recycle lifecycle, installation and GPU
or manual gameplay remain pending.
