# Sub-Zero runtime appearance diagnosis — December 6

Rough assessment: the selected blue MK4 source remains recognizable and complete
in offline views, but the user's missing lower legs and damaged head in CSS and
gameplay remain **unresolved structural defects**. The old software previews do
not establish native visibility. No model, source Action, texture, profile, BIN,
binding or package file has been changed in this pass.

Static observations:

- Both26-row descriptors point directly to the same own body displays. Common
  part flags are0, so no paired-display flag mismatch was found there.
- The raw741-triangle inventory includes head88, neck9, each shin57 and each
  foot18. The empty accessory display has0 triangles. These are stored-data
  facts, not proof of submission or correct matrix/cache state.
- All621 original OBJ face orientations agree with their supplied normals; the
  fitted transforms preserve orientation. This excludes a simple whole-limb
  winding inversion, not all view-dependent culling problems.
- `preview_native_specials.render()` rasterizes both triangle orientations.
  Native material commands retain inherited back-face culling. Therefore its
  complete-body image is not an equivalent native visibility test. No culling
  change has been proposed without actual emitted-state evidence.

The current immutable r3 ROM is
`artifacts/full-roster-stability-20261129-r3/EXTRA28-STABLE3-SRAM96.z64`,
SHA256`901b9d14363da51b7cbeab0b247fbef689fd44a66e54656428a5e99a751694c5`.
The hardening changes1e0c5f9e/9f3d3493 repair scene ownership and extend native
graphics evidence; their allocation/finalization checks do not verify each
submitted body part's triangles or geometry.

## Actual native observation

Actual V4 completes16.238s on that ROM. All four combinations of
unselected/selected requests and context0/1 submit exactly741 own triangles through49
own vertex loads, with48 actual native matrices and valid cache ownership.
Head88, neck9, each shin57 and each foot18 appear in every observed draw.
Current package bytes remain unchanged. This is bounded native CPU submission
evidence, **not** resolution of the user's CSS/gameplay appearance reports.
The selection flag is a request followed by two native update ticks; this does
not establish that the finite selected-pose packet has started or completed.

Receipt: `artifacts/subzero/appearance-runtime-20261206/native-display-v4/native-display.json`,
SHA256`8f3545521a758dcc7f0033898b08117ec07d458b07cd913d71464804e44f81f6`.
The helper executes the exact already-used graphics fixture CPU class and real
native scene/constructor/animation/matrix/material/draw functions. It does not
run the old all-roster job or replace their results.

The original Scorpion host walker failed on a segmented display address. Sub
V3 used a segment-aware walker but started at the allocation's embedded reset
sublist, which ends before the actual task's draw chain. Its zero count is an
observer failure, not a missing-body diagnosis. V4 observes the actual a1 task
root at the declared80005240 submission boundary. Native `taskman.c` builds
this16-byte call-reset/tail-branch wrapper. Earlier helpers/results are retained.

`scripts/subzero/native_draw_trace.py` adds only read-only command inspection:
each own triangle corner points to the actual VTX load,32-slot cache index,
rigid owner and raw64-byte native fixed-point matrix chain. Matrix stack
underflow, uninitialized/wrong-owner corners, undeclared segments and unsupported
stateful/conditional commands reject the observer. No source pose, matrix,
cache, draw result or native instruction is replaced.

F3DEX2 matrix flag encoding, vertex indices and matrix-pop size were checked
against the primary [GBI header](https://github.com/n64decomp/sm64/blob/master/include/PR/gbi.h).
Native traversal order comes from the preserved `objdisplay.c` and
`ftdisplaymain.c` in `artifacts/css-stability-audit-20261129/draw-pipeline-review/`.
The observer records exact native matrix bytes and their order; it does **not**
claim bit-exact RSP matrix multiplication, clipping, lighting, rasterization or
GPU/gameplay acceptance.

`analyze_native_projection.py` independently composes those exact saved Q16
words in Float64 for a diagnostic. All four rows retain noncollapsed head,
shins and feet, positive clip W (per-part minima4930–5002), zero trivial clip-volume rejects and
nonzero projected areas of both signs. Their actual cull bits are BACK400;
vertex alpha is255. This finds no gross matrix collapse, all-face cull or
whole-part clipping explanation in the sampled CSS states. It does not emulate
RSP arithmetic, clipping, viewport/scissor, texture/TMEM, RDP visibility or
gameplay. The user report remains open; no cull/body repair is justified yet.

Diagnostic: `native-display-v4/projection-diagnostic-v1.json`,
SHA256`7ba1520c93495d47ab3967aedf93e95ceee951b8c797eb0e69df4d2fc819ca3e`.

Coordinator-only native command (fresh output only; already executed once):

```powershell
.venv/Scripts/python.exe scripts/heavy_resource.py --task SubZero-native-display-v4 --timeout 600 -- .venv/Scripts/python.exe scripts/subzero/probe_native_display_v4.py --rom artifacts/full-roster-stability-20261129-r3/EXTRA28-STABLE3-SRAM96.z64 --output-dir artifacts/subzero/appearance-runtime-20261206/native-display-v4
```

Six pure-data controls pass0.002s, including the wrong-reset-root counterexample
and true-task-root control. They live outside the production discovery glob:
`python -m unittest scripts.subzero.draw_trace_controls scripts.subzero.draw_task_root_controls`.
No existing test IDs, public129 registry or production builder changed.

Both user emulators remain untouched. Next isolate actual visible texture/RDP
or gameplay behavior only from matching evidence; preserve the selected source
art rather than retuning geometry to hide an unlocated defect. Independent
private source animation refinement may proceed while runtime acceptance stays
open, with the current95/source59/native59 preserved.
