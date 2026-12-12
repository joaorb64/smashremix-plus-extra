# Cú Chulainn ready stance and club review

The new hurley swing has a useful backswing, level impact and downward
follow-through. The idle is still too quiet from the gameplay-facing side view
and remains **Needs work**. Neither change is installed in the R6 test ROM.

The private source31 candidate preserves the original27 Actions and selected
assets. All844 source samples and the save/reopen checks pass; all16 original
exports reproduce exactly. Four complete authored/exported front/side renders
provide608 images for Idle120 and Mid30. Both encoders pass with2000ms idle and
500ms club movies, separately verified half-speed timing, and untimed endpoints.
These are actor-local previews.

| Motion | Review | Verdict and next step |
| --- | --- | --- |
| Idle | Complete120-tick source/exported sequence; front/side and game128 | **Needs work.** Flexed stance improves the silhouette, but frontal sway does not communicate enough breathing or weight flow side-on. Add a restrained sagittal chest/shoulder contribution with planted feet. |
| Hurley Mid | Complete30-tick source/exported sequence, front/side; ordered decoded GIF timelines | **Acceptable offline** for the isolated club arc. It winds back through5, passes impact9 and continues down through13–18. Native hit/reflector timing, recovery joins and gameplay feel remain open. |
| Hurley High/Low | Source geometry and actual packets checked; complete motion presentation pending | **Unreviewed** for full acting and pacing. Do not inherit Mid acceptance. |
| Spear ground/air | Source33 attempt stopped at a stored-curve precision guard before media or save | **Needs work.** Preserve throw behavior and improve the follow-through; delayed release, airborne legs and native projectile behavior have separate checks. |
| Other10 active clips | Existing source/export identity retained | **Unreviewed** in this pass; movement, interruptions and new-ready joins remain open. |
| Face, muscle, clothing and shield | Current appearance inspected at full and game sizes | **Needs work.** Strengthen broad readable facial and clothing planes and the existing selected triskele contrast. Preserve the chosen motif and model. |

Two of16 active motion groups received a complete sequence review in this pass.
This is partial coverage, not a whole-fighter polish judgment. The source31
packet/region/contact/context audit is running separately; it executes no native
CPU collision or display path. The measured old-idle/new-ready shield edge is
large, so old move endpoints cannot be assumed to join the new stance.

Local evidence: `artifacts/cu_chulainn/ready-club-source31-readable-foot-study-20261211-v3`
(source receipt0c11386c, scene5099263e), and
`artifacts/cu_chulainn/ready-club-source31-readable-foot844-review-20261211-v3`
(side media7bc31b06, front media0bc015cc). R6 remains856ba79a; canonical42/source27
is unchanged. No emulator or save was touched.

The subsequent serialized audit completed844 poses,9284 region comparisons,60
contact-cloud samples and48 context edges. All481 idle geometry rows pass;232
club subframes exceed source/export fidelity limits, worst at High20.5. That is
a pending character-animation correction, not native CPU or collision evidence.
Tiny source-only region differences are under precision review; the existing
hurtbox data and limits remain unchanged. The first audit's decoder iteration
error remains a separate failed fixture report.

A corrected sagittal idle key study passes five source/packed key checks and20
front/side images, with the original31 Actions, selected assets, endpoints and
three club packets preserved. An initial left-arm pole bug was caught and held;
the corrected study keeps the shield forward. Its direction is acceptable
provisionally. Full481 source/serialized poses, saved32, timed movies and native
checks remain open. See local `Idle-sagittal-source32-key-study-20261211-v2`
(witness1b0e75a1).
