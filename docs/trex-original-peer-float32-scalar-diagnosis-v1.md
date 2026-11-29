# T. rex original-peer Float32 scalar diagnosis

Actual prefixc2de301f/rootacedd84f remains failed after three rows and8700
candidate point queries. The original unmodified-program peer fails first at
Idle.25, game34 TX: native44E04D28 versus reader44E04D29, one Float32 ULP
(0.0001220703125) above the unchanged1e−4 scalar bound. This happened before
the candidate quarter comparison. No old row is credited to a future prefix.

The actual primary `objanim.c` player computes CUBIC intermediates and weighted
terms asFloat32. Captured instructions8000CDB4..CE34 round every operation;
weighted sums are explicitly left-associated atCE14,CE28,CE34. Its2×term is
strength-reduced toADD.S atCDDC. LINEAR isMUL.S atCD9C followed byADD.S atCDA4.
The shared `model_files._anim_value` has the same algebra in Python double.
`figatree`, `jointanim` and the quarter sampler use that shared expression; a
later Float32 output cast does not reproduce intermediate native rounding.

The new T-specific value helper is diagnostic only. It evaluates STEP,
LINEAR and CUBIC from six actual captured AObj operands using the guarded
native operation order. On the already saved failing state it predicts all21
active AObj value words exactly, including44E04D28. This is arithmetic evidence
from an existing state, not a newly executed parser/player or independent
byte-reader qualification. No shared reader, writer, packet or source changes.

The root-only witness installs only the original two programs through the
unchanged constructor/loader/AObj allocator. A private CPU subclass observes
instruction fetches and ordinary steps, delegating every instruction to the
original interpreter. The constructor factory is restored immediately after
each installation. It supplies no new trap, native result or state write.
Actual AObj initialization/allocation and owned DObj/AObj pairs remain checked.

It samples original Idle0/.25/.5/.75/1 and FIVE_GUN0/.25/.5/.75/1/8/8.25/9:
13 selected states,42 intermediate states and40 ordinary sequential updates.
There are no geometry queries, new-candidate installations or cache resets.
The same real flags8/Main descriptor8/zero-lock/quarter-rate paths execute.
True NULL and parser/graph/domain checks remain in the original check helper.
Only its specifically reproduced scalar rejection is recorded as a retained
negative; unexpected structural errors still fail the diagnosis.

Selected game12/13/19/21/34 arithmetic records actual AObj words, GPR pointers,
FPU operand/result words, PC/opcode sequence and native floating operations.
Every observed elementary operation and complete ordered value-expression
block must agree bit-for-bit with the private expression. The exact saved
game34 quarter operands and old rejection must reproduce. First-fault state is
captured before the existing loader restores its call frame. Kinds actually
observed are reported; unobserved LINEAR behavior is not promoted from a
formula or static opcode listing to native playback evidence.

A diagnostic pass can justify a separately reviewed T-private reader change.
It cannot qualify a complete independent byte parser: Float32 rate/duration
and parser-state updates would also need their actual primary/native contract
and byte-derived verification. No `_anim_value` monkeypatch is used. The
unchanged1e−4 comparison, source/world2, source return2e−5 diagnostic, original
packets and every old failure remain intact. New nine-row/full866/END/return,
File, native moving geometry, bindings and GPU positives stay unset.

Exact root-only300-second argv and immutable preparation are under
`artifacts/trex/original-peer-float32-preparation-v1/`. Output is
`artifacts/trex/original-peer-float32-witness-v1/`. No full866 timeout is inferred
from this arithmetic-only witness. No worker native/heavy/Bpy/export/source-save
or package job is run, including during the shared CSS reservation.
