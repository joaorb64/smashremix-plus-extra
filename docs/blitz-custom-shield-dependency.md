# Blitz custom shield dependency

A native cold File load of the captured all28 ROM `d602190fa083` leaves
Blitz's declared custom shield File5503 pointer null. Main requests donor
File334 instead. DK and Gengar cold loads publish their declared shield roots.
The actual native malloc increments match the Main dependency predictions;
this is a separate finding from TagTeam slot capacity.

The uniform exporter rebuilt Main's request list from the donor dependencies
after the shield exporter had installed custom lookup/sector offsets. It kept
all nine donor shield requests even when `report['shield_pose']` was present.

`scripts/blitz/uniforms.py` now uses `${SHIELD_POSE}` for those nine requests
when the matched export contains the custom shield. The phase without a custom
shield retains its donor requests. The character-specific nine-reference guard
rejects an unexpected donor contract.

Only `extra_characters/Blitz/main_reqlist.txt` changes in the package. Its
request count/order is preserved; all120 other physical package files,
including Main/model/shield binaries, all animations, four uniforms, scene,
rig and profile are byte-exact. Source generation reproduces both old and new
lists from the same profile. No shared character processor change is needed.

Fresh banked96 all28 ROM `f85d6b1cd5b3` passes all59 matching controls,
zero skips, native cold DK/Blitz/Gengar loads and the8143-File/16-block
capture inventory. Blitz now publishes File5503 at802749E0; all its declared
roots are nonzero, and native399840-byte allocation equals the Main closure.
All5160 tracked package/stage inputs and25 shared source inputs stayed exact
during qualification. The unchanged ROM passed the final inventory after a
report-folder guard required a sibling output directory; both logs remain.

The immutable previous ROM and user's open emulator remain unchanged. The new
candidate was not launched. Manual shield movement/gameplay is separate;
TagTeam slot capacity/lifecycle remains unqualified, with no heap growth.

Local evidence is in `artifacts/blitz/custom-shield-dependency-20261129` and
`artifacts/full-roster-followup-ledgers-20261129/native-cold-files-witness-v1`.
