# Dragonite native foot encoding audit V5

V4 emitted the actual259920-byte candidate (`50964952…`) within the unchanged
262140-byte cap. Its first audit stopped before state/cache decoding at the
compound profile guard. The failed audit (`e5b1244d…`) and all64 frozen helpers
remain immutable; no model re-export or source change is needed.

Root's actual read-only witness (`420540f6…`) isolates both foot lengths:
JSON57.719 is stored natively as Float32 value57.71900177001953. Character cap,
Size2.5, parser30 and all seven other attribute comparisons pass literally;
foot roles l25/r30 and keys are unchanged. This is not tuple/list normalization.

The new auditor compares each length's exact encoded big-endian IEEE754 binary32
word to the profile's explicit Float32 encoding. It retains literal equality
for both roles, exact four-key membership and all seven other attributes. There
is no epsilon, rounding policy, changed profile metadata or physical waiver.
Static function checks use the actual witness and require rejection of either
length's one-bit mutation, a changed role or an extra key.

Every prior audit function, including45 state-only target validation and bounded
RETURN/cache traversal, remains AST-exact. Complete source2, ordered2343/7029,
270 episodes/peak22/MIN9, all five routes, indexed pixel and geometry loops also
remain unchanged. A saved exact word comparison is added to successful output.

Root-only argv reuses the same actual V4 emission with the new auditor and fresh
`indexed-prepost-model-v4/audit-v5` output. Frozen provenance is in
`artifacts/dragonite/prepost-audit-ready-v5/readiness.json`. Actual cache/native/
visual/motion acceptance remains unset; worker1 has executed no heavy audit,
native, emitter, GW/blob reconstruction, model/Main or source write.
