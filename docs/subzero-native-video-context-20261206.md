# Sub-Zero genuine video initialization diagnostic

The four-case V6 material audit is complete at
`artifacts/subzero/v6-material-review-20261206-v1/material-frame-report.json`
(`a28fe107`). All196 actual RGBA16 loads match the current model/export,
including affected head/shin/foot groups. Tile, stride, DXT, clamp, TMEM bounds,
full other-mode fields, combiner and vertex alpha are consistent. It establishes
submitted inputs, not final pixels or a product appearance correction.

## Exact frame-context cause

The genuine captured live seed has video width320, height240 and depth2 at
80046678/8004667C/80046674. The generic File fixture's large ROM mapping
overwrites these BSS cells with instruction words00037080/01F80019/00657823.
The reused Cpu.map special case skips length80C00; the current mapping length
is80000, so that special case does not apply. V6 subsequently restores resident
text/data only through8003FAD0 and never initializes video.

Those exact corrupt dimensions reproduce the actual V6 commands. Native
scissor minima use integer video-dimension/default-dimension ratios times10:
225408/320 gives704, and33030169/240 gives137625. Scaling and masking their
coordinates yieldsE00/FE8, the observed scissor upper fields. Masking the width
for ColorImage yields128. This is a deterministic fixture input defect; it
does not explain the user's partial-body issue as a product bug.

The actual missing outer entry is8013B33C, `mnPlayersVSStartScene`. Its native
words set the CSS ZBuffer, call syVideoInit80007024 with actual config8013B980,
and call scManagerFuncUpdate800A2698. V6 called the inner task manager8000683C
directly. The matching native config contains the three real framebuffer
pointers,320/240 and flags16A99. No plausible values are seeded by the new
observer. See [the original CSS entry](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/mn/mnplayers/mnplayersvs.c).

The [native video initializer](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/sys/video.c)
writes framebuffer pointers, ZBuffer, color depth and dimensions before
submitting framebuffer and VI messages. Native setters and entry words are
guarded against the matching r3 ROM. The manager's64 resident seed bytes match
current ROM413E8 exactly; the generic Rom.offset mapping is not used to infer
that segment. The source/data/word evidence is
`native-video-context-preparation-v1/static-evidence.json` (`0195a492`).

## Additive V7 scope

`scripts/subzero/probe_native_display_v7.py` leaves V6 and source95 unchanged.
It runs the actual outer entry, replacing the former direct task-manager call
and two observer arena writes. Native code owns arena/video setup. Existing
lighting class, draw loop, node snapshots, GBI reads and all four body checks
retain exact ASTs.

The only new service stops at80000970, the synchronous scheduler/device
submission. It accepts exactly the actual framebuffer caller return80006E08
(type5/priority100/three config pointers) and VI caller80007014
(type4/priority100/config width,height,flags), records copied message bytes,
and writes no emulated result register or native state. All other callers
refuse. The genuine initializer must return, execute its native stores and
produce both messages. The observer records native entry arguments and BSS
writes. Native video values must match their actual config after the call.

Root ran the bounded V7 command; the actual native capture completed in17.29s.
All four selected/unselected and context0/1 cases submit741 triangles,49 owned
vertex loads and48 matrices. The seventeen declared groups include an empty
accessory; head88, each shin57 and each foot18 triangles are present. Native
video initialization produces320x240/depth2/ZBuffer800A3940 and both exact
framebuffer/VI messages without injected native return values or video stores.
Current source95 and all15 prepared helper/archive hashes remain exact.

## December8 root review

The actual capture is `appearance-runtime-20261206/native-display-v7/native-display.json`
(`c5c26b99`). Root review `V7-root-review-20261208-v2/review.json` (`30ff2273`)
checks all four GBI digests, source95, helper archives and native video messages.
The saved streams contain only viewport/light MOVEMEM and segment/clip/light/
perspective-normalization MOVEWORD indices; no ForceMatrix or matrix insertion
appears in these captures. The indices follow the [original SDK definitions](https://ultra64.ca/files/documentation/online-manuals/man/header/gbi.htm).

The additive `analyze_captured_projection_v1.py` independently decodes saved
matrix halves, hashes and vertex-cache ownership, then compares exact rational
and Float64 evaluation of its declared row-vector transform. All four saved
captures place head/shin/foot triangles at positive W with nonzero projected
area and no triangle wholly outside a common standard clipping plane. Maximum
host evaluation difference is9.095e-13; this is not an RSP arithmetic error bound.
Both projected orientations are expected for a closed foot. The diagnostic does
not apply viewport/scissor or reproduce RSP fixed arithmetic and rasterization.
See `Q16-mathematical-projection-review-20261208-v2/projection.json` and the
[original matrix documentation](https://ultra64.ca/files/documentation/online-manuals/man/n64man/gsp/gSPMatrix.html).

These results remove a gross transform/omission candidate within the inspected
CPU submissions. They do not explain or resolve the user's appearance defect.
Actual RSP/RDP pixels, graphics-task memory lifetime, material/depth/cull effects
and manual gameplay remain open. No package, model, shader or shared engine
change follows from this diagnostic.
