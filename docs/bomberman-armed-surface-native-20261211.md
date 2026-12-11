# Bomberman armed surface qualification

The delivered R5 ROM now passes a fresh native Hyrule4 test of one raw Neutral-B
throw with no opponent. The real item allocator, stage collision and Map callbacks
execute. The bomb spawns at update8, arms through its actual mode0 release, and
detonates on floor contact at update68 with119 fuse units remaining. All18 blast
callbacks run, three complete updates expose the attack, then the item retires
and eight further updates finish with the fighter in Wait.

All685 observed callbacks return. The exact Item free slot and three processes
return, the fighter returns all12 current AObjs (global active12 to0), and its
FP pool roundtrip and raw controller restoration pass. All8 outer protections
pass; source283 plus the preserved backup284 are unchanged.

Evidence: artifacts/bomberman-native-surface-20261211-v1/current-R5-Hyrule4-plus1-v4.
Root review pins the exact child/outer receipts and R5 ROM. Four RAM/context
inventories are retained; no native draw or GPU result is claimed.

Three earlier fixture refusals remain recorded. The Item malloc return observer
used DEAC instead of actual DEB4; SC already initialized the pools, so no extra
initialization was added. The third output-only sound is native ItemMap FGM46
at8017376C, proven against actual ROM/RAM and primary itmap.c with an unused
return. Two inherited motion observer PCs were internal instructions, replaced
by actual ftMainPlayAnim E07D4 and ftMainPlayAnimEventsAll E0830. No callback return
assertion was waived and no game-source change was needed for this qualification.

The private RUN69 polish remains separate. Its observational V3 reproduces small
local translation drift2.098e-5..4.196e-5 under Blender matrix composition. No
scene/packet was saved, no tolerance widened, and all source protections passed.
Source rotation/export fidelity analysis is the next pass. Hardware feel,
character likeness and final rendered explosion appearance remain manual checks.
