# Bomberman validation

December 6, 2026. The matched capture below is the **manual gameplay candidate**
after the hurtbox and source-provenance fixes. Resource, hurtbox, allocation and
callback gates pass. Fresh model-decode qualification transfers the complete
reviewed animation movies to this candidate. **Live gameplay has not been
accepted.** No emulator was opened.

## Exact candidate

Capture: `artifacts/bomberman/builds/20261206-182540-868932`.
Verified handoff ROM: `artifacts/bomberman/SmashRemix-EXTRA-Bomberman-v1.z64`.
The capture's `ssb64asm_extra.z64` is byte-identical. Fighter ID: **0x4D**.

| Identity | SHA256 |
| --- | --- |
| ROM | `65712097c1db12e2f83a4e485f08eec9a1c3a729edc643dd44bbe82aa69a7ddc` |
| Symbols | `39c87d239dcb146472d3c77c645b67590c67f3d0819eb4fef5a5ac9d0294bb3d` |
| Captured input manifest | `41d3d92bf9ae6ece7d16bb0fac4011bf18e0d944956ed8fb871f076e5cb2269b` |

The build ran 18:25:40–18:27:43 UTC. Its 252 raw inputs still match the saved
manifest. `build.json` retains the status written before runtime tests; the
matching reports below contain their completed results. ROMs, captures, renders
and logs remain local artifacts, outside Git. `acceptance.json` and
`latest-candidate.json` record `offline_validated_manual_gameplay_pending`.

All 31 original source-file hashes match before and after the fresh export.
Exporter image writes are isolated in the work directory. The supplied ZIP
meshes and texture bytes remain preserved; the fitted native model, animations,
hurtboxes, shield and owned effects are a matched export.

## Passed evidence

**43 unique automated checks pass:** 5 native body/material tests, 3 source sprite
tests, 24 compiled specials/entrance tests and 11 compiled sprite lifecycle tests.
All have zero failures, errors or skips. `body-materials-runtime.json` also
passes the same 5 body tests on the actual appended ROM resources and captured
source inputs. Those confirmation repeats are excluded from the unique count.

`resources-audit.json` passes all 196 owned resources, including 191 animation
files, against the captured processed package. Internal/external relocation
chains close, targets are bounded, and all 201 resources in recursive dependency
closure exist. The actual 205 motion descriptors and 15 menu rows are valid;
215 status bindings resolve. These are actual compiled resources:

| Resource | ID | Decoded bytes |
| --- | --- | ---: |
| Main | 0x154F | 1,904 |
| Character | 0x1550 | 45,612 |
| Bomb | 0x1551 | 9,504 |
| Sprites | 0x1552 | 3,592 |
| Shield pose | 0x1553 | 9,376 |
| 191 animation files | 0x1554–0x1612 | per-resource report |

Both CSS portraits and all 5 stock icons exactly match their captured RGBA5551
inputs. The 30x20 HUD exactly matches native I4 pixels. The migrated stock palette
array has 5 costume entries and 4 safe spare entries in Character. Main retains
valid native header dependencies `0xCA/0x164/0xCC`; its model/shield pointers use
owned resources. FTData file6/file7 are the owned Bomb/Sprites, and file8 retains
native `0x129`.

`native-heap.json` executes captured native initializer `0x800D6FE0`, selection
`0x800D7194` and animation malloc `0x800D78B4`. It scans 98 fighters and 21,751
resource-size requests. Main's complete aligned dependency requirement is
**68,128 bytes**. Both animation banks require **13,776 bytes**, derived from
actual descriptors. For flags 1/2/3, native FTData+0x74 and the actual requested
16-byte-aligned animation allocations agree with that bound. File-size/DMA,
malloc/bzero and menu-lighting services are explicit fixture boundaries.

`specials-runtime.json` checks native ground/air throw, drop, Jet, separate ground
kick and quiet entrance callbacks. Covered cases include release once at the
native event marker, terminal-frame guards, ground/air transitions, interruption
cleanup, owned-descriptor/creator checks, kick dry-scan and whiff, 180-tick fuse,
3-tick blast, 3-bomb cap/pool failure, finite recovery and special landing.
`sprites-runtime.json` checks the owned hand/knob sprite attachment lifecycle,
cleanup, source resource and draw-submission inputs.

`hurtboxes.json` is a separate native-data audit. Actual FTData attribute offset
`0x428` contains 10 active boxes for torso, head, upper/lower arms and upper/lower
legs, at game joints `6,8,9,12,14,15,19,20,24,25`; the eleventh slot is disabled.
Offsets and full dimensions are finite, sizes are positive, placement and
grabbability are valid, and the actual body parts match captured OBJ/profile
ownership. Bounds mean `offset ± size/2`, as the native initializer interprets
them. Coverage requires each core part's mean and at least half its unique
vertices inside its box, allowing 1 model unit for quantization, with positive
overlap on every axis. It is conservative core-body coverage; silhouette
protrusions and decorative appendages need not all register hits. Runtime
invulnerability and actual hit registration remain manual gameplay checks.

