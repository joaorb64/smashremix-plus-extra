# Bomberman bomb cap and lifetime after rebirth

Current91862468, scoped fighter0x4D/manualv10, passes the targeted post-rebirth
test. The heavy job exits0 in595.2s; native fixture duration is590.74s.
No ROM/source package change is needed.

The test first completes its own genuine constructor-boundary KO/rebirth.
It preserves that entire passed result as immutable `stock-prefix.json` and
binds its SHA256 before any later Item calls. Current player number is3;
GObj/FP remain the actual native allocations. This is a fresh context, not
a restored RAM snapshot or rows borrowed from the earlier stock test.

Three actual `release_(mode1)` calls then each complete one real native Item
factory invocation. Three distinct live GObj/IT/DObj pairs consume precisely
their native slots and retain the current fighter's owner/creator pointers.
The fourth call returns0 before factory/malloc, leaving the exact live list,
free chain, full0x39C Item bytes and protected object headers unchanged.

Actual `gcRunAll` continues without host fuse, phase, position, status or
ownership writes. Each Item has180 fuse callback entries at180..1, then18
blast entries at18..1. All prior returns are0; each final blast returns1 to
native caller8016F598.594 real callback return tokens close with matching
RA/SP after their delay slots.

All three retire at post-rebirth tick197. Each final return precedes its
committed native SW at8016DFF0, which pushes that IT into the free chain.
The source-proved next-link/old-head relationship also matches the final
ordered free-chain readback. Each GObj is unlinked and its native Item slot
restored exactly once. Eight subsequent native updates contain no stale
callbacks or reappearing Item generations. The original16-slot set returns.
Legitimate EF activity is allowed; other allocator roundtrips are unqualified.

Evidence is `artifacts/bomberman/native-post-rebirth-bombs-20261207-v2`:
`actor.json`, `stock-prefix.json`, `independent-audit.json` and the pinned
primary native pool-push excerpt. The earlier v1 stopped before creation
because the test CPU lacked a factory observer. That failed result remains
preserved; v2 adds dispatch/return observation without replacing native code.

This closes post-rebirth API creation/cap and the declared native full
fuse/blast/unlink/Item-slot lifecycle. It does not test surviving old-stock
bombs, cross-stock self-hit, rendered effects/audio mixing, full controller
input or user gameplay. Earlier source-event and actual damage tests retain
their separate matching scopes. Character voice slots still use the explicit
NONE placeholder; authentic cue identification and presentation remain open.
