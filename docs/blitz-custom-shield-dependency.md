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

Fresh banked96 all28 assembly, native custom-shield publication and matched
regressions are pending. The immutable previous ROM and user's open emulator
remain unchanged. Manual shield movement/gameplay is a separate acceptance.

Local evidence is in `artifacts/blitz/custom-shield-dependency-20261129` and
`artifacts/full-roster-followup-ledgers-20261129/native-cold-files-witness-v1`.
