# Story and simultaneous character-select stability

This continues the Training-exit and single-panel cycling fixes in `98ee900`.
The user reported a story-mode crash and a crash when two controllers selected
an extra fighter and an original fighter together. Selecting them sequentially
worked. Exact live fault PCs for the new reports have not been captured.

The shared CSS changes leave character packages untouched:

- Fighter construction outside CSS uses the full native file loader. The old
  candidate's actual native relocation path published Main/model pointers but
  left primary motion pointers zero for Donkey Kong, Boris and Zangief in the
  story-match scene. The corrected path publishes both motions and models.
- CSS model budgets come from the current ROM's recursive dependency closures,
  including alternate preview request lists and native allocation alignment.
  Kirby and J Kirby share a permanently retained dependency family; five other
  buffers accommodate four current previews and a replacement. Their Main
  files remain distinct. Previous table values underestimated both fighters.
- Native preview setters queue requests before destruction. A round-robin
  dispatcher performs one successful preview change per frame, preserves each
  controller's argument and the panel's live fighter ID until dispatch, and
  cancels stale requests. Live models and previous-frame ownership remain
  protected. Duplicate sync calls cannot age that ownership twice per frame.
- Empty single-player selection never enters the native setter with a null
  actor. Sandbag's metadata names its actual model resource. Random has a real
  preview model and follows the same availability and sizing rules.

Reproduction and qualification files are preserved locally in
`artifacts/css-story-multiplayer-20261129/`. The old-ROM native counterexample,
matching candidate ROM/symbols, dependency audit, package hashes, assembly logs
and test logs are separate artifacts. Generated ROMs are not committed.

The controls execute compiled MIPS for allocation, cache ownership, native File
lookup/recursive relocation, fighter-data publication, scene cleanup and the
complete empty-selection native setter. They cover all 124 renderable kind IDs
(including Random), mixed original/extra previews in both controller orders,
four queued ports, full story dependencies, and the shared TagTeam heap guard.
ROM DMA, the VPK decoder, particle registration and graphics construction are
explicit fixture boundaries. These checks do not establish rendered gameplay
or emulator/hardware acceptance.

The all-28 save layout also exceeds the old 32 KiB SRAM capacity. That finding
and its banked-save integration are coordinated separately; a CSS-only legacy
save candidate is not the final deliverable. Existing user saves are preserved.
