# Jack’s playtest builds

**December 13 · Play [R8 — Bomberman follow-up](EXTRA29-20261213R8-BOMBERMAN-SRAM96.z64).** R8 repairs the exact run/stop null-translation crash path, seats grounded bombs, widens grabs, strengthens throws, and adds the select pose and “Bomberman!” announcer call. The large bombs and movement polish from R7 are retained. On EverDrive-64 PRO, use SRAM96 and Start Game / STD.

**Checked offline.** R8 passed 79 stability checks, 126-fighter sizing, 23 full-ROM bomb/runtime checks, the null-carrier guard, and native impact/kick/timed-self-hit checks. Both throws also pass native catch, damage, release, detachment and travel checks on the scoped candidate. The resource delta is accounted for exactly, including the announcer’s global sound-ID shift. [Build details and evidence](../docs/bomberman-followup-20261213.md)

**If you have five minutes.** Repeatedly run and stop, turn, and try running-A. Place Down B and check the bomb’s bottom against the floor. Grab and throw a second player from both sides, then kick and throw bombs into them. Check the select pose and listen for the announcer. Please report “R8” and whether any crash, floating, weak throw, or Castle visual glitch remains.

[R7 remains available](EXTRA29-20261212R7-BOMBERMAN-SRAM96.z64) for comparison, but it has the reported run/stop crash. R8 SHA256: `7d1633947d82f897fba51fefabd34bb8afe40af51fea4ebcceaa3afe94ba50c5`.

## Where work stands

Bomberman’s requested fixes are implemented and qualified offline. Live crash removal, floor appearance, throw feel, CSS/audio and Castle GPU appearance still need this named-build match test. The other fighter feedback remains queued. [Full feedback and move ideas](../CHARACTER_PRIORITIES.md)

| Pass | Last checkpoint | Next stopping point |
| --- | --- | --- |
| Scorpion | Jack still sees missing legs and a broken-looking body. R8 retains the previous roster model. | Compare the head, shins and boots on select and in a match before further move polish. |
| Sub-Zero | Jack reports the same problem. Two isolated poses show legs offline. The reported failure is open. | Find the failing screen, costume or pose and compare it with the corrected build. |
| Bomberman | R8 repairs the exact crash path, seats bombs, improves grabs/throws and adds presentation. | Confirm run/stop, floor height, throw feel, select audio and Castle visuals in a match. |

[Stages for the rest of the roster](../docs/character-finishing-status-20261211.md) · [Playtest priorities](../CHARACTER_PRIORITIES.md)

This folder keeps each published ROM under its own filename. Come back when you have time. The daily check carries the current pick forward while the next one is still in development.
