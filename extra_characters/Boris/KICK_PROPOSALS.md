# Boris kick options — previews only

No installed gameplay, model, bindings, hitboxes or canonical `boris.blend`
has changed. The user has not chosen which A slots/timings may be replaced.
Two editable proposal Actions live only in a fresh ignored scene copy.

| Proposal | Suggested slot | Provisional timing | Tradeoff |
| --- | --- | --- | --- |
| Compact front kick | JAB1 / regular A | Existing 22 ticks; contact 5–8, chain opens 9 | Upright quick strike with a clear boot extension; the inherited 5-tick startup may feel rushed |
| Low sweep | DTILT / low A option | Existing 31 ticks; contact 8–15 | More deliberate low boot arc; overlaps a low-coverage move that already works and needs further support-foot polish |

The timing comes from the saved Actions, retained for comparison rather than
approved as a new moveset. Future integration would need foot-joint 28 contact
data instead of the current right-hand joint 16 hitboxes. Neither proposed
native pose resource is installed or referenced by `animation_sources.json`.

Source review found a specific visual concern: JAB1 lowers the pelvis from
1.334 m to 1.041 m by tick 5, almost the same crouch as DTILT's 1.034 m. Both existing
side contacts read as a deep crouch and low palm stroke. That may contribute
to the reported awkwardness; it is an offline finding, not a proven gameplay
diagnosis. The front-kick proposal keeps the torso much steadier, with a 3.5 cm
pelvis drop. The sweep deliberately crouches 25 cm to reach its low extension.

Both previews retain the accepted 1.25x Slapper hand appearance and hide the
selected weapon as an A action does. Slapper source meshes, weapon selection,
visibility code, smashes, rapid slaps and every original Action remain intact.
The first derivative exposed insufficient boot reach and was retained locally;
the current v2 extends the boot farther and uses a less rigid arm guard.

Recommendation: compare a single front-kick regular-A option first if the goal
is to reduce the deep jab crouch while keeping the remaining Slapper kit.
Choose the slot and whether to retain its quick startup before installing
anything. Keep the low sweep as a second direction, with support-foot planting
and actual collision coverage to refine only if that slot is chosen.

Current editable candidate:
`artifacts/boris-kick-proposals-20261126/v2/boris-kick-proposals.blend`.
Actions: `PROPOSAL_BORIS_FRONT_KICK`, `PROPOSAL_BORIS_LOW_SWEEP`.
Candidate SHA-256:
`176a2f49520cdab2e598447dbaa61b570dabcc65a648c6019176578a8077ef3e`.
Canonical source SHA-256 remains
`b9962a7657db18da99c8ee1a82a1bfe88ea1a2aee4095432129e53bf32801286`.

`proposal-manifest.json` preserves fingerprints for all 25 meshes, 90 materials,
38 packed images, 80 original Actions and the rig. Both candidate native clips
have 26 finite tracks, constant leg lengths, preserved durations and idle joins
within normal native quantization. `decoded-pose-audit.json` records the
independent check. `author_kick_proposals.py` refuses canonical/existing output;
`render_kick_proposals.py` checks both saved scene hashes and never saves.

The current v2 previews were inspected:

- `artifacts/boris-kick-proposals-20261126/v2/boris-front-kick.gif`.
- `artifacts/boris-kick-proposals-20261126/v2/boris-low-sweep.gif`.
- `existing-vs-kick-contact.png` compares the current and proposed side contacts
  at the same scale. Both boots now extend clearly, and the limbs remain joined.

These show authored motion only; foot collision, balance and live acceptance
remain unimplemented proposal work. The next required decision is the chosen
regular-A/tilt slots and whether their existing timing should be retained.
