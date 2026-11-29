# Dragonite paired-model capacity measurement

Actual V3 failed before model/Main writes: original character64064 bytes plus
blob676928 bytes totals740992, above the unchanged262140-byte cap. The receipt
`indexed-prepost-model-v3/native-model.json` (`a2635e0b…`) and preappend sizes
(`824c288c…`) remain immutable. The V3 producer55 and its consumer57 are frozen.

`measure_prepost_capacity_v1.py` prepares a root-only allocation measurement.
It reconstructs the failed blob in memory and must reproduce676928/740992
exactly before reporting any alternative. It records every allocation, padding,
material setup count, pooled vertex batch and program category. The original
`GW.DLWriter.finish` and `GW.emit_tris` execute unchanged; the existing global
VTX-batch and identical-program pooling remains enabled in both measurements.
No character/Main, appended relocation chain or candidate model bytes are saved.

The second measurement shares44 material-state sub-display-lists, replacing
each repeated inline setup with a returning `G_DL` call. It retains every2343
ordered material pass and7029 owner/corner bytes, the authored32 frames and the
same270 retained-load/peak22 schedule. State lists may contain only the declared
material/texture commands and a terminal END, with real FD image/palette
relocations. Vertex, triangle, matrix, segment, nested-call and cache-changing
commands are refused. Filter, pixels, palettes, alpha/coverage, source surface2,
cache32/MIN9 and the complete donor prefix remain unchanged.

This is measurement readiness, not an emitter or acceptance. A successor emitter
is held until the actual ledger establishes fit. Its independent audit must
explicitly enter and return from bounded state-only calls, validate the complete
state command bytes/FD targets and allow-list, carry alpha/material state back
to each ordered TRI, and refuse cycles, branches, unknown nesting, matrices and
cache operations in state lists. It must retain the existing source/corner,
cache, CI4/CI8 pixel and cap checks. Native constructor/preload/suppression,
full578 motion and emitted visual/GPU gates remain separate.

Concrete root-only existing-lease argv and frozen bytes are in
`artifacts/dragonite/prepost-capacity-ledger-ready-v1/readiness.json`.
Worker1 has performed only source/metadata/AST reads and readiness preparation;
no GW/material/blob reconstruction has run in the worker.
