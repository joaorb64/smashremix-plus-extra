# Sub-Zero private RUN upper-body study

The first private RUN trial is technically valid but held on acting quality.
The torso responds slightly more; elbows stay wide/high and wrists still follow
a nearly fixed guard. It is not selected for public promotion or installation.
Missing legs/head reported in the game remain a separate unresolved defect.

The exact current95/source59 scene07b89a52 appends SUBZERO_RUN_ACTING_V1 as
Action60. It preserves all59 originals, selected MK4 geometry/rig/textures,
root/pelvis/leg motion,20-tick clock, markers and exact0/20 source/packed joins.
DASH16 -> RUN0 -> Brake0 remains unchanged. A new3748-byte packet replaces
nothing; installed RUN remains3620 bytes (76ee435d). Candidate scene51a86cb8
is local under run-upperbody-acting-study-20261208-v1/candidate.

Actual author/save/reload passes50.0s. All81 quarters and21 integer poses
retain original source/packed/floor/sole predicates. Protected source and packed
matrix differences are zero; evaluated source/packed vertex error max1.26041
and direct error.83930 native units are below2. Boot minimum-1.85297, body
floor minimum-1.74130 and support error1.66796 retain existing bounds. The
231 inherited-hurt observations retain exposure limits, not full skin coverage.
Independent decoding finds only spine/head/upper-arm rotation channels changed;
all22 other joint channels, physical translations/scales and endpoints are exact.
This is source/packed math, not native actor or animation-heap qualification.

Four fresh preview calls pass75.0s: complete21-frame source and packed front/
side views,84 raw images. All741 body triangles and32 selected RGBA16 tiles
are used by the packed raster. Cameras are independently fitted; side headings
agree. These are Blender/CPU previews, not native RSP/RDP/VI output.

Encoding passes7.6s, retaining every raw image. Four nominal60Hz GIFs show
ticks0..19; endpoint20 is a separate image/RAW-board tile. The exact decoded
centisecond timeline is330ms versus intended333.333ms, with no extra endpoint
loop tick. Palette quantization is not RAW RGB equivalence. Root and worker
personally inspect all4 RAW21 and4 decoded20 boards plus matched old RUN views.
No new clipping/missing part or obvious mesh break appears in those tiles.
That structural observation does not resolve native appearance or establish
strong acting quality. Source/packed wrist drive remains insufficient.

Old public source guards pin07b/59 and stay unchanged. A useful successor needs
explicit active binding, full source/export preservation, a matched compiled
RUN descriptor/heap/native phase and further visual review before adoption.
The next private pass targets actual wrist trajectories and fixed-link elbow
articulation; raising the same four Euler amplitudes would mostly enlarge guard
bob. Original59 and source95 remain intact.

Local evidence: candidate/authoring.json b063dd91, candidate/prefix.json0247dae3,
independent-mutation-review.json ea81f0a8, media/encoding.json cd4a4db3,
critical-visual-review-v1.json d8cd9be6 and root-review-v1.json, under
artifacts/subzero/run-upperbody-acting-study-20261208-v1. Scripts are the new
private author, preview and encoder in scripts/subzero. No generated scene,
packet, render or logs are committed.

## Articulated V2: useful private native candidate

A fresh original59 scene appends SUBZERO_RUN_ARTICULATED_V2 only (60 total).
Fixed-link arm IK drives opposed hands through explicit60-model-native-unit
fore/aft goals, with minimum-swing roll preservation and a closest-feasible
elbow-plane anchor. It changes forearm articulation as well as shoulders.
No unreachable target is clamped. Root/pelvis/legs, translations/scales/rest,
original59 Actions/assets,20 ticks and exact0/20 joins remain protected.

Actual author/save/reload passes51.2s. Candidate sceneec4c2f83 and3756-byte
packetca19e00e retain complete81-quarter/21-integer/231-hurt bounds. Actual
38 IK observations and32 endpoint-velocity diagnostics are recorded; the latter
are not a new C1 guarantee. Independent byte audit58dc5655 confirms only six
rotation joints2/4/5/8/10/11 differ; all other channels and26 endpoint words
are exact. Actual packed FK wrist range is60.969/60.860 model-native units
versus35.996/35.969 current. A half-outward elbow ANCHOR does not imply half
actual elbow flare; the remaining feasible-circle asymmetry stays explicit.

Four source/packed front/side previews plus encoding pass82.2s, retaining84
whole raw frames and4 nominal60Hz/330ms GIFs with endpoint20 separate. Root
and worker inspect all8 whole boards. Side hand drive is visibly clearer;
front guard remains high/wide/asymmetric. There is no new severe clipping,
missing part or obvious mesh break in reviewed views. This is a useful
INCREMENTAL private native/resource candidate, not a complete acting fix,
public promotion, hardware pass or resolution of the missing-head/legs report.

Private matched-successor preparation retains physical07b source59, adds an
owned scene60/profile, explicitly selects new RUN, and must freshly reproduce
model/other58 active packets and preserve the remaining current95 readset.
Compiled RUN descriptor, native player/heap and further integration remain.
No legacy source guard or public dispatcher is changed.

Evidence under run-articulated-study-20261208-v2: candidate/authoring.json,
candidate/prefix.json, independent-byte-review-v2.json58dc5655,
FK-arm-motion-diagnostic-v2.jsonf508c66c, critical-visual-review-v2.json9a8d5295,
media/encoding.json and root-review-v2.json.
