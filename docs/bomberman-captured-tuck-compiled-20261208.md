# Bomberman captured-pose compiled qualification

The private source56/matched281 export reproduces the model, Main and all198 existing animation packets exactly, and adds the reviewed4920-byte native16 CUBIC capture. Canonical275 remains unchanged.

The scoped appender and assembler both exit0. The343.4-second job preserves all twelve input/restoration checks, but its original readback fails a blanket shared-status byte comparison. That failed build report and executed helpers remain unchanged.

The actual difference is five physics callback words in shared actions209..213. Each moves from8051CBD4 to8051CBF4 and still names `AerialAttackFastFall.fast_fall_check`. The additional action changes the compiled layout; this routine is32bytes later in this assembly. All other shared status words, including171/177, remain byte-exact. Witness92c838ec records these differences.

A separate read-only qualification passes36.1seconds. Its V2 inspector changes only that one blanket assertion: it requires exactly those five labelled callback relocations and retains every other V1 inspection. Six final preservation checks pass. No assembly, shared-input write, CPU execution or old-report rewrite occurs during qualification.

Actual ROM: `922e11ab57b45d564744f44a1245b463a024c35edfcd5b812cafbe909a080a0e`.
Symbols: `5771c1cd0b6d879dd97c2b6453c6acf932994c0e1dfc438e0b1ec10bbf270a80`.
Full V2 readback: `194ae991a5aeb99ce2b145a9b4d5fec97b04a001de924feeda415580799bbf97`.

The compiled map contains only171→230. FP.status remains171 through the existing engine lookup contract; actual native execution must verify that behavior. Private action230 selects descriptor205: File5658, original relative event offset440 and flags80000001. Motion count is206. Original shared150/File5528 and shared177 remain byte-exact. The alignment wrapper has the same320-byte extent and instructions except four actual J/JAL relocations.

All prior Bomberman File IDs and contents stay exact. The existing appender allocates the new character animation before its final Freeze texture import: only `EXTRA_IMPORT_FREEZE_TEXTURES` moves5658→5659, retaining exact data, dependencies and metadata. This is an explicit single-entry correspondence, not a general renumbering allowance.

The native adapter reads two historical build metadata sites from the separately qualified context. It preserves the original failed `build.json`; that report never becomes a passing build. Actual capture/hold/abort, native CUBIC consumption, direct head-surface clearance, AObj retirement,177 initialization, visible paired posture and public integration remain separate gates. The current native job is pending; no native or gameplay acceptance follows from this compiled qualification.

Evidence: `artifacts/bomberman/captured-tuck-matched-build-20261208-v1`, including its immutable `capture`, `root-shared-status-relocation-witness-v1.json` and separate `qualification-v1`.
