# Achilles descriptorless GrabWait observer correction

The public capture `20261129-043225-866590` failed its identity File observer
after export, unit checks, append, assembly and both callback suites passed.
It remains failed and unqualified. Identity playback, allocation and boot were
not run. The installed86 package and its complete83 backup remain unchanged.

The observer demanded that all43 owned animation Files occur in the parameter
table. The actual table binds42 clips. The remaining File is the existing
`GRAB_WAIT` study: native GrabWait has motion descriptor index `0x3FE` (signed
`-2`) and retains terminal GrabPull instead of loading that File. This contract
already appears in the saved source bindings and `AchillesGrabs.asm`.

The actual GrabWait row is `FF800000, 0, 80149FCC, 800D8BB4, 80149B78`, exactly
the qualified83 baseline row. Primary `ftMainSetStatus` excludes motion IDs
`-1` and `-2` from descriptor loading; the captured resident branch at
`800E7540/7544` retains that bypass. All25 saved GrabWait integer samples across
26 native tracks exactly equal terminal GrabPull tick12. The same-capture
native pull/hold/attachment case passed in the recovery callback suite. These
facts establish the existing held-state contract, not a newly loaded GrabWait
animation or an additional native test.

Named `verify_identity_build_v2.py` retains all45 distinct File/payload checks,
43 owned payloads, captured86, processed Main/model/stock, actual fighter ID,
quiet event and ordinary0 identity flags. It separately reports the42 actual
parameter-bound clips and one descriptorless contract. It verifies original41
payload bytes and original40 parameter indices/flags against the actual83
baseline. No artificial parameter row is added.

`verify_identity_runtime_v2.py` consumes that schema while preserving every
native playback loop, count, limit and service. `identity_build_v4.py` preserves
all39 case IDs, including28 actual native cases, and keeps allocation/boot and
the external parent exit requirements. Its final report distinguishes resource
and parameter-binding counts. The old live dispatcher is unchanged; a held
copy changes only the identity-builder import. A literal focused-observer
root-review pin remains None before any new public run.

Root must first run the new read-only observer against the immutable failed
ROM into a fresh external result directory and review its actual proof. That
does not qualify the failed build or run playback, heap or boot. Only after an
explicit reviewed helper/schema transition can a fresh public39 capture run
through all gates. Existing V1/V2/V3 helpers, failure logs and frozen110 remain
intact; no rig, art, animation, callbacks, physics or package bytes change here.
