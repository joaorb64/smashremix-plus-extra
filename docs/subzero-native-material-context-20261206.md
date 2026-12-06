# Sub-Zero native material observation, December 6

The reported missing lower legs and damaged head remain unresolved. The existing
r3 CSS probe submits all741 triangles, including head88, both shins57 and feet18
each. Its fixed-matrix projection diagnostic finds no gross clip-space loss.
Neither result establishes RDP pixels or gameplay appearance.

The read-only comparison is saved at
`artifacts/subzero/appearance-material-state-20261206-v1/saved-state-comparison.json`.
It verifies all95 current package files against the actual V4 receipt before
reading the stored model. All49 stored material loads are RGBA16,64 pixels wide,
with matching load/extents,128-byte row strides and at most4096 bytes at TMEM0.
Both render tile descriptors use the same intended load. No palette is involved.
All49 use the same stored combiner. These are stored-model facts, not captured
executed material words or TMEM/pixel execution.

|Part|Actual submitted triangles|Stored alpha-compare groups|Stored load bytes|
|---|---:|---|---|
|Spine, comparison|88|88 OFF|2304–4096|
|Head|88|61 ON,27 OFF|3456/3712|
|Each shin|57|15 ON,42 OFF|3968/4096|
|Each foot|18|18 ON|2560|

The cutout images contain opaque texels: head1696/1728,shin1760/1984,
foot1184/1280. A claim that all their source pixels are transparent is false.
Likewise, the shin's stored cutout setting cannot alone explain all57 triangles.
No material, geometry, source, profile, animation or package byte was changed.

## Concrete fixture defect

Both Sub-Zero and Scorpion V4 actually submit `FB000000 8FBF0014` before their
body lists, in all four draws. This is environment RGBA143,191,0,20. The menu
getter reads `sSCSubsysLightsColor` at803929E0
(`artifacts/css-stability-audit-20261129/scsubsysfighter.c:18–21,52–56`).
The old fixture maps ROM through80392FF0, overwriting that BSS with the exact
word8FBF0014, and skips its real initializer at803904E0. The preserved live seed
has FFFFFFFF there. This contaminates alpha/render-state observations. It is
not evidence that the actual game has that light value.

Matching r3 native nine-word overlay records at ROM41DE4 and923F0 agree:
ROM1079C0–109FB0 loads into803903E0–803929D0; text ends80390BE0;
BSS is803929D0–80392A00. The primary
[overlay loader](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/sys/dma.c)
distinguishes ROM-loaded text/data from no-load memory. The complete byte
evidence is `fixture-lighting-evidence.json` in the comparison directory.

The old flat stream also contains actor scissor `EDE00FE8 004D8398` and
unresolved segmentF color-target addressing. The previous projection audit
does not include viewport/scissor/pixels. The fixture deliberately stops before
native80005240 task creation and scheduler framebuffer resolution; primary
`draw-pipeline-review/taskman.c:238–241,459–470,564–605` records the segmentF
patch-pointer handoff. These limits remain explicit in the new observer.

## Smallest next diagnostic

`scripts/subzero/probe_native_display_v5.py` is the preserved observer-only
version: all V4 function/module AST is unchanged after normalizing only the
observer import and schema label. It remains unrun.

`scripts/subzero/probe_native_display_v6.py` additionally maps only the matching
overlay text/data range and removes the lighting no-op. It lets the unchanged
native8000683C scene startup reach its own real setter, requires the actual
8013B2D8 caller, and records entry arguments and native BSS stores. It does not
manually call the setter or write a white color. If the real call is absent it
fails rather than reseeding state. The same fixture defect affects Scorpion;
its driver belongs to the coordinator and needs the same bounded context delta.

The additive `scripts/subzero/native_material_capture_v1.py` follows the existing
task-root observer's traversal. It records every read command, actual16-byte
viewports, and source bytes of actual LoadBlock/TLUT commands. It rejects an
unavailable owned load or a newly nested owned material list. Four pure-data
controls passed; they execute no native CPU. RSP transforms, TMEM swizzling,
filtering, coverage, depth, culling and final GPU pixels remain unexecuted.

Root-only bounded command, fresh output:

```powershell
.venv/Scripts/python.exe -B scripts/heavy_resource.py --task subzero-native-material-v6 --timeout 300 -- .venv/Scripts/python.exe -B scripts/subzero/probe_native_display_v6.py --rom artifacts/full-roster-stability-20261129-r3/EXTRA28-STABLE3-SRAM96.z64 --output-dir artifacts/subzero/appearance-runtime-20261206/native-display-v6
```

The prior four-draw native run measured16.238 seconds;300 seconds is a bounded
diagnostic allowance, not a full-animation budget. Root must account for lease
wait separately. No worker native job, emulator operation, build or save ran.
After the corrected capture, compare actual material commands/loads and viewport
with the stored ledger. If those match, the remaining gate is an actual matching
GPU/manual CSS and gameplay observation; another source still cannot settle it.
