# Scorpion's idle loop refinement

The earlier idle raised an elbow near the end of its loop and dropped it when
the animation restarted. The revised source keeps the original neutral endpoint
and eases into and out of the middle pose. The middle remains restrained; this
is a narrow loop repair, not a whole-fighter acting pass.

The saved scene has62 Actions, preserving all61 existing Action records and the
selected MK4 mesh, textures and rig. It freshly exports all58 active animations;
only Idle changes. Complete authored/exported front and side sequences were
reviewed across the275-tick loop, including the endpoint and game-size views.

The private paired builds have matching Main, model, animation arrays and owned
runtime code. Their complete5516-entry File comparison finds one changed native
payload: Idle5479. The scoped candidate is537d4f7f, with actual fighter ID77.

The native component run passes537 updates: entry,280 idle updates, raw-input
Dash/Run/release, C-up jump, landing and return to neutral. Every sampled idle
joint matches the actual exported packet at the animation player's return.
Later terrain adjustments are recorded separately. The loop preserves its live
animation cursors; controller state and the fighter pool return correctly after
cleanup. This establishes component behavior, not GPU or full-match acceptance.

The portable source version183 also reproduced all58 animations from its actual
saved scene. The normal exporter and verifier now recognize this source version
explicitly. Historical source checks retain their own meaning: recorded old
metadata is not presented as an execution of an unavailable old Blender scene.
The isolated current-source suite and production installer controls are the next
integration checks before canonical adoption and full-roster qualification.

This pass does not close the reported missing legs. Reviewed model previews
contain both legs, but the current costume/LOD/native draw-path audit remains
open. Sub-Zero's latest diagnostic retained an observer error in two scale-reset
instruction addresses; its corrected observer must run before drawing conclusions
about that path.

R6 remains the playtest build. This private Scorpion source is not yet included.
No emulator or save was changed.

Local evidence: source679c3187, matched export10a3659e, complete review3ea04909,
paired readback6346e0a7, native context7ef611fd and movementdae64fdb,
independent native reviewb25fded5, portable repeat aa5d54f2. Evidence lives in
the corresponding `artifacts/scorpion` source62 folders; generated files remain
outside Git.
