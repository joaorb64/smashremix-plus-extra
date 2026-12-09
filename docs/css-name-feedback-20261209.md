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
Fresh compilation, all matching controls, and native SObj qualification are
pending. No hardware pass is claimed at this checkpoint.

Native routine addresses are confirmed against primary mnplayersvs.c,
mnplayers1pgame.c, mnplayers1ptraining.c and mnplayers1pbonus.c from
VetriTheRetri/ssb-decomp-re; exact retrieved bytes are retained in
artifacts/css-name-bomberman-feedback-20261209/.

The same feedback requests Bomberman punch reach, larger pulsating/sizzling
bombs, Neutral B lob/contact detonation, and a distinctive jump. Those package
changes remain separate from this shared CSS source correction.
