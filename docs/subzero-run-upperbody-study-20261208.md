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
