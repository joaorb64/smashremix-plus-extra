# Jack’s playtest builds

**December 16 · Play [R14 — Bomberman](EXTRA29-20261216R14-BOMBERMAN-SRAM96.z64).** Pick **Bomberman 0x4F**. On EverDrive-64 PRO, use **SRAM96** and **Start Game / STD**.

1. Place Down B. The shell and highlight tip together, with a straight little wick and flame. Check its base on flat ground and a slope.
2. Run and tap A in both directions. Look for the low boot slide and how far it carries him.
3. Use Up B from the ground, then in midair. Watch the jets ignite and his gloves and boots move as he drops.
4. Try forward smash just outside the old range, up smash underneath a platform, and down smash with someone behind you.

[Whole-bomb comparison](../artifacts/bomberman-r14-20261216/candidate/tilt/tilt-profile.png) · [Running slide](../artifacts/bomberman/r13-review/v1/DASH_ATTACK-side.gif) · [Jetpack comparison](../artifacts/bomberman-r13-20261216/candidate/jetpack/jet-comparison.png) · [Move and build evidence](../docs/bomberman-run-jet-and-bombs-20261216.md)

R14 passed fresh prop, floor, bomb callback, motion memory and boot checks. R13 passed the controller and attack checks and all 79 roster regressions. R11’s stage-clear dance and quick aerial landings carry forward. [R13 comparison ROM](EXTRA29-20261216R13-BOMBERMAN-SRAM96.z64) · [R11 ROM](EXTRA29-20261215R11-BOMBERMAN-SRAM96.z64). R14 SHA-256 `565f90f5fd88e57a306ab9fcd51f16467728aacd700c23e3f7689edb70aa300e`.

The archived December 7 Bomberman v10 can overflow on entering character select. [Allocation report](../docs/bomberman-stage-clear-20261215.md#december-7-v10-allocation-report)

[R9 movement comparison ROM](EXTRA29-20261214R9-BOMBERMAN-SRAM96.z64) · [R9 movement notes](../docs/bomberman-movement-20261214.md) · [R8 build notes](../docs/bomberman-followup-20261213.md). Cú Chulainn’s separate thrust work still needs its strongest hit lined up with the spearhead.

## Where work stands

Jack's earlier report that kicked bombs slow and detonate too soon remains open. Live run/stop stability, throws, select audio and Castle visuals also await named-build feedback. [Full feedback and move ideas](../CHARACTER_PRIORITIES.md)

| Pass | Last checkpoint | Next stopping point |
| --- | --- | --- |
| Scorpion | Jack still sees missing legs and a broken-looking body. R8 retains the previous roster model. | Compare the head, shins and boots on select and in a match before further move polish. |
| Sub-Zero | Jack reports the same problem. Two isolated poses show legs offline. The reported failure is open. | Find the failing screen, costume or pose and compare it with the corrected build. |
| Bomberman | R14 has the tilted bomb, running slide, jetpack recovery and revised smashes. | Try the four checks above with a second fighter on screen. |
| Cú Chulainn | R9 still has the spear throw at **0x54**. The recovered melee thrust puts its strong hit behind Cú while the blade points forward. | Fit the hit to the blade, then try a tap at maximum reach and punish a missed full thrust. [Recovery and comparison](../docs/cu-chulainn-r9-recovery-20261214.md) |

[Stages for the rest of the roster](../docs/character-finishing-status-20261211.md) · [Playtest priorities](../CHARACTER_PRIORITIES.md)

This folder keeps each published ROM under its own filename. Come back when you have time. The daily check carries the current pick forward while the next one is still in development.
