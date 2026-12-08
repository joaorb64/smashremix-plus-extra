# Scorpion native drawing, HUD and material audit

The reported missing lower legs and damaged head remain unresolved. Four native
CPU draw captures submit all741 owned triangles (49 vertex loads/48 matrices),
including head, shins and feet. Actual GPU pixels and live gameplay are open.
Canonical181 is unchanged by this audit.

V7 initializes the genuine outer CSS video path8013B33C ->80007024 and scene
light setter803904E0, recording native device messages/BSS writes. The File
fixture is privately cloned; shared MIPS state is unchanged. Observations use
r3 ROM901b9d14 and matching symbols9fbb9e11. Current181 differs from the old
body authority at only projectile_data.asm and source-manifest.json; all179
body/presentation files remain exact. This is not a fresh current moveset build.
The native receipt is f632c2d8 under native-display-diagnosis-20261208-v7.

The first two attempts' strong source/compiled-model guards failed and are
preserved. The actual HUD processor, run in an isolated artifact directory,
reconstructs the entire198632-byte compiled model from the198352-byte source
RAW exactly (receipt247eb0b4). Six stock palettes plus ten pointers append280
bytes;267 original-prefix bytes change. No generic pointer mask was introduced.

The only body-command RAW difference is foot.R's G_VTX at offset198176:
0100B016/FFFFC0FE becomes0100B016/C1F0C0FE. The pointer field at198180 is the
internal relocation chain tail: its vertex target197624 stays exact, while its
next link advances to appended HUD pointers at198592. In all four actual native
streams the command at8029D570 points to8029D348, precisely modelBase8026CF50
plus197624. All176 loaded vertex bytes match. RAW command equality remains
false; this specific command's relocated semantics are proved unchanged.
Both high/low models retain all741 full corner tuples and raw vertex loads.

All196 captured texture/TLUT source loads lie inside the processed model,
match its actual slices, and overlap zero exact HUD changed/appended bytes.
Seven checked parts have supported contiguous RGBA16 base-tile dataflow in all
four captures. Vertex/primitive/environment alpha is255. Head, shins and feet
use BlendAlpha128 with alpha comparison on some/all triangles; both encoded
combine alpha cycles depend on TEXEL0 and SHADE. This contrast is not a defect.

The nominal scaled-UV footprint model reaches opaque texels for all checked
foot/shin triangles. An unscaled companion predicts some mixed foot/head
footprints; neither model produces an entirely transparent triangle. These
saved-input models omit RSP quantization, coverage, depth, selected-cycle RDP
arithmetic and actual pixel rejection. They cannot establish rendered visibility
or explain the user's whole-leg loss. Do not change material state from this
negative diagnostic alone.

Evidence: submitted-material-state-20261208-v1/report.json (01a540ed),
submitted-material-footprint-20261208-v1/report.json (ba9e2b79),
hud-relocation-tail-20261208-v1/report.json (9f528454), and
native-HUD-material-root-review-20261208-v1/review.json, all under
artifacts/scorpion. The read-only helpers are saved in scripts/scorpion.
The original selected MK4 model/rig/textures and user emulator sessions remain
untouched. Further native/GPU lifecycle evidence and the independent run-acting
pass remain separate work.
