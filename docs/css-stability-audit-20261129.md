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

Further native draw, repeated select/recall/costume and teardown controls are in
progress. Final evidence will be added after those runs complete. Their declared
boundaries include ROM I/O/VPK decoding, particle registration, audio/controller
mailboxes, kernel thread registration and GPU task submission. Fighter/object
construction, pool allocation/recycling, animation and CPU drawing are executed
from the captured ROM, not replaced by success stubs.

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
