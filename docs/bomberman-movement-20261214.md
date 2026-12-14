# Bomberman movement and fall

**December 14 playtest build.** R9 is the qualified full roster. Bomberman is
fighter `0x4F`. On EverDrive-64 PRO use SRAM96 and Start Game / STD.
[Play R9](../Playtest/EXTRA29-20261214R9-BOMBERMAN-SRAM96.z64)

The published copy is 84,098,372 bytes. Its SHA256 matches the build receipt,
`080b59b324bc427607e31ecffdd766e87a83321f29947a117b4929d2c521a38d`.
Sixteen focused source, model and sprite tests passed. On the full ROM the
79 roster tests, offline boot checks, 126-fighter native sizing, 23 bomb
callback checks and the run/stop translation guard passed. Bomberman's motion
heap remains 13,776 bytes. The compiled normal fall, aerial fall and menu
pose 9 all select File `0x166C`. All 199 Bomberman motion packets read back
from the ROM match the package. Exactly twelve native files changed from R8.
Jack's emulator and hardware match results are open.
[Full qualification](../artifacts/bomberman-r9-20261214/candidate/qualification.json)

## Recovered work

R8 was the last playable build. Its ordinary and aerial fall states both used
Bomberman's own clip. At match scale his gloves hung by his hips and his boots
overlapped in profile through most of the descent. Jack's stock-looking fall
report was visible in the R8 comparison.

Claude had packed twelve private movement studies. The first fall lifted both
hands inside the helmet silhouette. Its numerical loop and jump joins passed,
but the gloves disappeared in profile. Kimi had staged R8 and recorded Jack's
subsequent bomb-height, kick-travel, fuse and taunt feedback. The R8 checkpoint
is `61cde278`. The recovered study is `70bb56c0`.

## Movement review

The movement scene contains the original eighty actions and twelve new takes on
the same fitted Hero model and rig. The new fall sends one glove forward around
the lower visor and the other behind the helmet. Both trace small circles while
the feet paddle in opposite phases. A wider apex and a tucked double-jump
somersault both open into this pose. The landing plants the boots first and lets
the arms follow the squash.

| Actions | Reviewed movement and remaining match check |
| --- | --- |
| Idle, walk and run | Acceptable offline. The idle shifts weight gently. The helmet turns into each walking step as the opposite glove comes forward. The run has a lifted knee, trailing shoe and stronger forward lean. Check foot travel against moving stage geometry. |
| Dash, brake, turn and running turn | Acceptable offline. Dash stretches into the first running stride. Braking leans back and the hands swing through before he settles. Check a rapid reversal from more than one phase of the run. |
| Jump squat, jump and aerial jump | Acceptable offline. The four-tick crouch loads the takeoff. The second jump tucks into a forward flip. Both jumps open into the same visible fall silhouette. Check takeoff under player control and a double jump started early. |
| Fall and land | Acceptable offline. Both pink gloves stay visible in profile. The boots exchange the lead once per half-cycle. The landing holds low for three ticks, then rebounds briskly. Check a walk-off, fast-fall and short platform landing. |

The front and side review contains all 350 integer poses of the twelve revised
clips, plus their R8 counterparts at the same camera scale (1,476 view frames
total). The GIFs include the last displayed pose of each clip. The comparison
below removes the duplicated endpoint when repeating the fall loop. It shows
model-space movement without stage physics or player input.
[Jump and fall comparison](../artifacts/bomberman/bm64-locomotion/review-v2/R8-R9-jump-fall-landing.gif)
· [All twelve comparisons](../artifacts/bomberman/bm64-locomotion/review-v2/index.html)

Across the 24 joints in the motion tree, the largest position difference between the authored poses and the
decoded Blender-exported clips was 0.42 game units, rounded up. The lowest
supporting shoe vertex stayed within 0.37 units of the flat floor across the
ground clips. Both jump exits met the fall entrance within 0.002 units.
The walk still runs for 64 ticks, jump squat for 4 and landing for 12. Idle
and run now loop in 90 and 24 ticks respectively.
[Decoded pose and join measurements](../artifacts/bomberman/bm64-locomotion/replay-pose-comparison-v2.json)

Combat, helpless fall after recovery, hit reactions, ledge actions, taunt and
victory did not get a fresh artistic review in this pass. The antenna follows
the helmet. Its spring motion and the 150-tick podium taunt remain separate
animation work. Jack's report that grounded bombs still hover and that kicked
bombs slow and detonate too soon remains open.

## Replaying the source

Run the usual `scripts/build-bomberman.ps1` for a scoped build. The public
`scripts/bomberman/export.py` selects `movement_source/bomberman-bm64.blend`,
regenerates its rig reference and reopens the saved scene. It exports twenty
clips, including eight earlier combat and special clips, before assembling the
complete package with all 199 animation files.

The full-roster builder uses the preserved R8 workspace for the other fighters
and shared code. Its entry point is `scripts/build_bomberman_motion29.py`
under `scripts/heavy_resource.py`, with `--package` pointing at the matched
export and `--output` pointing at a fresh directory under `artifacts`.
