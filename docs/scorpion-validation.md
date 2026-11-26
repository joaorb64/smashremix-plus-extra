# Scorpion actual MK4 source replacement validation

November 25, 2026 (capture UTC November 26). The rejected procedural body is
replaced with the user's exact MK4 Nintendo 64 source geometry/diffuses. Existing
spear runtime, recorded callout, native26 rest rig and saved cast Actions remain.
Offline/build qualification is complete; no live gameplay acceptance is claimed.

## Current candidate

- ROM: `artifacts/scorpion/builds/20261126-030146-236768/Scorpion-spear-first-pass.z64`.
- Fighter ID: `0x4D` for this scoped build only.
- ROM SHA-256: `e164ae28d4c17b99bfee877b7d2da02d663ffe536570893c6d5538e3ac60e404`.
- Matching symbols SHA-256: `0a11418806a73fdaab2e3d4d8fb8f9b21e29bea7cb0988d7d996905494f83ed1`.
- Recomputed CIC6103 CRC: `000F432C / FCEF24D4`.
- Beside ROM: `build.json`, logs, `native-audit.json` and the exact captured
  `get_over_here.aifc`. Later builds cannot substitute a shared audio artifact
  during this candidate's audit.

## Actual source and fitted geometry

User-supplied ZIP: 574,401B, SHA-256
`cc440984342ef78a3b71682a4c5c02560f41dbacaabcadff4424c3b9f46bd991`.
Source page: [MK4 N64 Scorpion](https://models.spriters-resource.com/nintendo_64/mortalkombat4/asset/348275/),
uploader BillyGaming964. Original-ripper identity is not independently established.
Only primary Scorpion OBJ/MTL and its 24 diffuse PNGs are selected; alternate,
frozen and recolor variants are excluded. Raw ZIP/inventory remain ignored.
Adopted original files are preserved in `extra_characters/Scorpion/source/mk4`;
package attributes preserve OBJ/MTL byte identity across Windows checkouts.
`model_sources.json` pins all selected inputs. Source has no rig or animations.

The source contains 417 vertices / 621 triangles across 13 anatomical objects.
Its actual parts were unposed to the existing rig using explicit source pivots;
torso/hood proportions, mask and costume detail are preserved. Source boot sole
planes were leveled and arm pivots corrected after front/side review. No substitute
body primitives were added. All 621 original faces remain represented after
UV row clipping: 741 exported triangles, with 42 additional clipped slivers
omitted because they quantize to zero native area. Model size is 198,352B,
within the 256,000B working budget and native relocation address space.

All original diffuse pixels are retained without resizing. Width padding repeats
the original edge, while row/UV splitting fits native 4KB RGBA16 TMEM. There are
41 packed/editable tiles; 32 actually addressed payloads (121,216B) enter the ROM.
Tests reconstruct every original image exactly, compare all exported RGBA16
payloads against the real selected pixels and verify native display-list loads.
Native format quantizes eight-bit channels to five bits, with binary cutouts.

Canonical source: `scorpion.blend`, 268,496B, SHA-256
`82817d1fc7e27cfcf7a008a5b42a4793cc2be547dcf2015d0cee39b62bf28428`.
Model SHA-256: `aa51588706c91e8b80c479f9529cc4b1cd9ef5ffb77e9932a455ab657d9600b7`.
The matched v3 manifest pins source/profile, selected assets, main/model,
animations/events/projectile, runtime/config/bindings and audio identities.
Detailed per-vertex export evidence stays ignored in the export report.

## Preservation, checks and previews

Read-only `mk4-fit/source-preservation.json` compares the previous source to the
new one: all 26 rest matrices/hierarchy, every key/handle/marker of all three saved
Actions (`SCORPION_ARTICULATION_CHECK`, `SCORPION_SPEAR_CAST`, `SCORPION_SPEAR_AIR`)
and editable spear/rope geometry are identical. Both exported spear animation
hashes are unchanged. Ground/air E4/E5 bindings and 0–56 tick duration, release12 /
retract28 / recovery56 markers and matching endpoints remain verified.

**23 focused checks pass: 10 source/resource/pixel checks plus 13 compiled MIPS
callback checks.** Unit discovery skips the compiled-only cases; the build then
runs those 13 against the fresh captured ROM and matching symbols, without skips.
Coverage retains all four ports, both directions, fresh/stale damage attribution,
KO/swap/interruption cleanup, hitlag, vertical/close-X contacts, one-shot allocation
and real compiled projectile descriptor geometry.

The native audit independently checks ROM SHA/CIC6103 CRC, USA boot prerequisites,
canonical InputDelay, all 80 resident Scorpion labels below heap `0x805A6014`,
actual E4/E5 resource hashes and injected body bytes except external-ID relocation
words. Exact encoded voice payload is present in the captured ROM. These checks
use explicit native-service boundaries and do not run the game.

Reviewed original/fitted front/side stills: `artifacts/scorpion/mk4-fit/original`
and `fitted-v2`. Final saved-action GIF:
`artifacts/scorpion/mk4-fit/scorpion-mk4-spear-native.gif` (29 frames, 1,228,652B),
with `cast-native-contact-sheet.png` and render manifest beside it. The read-only
native-unlit preview shows source texture detail without render noise. It adds
no projectile/collision and does not save the authored scene. Earlier noisy
cast sheet was also reviewed before export. No further anatomy polish is claimed.

## Preserved move, voice and manual gates

Neutral B remains a real swept spear/rope projectile leading into bounded native
hitstun drag, without teleport/command-grab lock. Current tuning: 5 damage;
16 outbound / 18 moving pull / 12 return tick limits; horizontal speed
`min(95,abs(dx))`; vertical correction capped40; stopping separation200. Native
hitlag pauses pull ticks, and every velocity write validates live target/fresh
damage attribution. Shield/clang/stage contact retracts; reflect/absorb removes
the spear. Owner interruption/KO/swap and newer target hit/capture cancel control.
Runtime and move data were not changed in this source replacement.

Recorded voice source: [MKWarehouse Scorpion sounds](https://www.mortalkombatwarehouse.com/mk1/sounds/).
No synthesis was substituted; exact recording release/platform/actor remains
unverified. `audio_sources.json` records URL, source hash and mono conversion.
Captured AIFF-C SHA-256:
`2fec33f78cc4783b426d21adfeaf375890031432f4acbb3a5953faae45f4ae3f`.
Decoded native playback: 16kHz / 22,496 samples / 1.406s / peak6531; exact sample
payload found in ROM at `0x03E2EA50`.

The user operates the emulator. Check actual source textures/cutouts, body scale,
rigid joint seams and source head orientation during inherited movement/combat;
hand/kunai/rope anchoring in both facings and ground/air transitions; pull/stop
feel, vertical contacts, walls/platforms/ledges; shield/reflect/absorb; newer
hits/grabs, interruption, KO/respawn/Tag Team; all ports/multiple Scorpions; callout
timing/volume and inherited up/down B. Other attacks/throws, teleport, costumes,
taunt/victory and presentation remain later passes. No installs or emulator used.
Shared build/audit and final render turns are released.
