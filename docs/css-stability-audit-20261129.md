# CSS stability audit — 2026-11-29

This pass follows reported EverDrive-64 Pro failures in Story, Training and
simultaneous multiplayer selection. The reported card filename was EXTRA28.z64;
the local alias is the older c58799ff build. That does not establish the hash of
the user's SD-card copy or excuse failures in newer builds.

## Corrected native ABI defects

The shared single-player constants are **normalized selection-field bases**,
not native struct starts. They align fighter kind at +0x48. Their actor field is
at +0x30, whereas VS and Training use +8.

| Scene | Normalized base | Actual actor field |
| --- | --- | --- |
| Story | 0x80138EC0 | 0x80138EF0 |
| Bonus 1/2 | 0x80137620 | 0x80137650 |
| VS | 0x8013BA88 + port × 0xBC | base +8 |
| Training | 0x80138558 + port × 0xB8 | base +8 |

Four preview-cache/dispatch paths incorrectly read normalized +8 for Story and
Bonus. Those locations contain static float constants in the actual ROM:
0xC4898000 and 0x40C90FDB. Ownership synchronization then reads an invalid actor
at 0xC4898084 or an unaligned address at 0x40C9105F. Native Story startup followed
by its first real preview update reproduces the former fault in frozen d602.

`preview_actor_` now resolves the correct per-scene actor field. All four callers
use it: eviction safety, the NONE guard, queued-selection baselines and current
ownership synchronization. The existing normalized selection/UI fields stay
intact.

Training's two visible previews occupy a four-element **physical controller**
array. The human can be port 0–3; the CPU is port 1 for human 0, otherwise port 0.
The former two-element lookup/ownership scan ignored a human on port 2 or 3.
After its protection bytes expired, CPU cycling could recycle its live model.
Lookup and the live-actor scan now cover all four actual structs; native startup
clears unused actors.

The earlier synthetic single-player fixtures also placed actors at the wrong
offset. They now use native actor fields and retain the real nonzero static
constants, so an incorrect pointer interpretation fails visibly.

## Captured build and regression evidence

- ROM: `artifacts/full-roster-stability-20261129-r3/EXTRA28-STABLE3-SRAM96.z64`
- SHA256: `901b9d14363da51b7cbeab0b247fbef689fd44a66e54656428a5e99a751694c5`
- CRC: `468FBA42 / 41CD3819`; size 84,079,556 bytes.
- All 28 extra packages, 125 character records, banked96 save profile.
- 61 compiled/source checks passed, zero skips, including native File relocation,
  slot/dispatch controls, Training-exit bookkeeping, Tag Team and SRAM guards.
- The new controls fail five subcases against d602: Story, Bonus 1/2 and Training
  physical ports 2/3. Native Story startup plus its first update separately
  reproduces the actual invalid-address failure.
- All 5,160 tracked character/stage input files were unchanged during the build.
  Canonical InputDelay was preserved. ROM/symbols/source receipts are captured
  together; generated ROMs, logs and RAM snapshots remain outside Git.

## Additional native execution

Local evidence lives under `artifacts/css-stability-audit-20261129/`. Independent
read-only worker reports identify the actual native fields, effect fault chain,
draw pipeline and emulator setting semantics. The character pipeline remains
paused; no character worker/export was restarted. All expensive jobs use the
shared resource lease sequentially.

Before the ABI correction, 248 actual native VS fighter replacements across all
124 renderable IDs and two costumes returned the four live fighters' pool counts
to their initial values. A separate full native VS task/scene test completed 60
queued replacements, name/emblem rebuilds and 480 fighter animation updates.
Its object pools and heap cursor settled after initial growth. These are scoped
CPU lifecycle observations, not live gameplay acceptance.

The rebuilt ROM's native boot sizing routine measured all 125 animation records.
The maximum menu animation remains 65,264 bytes (Meta Knight); these measured
values feed subsequent scene tests, rather than a fabricated animation reserve.
Native Story startup constructs Zangief on physical port 3. Native Training
startup constructs that human and Donkey Kong on physical port 0. Both complete
their first ownership synchronization without the old fault.

