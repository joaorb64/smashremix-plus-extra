# Dragonite actual inner-DL prologue and capacity ledger V2

Actual V1 allocation measurement passed (`6f5cd4aa…`): the failed676928-byte
blob was reproduced exactly, and sharing44 material setup lists still produced
456496 total character bytes. That is negative capacity evidence, not adoption.

Read-only inspection found that both donor COMMON detail flags are1. Descriptor1
points to the pointer pair at21032; its post pointer field21036 relocates to real
DL10440. Passing21032 directly to `IF.prologue_of` interpreted pointer and model
data as instructions and returned4192 bytes. The actual inner DL has a64-byte
state header: exact sync, four DB0A light-color writes, lighting geometry and FC
combiner words. That chosen header has zero relocation fields and no DC/light
data or segment pointer to lose. The new reader checks the exact64 source bytes
and actual pair topology; it never filters unknown bytes into a claimed header.

`donor_prologue_v1.py` reads this actual contract. The root-only V2 ledger first
reproduces both old totals, then measures the corrected64-byte header inline and
as one shared72-byte list (original64 plus END). The latter is distinct from the
44 unchanged material-state lists. Each context calls the header with returning
`G_DL`, retaining the original word order and all lighting/combiner state before
the writer's existing geometry setup. There are no new matrices, draw nodes,
owners, vertex/cache operations or source changes.

The old generic decoder (`MF.decode_model`) uses the same mutable material state
and vertex cache across its recursive returning-DL call. It follows relocated
`DE000000` and returns to the caller on inner END; `DE010000` branches instead.
Its generic depth limit alone is insufficient evidence: the pending V4 audit
must independently require exactly the declared one-level state targets, exact
original words/FD payloads, bounded RETURN, active alpha on material return and
cleanup only on the outer END. Branches, cycles, unknown nested lists, VTX/TRI,
matrix, segment and cache mutation inside either state list remain forbidden.
No RSP/RDP/GPU execution is claimed by this CPU decoder review.

The arithmetic expectation is262480 bytes for inline64 (340 over cap), then
about259920 with the one shared header. Those are estimates until root executes
the new ledger. All58 prior helpers, old182 inputs, failed V2/V3 evidence and
V1 ledger remain immutable. The V4 emitter/audit drafts stay unexecuted and
fail closed with no feasibility-positive pin; a fresh exact emitted-byte/cache
audit and actual native/visual/motion gates are still required after measurement.

Frozen root-only argv and provenance are recorded in
`artifacts/dragonite/prepost-capacity-ledger-ready-v2/readiness.json`.
Worker1 has run no GW/material/blob reconstruction, export, native or heavy job.
