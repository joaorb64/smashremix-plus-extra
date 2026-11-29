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

The all-28 save layout ends at `0xA020`, beyond the old 32 KiB capacity. The final
candidate uses the coordinated banked96 implementation from `3c4b31e`, selected
with `character_appender.py --sram-profile banked96`. It retains every record,
splits transfers at each 32 KiB boundary, initializes Bonus3, identifies the
roster/layout and refuses writes to incompatible nonblank storage. Old saves
are not migrated or reset. Legacy32 remains the explicit default for compatible
scoped work; the all-28 delivery must select banked96.

The exact final ROM is preserved in
`artifacts/full-roster-stability-20261129-r2/EXTRA28-SRAM96.z64`, SHA256
`d602190fa083daf571817bfcdc41db0c802358ce48ed2a07d9a943c04e5bba85`.
All 59 combined controls pass with zero skips: 33 CSS/generation controls,
14 TagTeam controls, four save-generation controls and eight compiled save
controls. The cold story sweep covers all 123 concrete fighter IDs, checking
every declared primary/submotion and model root. The preview sweep includes
all 124 renderable IDs. Native variants with no primary motion use their
declared submotion. The test CPU supports the low word of DADDU register moves
used by Menu.export_; general 64-bit additions still fail closed.

Compiling legacy32 after integration gives byte-exact parity with the preceding
CSS candidate (`cc7bba0d...`). All 5,160 tracked character/stage inputs remain
unchanged during the clean build, and InputDelay is canonical. The first failed
fixture logs and the corrected 59-pass log are retained separately.

Live backend checks found that installed Project64 3.0.1 routes SRAM writes only
through physical `0x08010000`; its bank mapper alone does not establish 96 KiB
support. An isolated official portable Project64 Dev4.0.0-6807-777fbdf routes all
three banks. It created a separate save through logical `0xA014` (40,980 bytes),
with the correct version/layout header and nonzero second-bank data, and reloaded
it. The original install and older user saves are preserved. Interpreter mode
has displayed the title and attract demo. Recompiler compatibility is recorded
separately in local evidence; no gameplay acceptance is inferred from booting.

On EverDrive-64 PRO, select the 96 KiB SRAM profile and Start Game/STD. The
manufacturer documents the profile and warns that IGM occupies the Expansion
Pak required by this ROM. Automatic Pro parsing of the legacy ED40 header and
an actual Pro save roundtrip have not been verified. The user's story and
simultaneous-controller gameplay trials remain pending.
