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
in this diagnostic. All ten front/side punch boards have now been reviewed.
The same captured ROM also passes all three actual native Item release cases:
timed drop contact, timed drop miss, and Neutral B impact. They execute damage,
18 blast updates, retirement and clean post-retirement ticks. Evidence is in
`artifacts/bomberman/feedback-real-release-v2-20261209-r2`; earlier failed
fixture assumptions remain preserved separately. Final combined-ROM checks
remain pending.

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
An isolated copy of the existing GLideN64 plugin now renders actual native CSS
display streams. Native material settings reproduce the missing heads, shins
and feet; disabling culling does not fix them. Replacing alpha threshold with
texture-edge coverage restores the complete bodies while preserving cutouts.
The source follows Nintendo's documented G_AC_NONE plus TEX_EDGE combination.
Texture alpha is kept independent of native fog's SHADE alpha.

The scoped correction replaces50 commands (139 changed bytes) per198352-byte
model. Meshes, texels, rig, animations, Main, relocation and allocation sizes
stay exact. Both full historical source exports reproduce byte-for-byte, then
the material correction repeats exactly. Three independent tests check actual
triangle material state, all decoded vertex/UV/color/triangle data, and refusal
of unknown inputs. All pass in `artifacts/ninja-alpha-edge-matched-20261209-r4`.

The durable frame-capture and32-bit GPU harness use existing locked tools;
no user emulator, saves, dependencies or source meshes are replaced.

The final combined SRAM96 ROM now passes 79 regression controls, 21 Bomberman
callback checks, 12 native punch cases, all three bomb release lifecycles,
nine repeated scene starts and 36 name updates. All eight final-ROM native GPU
frames were reviewed with both ninjas' heads/shins/feet visible. See
[the delivery and evidence report](three-fighter-rom-20261209.md). Offline
render evidence remains distinct from hardware acceptance. The rest of the
character queue is stopped.