The matched export is
`artifacts/bomberman/exports/20261206-182419-871943`.
Its source/packed audit passes all 1,715 poses across 48 own clips, with maximum
vertex error 0.512 model units. The packet contact audit confirms forward strikes
travel +Z, back-air travels -Z, up-air rises, and down-air descends 19.354 units
between tuck frame 7 and stamp frame 13. Across 1,170 frames in 33 grounded clips,
the lowest actual boot vertex stays within 0.734 units of the flat floor. Native
WALK/RUN/DASH lengths are 64/32/16 ticks.

`artifacts/bomberman/shield-fit.json` passes the actual packed shield/body audit.
The neutral center is `(0.44676, 127.83462, 6.76098)`, inside the decoded body.
Main radius 163.75977 covers the required 149.33639 units. All 361 directional
samples are finite, with Y/Z spans 151.16286/110.63415; all 8 sector seams close
and XRotN stays identity. Coverage measures the neutral static body; billboard
sprites, Jet variants, shield shrink and stage behavior are separate limits.

Offline boot checks pass the SSB USA bootcode, CIC6103 CRC, entry point,
Expansion Pak DMA and compiled heap pointer. CRC1/CRC2 are `FEDEABC0/2BD4748F`.
Canonical `src/InputDelay.asm` matches `smashremix/src/InputDelay.asm`, SHA256
`a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6`.

## Review and remaining limits

The complete 48-clip front/side software render in
`artifacts/bomberman/packed-preview-v3` has an independent all-frame review with
no visible blockers within its CPU scope: 96 boards and 3,430 view frames cover
all 1,715 poses. `independent-review.json` records the full review and limits.
Within the 217-file matched set, the subsequent fresh export changes only 282
Main bytes, all inside the hurtbox block; all other generated inputs match.
`refresh-equivalence.json` proves the body, material, animation, sprite and event
inputs are unchanged. The fresh generic model decode and
`packed-preview-v4-audit/audit.json` pass all 48 clips and 1,715 poses. Their bounds
and complete clip metadata exactly match v3. The visual transfer is qualified;
the changed hurtbox bytes do not drive the renderer.
The decoder/render checks do not execute native GPU submission, full fighter or
Item scheduling, stage geometry, shield code, input feel or opponent collisions.
Compiled callback fixtures state their allocation/status/stage/render boundaries
in each report. Passing these gates does not establish live gameplay.

The package retains 143 fitted Mario compatibility animations for remaining
statuses. Forty-five of 48 authored clips are bound; `GRAB`, `THROW_F` and
`THROW_B` remain unbound studies. Jet pods/exhaust are an authored approximation.
Five costume slots currently use the same white Bomberman. Authentic voice/audio
has not been added; inherited actor voice is muted. Own clips are authored
Hero-inspired motions, not animation rips from Hero.

Manual acceptance uses the exact candidate above:

- Check CSS, entrance/respawn, stock/HUD, source likeness, eyes and shield tilt.
- Try A attacks and running/crouching; verify forward reach, ground contact and
  aerial landing behavior against an opponent.
- Throw/drop bombs, kick a nearby owned bomb, wait for expiry and test walls,
  ledges, interruption, KO, self-damage and multiple bombs.
- Try ground/air Jet, steering, ceiling/ledge contact, landing, interruption and
  respawn; verify the prop/exhaust always clears.

## Retained negative controls

Capture `20261206-180747-484041`, ROM SHA256
`4a553fe323e53a538146c7b9ef4b8017d23f71cb2c00d88cffba7d3f2574daef`,
remains rejected for zero active hurtboxes; `hurtboxes-negative.json` preserves
the compiled failure. Its captured source PNG metadata had also been re-encoded,
although pixels were exact. The current capture fixes both defects.

Capture `20261206-170903-269086`, ROM SHA256
`8a8a39097b0ecc76d68d4d65e8a9d10e1f3515cb85b5e3e9780b064d489d40ad`,
remains rejected: menu row 15 overwrote count 15 with 5624, the guarded icon writer
skipped stock/HUD, and packed strikes faced backward with sinking feet.
Its `resources-audit.json` and
`artifacts/bomberman/pose-contact-negative-old-package.json` preserve those
failures. Export `20261206-175823-064934` also retains its rejected zero-centered,
non-directional shield in `artifacts/bomberman/shield-negative-old.json`.
None of these rejected artifacts is the candidate named above.
