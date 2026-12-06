# Character pipeline paused at the user's request

Historical record: the user explicitly resumed the rolling queue on December6.
Current ownership and assessment are in docs/character-development-status.md
and the latest work log. The shutdown facts below remain preserved.

The user stopped the rolling character lifecycle on November 29, 2026 so the
other chat can harden the game. Do not refill worker slots, retry failed jobs,
advance prepared studies, export, render, build, install packages or launch an
emulator from this queue until the user explicitly resumes character work.
The final assignment was one critical audit of existing appearance evidence,
beginning with Scorpion and Sub-Zero. It is complete in
`docs/character-appearance-audit-20261129.md`: 43 images inspected, with the
runtime missing-leg/head defects still open and sixteen imported packages
explicitly unaudited. Both workers have stopped. No fixes were made.

## Shutdown evidence

At 2026-11-30 01:46:31 UTC, none of this coordinator's recorded task names or
three batch drivers was running, and the shared heavy-resource lease was
absent. No active owned process needed termination. All recorded standalone
jobs had already exited. The Mises visual batch stopped on its failed second
job; the remaining ten commands were never launched. Mundo's eight renders
and Godzilla's four renders/four encodes finished. No follow-up encoders,
retries or studies will be started.

The exact task/driver inventory, process snapshot and logs are retained in
`artifacts/character-pipeline-stop-20261129/owned-jobs.json`,
`process-state.json` and `job-outcomes.json`. Twelve pending helper sources
were parsed without execution and frozen in `frozen-sources.json`.

Worker1 saved its existing read-only CSS observations and stopped. Worker2
owns the appearance audit only. The shared CSS/runtime hardening chat,
its later native-actor jobs, and the user's Project64 session remain untouched.
An empty character queue does not mean that unrelated hardening jobs must stop.

## Final job outcomes retained for a later resume

These are bounded offline observations, not gameplay or appearance acceptance.
No package was installed as a result of these final studies.

| Study | Recorded outcome and remaining boundary |
| --- | --- |
| Sub-Zero quiet entrance resources | Full 1,028 rows, 1,024 updates, 26,728 role observations and direct Wait controls passed; scalar difference zero. Result `a6b527f4`. Natural entry callbacks, current appearance and GPU remain unproved. |
| Achilles ground resource prefix | Corrected caller ABI passed 60 selected rows, 248 updates and 276 checks, result `97dbfa27`. Full 1,319, constructor, world/hurt and native finite completion remain unrun. Original host-API failure is retained. |
| T. rex native Size and foot traversal | Size primitive `f43a3ed3` and private four-field writer/traversal `865c0cdb` passed their stated bounds. Old leaf-foot selectors faulted at the expected native accesses; new chains reached the bounded prefixes. Full IK, item anchors, collision, real model emission and fighter lifecycle remain unproved. |
| Godzilla native breath | Actual native pair `d588884d` failed the original world bounds. Winding study found zero passing candidates; protected-root error remains. Continuous/packed previews and muzzle transfer `2d25cf8b` do not override that negative. No breath binding installed. |
| Mises RUN | Exact RZ strips and the bounded coupled RY/RZ study found no passing lattice candidate. No packet or source adoption. Entrance packed-front render failed after the first source-front render; batch incomplete and not retried. |
| Mundo retained Idle event | Probe failed before any native parser/event calls with host `KeyError: IDLE`, result `ac7850e4`. Direct Wait follow-up is still held. Full entrance renders are offline evidence only. |
| Zangief ground clearance | Full in-memory 1,347-row study `b09a9c52` passed its original predicates. Saved-source35 author/audit remain prepared and unrun. |
| Gyarados | All 1,088 choices in the existing restricted family were excluded by necessary bounds. Expanded original37-target screen remains prepared and unrun. No general rig impossibility claim. |

## Local hardening handoff, without further investigation

The completed TagTeam initial allocation trace is
`artifacts/tagteam-initial-native-files-20261129/observations-v2/initial-native-heap-files.json`,
SHA256 `22eee1ef63917aa8f44b63068591ce283d65434362e98f6caadd238088570d16`.
All seven fixture observations completed; only the DK control completed its
load, while six reached the real allocator refusal boundary at `0x80006D30`
with fixed `0x4C000` heaps. The trace observes the actual allocator branch
before the missing fatal logger; it substitutes no malloc/File results.
This is a concrete bounded allocation counterexample, not a captured hardware
crash cause or complete match-memory qualification. No heap/runtime fix was made.

Worker1's existing constructor/lifecycle coverage report is
`artifacts/shared-css-native-actor-lifecycle-review-20261129/worker-review-paused-v1.md`,
SHA256 `2ad2ad80279f85c8c7bea153cb5c496cd2b896605561be9f172a604e5fd9292f`.
It distinguishes the passing File fixtures from actual scene-owned actor
construction, object/animation allocation and destruction/reuse coverage.
The other hardening chat owns all corrections and further validation.

## Preserved delivery boundary

The last offline roster candidate remains
`artifacts/full-roster-blitz-shield-20261129/EXTRA28-BlitzShield-SRAM96.z64`,
SHA256 `f85d6b1cd5b3048fa758b062fa11745c7eeb0a5306b8e00834aa8e71a189c2f9`.
Its 59 matched controls are historical offline evidence, not a new stability
claim. No new emulator session, ROM promotion or save migration was performed.
Preserve all pending source scenes, packages, partial renders and negative
reports. The user-reported in-game appearance defects remain open until
matching runtime evidence establishes their correction.
