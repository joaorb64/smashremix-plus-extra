# Bomberman original Jet source pass — December 7

Canonical Bomberman is the qualified265-file source53/Hero/suit set, now with
the narrow torso-state correction (ROM06ed31f7, fighter0x4D). Original Jet asset
studies remain uninstalled. This pass does not change the all28 ROM or interrupt
the user's emulator.

The existing user-local US Hero revision0 ROM hashes to
`e021ec484a88c528256dbff80617e599768b074b0918dcec081ecbf365386542`.
The named JetQuick demo chain is supported by Bomberhackers/bmhero commit
`a07c57e1ee9bd20d054a7180017d30f5aa86d70f`:
[types.h](https://github.com/Bomberhackers/bmhero/blob/a07c57e1ee9bd20d054a7180017d30f5aa86d70f/include/types.h),
[Demo_Start](https://github.com/Bomberhackers/bmhero/blob/a07c57e1ee9bd20d054a7180017d30f5aa86d70f/src/code/4DFF0.c)
and the matching native record at ROMF2DF8. The38189-byte compressed payload
expands to124800B. Source ROM and the selected normal-body assets are unchanged.

## Recovered assets

Three active components have16/21/1 nodes,14/18/1 mesh instances and
1191/512/120 source triangles. Component1 repeats two actual DL sections;
those instances must not be deduplicated into one placement. All192 source
TRS samples retain their real zero scales. The demo transform program is
T/R/S with Y/X/Z rotation order; the normal actor's different order was rejected.

The texture pass recovers10/2/1 distinct image/palette pairs. It preserves
original triangle order, signed ST and all raw vertex attributes against the
prior independent geometry receipt. CI index repack, RGBA5551 word roundtrip,
palette bounds and actual-command VTX-load/TRI BB-scale equality pass. The V3
scale check uses recorded command fetches, avoiding V2's generic-payload hook.
Source PNGs and raw image/palette bytes have individual hashes. No unsupported
segments or missing textures were replaced with stand-ins.

Source-coordinate math follows the SDK's unsigned16-bit fractional scale:
[gSPTexture reference](https://ultra64.ca/files/documentation/online-manuals/functions_reference_manual_2.0i/gsp/gSPTexture.html).
The diagnostic uses signed ST/32 times BB/65536 with nearest sampling. It does
not claim native rounding, texel-center, filtering, lighting or blending parity.
It supports only this bank's proven zero-shift/zero-origin, whole-image masks;
other states fail. Binary texture alpha and transparent-foreground depth controls
pass. Gray in these views means genuinely untextured geometry.

Actual texture recovery jobs complete0.9/0.8/0.8s. The initial fixed-camera
diagnostic completes69.5s but its all-frame bounds make moving objects too small.
The84.7s V2 diagnostic uses labelled moving inspection cameras, minimum spans,
collapsed-frame blanks and recorded framing/zero-area counts. It samples48
uniform four-tick positions, with illustrative15-sample/s playback. Original
source clock and composed demo camera are not established.

Local evidence is in `artifacts/bomberman/Jet-demo-textures-20261207-v3` and
`Jet-textured-preview-20261207-v2`. Root reviewed the texture sheet, component
front/side board and component2 timeline. The paired green120-triangle component
matches the Jet-pod reference. Component0 also contains the player and a large
separate transformation object; component1 contains tunnel/trail-like effects.
Those visual roles are not a gameplay-form1 pointer proof.

## Reversible fit and a concrete existing defect

The121.9s uninstalled CPU fit places the entire original120-triangle component2
with the explicit column-vector transform
T(0,30,-28) * Rx(-90degrees) * S(1.4), relative to torsojoint2. It does not
recenter the source pivot or mirror/skew the mesh. Native local bounds become
X[-42,42], Y[-5,46.8], Z[-60.2,-26.6]. The7.6-unit torso-box gap is not whole-body
clearance or a proven original attachment.

Four-view comparison plates and both complete53-integer-pose USP resources
(0..52, identical native bytes) are retained in
`artifacts/bomberman/Jet-source-fit-20261207-v1`. Root reviewed the full front/side
every-frame boards. The study retains the accepted body via existing basepart0,
shows the source prop only under existing Jet selectors, and leaves all265
canonical files RAW-exact. It omits the old approximate exhaust and is not an
exported candidate. Its attachment/material treatment needs further work.

The comparison exposed a separate actual export defect: old Jet variants1/2
load the Body texture but keep FC327E05/FF17FDFF, the flat primitive-color shader.
Basepart0 uses FC127E05/FF17F3FF. The CPU view correspondingly shows a white torso
during Jet deployment. The generic emitter's desired-state map does not restore
an omitted material combiner after a flat-color prop. A narrow Bomberman source
correction explicitly selects the Body's textured shader; it is being qualified
without a shared exporter edit. The existing bad variant remains the rejection
control. This is exported-state/CPU evidence, not an observed native GPU result.

Original prop untextured parts also carry actual gray, red and green light-color
programs. The texture-only diagnostic deliberately does not reconstruct them.
They must be recovered before material adoption; default gray is not final art.
The [source light setup](https://github.com/Bomberhackers/bmhero/blob/a07c57e1ee9bd20d054a7180017d30f5aa86d70f/src/boot/17930.c)
uses two directional lights and ambient. Any Smash lighting mapping will be an
explicit adaptation rather than an original Hero render claim.

## Installed torso correction and continuing source pass

The first source-property candidate targeted `BombermanBody`, which controls
the limbs. Its emitted model remained RAW-identical and failed all four active
variant/C0/C4 checks. Work GLTF then established that the42 torso triangles use
`BombermanBuckle`. This static material now explicitly restores
FC127E05/FF17F3FF. The generic exporter is unchanged.

Saved source20530dab0472dbd3d24616958bc7dac7ca435355b9a39545adba51d0426ca9cc
preserves geometry, rig,53Actions, Face and assignments. Author41.0s, two fresh
public exports89.2s (all224 payloads/manifest identical), native-data readback3.3s
and scoped build112.9s pass. Old variants remain a real four-case rejection
control. All196 packets, sprites, moves, fireball and profile are exact. Existing
565 motion evidence is inherited through this material-only chain, not rerun.

The exact new ROM is
06ed31f7c9f01b8042f11b64ca8c18c9cdbe12a61687d311df515df9f67b9bc5,
symbols7f5faa84, fighter0x4D. Seven matched runtime groups pass; native suit
readback preserves all11 Face images, five Body images and ordered286 C0
triangles. Fresh genuine local GC/File/MObj/AObj checks pass1.7s for5colors and
0->4->0 recreation. Main1904B and compiled model50044B are net unchanged by that
local check; guards pass and its heap settles802578F8. Raw source model49808B
and closure72560B grow16B. Motion/menu heap remains13776B in the matching gate.
The fixture still uses a declared12-byte kind identity, not a complete fighter.

The92.5s first aggregate retained a stale pre-suit decode and was rejected;
the corrected same-ROM asset readback passes. The native probe's fixed receipt
filename was made explicit in V9. These fixture failures and reports remain
local; they are not classified as product bugs. Successful seven-group results
were reused for this unchanged ROM rather than rerun unnecessarily.

Complete C0/C4 recovery movies57.7s contain all53 integer poses in front/side
(212 rendered views); root reviewed all four every-frame boards. Both identical
ground/air packets retain the torso's blue texture and the frame52 base reset.
This is CPU visual/event-source interpretation, not native actor dispatch/GPU.
The45.7s installation preserves the complete previous265 backup and reproduces
all224 outputs/manifest from canonical source alone. Separate manualv4 preserves
v1-v3 and the all28 candidate. The user operates the emulator.

The original prop's0.3s material pass also succeeds:120triangles/360corners,
102commands,6VTXloads/100loaded vertices. Programs cover80 textured triangles
(white255/ambient127),20 gray (60/30),8 red (217/108) and12 green
(72,147,28 /36,73,14). Exact paired BC words/PCs and VTX-latched signed normals
are retained; no mixed/uninitialized/pending used program was admitted. Raw
triangle order matches the texture ledger. Source Light1's runtime state remains
unknown. These facts support an explicit source-color-informed Smash adaptation,
not original Hero lighting parity.

The initial neck-height fit is held. The next uninstalled study lowers the
source prop with T(0,0,-20)*Rx(-90degrees)*S(1.4), using the recovered programs
and transformed normals. Red rear planes are candidate exhaust ends; their
role is an inference until source/reference linkage proves it. Real Item
dispatch/capture, native graphics, recovery feel and hardware acceptance remain
open. Audio acquisition is still403.

## Complete lower fit and uninstalled original-source candidate

The first lower-fit render was rejected after root updated only the canonical
README during its final input window. Model/motion/runtime hashes remained
exact; the failed guard is retained. Its retry uses immutable captured inputs
and passes120.2s. A subsequent sprite-inclusive pass63.8s includes the actual
camera-facing gloves and ornament, all53 Air poses, and four-view landmarks.
Ground/Air pose packets, matrices and visual-event states are explicitly equal,
so the complete Air views cover this shared pose/event sequence. Root reviewed
the full front/side boards and four-view plate. These are authored-fit CPU views,
not original gameplay attachment or native part dispatch.

The lower transform T(0,0,-20)*Rx(-90degrees)*S(1.4) is accepted for an uninstalled
source study. The original120 triangles, pair spacing and connector are intact;
the normal body, gloves and head silhouette are retained. Source light colors
inform its one-light adaptation. The actual red rear regions have four triangles
per side, centers(+-18,10,-19), and geometric normals along negativeZ. Their
fitted exits are(+-25.2,83.9,-34) in native bind-world coordinates, facing down.
Their exhaust role remains an inference from geometry/reference.

The40.8s saved-scene author now passes for candidate source
4bde5e7b93d98078d19fe878b00dec0e9671cb7167f1e2655f7b49704a54a677.
Base0, normal body, rig,53Actions and original packed images remain exact after
save/reload. Only variants1/2 are rebuilt from separate rigid-owner objects;
the existing importer strips Blender suffixes and merges them into one payload
per joint/variant/detail. Body geometry is copied separately to preserve its
custom normals. Expected totals are162/218 triangles (42 torso +120 original
prop; phase2 also retains the actual56-triangle old flame shape).

Each old flame's measured wide-end center is(+-28.9,79.9,-34). The source candidate
translates them inward3.7000008 and upward3 native bind-world units, separately
per side. Their new rim lies one unit beyond the closed outlet cap along its
normal, avoiding coplanarity. No prop fit/scale is applied to old flame geometry.
This is a cosmetic attachment adaptation; move physics/timing are unchanged.

Editor pixels are an exact row flip of the recovered native-row image. With the
existing tex_flip_v=True path and BlenderUV=rawST/512, the export/import flips
restore original native rows and ST; BB=FFFF is not baked into the UVs. Source
palette colors are converted losslessly to RGBA16. Emitted pixel words, ST,
custom-normal directions, int16 geometry, state and selector readback remain
required; a Blender save alone does not establish them. Two fresh public exports
are running from the uninstalled candidate. Canonical source20530dab and manualv4
remain the qualified checkpoint while this original-source pass is evaluated.


## Installed original Jet source and packed review

Saved sourcee00e592a0409f496e5bcca516283490ba9ef2580b78e61bbde30af067aa188de
now replaces only the old approximate pod domains with the recovered120-triangle
component. The normal body, base0, rig,53Actions and original images remain exact.
The old56-triangle exhaust is translated inward3.7/up3 units per side. Unused
untextured flame UVs are explicitly normalized; they are not claimed unchanged.
Normals use saved Float3 corner attributes on only the six new mesh instances.

The installed Blender glTF evaluation had compressed those normals despite the
stored Float3 values. A character-only transport now matches saved source
geometry/UV/material/oriented triangles and restores only their NORMAL buffer
ranges. It rejects ambiguous mappings and shared/protected-body ranges. All
other buffer bytes stay exact. The public exporter retains v5 for legacy source
and selects v6 for the validated original-Jet source marker. Two fresh exports
pass86.4s:224 managed payloads plus manifest RAW-exact, all196 motions preserved.
The failed normal-codec/signature investigations remain local; no tolerance was
relaxed. Source-to-glTF maximum vector error is4.47e-8 against the2e-6 bound.

Native-data readback passes1.2s for both detail levels:42/162/218 torso variants,
120 original prop triangles per active part,80/20/8/12 material regions,256 exact
RGBA16 words, original raw ST and actual encoded normals. No part MObjs are
added. Full ordered joint display-list replay carries state and vertex cache;
every other joint's triangles/material state stays exact. The flame check
passes0.8s for56 oriented triangles/detail, actual writer-input quantization,
material state and corrected normal bytes. A private reachable VTX T128->384
mutation changes one byte and is rejected by source-ST correspondence without
consulting SHA. This is content/multiplicity and static data replay, not actual
fighter selection or GPU execution.

Scoped ROM56571ce80b1f2ce10a5e3b2c4309afb73bc9772697c5d7d7fbcac78d41ff374a
(fighter0x4D, symbols7f5faa84) builds99.3s and passes the seven matched runtime
groups plus native suit/Face readback96.2s. Fresh local native GC/File/MObj/AObj
construction and0->4->0 material recreation pass. Loaded Main1904B/model54980B
stay immutable with guards intact; rawmodel54744B. The kind-only12B input remains
explicitly not an FP. This is a scoped legacy32 trial, not a replacement for the
separate all28/banked96 delivery.

Complete packed CPU review86.1s includes all53 poses in front, side and rear
three-quarter for C0/C4,318 view frames. Root inspected all six complete boards.
Waist mounting, paired flames, body/glove clearance, preserved torso and face,
frame35 flame cutoff and frame52 base reset pass this review. Events are source
interpretation, not executed native moveset dispatch; original Hero mounting and
lighting are adaptations. The46.9s installation backs up all previous265 files
and a fresh canonical-only public export reproduces224 payloads/manifest exactly.
Manualv5 preserves v1-v4 and every all28 ROM. Actual native fighter part selection,
Item dispatch/capture, GPU appearance, recovery feel and user acceptance remain
open. Authentic audio acquisition remains403.


Fresh native Demo actor construction/destruction and C0/C4 hidden-part/Jet event
parameter processing now pass. See [the bounded native report](bomberman-native-actor-events-20261207.md).
Actual player action physics, Item/capture and submitted Jet drawing remain open.
