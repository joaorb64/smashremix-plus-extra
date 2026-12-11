# Jack: actual four-fighter pre-entry initialization

The delivered Jack107 full29 ROM `ce774e103e897382e729c2474619205338ffeeb0c2bbe68c2b6ca823a78dad42` now passes a fresh native scene initialization with Jack, Boris, Blitz and Bomberman selected together. This stops immediately before the entry-interface function. It does not establish visible hill drawing, the threaded countdown, natural round start, GPU output or manual gameplay acceptance.

The new receipt is `artifacts/skellington/native-battle-current107-preentry-four-20261210-v3/native-preentry-memory.json`, SHA `c85e83c487e13d74293751c643598464ad2b7742210fc5f225d6fa6001bd3715`. The existing heavy-resource helper ran the job alone in 183.6 seconds. The ROM and its immutable delivery receipts were not changed.

The fixture executes actual startup fighter sizing, video/task initialization, native File relocation, common resources, particle pools and banks, stage and camera construction, all four fighter constructors, battle statistics and the interfaces preceding entry. No fighter, FTData, pose, sizing table, native heap or File publication is supplied by the host. The declared services remain ROM DMA, VPK decoding, libc zeroing and video/controller device transport. The existing finite CPU implementation is unchanged.

All 1,584 observed Task allocations return through actual native code. Native fighters are kinds101,80,78,79, with their actual GObj/FTData ownership checked. The native File-status counts are47 and1, within the physical256 and7 records. Three real particle banks are published. All seven source/readiness/code/primary/InputDelay protection checks pass.

The native allocator initially uses `[8018E7E0,803903E0)`. Loading the second fighter actually invokes the existing `CharacterSelect.increase_heap_` hook and retries in `[806371D4,80800000)`. The observer pins the full compiled hook and JAL/SLTU instructions, watches its actual stores and tail retry, and checks every returned allocation against these two disjoint banks. The intervening framebuffer/program gap is forbidden. No heap extent or cursor is repaired by the host.

At this boundary the high cursor is`80703F54`, leaving1,032,364 high-bank bytes. The saved low remainder is98,864 bytes. These are separate extents, not one contiguous allocation promise. No real fatal allocator branch or repeated native bank retry state was reached.

The preceding baseline863 audit is retained separately. Its original four-player observer rejected a legitimate bank switch because it assumed the arena end never changed; that refusal was not a ROM allocation failure. The corrected baseline one/four observations pass822/1,584 native allocations. The current107 test then executes every initializer again on its own delivered ROM. Its23 native task/scene ABI spans are byte-equal to the passed baseline anchor, while its actual high-bank start and source107 inventory are independently matched. No baseline105 source or native RAM is projected into the current subject.

Reproduction inputs are in `artifacts/skellington/native-battle-preentry-current107-preparation-20261210-v3`: driver SHA `d3ab6dc81703016d15502321585a379303410cec8a7606ba4d2afbbe2e4c4001`, readiness SHA `dc767bcd075b99c170249033137e9b0311f759d69ba052ca4360ea419075e7ba`. Its recorded `inner_argv` is run only through the existing shared helper. The Root job record is `artifacts/near-completion-queue-20261209-r1/Jack-current107-four-native-preentry-bank-memory-v3`.

Blitz's subsequently installed Ground93 recovery is a different source checkpoint and is not in this delivered ROM. Its scoped normal export/build/native evidence remains separate until the next full29 integration. The two-worker finishing queue continues on Boris and Blitz.

## R4 cold entry/camera continuation

The later R4 subject is `1573513026cc` with unchanged Jack107. A fresh cold
native continuation `f5429ad6` completes sizing, video/task, real File/particle
relocation, camera and all four fighters. All nine protection checks pass. It
then stops in the Python snapshot reader before calling appear: the reader
unconditionally reads26 profile joints and dereferences a NULL slot. This
failed overall result does not establish a game-side NULL access or drawing.

The first new-camera attempt `65f20d81` failed earlier because its local HI/LO
adapter decoded instructions before native-observer suppression, duplicating
allocator notifications. Corrected local fallback controls `ab6ee24a` retain
all24 register/FCSR/refusal cases and observe synthetic executed-PC sequences
exactly13/4/4 times. The retained old adapter produces20/5/6 notifications for
the same sequences, confirming the defect. Shared CPU and game sources remain
unchanged. The fresh R4 continuation above executes the corrected adapter.

Its actual camera-owner record points to first Jack GObj2151102352 and
FTData2150046560. The frozen prefix explicitly resets these variables after
constructing all four fighters; last-native-call registers are not evidence
of selecting Bomberman. The next snapshot correction must prove the actual
source/setup/native body domain, retain required-part checks and represent any
intentionally disabled slot explicitly. No fake joint or pose will be supplied.

Visible hill/body drawing, actual submitted roots, GPU output, natural threaded
round start and manual gameplay acceptance are still pending. Existing ROMs,
emulator sessions and saves are unchanged.

## Typed body/entrance pass; drawing arithmetic boundary

Fresh V5 continuation `b50246f4` verifies the source, processed and actually
relocated26-descriptor contract. Native setup creates25 body joints4..28;
TopN0 is live, structural1/2/3 and empty heavy29 are measured NULL. All required
body joints have the actual owner, FTParts IDs, parents and finite transforms.
The native appear API returns statusE0/clock0 with all required parts retained.

The overall result remains failed: drawing reaches the unimplemented64-bit
logical-shift helper at800309B0 before the camera/body draw completes. Its
44 compiled bytes hash `675cfd7a`; actual caller80017C60 passes two word pairs
and stores returned high/low words at80017C68/6C. A narrowly scoped private
instruction extension is being reviewed; no game or shared CPU source changed.
The [manufacturer instruction manual](https://faculty.kfupm.edu.sa/COE/mudawar/coe501/tools_manuals/MIPS64_Vol2.pdf)
defines the64-bit shift operations used here. Full camera/GPU/natural-start
acceptance is still open. All nine source/code/readiness/InputDelay/ROM
protection checks pass.

The queued V4 successor never executed. Root cancelled only that waiting job
after finding its new preflight could retain the prefix success flag on error.
V5 clears success before preflight; host control `7a55b003` demonstrates the
old stale-success negative and new fail-closed result. No actor state was
changed by that reporting correction.

## Complete native callback returns; strict GBI trace still open

Root's exact-helper V6 executes all eight appear/task/scene/owned-display/
prepare/visual/native-body/restore callbacks and304 paired-word shift calls.
All native callbacks return and all nine protections pass. Original report
`f469fa7f` remains failed: the strict software GBI walker refuses actual
G_MW_MATRIX insertion before its final triangle-count/owner-link closure.
The complete cold RAM, frame/task roots and native observer records are retained.
Cached topology/mutation analysis is separate; no matrix operation is ignored,
no world coordinate is invented, and no GPU/pixel/Ready status is claimed.
