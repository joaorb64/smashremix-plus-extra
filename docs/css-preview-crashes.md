# Full-roster character-select memory and four-player fixes

The November 28 all-28 ROM could stop immediately on entering 1P character
select. The shared loader permanently preloaded every model larger than its
118,784-byte preview slots. A read-only snapshot of that failed session shows
the 1P screen, main-heap cursor `0x807D7F50`, and only `0x280B0` bytes left in
expansion RAM. Several remaining previews require more than that. The first
large preload began at `0x8032E4A0`; the original region ended at `0x803903E0`.

The old recycler also bypassed previous-frame protection on exhaustion and
could force-reuse slot zero. Its 1P/bonus path always reset slot zero, even
when the old preview still used it. Increasing the old uniform pool to eight
slots would exceed the full-roster 1P memory budget.

The generator now retains the twelve native initial models and loads other
previews on demand. It reserves six buffers through native malloc, allowing
the existing expansion-memory allocator to enforce region boundaries. One
buffer is reserved for the largest dependency set (currently Sonic); five
buffers fit the next-largest set. Sizes come from the complete native/extra
allocation table, including the unchanged dependency budgets and loader pad.
Original meshes, dependencies, package binaries and canonical InputDelay are
unchanged.

Recycling excludes live model owners, variant aliases and both previous/current
frame slot references. Exhaustion returns no slot. The ID getter and all four
native preview-change callers defer the selection before committing its ID or
destroying the old model. A later frame retries normally. Thus simultaneous
changes may retry across several frames without reusing referenced memory.
Non-CSS screens continue through their own native loading paths.

`tests/test_css_preview_generation.py` checks source generation and preserves
the native allocation table. `tests/test_css_preview_runtime.py` executes
captured MIPS code, including actual native malloc/heap reset, the six-buffer
1P/Training memory budget plus 384 KiB for late UI allocations, four-player defer/retry, 1P/bonus lifetime, shared/variant
owners, full exhaustion, all four preview-change guards, every extra fighter's
fitting slot, cache reuse and non-CSS bypass. Rendering registration and file
DMA are explicitly declared service boundaries; these tests do not validate
GPU rendering or live gameplay.

Run compiled tests with matched `CSS_TEST_ROM` and `CSS_TEST_SYMBOLS` through
`scripts/heavy_resource.py`. The full-roster candidate, immutable symbols,
package hashes, CRC/boot report and regression output are kept under ignored
`artifacts/full-roster-css-fixed-20261128/`. The previous failed ROM and read-only
snapshot remain under their original artifact directories.

Live acceptance: enter 1P select immediately; cycle the extra roster; then use
four live VS panels, switch extras simultaneously, share a fighter, change
costumes, start a match and return to select. The user operates Project64;
offline passing results do not substitute for these live results.

## Live Training failure after the first revision

The eight-slot revision at1279824 still froze on Training select. Its live
snapshot has screen0x12/frame0, all buffers allocated, original cursor8038DC80
and expansion cursor807FDB30: only19,504 bytes remain across both regions.
Later UI/player allocations were missing from the first offline budget test.
The saved main thread is stopped in native malloc at80006CF4 with a65,264-byte
request (FEF0); neither remaining region fits it. The expanded test executes
this same request after the conservative late-setup reservation as well.
The six-slot revision releases520,608 bytes, retains capacity for four live
previews and safe defer/retry, and requires384 KiB of real native malloc after
cache reservation against both captured baselines, with64 KiB still spare.
The failed eight-slot ROM and live snapshot remain preserved; its twelve
passing tests do not constitute live acceptance.
