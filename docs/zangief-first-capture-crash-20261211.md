# Zangief first-capture crash

The current43 package's genuine two-controller native capture baseline failed
after455 completed GC updates. One WALK32 approach, a natural release into two
Wait states, and one B attempt reproduced the predicted read fault at
PC800C9A4C, address00000004. This is CPU execution of the captured R4 ROM;
it is not a hardware or emulator gameplay observation. R5 has the same Zangief
package. The earlier raw80 approach failed before B and did not reproduce it.

The bounded review proves the actual order at capture tick6:

| Native boundary | Captor status | Hidden29 pointer | Hidden flags |
| --- | --- | --- | --- |
| CommonCatchPull return | CatchPull167 | 80342568 | 10000000 |
| Custom HOLD SetStatus return | HOLD239 | 00000000 | 00000000 |
| Victim CapturePulled first physics | HOLD239 | 00000000 | 00000000 |

Native matrix construction then dereferences the missing joint. The custom
victim-physics hand alias is installed after this initial native capture call,
so it cannot protect this boundary. Native ftMainSetStatus ejects hidden parts
when their previous flag is absent from the new motion descriptor. The current
HOLD declaration uses1. The proposed one-token change10000001 preserves the
heavy attachment; the existing26-entry HOLD packet already has its matching
auxiliary channel. This is a concrete fix hypothesis, not an accepted fix.

Evidence is preserved locally under
`artifacts/zangief-native-capture-20261211-v1/baseline-current43-plus1-v2`.
The186MB inner receipt is reviewed with bounded mmap extraction, without loading
the whole JSON. The sealed review is
`artifacts/zangief-current43-capture-fault-review-20261211-v1/first-capture-NULL-review-v2.json`
(SHA256bff1b70e0aa6bec0c1ffcc8472225f2b9014e91cbdcac67ae704b17d4b25e795).
Primary source and actual compiled spans are pinned in the capture contract.

Root started a private experiment at18:32UTC. It runs the same typed source,
File, native input, actor and allocator assertions, then changes exactly the
HOLD flag word in the initialized ROM buffer before native execution. Physical
ROM and canonical43 files remain exact. It is explicitly an experiment, not a
compiled-source successor or a delivery ROM. Actual capture/hold/throw/release and cleanup remain delivery gates. The later
source-only checkpoint below is a candidate, with those gates explicitly open.

The user-operated emulator and all saves remain untouched.

The V4 initialized-buffer experiment passed the original NULL boundary and
executed capture, hold, landing, throw and release. All33 deliberate hand16
aliases were restored from the actual native caller stack. At tick151, Mario
entered native DownWaitU with motion-2; the original rich body reader rejected
that legitimate NoAnim descriptor. This negative report is preserved, and its
cleanup is not accepted. It is not evidence of a second native NULL fault.

Checkpoint2aa2a318 adds the exact source flag plus a closed44-file source layer.
All41 other original inputs and all17 source/packet bindings remain unchanged.
The original43 contract body remains intact behind three explicit dispatches.
The R6 build captures this candidate; it must pass an actual compiled native
capture and destruction cycle before delivery. The new observer recognizes only
Mario DownWaitD/U's actual signed-2 row and retains real FP+0x198 flags. It keeps
all native DObj ownership, tree, FTParts, finite-state and lifecycle checks.
It does not invent a File or frame bound or alter native memory for observation.
