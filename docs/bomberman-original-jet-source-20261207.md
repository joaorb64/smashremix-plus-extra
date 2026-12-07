# Bomberman original Jet source pass — December 7

Canonical Bomberman remains the qualified265-file source53/Hero/suit set,
ROMb150a46a, fighter0x4D. This pass recovers source assets and makes uninstalled
studies. It does not change the all28 ROM or interrupt the user's emulator.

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

Next: finish the narrow Body-state candidate, recover the prop's per-VTX light
programs, revise the source-pod fit against the original reference, then export
and review a complete matched candidate. Real Item dispatch/capture, graphics,
recovery feel and hardware acceptance remain open. Audio acquisition is still403.
