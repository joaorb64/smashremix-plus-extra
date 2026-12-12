# Cú Chulainn ready stance and club review

The stronger sagittal idle now reads from the gameplay-facing side and is
accepted for a private native transition check. The earlier quiet idle and
the three club prototypes remain held. No change from this pass is installed
in the R6 test ROM.

Jack confirmed that Neutral B should become a **tap-or-hold melee thrust**.
The throw follow-through study is retired from the active pass. The spear
stays in hand; the charge, release, aerial landing and return to guard need
their own animation and native controls.

The private source31 candidate preserves the original27 Actions and selected
assets. All844 source samples and the save/reopen checks pass; all16 original
exports reproduce exactly. Four complete authored/exported front/side renders
provide608 images for Idle120 and Mid30. Both encoders pass with2000ms idle and
500ms club movies, separately verified half-speed timing, and untimed endpoints.
These are actor-local previews.

| Motion | Review | Verdict and next step |
| --- | --- | --- |
| Earlier source31 Idle | Complete120-tick source/exported sequence; front/side and game128 | **Needs work.** Flexed stance improves the silhouette, but frontal sway does not communicate enough breathing or weight flow side-on. Superseded by the source32 study below. |
| Hurley Mid | Complete30-tick source/exported sequence, front/side; ordered decoded GIF timelines | **Acceptable offline** for the isolated club arc. It winds back through5, passes impact9 and continues down through13–18. Native hit/reflector timing, recovery joins and gameplay feel remain open. |
| Hurley High/Low | Source geometry and actual packets checked; complete motion presentation pending | **Unreviewed** for full acting and pacing. Do not inherit Mid acceptance. |
| Neutral B ground/air | Throw refinement stopped before a new source was saved; Jack subsequently selected tap-or-hold thrust | **New design pass.** Keep the spear attached, give the strike a clear tip payoff and committed recovery, and check both facings and aerial landing. Stored charge remains a tentative later option. |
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

A corrected sagittal idle now passes all481 source/serialized quarter poses,
save/reopen with32 Actions, and the complete source/exported front/side review
of120 ticks. All484 images and16 timed GIFs were reviewed; shoulders and props
follow the breath while the feet stay planted, without the earlier shield
crossing or a loop pop. This is **accepted for private native joins**, with
restrained acting; it is not whole-fighter polish or gameplay acceptance.
The fresh16 export contains this idle and all15 canonical motions byte for
byte. The failed club prototypes remain historical Actions, not selected clips.
See `Idle-sagittal-source32-full-study-20261211-v1` (b83a937a/fee239f2),
`Idle-sagittal-source32-complete-media-review-20261211-v1` (fd302b66), and
`Idle-only-source32-canonical15-checkpoint-20261211-v1` (90ff80e7).

The old neutral-to-new guard shield edge is about215 native units. A private
42/43 paired build and actual entry/run-release/attack-to-Wait checks are next;
no unmeasured native tween is assumed. The new idle cannot be promoted with a
visible cut left unresolved.

The second colour-only study preserves the selected mesh, UVs, alpha, rig and
all16 packets. It passes save/reopen and RGB-byte scope checks (3cb07fa5), with
the stronger existing triskele preserved. Face, muscle and clothing detail
still require critical game-size review and further work; numerical scope is
not artistic acceptance. It is a source31 study and must be explicitly rebased
onto the newer idle/thrust source before integration.
