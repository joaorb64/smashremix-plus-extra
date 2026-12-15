# Jack’s playtest builds

**December 14 · Play [R9 — Bomberman movement](EXTRA29-20261214R9-BOMBERMAN-SRAM96.z64).** Bomberman reaches around his helmet and paddles his boots in a fall. His double jump turns into a forward somersault, and he compresses on landing. Walk, run, braking and turns use the same new movement set. On EverDrive-64 PRO use **SRAM96** and **Start Game / STD**. Bomberman is fighter **0x4F**.

**December 15 · Keep R9.** Cú Chulainn’s fighter-only build passed its offline checks. His new thrust still needs its strongest hit lined up with the spearhead before it goes into a full-roster build.

**One short match.** Walk off a platform, then jump, double-jump and hold down to fast-fall. Look for the two gloves and alternating boots on the descent. Try a short landing, then run and reverse direction. Tell me whether the landing pops up too quickly and whether the run feels right beside another fighter. [R8/R9 movement comparison](../artifacts/bomberman/bm64-locomotion/review-v2/R8-R9-jump-fall-landing.gif)

**Checked offline.** All 79 roster tests, 126-fighter motion sizing, 23 bomb callback checks, boot checks and the run/stop translation guard passed on this ROM. Twelve Bomberman motion files changed from R8. The other 8,339 native files matched. Emulator and N64 match feedback is open. [Release evidence](../docs/bomberman-movement-20261214.md)

[R8 comparison ROM](EXTRA29-20261213R8-BOMBERMAN-SRAM96.z64) · [R8 build notes](../docs/bomberman-followup-20261213.md). R7 has the reported run/stop crash. R9 SHA256 is `080b59b324bc427607e31ecffdd766e87a83321f29947a117b4929d2c521a38d`.

## Where work stands

Jack still saw a gap under a placed bomb on R8, and reported that kicked bombs slow and detonate too soon. Those reports and the requested podium taunt remain open. Live run/stop stability, throws, select audio and Castle visuals also await named-build feedback. [Full feedback and move ideas](../CHARACTER_PRIORITIES.md)

| Pass | Last checkpoint | Next stopping point |
| --- | --- | --- |
| Scorpion | Jack still sees missing legs and a broken-looking body. R8 retains the previous roster model. | Compare the head, shins and boots on select and in a match before further move polish. |
| Sub-Zero | Jack reports the same problem. Two isolated poses show legs offline. The reported failure is open. | Find the failing screen, costume or pose and compare it with the corrected build. |
| Bomberman | R9 gives him twelve revised movement clips, including ordinary and post-double-jump fall. | Check ledge drops, the flip, fast-fall and landing in a two-player match. |
| Cú Chulainn | R9 still has the spear throw at **0x54**. The recovered melee thrust puts its strong hit behind Cú while the blade points forward. | Fit the hit to the blade, then try a tap at maximum reach and punish a missed full thrust. [Recovery and comparison](../docs/cu-chulainn-r9-recovery-20261214.md) |

[Stages for the rest of the roster](../docs/character-finishing-status-20261211.md) · [Playtest priorities](../CHARACTER_PRIORITIES.md)

This folder keeps each published ROM under its own filename. Come back when you have time. The daily check carries the current pick forward while the next one is still in development.
