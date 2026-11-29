# T-Rex private native loader V3

The actual V2 neutral run failed before its first completed case at
`8000BB04`, while executing the ordinary loader fragment `800E766C..800E78A8`.
The zero-lock constructor had already reached its expected lazy state. That
failure remains unqualified; its outer RA was the restored constructor frame,
so it cannot identify the failing native caller.

The missing function is `gcSetAnimSpeed`, rather than the format-32 parser.
Primary `artifacts/scorpion/research/objanim.c` lines 40–49 shows a traversal
that writes each DObj's animation speed. Lines 11–38 define its sole callee,
`gcGetTreeDObjNext`. The actual loader compares the requested speed against
TopN speed and calls the setter at `800E7800`; the T-Rex request remains .25.

Both functions occupy exactly `8000BAA0..8000BB4C`, mapped by resident ROM
delta `7FFFF400`. Raw bytes from the actual ROM `6874c45f…` hash to
`47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea`.
The range has one JAL, to `8000BAA0`, and no LUI/global literal dependency.
Its entry, DObj speed store, return, and the loader compare/call words are
guarded. This matches the independently preserved same-ROM Sub-Zero mapping;
that evidence does not establish a T-Rex native pass.

New `constructor_loader_fixture_v3.py` adds only those 172 read-only bytes.
The original Godzilla loader and all previous T-Rex helpers remain exact.
Existing mappings already supply `lbCommonAddDObjAnimJointAll`,
`gcAddDObjAnimJoint`, the format-32 parser/player and AObj initialization.
No extra attach-function family, mutable resident data, trap or fallback is
added. Actual bounded allocation and native linking remain inherited.

New `probe_selected_native33_v3.py` retains the seed composition, constructor,
native calls, CPU writes, source comparisons and numerical limits. Its only
operational change is the private ROM mapping. Loader/first-player and point
exceptions now capture GPR/FPR/HI/LO/condition and memory diagnostics before
the fixture restores its synthetic call frame. No error is converted to a
successful native result.

The fresh root-only retry retains four cases: details 1/2 crossed with Idle
and Five Gun at tick zero. Each compares all 1,388 selected vertices and 31
weighted owners against the actual source archive, preserving the 33-joint
native graph. World error stays at most 2; independent reader and primary
point parity stay at most .0001. Genuine point queries must construct native
matrices; zero-lock constructor matrix warmup is not supplied.

Read-only byte/primary/AST evidence is frozen in
`artifacts/trex/native33-format32-preparation-v3/static-witness.json`.
The root command and complete old/new maps are in
`artifacts/trex/native33-neutral-smoke-ready-v3/readiness.json`. All native
positives remain unset. The descriptor-only seed is not a drawable source
model; full 866-pose playback, GBI/cache/materials and functional acceptance
remain separate. No native, Blender, export, process or source-save job ran
during this preparation, and CSS retains the shared heavy/build window.
