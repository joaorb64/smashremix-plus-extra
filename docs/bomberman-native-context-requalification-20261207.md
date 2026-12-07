# Bomberman native initialization requalification — December 7, 2026

The native fixture needed an initialization correction. The generic File runner
mapped 0x80000 ROM bytes at SYS, while the old adapter only recognized a different
length. That put ROM instructions into controller and object-manager BSS. The
abandoned contact V1 run is not contact or miss evidence. Its 80-tick partial
receipt is retained unchanged.

The audit also corrected a48-byte ovl0 BSS overshoot, restored64 initialized ovl2
tail bytes, and mapped the omitted ovl2 initialized prefix. Materials V10 now
imports the same private adapter instead of maintaining a divergent copy.
No character asset, runtime ASM, shared MIPS implementation or ROM byte changes.

The current context is `bomberman-pinned-US-initialized-segments-v3`. Before the
first native File call it verifies five complete BSS ranges. Only the exact16
Task-heap input bytes and declared scene byte are exempted, with values checked.
Controller bytes are zero. The initialized global frame counter is1 from ROM;
it is never seeded. The initialized ovl2 prefix/tail match the captured ROM.
A later ovl0 map preserves the entire already initialized File BSS.

| Segment | Initialized RAM end | BSS checked before first native call |
| --- | --- | --- |
| SYS | 8003FAD0 | 8003FAD0..800A1980 |
| SC plus zbuffer | 800A44D0 | 800A44D0..800C7840 |
| ovl0 | 800D62B0 | 800D62B0..800D6490 |
| ovl2 | 80130D40 | 80130D40..80131B00 |
| ovl3 | 8018CF80 | 8018CF80..8018D0C0 |

Extents follow the pinned US segment configuration at decomp commit
`2a299c082d09df5f01d2f7fbb1bcca53fcfa1f50`. VS and Menu initialized ends remain
8018E480 and803929D0. Compiled Remix data uses the matching captured boot source
and custom_heap extent; this fixture does not execute complete boot DMA or its
rounded padding. Task allocations start at the declared current cursor802459D0,
not the nominal lower arena address that overlaps battle overlays.

All five affected gates pass again on the exact same ROM
`bc805ffb8df621129caf22a3f447084a75355244655d8854f6e88ef93d4f3ed6`, fighter0x4D:

- Five suit materials and local0/4/0 recreation, with native bomb/sprite residency.
- Fresh native fighter construction:24.69s.
- Real native Item factory, root promotion, first stage dispatch and cleanup:27.66s.
- Actual neutral Man0/DK construction, registration and three updates:45.21s.
- Natural native scheduler lifetime:169.46s,180 fuse/18 blast callbacks,
  phases3/5/5/3/1/1, three damaging updates, native retirement and eight-step suffix.

The aggregate is
`artifacts/bomberman/native-context3-requalification-20261207-v1/qualification.json`.
Every new receipt includes context, BSS witnesses and actual adapter/consumer
source hashes. The seven-step job preserves its exact source snapshots. Older
receipts remain historical observations under their original mapping. Source,
RAW export, dependency-graph and serialized tree evidence remain distinct from
these context-dependent execution results. Prior Jet event/warm interaction
claims are not silently requalified by a fresh constructor alone.

The current contact/miss pass traces geometry, native candidate insertion,
HitLog occurrence, Stats processing, versioned damage queue, Params consumption
and applied percent. It is pending. The separate actual Bomberman place/cap
pass is prepared. Neither is accepted by the five gates above. GPU appearance,
full SC/video orchestration, hardware gameplay, stock/recycle behavior and
authentic Hero audio remain open. No emulator or save was opened or modified.
