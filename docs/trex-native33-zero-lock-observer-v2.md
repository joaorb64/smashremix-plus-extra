# T. rex zero-lock native matrix observation

The first native smoke failed after2.9s at its constructor assertion, before
any point query. Preserve `native33-neutral-smoke-v1`: receipt
`ff011df5d65153a8d1fcc8a6144e2040d441cc266be1973bd683aa013b3eb2cf`,
seed files and raw logs. PC and RA both reached800D8450. Its complete68 logged
allocator services contain34 DObj and34 XObj allocations. The old helper did
not serialize its native-entry counters or graph at this failure, so those
counts/states are not claimed as observed.

The assertion was copied from the six-lock native carrier. This selected own
profile explicitly uses animlock words[0,0]. Primary `ftparam.c:2352–2398`
loops only while either word is nonzero. Captured instructions load the masks
at EB728/EB72C; EB730/EB738 skip directly to EB7C4 when both are zero. The
ECDE4 matrix call at EB784 is inside that skipped branch. Actual failed v0
81A007D8 names the real own zero-mask table at Main+2008. The constructor calls
SetAnimLocks at D8448 and returns at the observed D8450. Primary
`gmcollision.c:320` onward builds mode0 matrices lazily when genuine point
queries need them. No early matrix work is required by this zero-lock policy.

The separately named `probe_selected_native33_v2.py` retains every native
constructor, loader, first-player and point call. It changes observation timing:

- Save actual constructor counters/pools/full graph before assertions. Require
  exactly one setup and SetAnimLocks, all34 FTParts initializations and34 DObj/
  XObj allocations. Require actual own34-node membership, original zero masks,
  lazy mode0 and zero premature ECDE4 entries at this stage.
- Run the same existing point-query sequence. Then require actual native ECDE4
  execution and retain its counts/cached graph. No direct matrix call, synthetic
  warmup, forced mode or native result is introduced.
- Require all three newly composed seed files RAW equal to actualV1. Keep the
  four cases/all1388 source points, source/world2, reader0.0001 and primary point
  parity0.0001 unchanged. Save completed point diagnostics before later guards.

Static evidence verifies the actual captured branch/call words and source
meaning. It is not a successful constructor/point retry. No native job ran while
preparing V2. The endpoint-only pass and analytic source-scene pass remain
separate; neither qualifies the predicted native body error. Every native,
full866/model/cache/physics/functional/GPU positive stays unset.

Root's existing-helper command and43-helper/input freeze are in
`artifacts/trex/native33-neutral-smoke-ready-v2/readiness.json`. Original42/67,
source31/57 and all earlier failures remain immutable.
