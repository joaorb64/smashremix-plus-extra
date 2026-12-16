# Jack’s playtest builds

**December 15 · Play [R11 — Bomberman](EXTRA29-20261215R11-BOMBERMAN-SRAM96.z64).** Pick **Bomberman 0x4F**. On EverDrive-64 PRO, use **SRAM96** and **Start Game / STD**.

1. Run right until Bomberman reaches his stride, snap the stick left, then snap right again. Check that he skids and runs back both ways.
2. Place Down B on a flat platform. The bomb is 31% wider than R9 and its base should sit on the platform from first contact.
3. Select Bomberman, then taunt in a match. Look for the spin, happy eyes, raised glove and tilted helmet.
4. Land a down-air, then a neutral-air. Try walking straight out of each landing. The brace now lasts 12 ticks, about 0.2 seconds.

[Ground-contact comparison](../artifacts/bomberman-r11-20261215/candidate/bomb-floor/side-by-side.png) · [Stage-clear dance](../artifacts/bomberman/r10-taunt-review-v2/stage-clear.gif) · [Build evidence](../docs/bomberman-stage-clear-20261215.md)

R11 passed all 79 roster tests, 126-fighter motion sizing, 23 bomb callback checks, boot checks and the run/stop translation guard. Emulator and hardware feedback is open. SHA256 `127819264b5964e6567b1322faf95052e46c9e6d8cd95c2fc4794d818f0d116b`.

The archived December 7 Bomberman v10 can overflow on entering character select. [Allocation report](../docs/bomberman-stage-clear-20261215.md#december-7-v10-allocation-report)

[R9 movement comparison ROM](EXTRA29-20261214R9-BOMBERMAN-SRAM96.z64) · [R9 movement notes](../docs/bomberman-movement-20261214.md) · [R8 build notes](../docs/bomberman-followup-20261213.md). Cú Chulainn’s separate thrust work still needs its strongest hit lined up with the spearhead.

## Where work stands

Jack's earlier report that kicked bombs slow and detonate too soon remains open. Live run/stop stability, throws, select audio and Castle visuals also await named-build feedback. [Full feedback and move ideas](../CHARACTER_PRIORITIES.md)

| Pass | Last checkpoint | Next stopping point |
| --- | --- | --- |
| Scorpion | Jack still sees missing legs and a broken-looking body. R8 retains the previous roster model. | Compare the head, shins and boots on select and in a match before further move polish. |
| Sub-Zero | Jack reports the same problem. Two isolated poses show legs offline. The reported failure is open. | Find the failing screen, costume or pose and compare it with the corrected build. |
| Bomberman | R11 repairs the run reversal and includes the larger planted bomb, stage-clear taunt and quick aerial landings, along with the R9 movement set. | Try the four checks above with a second fighter on screen. |
| Cú Chulainn | R9 still has the spear throw at **0x54**. The recovered melee thrust puts its strong hit behind Cú while the blade points forward. | Fit the hit to the blade, then try a tap at maximum reach and punish a missed full thrust. [Recovery and comparison](../docs/cu-chulainn-r9-recovery-20261214.md) |

[Stages for the rest of the roster](../docs/character-finishing-status-20261211.md) · [Playtest priorities](../CHARACTER_PRIORITIES.md)

This folder keeps each published ROM under its own filename. Come back when you have time. The daily check carries the current pick forward while the next one is still in development.
