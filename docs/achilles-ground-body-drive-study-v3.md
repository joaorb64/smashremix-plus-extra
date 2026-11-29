# Achilles ground body-drive study V3

Prepared only. No source author, export, audit or preview job has run for V3.
This ground source53 branch is separate from the held air source53 branch.

The revised V2 review personally inspected all 96 boards, 1340 RAW images and
the 28 actual GIF timelines (1324 decoded frames). Review
`2023d9e652c9b2d7980bd5de8200ef6e250e557dd1de5247abbbdb4a6d2cda5c`
accepts offline actor/equipment/framing and source-packed continuity, but keeps
overall locomotion visual promotion false. V2 has clearer opposing strides.
Run side5-11/21-27 and dash side4-6/11-13 still read as upright guarded stepping.
The three cautious walks improve on V1; brake and turn remain restrained
placeholders. No numeric pass is being treated as visual acceptance.

The existing body-drive envelope is half strength at opposing-stride peaks
(run8/24, dash4/12), and strongest when the legs pass neutral. The new two takes
retain the V2 stride, lift, pelvis translation, own foot targets, durations,
ankle rules and phase-specific support. A separate capped sine-squared drive
envelope reaches full strength by one sixth of each cycle and holds through
both opposing-stride phases. Proposed visual pelvis/spine/neck pitch is
0.10/0.12/-0.04 radians for run and 0.14/0.14/-0.06 for dash. These reversible
acting defaults are not a selected gameplay timing or physics change. Existing
arm amplitudes use the same drive phase; the shield-side multiplier stays0.72.
The own fixed-length legs are re-solved against their unchanged V2 targets after
the visual pelvis pitch. No stride increase is used to disguise body drive.

Pelvis descriptor1/native engine5 is an authored visual body node. Root0/native
engine4, gameplay TopN/TransN, FP velocity, profile, model, props, UVs, pixels,
grips, slots and attributes stay unchanged. Exact Idle0 endpoint policies remain.

`author_ground_drive_v3.py` opens the actual V2 scene and appends only
`ACHILLES_GROUND_RUN_DRIVE_V3` and `ACHILLES_GROUND_DASH_DRIVE_V3`, producing53
Actions. All51 old Actions, including both V2 run/dash references, remain exact.
All50 old V2 packets are source-reexported to `v2-protected-animations` before
append, then rechecked before save and after reload. Active exports live in a
different `animations` directory: old43 plus five unchanged V2 clips plus two
new clips, complete50. The five unchanged active packets must equal V2 RAW;
the two new packets must reexport identically after saved-scene reload.

The named strict audit retains the existing numerical computation and every
geometry/codec/hurt/sole/floor predicate: 1319 quarters, 14 exact Idle0 joins,
6695 evaluated vertices; total/motion/hurt-corner/support<=2, rigid<=0.003,
floor delta>=-2, source join matrix<=0.00002. Existing immutable descriptors and
pelvis scale checks remain. Only action-name lookup and source53 receipt/schema
transport change. All previous V1/V2 scenes, packets, helper bytes, manifests,
movies and reviews are preserved. Current qualified86/source44/native43 remain
the installed authority.

Root commands and literal future author/audit pins are in
`artifacts/achilles/ground-drive-preparation-v3/readiness.json`. Root first runs
the new source author, reviews the actual receipt and saved scene, then pins a
named strict launch. Only an actual full strict pass permits the full335-frame
source front and side, complete670 packed frames, and28-movie/96-board encoder.
The original cameras, source art, unlit packed rendering and indexed60Hz timing
are retained. Source and packed side cameras face opposite directions. Every
board and actual decoded timeline must be reviewed again, especially run/dash.

All V3 source/audit/movie/visual/native/binding/install/public positive pins are
unset. In-place previews do not establish world-foot synchronization, live
physics, native moving playback, GPU behavior or manual gameplay acceptance.
