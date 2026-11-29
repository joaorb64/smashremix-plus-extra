# Rodman effect control observer V11

Actual V10 failed25.6 seconds after12 entry samples and stale4. The exact
native Sin/Cos mapping worked; real status59, resource index, FP and the
four-word/16-byte GFX request passed. Native DustHeavyDouble and NoForce
entries were observed. The free-count read at800FD44C then rejected because
`nonforce_false_entry` was absent. Receipt `97569af8…` remains negative.

The cause is the observer location. In unchanged `tests/blitz_mips.py`,
`Mips.run` fetches each instruction at239 and dispatches branches/jumps at
241–264. Only noncontrol instructions call `ordinary(pc)` at266. Therefore
the old `ordinary` observer cannot see these real control instructions:

| PC | Word | Native role |
| --- | --- | --- |
| 800FD43C | 14800009 | BNE at allocation entry, before a0 is repurposed |
| 800FD45C | 03E00008 | Early JR when the free count is below5 |
| 800FF418 | 10000058 | Constructor's unconditional NULL branch |

V11 moves only those three observations to `read(instruction=True)`. The
original fetch result is obtained first, checked against the pinned word,
observed once and returned unchanged. Noncontrol prologue/NULL-return/status
observations remain in `ordinary`, so ordinary's repeated instruction reads
cannot duplicate those counters. Unexpected repeated control fetches reject.

At the real allocation entry a0 must still be false, RA800FD4C8 and the
NoForce count1. Its native instructions later repurpose a0 to801313C0; that
is the recorded V10 free-read state, not a reason to change the entry guard.
The real count read must remain0. The genuine JR/delay slot must produce
NULL before the ordinary return observer accepts v0=0; the constructor branch
and native scratch clear remain required. V11 supplies no register, branch,
allocator, position, matrix or effect result and changes no VM instruction.

Five fresh helpers reuse the frozen V10 lookup mapper and original V6 audio
callback. V10/116, its negative output, original production138 and canonical63
remain intact. Status/resource/header/owner guards, empty headless cosmetic
pool, source29/native20/physical23, all bounds and native functions are unchanged.
The empty pool is not live effect residency or GPU acceptance.

Static dispatcher checks and synthetic fetch/ordinary controls are separate
from native execution. The root must run a fresh40/stale4/AV3/effect5 first,
then same-helper fresh243 and full1690. No V10 or older partial-row union is
accepted. All V11 positive pins remain unset. The held production successor
must be revised to this actual producer chain only after its hashes freeze.
