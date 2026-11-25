# Blitz candidate validation

This is an implementation candidate across Phases 1-4. Live Phase 1/2/3
acceptance remains pending; it is not a gameplay-qualified release.
Boot is now observed in two fresh Project64 processes; see the recovery
record below. Fighter selection and match acceptance are separate gates.

## Committed baseline capture

Baseline commit: `7241fe4` (`Add Blitz fighter foundation, moveset, and offline
validation`). The capture and results below are preserved for that baseline.

- Build: `artifacts/blitz/builds/20261123-023313-767-Blitz/build.json`
- Captured ROM: the adjacent `Blitz.z64` (fighter ID `0x4D`).
- ROM SHA-256: `cadd6e81ede5b035d2b9d59eec9705a7db7b993700b27613dfbd0ac843d5a47f`.
- Source scene SHA-256: `3ad6812a1f37943e84411834004f3bcb06a187608023f15a6a689939f4bf2b9a`.
- Build/export passed with all package inputs unchanged during compilation.
- 73 animation slots, custom shield pose, 17 packed texture tiles.
- Native model: 890 triangles including football and waist cap, 152,192 bytes.
- Source references: 11 original clips; other gameplay/support poses are authored adaptations.

## Polish capture and original startup-failure report

- Build: `artifacts/blitz/builds/20261124-024611-993-Blitz/build.json`.
- Captured ROM: the adjacent `Blitz.z64` (fighter ID `0x4D`).
- ROM SHA-256: `1f7444bfd60a47a1d77141aee71713a8c2ab08ee00318a7999cfb612d75ce461`.
- Symbols SHA-256: `f20e0331378cf5d6706c30664bc4add5b24c2361cbe01749d85fc80cfbdbc2a8`.
- Source SHA-256: `30c4a67fa95a33ab15eefbc36097c053db1832e09a574905f15d3ad8d83f8a5e`.
- Qualification: `artifacts/blitz/validation/polish-candidate/validation.json`.
- All seven groups passed: **58 tests**, comprising 9 move contracts,
  3 installation checks, 23 native-format checks, 5 presentation checks and
  18 compiled native-MIPS runtime checks; **zero skips, failures or errors**.
- The matched-ROM audit passed for 76 resources, 73 animations, 17 texture
  tiles, both native skeletons and Blitz CSS/SP identity. The saved source and
  canonical InputDelay remained unchanged.

The pass addresses the user's jump, animation and special-move feedback:

| Area | Implemented change | Offline evidence |
| --- | --- | --- |
| Ordinary jumps | 8% lower launch impulse; refined ready, takeoff, jump and landing poses | Native input/jump entry comparison gives a 0.92 impulse ratio for all four tested inputs |
| Neutral B | Stronger throw; tick-12 release in a 34-tick Action; release approximately Y=400/Z=250 after the 1.05 size factor; horizontal speed 140, vertical speed -8, gravity 0.45 | Captured native release, ownership and trajectory checks pass; ground/air source release points agree |
| Up B effects | Native jump ring at launch, hand-centered flash at the catch marker and sound cues; launch impulse 79.12 | Compiled calls occur once through hitlag/skipped updates, and interruption suppresses late flash dispatch |

Eleven targeted Actions were polished, with 75 other Action fingerprints
preserved. Native jump values below are rounded for readability; exact float
results and execution boundaries are in
`artifacts/blitz/validation/polish-candidate/jump-comparison.json`.

| Input | Baseline impulse | Polish impulse | Ratio |
| --- | ---: | ---: | ---: |
| Full stick | 104 | 95.68 | 0.92 |
| Full button | 101 | 92.92 | 0.92 |
| Short button | 69 | 63.48 | 0.92 |
| Double jump | 93.6 | 86.112 | 0.92 |

The user subsequently reported that this exact polish capture displays only
black when loaded in Project64, before reaching the game. This overrides any
interpretation of the offline pass as a working release. No emulator was used
by this task to reproduce that report.

The captured polish build passed the stated offline character checks.
Blender previews do not render native effects. Allocation, graphics submission
and open-stage geometry remain test boundaries; visible in-game effect quality
and gameplay feel remain unobserved.

## Startup investigation

The delivered ROM remains immutable, with the SHA-256 recorded above. Its
actual, post-update header CRC is `FFBFC5BF / 0C1A1A3A`, country `45`.
The CRC printed by `rn64crc -u` in the old build log is its input CRC, not the
updated header value; it must not be used to identify the ROM in Project64.
An independent checksum check passes. The bootcode matches the earlier
capture and donor. The boot DMA still loads ROM `02C00000` to RAM `80400000`
for `001B0000` bytes. The custom heap grew only `120` bytes, without crossing
that DMA boundary.

