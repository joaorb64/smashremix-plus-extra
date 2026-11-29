# T. rex endpoint angle arithmetic

This is a static operation-order comparison, held for actual native endpoint
evidence. The fresh source witness `c472c330` finds exactly equal Idle0/firing96
source bases, world/skin matrices and all1388 evaluated points. No source or
packet repair follows from the older primary-lookup prediction.

The captured ROM uses Float32 factor `4422F983` (651.8986206054688) for both
functions and quarter-turn `3FC90FDB`. Sin executes MUL.S at800C784C,
TRUNC.W.S at800C7850, MFC1 at800C7854 and ANDI0FFF at800C785C. Cos first
executes ADD.S at800C78C8, then MUL.S at800C78D0, TRUNC.W.S at800C78D4,
MFC1 at800C78D8 and ANDI0FFF at800C78E0. The original mirror/sign branches
then choose and possibly negate the recorded Float32 table entry.

| Input word | Function | Float32 product | Truncated integer | Masked index | Result word |
| --- | --- | --- | ---: | ---: | --- |
| π `40490FDB` | Sin | `45000000` =2048 |2048 |2048 |`80000000` |
| π `40490FDB` | Cos | `45400000` =3072 |3072 |3072 |`BF800000` |
| 13π `42235CE2` | Sin | `46D00000` =26624 |26624 |2048 |`80000000` |
| 13π `42235CE2` | Cos | `46D80000` =27648 |27648 |3072 |`BF800000` |
| −7π `C1AFEDDF` | Sin | `C65FFFFF` =−14335.9990234375 |−14335 |2049 |`BAC91080` |
| −7π `C1AFEDDF` | Cos | `C64FFFFF` =−13311.9990234375 |−13311 |3073 |`BF7FFFAC` |

The labels π/13π/−7π describe the intended angles; their stored Float32 words
are approximations. Truncation toward zero after the native Float32 multiply
does not make the negative returned word periodically identical to the start.
Mathematical equivalence alone does not establish native table-bin equality.

The small reproducer under
`artifacts/trex/native-end-angle-arithmetic-v1/reproduce_operand_table.py`
uses exact rational operands and integer quotient/remainder nearest-even
Float32 rounding for each ADD/MUL stage. It reads the recorded table words and
compares each result/index with the unchanged `PrimaryLookup.value`. All six
agree. Thus static evidence currently supports no reader-only correction.
The full operand/index table and hashes are saved beside the reproducer.

The next comparison is the actual end-angle diagnostic: native FPR operand
words, MUL/TRUNC/MFC1/index instructions and cached matrices, including real
END/hold behavior. A warm cache may avoid new trig calls, which must be reported
as observed. If native instructions agree with this table, the discrepancy is
an encoded-angle/native-grid representation issue; any reproducible serializer
proposal would be a separate held candidate. If they differ, preserve the
first exact operation/word discrepancy before proposing a private reader fix.
No shared reader, source curve, packet, native result or acceptance is changed.
