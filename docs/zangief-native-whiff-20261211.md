# Zangief Neutral B whiff — December 11

The current43-file Zangief package passes an actual native missed-grab case in
the captured full29 R4 ROM. R4's fighter ID is105 (`0x69`), Main8289/model8290.
This closes one offline whiff path. The user's reported gameplay crash remains
open until genuine opponent capture and broader play are checked.

The fresh case constructs the current fighter through native File/scene paths,
runs his own Captain-family entry for120 GC updates, then submits raw B for one
update and releases it. Native Man dispatch calls the actual ground initializer
once, enters SPD_START/E4 and returns directly to Wait at update28. Four Wait
states are retained. No opponent pointers, fake capture trigger, pose/clock/FP
repair or invented SPD_RECOVERY requirement is used.

All152 GC updates and690 observed native calls return. All25 enabled body joints
and structural/optional-part relationships remain valid. Cleanup returns225
unique actor AObjs from269 to44 and restores the fighter pool exactly. The eight
source, code, primary, ROM and InputDelay protections pass. Canonical source and
the delivered R5 ROM were not changed.

Joint29 genuinely appears in11 transient common-Catch callback states and is
absent from the completed E4 whiff updates. Those native flag-dependent changes
remain checked; a blanket NULL requirement would misdescribe the actual case.

Two earlier failed fixtures remain preserved. V1 expected the temporary TransN
construction tree after native SetStatus had deliberately made TransN a sibling.
V2 then reached39 entry updates, but blocked in a controller-device queue because
the fixture had not initialized or completed that service. Neither reached B.
V2's actual fighter destruction passed; its device failure is not a game leak.

The qualified V3 executes native InitDevices and AddClient. Its declared device
boundaries provide one neutral normal controller with no RumblePak and acknowledge
the exact scheduler transport message. Between updates, native nonblocking
receive and native controller ParseEvent process22 actual motor messages; all153
pumps preserve the complete fighter state. Native Send/Recv, rumble and parser
functions remain untrapped. This explicitly serviced component does not establish
natural OS-thread/scheduler startup, native GPU output or manual gameplay.

[Outer qualification](../artifacts/zangief-native-whiff-20261211-v1/candidate-plus1-v3/native-sc-Zangief-whiff.json)
(`4308233d…`) · [complete whiff/lifetime receipt](../artifacts/zangief-native-whiff-20261211-v1/candidate-plus1-v3/native-Zangief43-whiff-v3.json)
(`e6c95356…`). The actual task exited0 in334.1 seconds.
The [complete independent peer review](../artifacts/zangief-native-whiff-preparation-20261211-v1/actual-whiff-V3-peer-review-v2.json)
(`4d4f57ec…`) covers all1570 retained states and the device/cleanup records.

The next disabled design uses a real second native fighter, controller approach,
catch/capture/throw/release paths and two-actor cleanup. It must earn a separate
two-controller device contract and fresh capture evidence. A whiff does not
qualify those paths.
