# Godzilla native fit study

The selected body is the supplied *Godzilla Unleashed: Double Smash* DS
model. The original editable source preserves all 32 source joints, 1,094
vertices, 600 faces, rigid source weights, UVs and the original 64×64 diffuse.
It is not yet an installed fighter. Mecha Godzilla still needs its own source.

The original DAE SHA256 is
`8e42dd6db213df294277944054cf264b0f4e0fd68b8418a31831793fff46ae8a`;
the diffuse SHA256 is
`95ecd6b37a7de721f1b209387bd69bf906cba989b4453affe02174f4a381dacc`.
Source import and provenance are in `scripts/godzilla/import_source.py` and
`docs/giant-fighter-source-scout.md`.

## Native contract and corrected fit

The matched native Giga Bowser donor is File A80/A81, 28 body joints and the
Yoshi engine ABI. The donor is a reference for native structure and inherited
motion; it does not replace the selected DS body. Godzilla's original32 rig
remains an untouched reference beside a separate native duplicate.

The first rest-fit study preserved the neutral silhouette but put the knee
translations 35.7% off the native positive X axis. The native slope solver
requires a coincident thigh/hip pair and knees/ankles along positive X. The
translation-only V1 bank/shield helpers are retained studies and must not be
used with the corrected fit.

`prepare_axis_fit.py` changes only the world axes of joints17/18/19 and
22/23/24. It preserves all neutral joint pivots, the complete source surface,
original32 reference and hidden/item helper local contracts. Actual V2 proof
in `artifacts/godzilla/native-axis-fit-v2/native-fit-study.json` reports:

- 600 faces/1,094 source vertices preserved; neutral vertex error1.54e-5 source units.
- Knee/ankle off-axis residual at most7.11e-15 native units.
- Existing native leg detector accepts game joint IDs26/21. Own shin lengths
  are82.4344/82.4347; the documented0.925 default gives76.252 for both attributes.
- Candidate SHA256
  `722cecbfe775c0cbc8bbacd58e0ba88eef1ca2b7ed8f09cb9de5bcee5bfb214e`.

The coordinator inspected the corrected front and side. This accepts the
neutral fit for motion retargeting; native animation, source Action and
gameplay acceptance remain pending.

## Exact source texture conversion

`prepare_textures.py` uses the existing native material encoder. It assigns
524 faces to a64×64 CI4 body atlas and76 faces to the original lower32-row
CI8 detail crop. Both texel payloads are2,048 bytes; palettes are32/64 bytes.
The detail UV mapping preserves native ST by an exact constant32-row offset.
No face or skin vertex is split, and the original UV layer/PNG remain intact.
The body atlas replaces only pixels outside every body face's conservative,
repeating sampled UV box.

V1 produced its native payloads but could not serialize NumPy palette scalars
in the report. V2 changes report scalars to ordinary integers and keeps every
pixel/palette/UV guard. Actual texture V2 proof passed94,453 native texel
comparisons with no palette reduction or new vertices. Its SHA256 is
`59de8949bdaf4bb9a6ee954f3732e78c52c772eff249d0de46998d80df3d3fb4`.

## Complete inherited bank and visible forms

The actual native bank contains208 parameter rows,234 action rows,15 menu
rows and156 nonzero File/flag resources. One additional File0 descriptor is
used by12 action rows and menu7. Direct captured engine words at800E7584–75B4
prove File0 skips the loader, clears `fp.figatree`, then skips body animation
when NULL. `native-bank-v1/file-zero-engine-proof.json` records the exact rows,
callbacks, native words and local primary source. Those descriptors remain
unchanged; a missing nonzero resource remains a failure.

`retarget_axis_bank.py` retargets body rest-relative rotations and
length-scaled translation displacement using the existing native writers.
Hidden/control/item-helper programs are carried with relocation only; two
actual playback cycles are checked. `retarget_axis_shield.py` separately
handles the actual A77 shield lookup/eight sectors through `shieldpose.py`.
These two jobs are prepared, not qualified by the neutral fit.

The material source/model exporter drafts require the matched axis bank and
shield. The planned native model replaces both detail levels, all four head
variant entries, hidden helper5's old visible DL and every electric table
slot with own source assets. It keeps source-derived hurtboxes/ECB and checks
all600 faces through the actual32-slot cache in body/LOD/electric forms.
Three-owner seams use the explicit existing `max_triangle_joints=3` opt-in;
the normal two-owner importer default remains unchanged.

Giga Bowser's actual entry hook skips the Clown Copter loader
(`GBowser.asm` uses8013DD68). A future Godzilla package must preserve that
role while copying the compatible native callback/bank contract. Raw Yoshi
motions with the fitted giant skeleton are insufficient. Source Actions,
fractional surface review, native special callbacks, sprite presentation,
scoped build and manual gameplay still remain.

The exact V2 helper snapshots, actual input hashes and sequential job argv are
saved in `artifacts/godzilla/axis-v2-ready-v1/readiness.json`. Run each job
through the coordinator's existing heavy-resource lease, never nested.
