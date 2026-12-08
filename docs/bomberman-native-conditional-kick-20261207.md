# Bomberman native conditional kick event

The real conditional DownB→kick path passes54.19s on the unchanged installed
audio ROM751fe453, fighter0x4D. This completes the source-event binding beyond
the earlier direct mode2/3 mechanics check.

A real Man0 Bomberman places one native bomb, which grounds naturally. The
actual DropGround constructor performs one read-only mode2 query and selects
E5. Its native animation writes flag **value1** at logical source **clock9**.
The registered KickGround/shared consumer clears the flag before one mode3 call.

The query returns1 with exact selected GObj/Item/DObj snapshot bytes and no
target stores. Mode3's actual PC/SP-matched return occurs before subsequent
Item updates: immediate vx44/LR+1, fuse170 unchanged, exactly two four-byte stores
to Item+24/+2C and no other selected-object byte change. No native Item factory
call occurs. Native pool membership and the original Item generation remain
stable through forty updates, including more than sixteen after the kick.

All forty fuse stores form an observed−1 sequence from armed fuse178. Neither
mode2 nor mode3 writes the fuse or allocates. Nine36-byte native animation
allocations occur during status initialization outside those modes; the first
pilot incorrectly rejected all global allocations. The corrected fixture keeps
those records, rejects allocation inside the modes and requires no new Item
factory/pool change. It does not hide or reinterpret the observed allocations.

Subsequent native updates move the bomb. No fighter flag, clock, fuse, ground
state or position is driven by the fixture. Native File guards remain intact.
This covers a native conditional source event in one grounded facing; it does
not establish physical controller selection, full trajectory, airborne kick,
kick damage or GPU appearance.

Evidence: `artifacts/bomberman/native-source-kick-20261207-v2`, its frozen helper
and durable job logs. The previous stricter global-allocation attempt is retained.
No source asset, runtime or ROM edit was required. The next active integration
pass uses two genuine Man participants for catch, descriptorless hold and throws.
