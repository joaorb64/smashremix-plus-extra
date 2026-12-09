# Focused Bomberman / Sub-Zero / Scorpion repairs

The user requested these three fixes and their integration into the stable ROM.
The rest of the character queue stays stopped. Root owns these three matched
packages and shared CSS/build integration; the existing workers remain usage
limited and are not restarted or replaced. Heavy jobs use the existing single
lease, below-normal priority and at most two threads. User emulators/saves are
untouched.

## Bomberman private V2

The original feedback V1 remains preserved. New V2 source retains the same Hero
asset, all56 historical Actions and seven already reviewed feedback clips. Five
punches gain visible forward drive and a higher aim; glove-centered radius is65.
The real enlarged-bomb bottom bound is-53; Down B release height is corrected
from40 to70. Neutral B remains the selected Hero round fireball,26/44 lob,
impact detonation, instance pulse/sizzle and1.25 blast scale.

Two reopened-scene exports match all284 physical files exactly. The captured
private ROM is `b59407c4bcdc87f9e478f6daa72b2973aa9ad499f994f65f4715755af776799e`
under `artifacts/bomberman/feedback-native-v2-20261209-r1`. Correctly mapped
native overlays pass21 callback controls and the complete animation heap scan.
Four actual Man-fighter cases pass: Jab1 hits both facings, forward smash hits
close, and distant forward smash misses. The former left-facing miss is fixed
in this diagnostic. Source/model visual review and full native Item release/
contact/retirement are still required before installing the package.

The callback fixture's earlier full-roster compatibility change accidentally
dropped its original battle-overlay ROM delta; V2 exposed nine resulting
fixture failures. FeedbackRom now retains that exact battle/math mapping while
reading the matching Boot DMA source. No ROM source changed for this correction.

The new Item diagnostic uses a second genuinely constructed Man-Bomberman and
the actual authored release helper, rather than a neutral-parent factory. Its
expected projectile Z is explicitly0, matching release_'s 2D plane even when
fighter push collision separates display roots to Z+/-9. Failed assumptions and
partial runs remain in artifacts; they are not counted as passing lifecycles.

## Ninja appearance

Earlier CPU draw audits found all741 triangles but did not execute final pixels.
The missing-leg report remains open. A separate read-only frame capture and
isolated copy of the existing GLideN64 plugin are being used to inspect actual
submitted frames. The existing system compiler builds the bounded32-bit harness;
no dependencies, user emulator configuration or source mesh are replaced.
The historical body authority is checked for Main/model/profile/config RAW
identity; current animation work stays protected and is not claimed compiled
by an older appearance capture. No model correction follows from counts alone.
