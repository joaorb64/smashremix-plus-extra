# TagTeam animation reserve ledger correction

The actual banked96 V2 File ledger completed against ROM `d602190fa083`.
It measures Gengar's family at445488 bytes and Blitz's at369344 bytes after
the modeled native common/queue preloads. Both exceed a311296-byte slot.
The four heap sizes and all packages remain unchanged.

Its animation reserve fields are unqualified: compiled `SEGMENT_SIZE_TABLE`
animation words are all zero because boot initializes them. Zero is not a
memory reserve. The immutable V2 helper and result are preserved.

V3 reuses the complete V2 dependency/family calculation and adds a scan of
actual FTData main/menu descriptor arrays. Original menu arrays use the ROM
mapping declared in the captured `Character.asm` macros; custom arrays use
the captured extra-segment mapping. Each eligible File is sized with a fresh
request closure, aligned to16 bytes. The output records witnesses and all125
rows, including the two placeholder slots.

Four times the largest menu-inclusive descriptor closure is a conservative
animation sizing bound. It is not the observed post-boot global at80130D9C
and does not prove complete match free RAM. No heap growth, preload addition,
save access, source/package change or native lifecycle acceptance follows
from this metadata calculation. Real File/cache ownership and match high-water
controls remain required before changing allocation policy.
