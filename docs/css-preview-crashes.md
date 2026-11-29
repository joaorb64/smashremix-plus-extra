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

The current generator loads every preview on demand, including the twelve
original fighters. It reserves six buffers through native malloc, allowing
the existing expansion-memory allocator to enforce region boundaries. One
buffer is reserved for the largest dependency set (currently Kirby); five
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

All four native setter function entries are also guarded before destruction,
covering direct calls from costumes, Random and mode-specific paths. Blocked
direct calls queue a screen/target-specific retry; cancellation or scene changes
retire it. Live GObjs determine current ownership each frame, while the previous
frame remains protected. Unselected/closed panels release their ownership after
that grace period. Training scans its two real panels, not four VS structures.

General heap reset now clears all eight physical owner records, owned primary
and variant Main pointers, pending requests, alternate loader state and cache
readiness. Pointer invalidation is restricted to the old slot's bounds. Each
new CSS entry separately clears all Main cells before allocating new buffers,
so the preceding practice match's pointers cannot satisfy a preview load. The
native scene manager remains responsible for object/File-manager destruction
and reinitialization; resetting our metadata does not replace that work.

`tests/test_css_preview_generation.py` checks source generation and preserves
the native allocation table. `tests/test_css_preview_runtime.py` executes
captured MIPS code, including actual native malloc/heap reset, the six-buffer
1P/Training/VS memory budgets plus 768 KiB and the captured 65,264-byte late
request, four-player defer/retry, 1P/bonus lifetime, shared/variant
owners, full exhaustion, all four native setter guards, all 123 concrete
fighter IDs' fitting slots, cache reuse and non-CSS bypass. It also executes
50 scene reentries, Zangief unselect/reclamation, real Z/R cycling through all
33 bonus entries, and the actual Training match-exit hook (t2=0) for all four
controller ports, including temporary pause-owner restoration. Audio, settings
UI, renderer construction and File DMA have explicit service boundaries. The
actual task-manager destruction/render loop is not simulated; separate reset
and CSS-entry hooks execute afterward. These checks do not validate GPU
rendering, the complete scene transition, or live gameplay.

Run compiled tests with matched `CSS_TEST_ROM` and `CSS_TEST_SYMBOLS` through
`scripts/heavy_resource.py`. The full-roster candidate, immutable symbols,
package hashes, CRC/boot report and regression output are kept under ignored
`artifacts/full-roster-stability-20261129/`. The previous failed ROM and read-only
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

## November 29 selection and practice-match-return pass

The six-slot ROM still failed after selecting/unselecting Zangief and cycling
extras with only P1 open. User also reports a crash leaving the actual Training
practice match. The preserved live capture is VS CSS0x10/frame346, not a captured
Training exit: `artifacts/css-stability-20261129/live-before.ram`. Its main thread
is in native malloc80006CF4, requesting36 bytes from the AObj allocator, with
cursor807FFFEC/ceiling80800000 and only28 bytes in the leftover original region.
Finite valid SubZero animation tracks were present. This establishes memory
exhaustion at that capture; it does not establish a malformed animation or leak.

The first Mario model in the old captures identifies pre-original-preload
cursors8023F870 (1P),8023E8F0 (Training) and802459D0 (VS). Tests now initialize
against those captured cursors. Removing unused originals supplies additional
headroom while allowing originals, Kirby included, to use the bounded cache.
The old twelve-original policy and incomplete scene/setter coverage are
superseded by this revision. Match-exit cleanup is implemented, but the reported
Training crash's precise live failing instruction remains unknown.

Candidate: `artifacts/full-roster-stability-20261129/SmashRemix-EXTRA-All-28-Stability.z64`.
SHA256 `c58799ff0187b8a5023c84db826322f1f01cc9bc6c6af4629bd5bbd59e867121`;
CRC356F33A6/300721A1. All28 packages were freshly appended; their5160 tracked
character/stage inputs stayed byte-identical during the build. Canonical
InputDelay and offline boot/CRC checks pass. Project64 was reopened with the
candidate and its8MB profile (PID16428); this observes launch, not gameplay.
On November29 the user confirmed both reported sequences work in this ROM:
leaving the actual Training practice match back to character select, and
selecting Zangief, unselecting him, then pressing Z with only P1 open. These
two regressions now have live user acceptance in addition to the22 offline
checks. Four-player transitions and TagTeam still need separate live acceptance.

The other coordinator's existing worker supplied an independent read-only
review at `artifacts/shared-css-training-lifetime-review-20261129/worker-review.md`.
It confirms that eight protection bytes are four previous plus four current
references, not eight allocated buffers. It also identifies a separate TagTeam
replacement scan without a four-slot bound and a fixed match-heap size requiring
an actual dependency-closure audit. The CSS model size alone does not prove that
TagTeam's different full-file/preload graph overflows. TagTeam source was not
modified in this pass; its match-pool/compaction follow-up was handed back to
that coordinator, with shared build ownership released and the user's new
emulator PID explicitly reserved.
