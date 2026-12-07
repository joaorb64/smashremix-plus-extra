# Bomberman current-actor bomb cap and Jet requalification

On the unchanged scopedbc805ffb ROM, a real neutral Man0/Bomberman actor now
passes the place-mode ownership/cap gate in38.87s. Native SC/MP/GR, particle,
FT/Item/WP/EF managers, controller registration and six fighter processes run.
This uses the corrected context3 initialization, not a live-RAM seed.

Three calls to the actual release API each enter the real Item factory once.
Their factory inputs are the current fighter position plus85 times integer LR
on X,40 on Y and zero Z, with velocity(0,-8,0). The observed native facing is+1;
the opposite facing remains untested here. Each birth has its native owner,
creator FP address, team/port and integer facing. Three concurrent GObj/IT/DObj
allocations are distinct. The legitimate Castle Item remains separate.

The Item free baseline15 becomes14/13/12. A fourth place returns0 before the
factory or malloc executes. The free chain, Item list and all three live Item
records remain unchanged. This is a current-actor cap result; no cleanup or
three-bomb retirement is inferred from it. No scheduler step occurs between
these births and refusal.

The saved creator value is an FP address compared alongside the native owner
GObj. It is never dereferenced by this scan. This establishes a pointer pair,
not uniqueness across native fighter lifetimes. Genuine replacement/stock
cleanup and address reuse remain open.

The source-event/grounding/kick gates are separate. Mode2 is a kick-eligibility
predicate, not a cap scan. No kick, human-input route, throw, self-hit or capture
acceptance follows from this cap test.

Both native Jet event variants also pass again with context3: C0 in52.34s and
C4 in50.42s. The actual status path inserts/ejects hidden part28, plays the Jet
animation/moveset selectors, restores the body on exit, and returns the native
FP pool allocation. These are Demo status/animation events, not player battle
physics or a gameplay Jet recovery result. GPU rendering remains untested.

Evidence: `artifacts/bomberman/native-owner-cap-context3-20261207-v1/actor.json`
and `native-Jet-C0-context3-20261207-v1` / `native-Jet-C4-context3-20261207-v1`.
The job preserves exact helper snapshots. Source53, all196 motion packets,
package267, ROM bytes, other characters, shared engine code and emulator/save
sessions remain unchanged. Bomberman remains **Advanced features / polish**.
