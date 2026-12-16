# Bomberman R14

Pick Bomberman **0x4F** in the 29-fighter expansion. On EverDrive-64 PRO, select **SRAM96** and **Start Game / STD**. [R14 playtest ROM](../Playtest/EXTRA29-20261216R14-BOMBERMAN-SRAM96.z64)

## The tilted bomb

The small wick stands straight out of the shell, perpendicular to its equator. The complete shell, highlight, wick and flame roll together by 20°. R13 angled the wick on an upright shell. The revised shape appears on the planted, thrown and kicked bomb. Its 120-unit shell height, grounded draw scale and map collision bounds are unchanged. In the packed model, the shell axis and wick both measure 20.56° from vertical. The wick is within 0.41° of perpendicular to the equator. On the sampled Castle platform the settled shell intersects the floor across 64.2 by 68.3 game units. The eight ground and air release checks covered both facings, and the first blast retained its 275-unit damage radius. [R13 and R14 at the same scale](../artifacts/bomberman-r14-20261216/candidate/tilt/tilt-profile.png) · [Ground-contact comparison](../artifacts/bomberman-r14-20261216/candidate/bomb-floor/side-by-side.png)

## Running attack and jetpack

Run and tap A. R11 entered the attack and immediately stopped. Bomberman now slides on one boot with the other extended. In the R13 native input test he advanced about 250 game units and the lead boot hit on frames 10–13 in either direction. His feet gather under him as the slide ends. [Running A at game speed](../artifacts/bomberman/r13-review/v1/DASH_ATTACK-side.gif)

Grounded Up B crouches into takeoff. The airborne version starts from his falling pose. The original green twin tanks are 42% larger, with gold-to-orange exhaust extending 70 model units during thrust, up from 30. On cutoff his gloves lift and his legs swing into his paddling fall. Both takes end in that loop’s opening pose. The stock recovery rules still govern drift, gravity and landing. R11’s post-jet animation held every joint still. Native ground and air recovery traces on R13 found movement on at least 11 sampled joints after entering the helpless state. [Jetpack comparison at match scale](../artifacts/bomberman-r13-20261216/candidate/jetpack/jet-comparison.png) · [Grounded takeoff](../artifacts/bomberman/r13-review/v1/USP_GROUND-side.gif) · [Airborne takeoff](../artifacts/bomberman/r13-review/v1/USP_AIR-front.gif) · [Native controller and recovery traces](../artifacts/bomberman-r13-20261216/candidate/R13-dash-recovery/actor.json)

## Smash attacks

| Move | Animation | R11 → R13 native reach in game units, carried into R14 |
| --- | --- | --- |
| Forward smash | Quick step into the glove punch, including angled smashes | 216 → 319 forward from the starting position |
| Up smash | Bomberman rocks back, hops and drives his helmet overhead | 185 → 340 above the fighter origin |
| Down smash | Bomberman sweeps one extended boot through the front and then behind him | 83 → 144 in front, about zero → 136 behind |

The three attacks retain their damage and active windows. Native checks measured contact with the actual attacking limb in both facings. [Forward smash](../artifacts/bomberman/r12-review/v2/FSMASH-side.gif) · [Up smash](../artifacts/bomberman/r12-review/v2/USMASH-side.gif) · [Down smash](../artifacts/bomberman/r12-review/v2/DSMASH-side.gif)

## Build and playtest coverage

R14 freshly checked the rotated prop, ground contact, bomb callbacks, motion memory sizing and boot. The matched source replay reopened 99 actions, replayed 25 native motions and reproduced the complete 291-file fighter package. R13 ran the controller, smash and recovery tests and passed all 79 roster regressions. The R14 build comparison identifies the changed item file and the tested fighter data carried forward. [R14 qualification](../artifacts/bomberman-r14-20261216/candidate/qualification.json) · [R13-to-R14 build comparison](../artifacts/bomberman-r14-20261216/candidate/native-File-delta.json) · [R13 qualification](../artifacts/bomberman-r13-20261216/candidate/qualification.json) · [R14 matched export](../artifacts/bomberman/r14-public-replay/export.json)

The artistic review covered the bomb, all three smashes, running attack, both jet takeoffs and the transition to fall. Try Down B on a flat and sloped platform, running A in both directions, Up B offstage, and down smash with a second fighter behind you. Match feel, in-game camera presentation and hardware play remain open. Other move families did not receive a new artistic review in this pass.

ROM SHA-256 `565f90f5fd88e57a306ab9fcd51f16467728aacd700c23e3f7689edb70aa300e`.