The revised ROM then completed these additional native controls:

- Twenty Story and twenty Training select/recall/costume cycles on physical port
  3, with actual name/stock/emblem rebuilds and selected-pose animation. The six
  tracked object/process counters all return to zero after native scene ejection.
- Ten dense/mixed four-player rosters, drawing both graphics contexts. Four Boris
  and four Zangief previews are included. The largest measured graphics allocation
  is 11,248 bytes of the actual compiled 31,384-byte per-context arena. Native
  display-list finalization and length checks also pass.
- Seven more four-player rosters cover native construction, animation and drawing
  of **every one of the 28 extras**, in both contexts. Maximum graphics allocation
  is 10,448 bytes in this pass.
- Nine complete native task/scene entries alternate Story, Training and VS, with
  real object teardown between them. Every return to a scene reaches exactly the
  same heap cursor: Story 0x807400FC; Training 0x807713F0; VS 0x8077BBEC. Their
  remaining expansion headroom is 786,180 / 584,720 / 541,716 bytes respectively.

Declared boundaries include ROM I/O/VPK decoding, particle registration,
audio/controller mailboxes, kernel thread registration and GPU task submission.
Fighter/object construction, pool allocation/recycling, animation, matrices,
materials and CPU drawing execute captured ROM instructions. These services are
not replaced by success stubs. Both actual display contexts are tested; testing
only context 0 would understate dynamic matrix demand. The current ROM already
enlarges graphics arenas relative to upstream defaults; no speculative buffer
enlargement was added.

The diagnostic was corrected when it exposed missing fixture behavior: fighters
use the native 16-bit animation dispatcher, shared object helpers require the
proper overlay ROM delta, and Story costume changes receive a slot pointer from
the preceding native cursor callback. These fixture failures are preserved
separately and are not attributed to the game. The original shared 59 controls
did not execute these complete native paths.

Source correction checkpoint: `1e0c5f9`. The captured build's source-head receipt
predates that commit, but its recorded input hashes include the exact correction.
An isolated copy of the existing Project64 Dev 6807 binary runs the new ROM with
the Interpreter/8MB profile (PID 12884). The original process remains alive. The
new session displayed its normal tutorial and title sequence. Two passive
two-minute observation windows recorded 3,464 samples with no guest fault,
including automatic demo fights. The second window uses the actual allocated
fighter buffer and confirms finite, ordinary match positions. This is passive
observation; no gameplay controls were automated.

Live RAM contains the exact new `preview_actor_` instructions. The isolated save
is 40,980 bytes, has the expected F8/layout header, and contains 2,570 nonzero
bytes beyond the first 32KB. All fifteen payload blocks match captured boot RAM;
the native write gate and compatible-save mode are both enabled. Old saves were
not copied, migrated or overwritten. This verifies the emulator's banked save,
not an EverDrive roundtrip.

## Separate floating-point observation and hardware scope

The preserved Project64 d602 session faulted at 0x8001C6F4 converting a matrix
translation outside signed 16.16 range. The newly created native death effect
copied P1 Wolf's already-invalid X position; collision state records a roughly
−4.29-billion single-frame displacement. The first bad movement writer is not
established. This is an attract/demo fight observation, not proof of the cause of
the user's pre-match EverDrive failures. No blanket float clamp or exception
suppression was added.

At exact Project64 commit 777fbdf, standalone Interpreter forces the 64-bit
execution path regardless of the RDB `32bit` option. Changing that flag is not an
established fix for the Wolf observation. Existing emulator PID 11308 and its
saves remain untouched.

For EverDrive Pro, use the separately identified SRAM96 build with SRAM96K and
the manufacturer's normal Start Game/STD compatibility mode. The actual card's
launch mode is unknown. No firmware/configuration write or physical-card save
roundtrip has been performed. Hardware gameplay and GPU execution are separate
acceptance boundaries; CPU/build passes do not establish crash-free play.
