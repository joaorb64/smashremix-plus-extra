# Bomberman R11

[Play the December 15 full-roster ROM](../Playtest/EXTRA29-20261215R11-BOMBERMAN-SRAM96.z64). Bomberman is **0x4F**. The verified SHA256 is `127819264b5964e6567b1322faf95052e46c9e6d8cd95c2fc4794d818f0d116b`. Use SRAM96 and Start Game / STD on EverDrive-64 PRO.

## Crash when reversing a run

Holding right until Run and snapping the stick left reproduced Jack's exception in the exact R9 Playtest ROM and in the intermediate R10 build. The R9 native controller trace entered Dash at tick 0, Run at tick 13 and TurnRun at tick 15. On that first reversal tick, the instruction at `0x800D8C58` tried to read the missing turn animation joint at offset `0x1C`, matching both addresses on Jack's screen. The earlier guard checked the other axis and its test stopped before this instruction. [R9 controller reproduction](../artifacts/bomberman/r11-historical-R9-turn-v1/actor.json) · [R10 control](../artifacts/bomberman/r11-historical-turn-v1/actor.json)

R11 restores the motion joint and its displacement in the saved Blender action. The 18-tick skid now follows the original turn's travel, reaches its pivot on the tick when the move changes facing, and carries him into the return stride. All of the existing body motion tracks decode identically. The other 14 Bomberman actions that use this physics routine already supplied the required joint. [Native turn logic](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftcommon/ftcommonturnrun.c) · [Native ground movement](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftphysics.c)

On R11 the native controller test entered the first skid at tick 15, turned left at 27 and resumed Run at 33. It entered the second skid at 36, turned right at 48 and resumed Run at 54. Bomberman stayed grounded and moved in the requested direction after each pivot. All 36 reads from the previously faulting instruction had a live joint. [R11 controller trace](../artifacts/bomberman-r11-20261215/candidate/R11-reversal/actor.json)

## Grounded Down B

R9 put the bomb's origin 106 units above the collision surface. Its native draw transform applied position and rotation, silently ignoring the scale written by the fuse callback. Its visible radius was 60 units. That explains the 46-unit gap Jack saw and why a check of the scale field missed it.

The visible item now uses a scale-bearing transform. Its grounded scale is 1.3125 and the collision bottom is 70 units below the origin. The first full ring of the round mesh now crosses the floor. Grounded Down B places the item two units above its support height and sets the settled draw scale on first contact. Airborne Down B keeps its higher release and fuse pulse. The six explosion meshes share the corrected transform and use their own 1.25 scale.

On Castle, the visible body measured 116 units across in R9 and 152.25 in R11. On both the first contact frame and the settled frame, its supporting ring sat 0.82–0.93 units inside the native floor plane. The comparison uses the same side camera scale, the packed triangles and the matrix emitted by each ROM. [Floor comparison](../artifacts/bomberman-r11-20261215/candidate/bomb-floor/side-by-side.png) · [Native measurements](../artifacts/bomberman-r11-20261215/candidate/bomb-floor/floor.json)

## The stage-clear celebration

The supplied JPEG shows the opening pose. The moving recording from the same scene shows a short windup, a rising spin, a soft two-foot catch and a tilted one-glove salute. The new 112-tick action starts the windup immediately and holds the salute before returning to the ready pose. Bomberman's curved happy eyes appear at tick 6 and return to neutral at tick 97. The match taunt and the selected fighter on the character-select screen use the same animation and expression script. [Bomberman 64 reference](https://tenor.com/view/bomberman-bomberman-64-stage-clear-victory-nintendo-64-gif-296922943520508812)

I reviewed the old and new packed animation at the same scale from the front and side, including all 113 new poses. The first version turned the salute away in profile. The final turn shows the raised glove and faceplate in both views. R9's movement set, including the paddling fall, replays from the extended 93-action scene. Other attacks, victory, and helpless fall received no fresh artistic review in this pass. [Dance at game speed](../artifacts/bomberman/r10-taunt-review-v2/stage-clear.gif) · [Both builds and camera views](../artifacts/bomberman/r10-taunt-review-v2/index.html)

## Landing after an aerial

R9 reproduced the same long brace after down-air and neutral-air. Both raised a landing flag of 1 and lacked a dedicated landing animation. The shared fallback interpreted the flag as a percentage. Seven motion ticks at 1% speed took about 700 updates. R11 binds both landings directly to Bomberman's 12-tick landing animation, which runs at normal speed. The aerial attacks keep their original hit timing. The side-by-side preview shows the first two seconds after contact, with Bomberman upright in R11 by 0.2 seconds. [Landing at game speed](../artifacts/bomberman/r11-run-turn-v1/landing.gif)

## December 7 v10 allocation report

Jack reported `ALLOC OVERFLOW` while entering or using character select on `artifacts/bomberman/SmashRemix-EXTRA-Bomberman-v10.z64`. That file hashes to `91862468eaee488f8418620d8ab1a08c6b41c906018ed4da5279ce185646a58e` and registers Bomberman at `0x4D`. It was the December 7 fighter-only build for the neutral-spacing change. The December 15 full-roster builds register him at `0x4F`. [Archived build provenance](bomberman-neutral-spacing-profile-20261207.md)

The archived ROM reproduced the overflow during normal cold entry to all five character-select screens, before loading Bomberman's preview. A 6,992-byte request exceeded heap 65537 by 2,080 bytes. Its five Tag Team controls completed. R11 completed all ten corresponding loads, including Bomberman's first-port preview files. The tests ran the native particle and allocator code. The exact menu mode and moment of Jack's original report remain unknown. [Paired character-select allocation traces](../artifacts/bomberman/r11-scoped-v10-allocator-v1/all-css.json)

## Build coverage

The public exporter reopened 93 actions, replayed 21 motion files and reproduced the complete 291-file package. The full ROM contains 29 added fighters. R11 passed all 79 roster regressions, boot checks, motion sizing for 126 fighters and 23 Bomberman callback checks. Of the 8,351 native files, only the repaired turn packet changed from R10. Match play and hardware presentation remain Jack's checks. [Release receipt](../artifacts/bomberman-r11-20261215/candidate/qualification.json) · [Saved scene replay](../artifacts/bomberman/r11-public-replay-v1/export.json)