Read-only inspection found no matching installed Project64 RDB profile for
either the polish or earlier baseline CRC. The installed revision already
defaults to 8 MB ([Project64 revision 2df3434 settings source](https://github.com/project64/project64/blob/2df3434/Source/Project64-core/Settings.cpp#L120)),
so a missing Expansion Pak setting is not a confirmed cause.
Other unknown-ROM defaults differ from the repository's compatibility
template. An exact-ROM RDB snippet is now packaged by the build and offline
verification tools, alongside an explicit header/checksum/boot-DMA report.
Generating that file does not install it, modify emulator settings or prove
that the startup failure is fixed.

The expanded verification passed all nine check groups, including **67 tests**
(the earlier 58 plus nine boot-check regression cases), without skips or
failures. Evidence is in `artifacts/blitz/validation/black-screen/validation.json`;
the adjacent `boot/boot.json` and `boot/Project64.rdb` identify this exact ROM.
The build wrapper also passes PowerShell syntax validation. The character
source, captured ROM/symbols and canonical InputDelay remain unchanged.

A clean rebuild of the installed matched package (`-SkipExport`) completed
successfully at `artifacts/blitz/builds/20261125-021316-728-Blitz/build.json`.
It reproduced the delivered ROM and symbols byte-for-byte, including their
recorded SHA-256 values. The new build's boot gate passed and captured its
RDB section. This is reproducibility evidence, not a repaired ROM.

`artifacts/blitz/boot-audit/rom-pair.json` also accounts for all 48 changed
words in the first MiB compared with the earlier capture. Every native
sprite/audio bank relocation is correct; sprite/image and audio payloads
match. Expected relative MIDI offsets preserve their absolute targets.
The complete Boot scope, including `Boot.load_`, is byte-identical.

The build now rejects an invalid final checksum or boot DMA and records the
post-update CRC. Candidate verification also rejects ROM/symbol hashes that
no longer match their capture manifest. These are additional offline gates;
they do not simulate whole-game startup. At that point, a successful fresh
boot remained unverified under the instruction to keep the emulator closed.

## Observed boot recovery

The user subsequently authorized live emulator diagnosis. A full saved-Blender
export and build completed at
`artifacts/blitz/builds/20261125-021921-611-Blitz/build.json`, with current
fighter ID `0x4D`. All 67 offline tests passed afterward; see
`artifacts/blitz/validation/live-rebuild/validation.json`. The native source,
matched package, canonical InputDelay, ROM and symbols remain unchanged from
the captured polish SHA-256 values above.

The old Project64 window closed while its process remained alive. A new
launch detected that stale process; after it exited, the reserved emulator
was restarted cleanly with the exact rebuilt ROM. Two fresh processes then
rendered the Remix startup notice and live tutorial. Native screenshots also
show a subsequent character-biography screen. Boot is observed, and the
reported black startup did not recur in these clean launches. This establishes
recovery after restart; it does not identify a ROM-code defect.

Environment: Project64 `3.0.1.5664-2df3434`, GLideN64 `rev.c36ffa9`, with two
CPU cores and below-normal priority. No ROM patch, temporary InputDelay
harness, RDB installation or graphics/core/controller setting change was
needed. The Windows capture helper still timed out, so evidence uses
Project64's native F3 graphics-plugin screenshots, inspected directly.

Evidence: `artifacts/blitz/live/boot-recovery/live-boot.json` and adjacent
startup/tutorial/biography PNGs. Both the emulator and shared heavy-work
leases were coordinated across chats. This passes the boot gate only;
Blitz selection, spawning and move gameplay were not accepted by these tests.

## Baseline phase status

| Phase | Implemented | Acceptance still needed |
| --- | --- | --- |
| 1: foundation | Native 26-joint fitted model, locomotion, package and ROM | Observed selection, spawn, movement, damage, KO/respawn and finished stock match |
| 2: moves | Football neutral B, pass-catching up B, spear down B, stiff-arm A, grounded shoulder running A; other combat/support actions | Live hit/shield/whiff, interruption, short fighters, reflection and two-player ownership |
| 3: polish | Original charge/catch references, tucked charge, overlapping waist cap, ROM football laces, marker-driven contact/release, complete identity art | Live animation and spacing review, recovery/ledge/item coverage, balance and alternate costume polish |
| 4: asset needs | [ASSET_NEEDS.md](ASSET_NEEDS.md), including inventoried source audio and exact integration gaps | Audio audition/mapping; optional user assets only if the local banks cannot supply selected clips |

## Baseline offline result

All seven offline check groups passed. There were **56 passing tests**:
9 move contracts, 3 transactional-install checks, 23 native-format checks,
5 presentation checks and 16 compiled MIPS runtime checks, with **zero skips**.
The compiled-ROM audit verified 76 resources, 73 animation payloads, 17 texture
tiles, both native skeletons and the installed Blitz CSS/SP identity.
Source scene and canonical InputDelay hashes were unchanged. Full results and
per-check logs are in `artifacts/blitz/validation/final-candidate/`.

The native runtime checks cover actual command parsing, marker windows,
short-opponent collision in both facings, football release/trajectory, native
reflection, expiry/owner cleanup, ground-air transitions, spear launch/brake,
catch recovery/helpless/landing, display-pointer restoration and per-fighter
action dispatch. Allocation, graphics submission and open-stage geometry are
explicit test boundaries. This is not a whole-game simulation.

## Live gameplay status

The earlier user instruction requested continuation **without the emulator**,
so the original candidate validation ran offline. An earlier
Project64 capture/control attempt failed; its historical details remain in
`artifacts/blitz/live/backend-blocker.json`. The emulator lease was released.
The user later authorized the observed boot recovery above. Fighter gameplay
remains untested; `verify_candidate.py` itself never invokes an emulator.

The clean candidate retains canonical `InputDelay.asm`; no test harness is
embedded. Build, render and offline native-instruction evidence must remain
separate from live gameplay evidence.

## Reproduce baseline offline checks

```powershell
.venv/Scripts/python.exe scripts/heavy_resource.py --task 'Blitz candidate verification' -- .venv/Scripts/python.exe scripts/blitz/verify_candidate.py --build artifacts/blitz/builds/20261123-023313-767-Blitz/build.json --output-dir artifacts/blitz/validation/final-candidate
```

This verifies the matching captured ROM/symbols/export, records per-check logs,
and writes `validation.json`. It never marks gameplay accepted.

For the qualified polish capture, use:

```powershell
.venv/Scripts/python.exe scripts/heavy_resource.py --task 'Blitz polish verification' -- .venv/Scripts/python.exe scripts/blitz/verify_candidate.py --build artifacts/blitz/builds/20261124-024611-993-Blitz/build.json --output-dir artifacts/blitz/validation/polish-candidate
```
