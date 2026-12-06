# Rodman defensive crouch: head-region source correction

The actual V1 author/source33 passes, but the completed20-row prefix is
negative: eighteen of220 hurt-region rows fail, all at engine12 (head).
The other geometry/sole/skin/contact/join checks pass. Keep canonical63,
source29, negative source33 and all V1 helpers/receipts unchanged.

The cause is narrower than pelvis depth or arm IK. `audit_kit.REGIONS[12]`
contains neck/game11 and head/game12. `region_row` transforms both existing
native clouds into head-local coordinates. The head cloud uses identity;
the neck cloud depends on `inverse(head_world) @ neck_world`. Shared pelvis,
spine and other world transforms cancel. V1's author splits its8-degree
counter-pitch between neck40% and head60%. The latter changes the relative
head/neck transform, taking source-transformed outside distance from22.5 at
Idle to24.469185 at crouch, above the qualified23.357098 envelope. Packed
24.473780 closely follows it; codec delta.008979 cannot explain away the
source failure. No envelope, region assignment, mesh or hurt descriptor changes.

The proposed V2 gives the same8-degree counter-pitch entirely to neck and
protects head's original Idle local basis. Head is removed from the new
changed/refinement domain; its world pose still follows the real neck chain.
This is a measured-source hypothesis, not an assertion that head position or
all other geometry stays numerically identical. The fresh prefix must prove
all original local/surface/shoulder/sole/hurt bounds. In particular, the
qualified head envelope is neither enlarged nor replaced with a codec bound.

Five new artifact-only helpers are under
`artifacts/rodman/defensive-neck-local-preparation-v2/proposed/scripts/rodman`.
The author differs only by the data import and one neck/head pose-loop subject.
Audit, render and assembly functions retain exact original ASTs. Data gives
the variants distinct names, protects head, changes its preparation schema
and requires the actual completed18-head-only negative. All other posture,
timing8/160/10/31, markers, source interpolation, writer and numerical code
remain unchanged. The fresh source33-v2 branch starts from the same exact
source29 and preserves its29 Actions/20 packets. The previous negative source33
and its four variants stay in their separate immutable files.

Root runs the concrete author command in `readiness.json` first. Only its
actual saved/reloaded source/author hashes may fill the held20-row prefix
command, then the same80 source/packed contact images. Full840/native1690,
installation and gameplay remain held. No new source/packet or job was
executed by this preparation.

The worker personally viewed all40 original source contacts and both packed20
boards. Photographic body, green hair, head, limbs and shoes remain present;
no source/packed structural break is visible in this sample. The deeper knee
bend reads better than old29. Acting remains unapproved: elbows flare strongly
in front view and DownTilt has little torso/weight movement in side view.
The head-region correction does not solve those acting concerns. These20
contact samples are not full movies, motion continuity, native pixels or a
whole-pass visual approval.
