# Native ninja material context — actual follow-up, December 6

Sub-Zero V6 actually completed in20.1s on the immutable r3 ROM, with fighter
ID0x66. Result72eda8b230cdfac05a123ee3523ca96d1c9340a6c3aedbbdfc0ee3d05e6157f2
and root7401b1474de09749b124f5db829fd68162892b0a8d51b3e32906d54a18ab3222 live
under artifacts/subzero/appearance-runtime-20261206/native-display-v6.

Two matching native overlay records prove text/data ends803929D0, before BSS.
The old observer mapped ROM through80392FF0 and skipped the genuine menu-light
initializer. That replaced its light color with MIPS instruction8FBF0014
(alpha20); both old ninja captures were affected. This was a fixture defect.

V6 preserves BSS and lets actual scene startup call803904E0. Its genuine
caller8013B2E0 and twelve native BSS stores are observed. Four native draws
still submit741 body triangles,49 vertex loads and48 matrices. Replaying
submitted EnvColor commands up to the own actor triangle PCs givesFFFFFFFF
for every own actor draw; unrelated UI colors are excluded. All own49 texture
load source bytes are available. No manual light color or pose was supplied.
The source95 package is unchanged. Scorpion has not yet executed this separate
corrected material-context observer.

These are CPU construction/draw/material-state observations. The selected flag
is a request, not complete selected-animation playback. Task scheduler,
segmentF framebuffer resolution, RSP/TMEM/RDP pixels, stage rendering and
user appearance acceptance remain pending. This does not clear the reported
missing legs or damaged head, and provides no reason for a speculative mesh
replacement or a product lighting patch.
