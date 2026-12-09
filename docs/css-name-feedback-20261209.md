# Deferred CSS nameplate correction

User hardware feedback: the bonus bookend starts blank at Dark Samus; the next
selection (Terry) shows Dark Samus, with subsequent names one selection behind.

The deferred native fighter setter restores the old published ID while its
request waits. The surrounding native cursor callback then refreshes the name
from that old ID. The frame dispatcher later commits the new fighter but did
not call the native name/emblem refresh. This is presentation lag, rather than
an offset to apply to the texture table.

The dispatcher now refreshes the native name/emblem after a successful commit,
using the same physical player argument and the correct scene's native routine.
It skips labels that have not been constructed yet. Failed, cancelled or
deferred transactions do not publish a different label.

The new compiled regression fails on all five CSS screens in the exact bf71
ROM. Evidence: artifacts/css-names-fix-20261209-r1/old-ROM-name-counterexamples.json.
Fresh full29 compilation and all 76 matching controls pass (233.866 seconds).
Candidate: artifacts/css-names-fix-20261209-r1/EXTRA29-NAMES-FIX-SRAM96.z64,
SHA256 a3acac45197c096d474b76da2a1ddc7894ebc330a65a773ebfc6470f2b14c48e.
The 5453 tracked character/stage inputs remain unchanged in this candidate.

Nine native Story/Training/VS scene cycles pass with 36 explicit name changes
(278.4 seconds). Each sequence requests Dark Samus, Terry, Bomberman, Dark Samus,
performs the original immediate native label update while the preview waits,
then runs the frame dispatcher. Both the actual native fighter and the sprite
source supplied to lbCommonMakeSObjForGObj match the committed character.
The label object is visible. Sprite construction, removal and actor lifecycle
are native; they are not mocked in this diagnostic. Scene heap endpoints are
identical across the three repetitions, including four live VS previews.
Evidence: the candidate's native-names/native-scene-transitions.json.
No GPU or hardware pass is claimed.

Native routine addresses are confirmed against primary mnplayersvs.c,
mnplayers1pgame.c, mnplayers1ptraining.c and mnplayers1pbonus.c from
VetriTheRetri/ssb-decomp-re; exact retrieved bytes are retained in
artifacts/css-name-bomberman-feedback-20261209/.

The same feedback requests Bomberman punch reach, larger pulsating/sizzling
bombs, Neutral B lob/contact detonation, and a distinctive jump. Those package
changes remain separate from this shared CSS source correction.
