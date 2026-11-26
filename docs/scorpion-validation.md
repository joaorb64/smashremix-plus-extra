# Scorpion actual MK4 source replacement validation

## Pending matched specials — source/packed review, November 26

The installed fighter still has the earlier spear group below. A separate saved
candidate adds original Smash acting for Up B Teleport Punch recovery and Down B
finite Flame Breath; native transport/weapon integration is still in progress.
This source-only checkpoint is not a gameplay or new-build completion claim.

The actual [Midway MK4 PlayStation manual scan](https://oldgamesdownload.com/wp-content/uploads/manuals/mortal-kombat-4_ps1_manual_en_o4j.pdf),
printed page 25 (PDF page 14), names Teleport Punch and Flame Breath alongside
Spear. The 14,108,524-byte PDF is pinned locally at
`artifacts/scorpion/research/mk4-manual/`, SHA-256
`9ed46002284144b772aaef94af8a2f40fb75438f1ca8048b0c15ec3c9d7e5929`;
the inspected readable spread is `scorpion-page-printed25.png`.
The source mesh is the selected **N64** MK4 asset; the move-name reference is
this **PlayStation** publisher manual. No animation import, source-game timing
or exact original move behavior is claimed. Smash inputs/timing are reversible
adaptations; no new voice is invented and the spear callout is preserved.

Candidate `artifacts/scorpion/specials-20261126/v3/scorpion-specials.blend`,
SHA-256 `ac86dcececce4c255a8d5bfa21d17d3facacc7a3a56049d9858aa3ffa03f5ba6`,
preserves all canonical package files, selected source geometry/pixels, native
rig/profile, all original Actions and the two original spear animation bytes.
The six added editable/native clips are Up ground/air (44 ticks), Down
ground/air (48 ticks), helpless fall (40-tick loop) and landing (20 ticks).
Proposed transport is ticks 12–23, reappearance 24, punch 28–31; source poses
show startup/contact/recovery without simulating game travel or invisibility.

The new flame is an explicit original VFX prop in a **separate saved scene**,
excluded from fighter mesh exports. Its 23 triangles/29 vertices form jagged
double-sided tongues with a smaller visible golden core on both depth sides.
Actual source/native RGBA is outer `(255,46,4,255)`, core `(255,209,15,255)`.
Proposed real puffs emit at ticks 12/18/24, live 12 updates and move at 24 native
world units/tick. Default actor scale 1.049999952 is baked into that geometry
once. Actual maximum vertex radius is 121.264175, giving a derived physical
radius 124 with 2.735825 native units of coverage margin. Native allocation,
collision, optional Size and complete visible-cloud proof remain integration
gates; displayed puff motion is explicitly a source study.

Rejected evidence remains intact. v1 saving purged four original zero-user
palette material blocks; v2 retained them through explicit fake-user metadata
without changing shader values. Its white flame previews were a nodeless
material renderer bug; corrected native palette then exposed solid arrow-like
cones and an occluded core, rejected as flame design. v3 changes only the two
new VFX meshes, with all six source Action curves and native bytes exact to v2.
The preservation contract now checks nodeless diffuse RGBA, `use_nodes`,
viewport/culling, shader inputs and texture-node/image properties explicitly;
the harmless fake-user retention metadata is recorded separately.

Independent packed geometry measurements compare actual boot vertices against
the existing spear stance: Up prelaunch maximum 1.251, Down ground 1.292,
Down air 0.642 and landing 1.217 native units, all below the unchanged two-unit
bound. Original stance soles are approximately 11.176/9.191 above model origin;
this is trajectory preservation, not a floor-zero claim. All original-pose
starts/Down+landing endpoints and the fall loop are exact. Identical authored
Up-to-fall joins differ only in independent JA packing: maximum rotation matrix
component 0.002 and translation 0.118252 native units, audited separately.
The actual right fist clears the torso front by at least 145.867 native units
during contact. Its source-derived local sphere is center `(18,-4,4)`, radius
34 including actual default scale once and four units of padding.

Source front/side/angled phase contacts and full packed motion were reviewed.
`v3/packed-review/preview.json` contains 93 side PNGs and verifies all 741 actual
native body triangles, all 26 bones and scrambled/repeated frame order. Maximum
bone error is 8.94e-7 source units; actual native vertex error is 0.000325 units;
repeat error zero. Actual projected vertices retain at least 17.14 image pixels.
`v3/packed-flame-three-quarter/preview.json` adds both complete angled breath
sequences. The renderer keeps body/texture geometry intact and derives VFX
palette directly from saved source, with native-byte sRGB decoding.

Eight GIFs/contact sheets are assembled through the existing
`make_preview_gif.py`, at the original 60-tick timeline/1x speed with a labeled
450ms terminal pause. Six side files are named `usp_ground`, `usp_air`,
`dsp_ground`, `dsp_air`, `fall_special`, `landing_special` plus
`-side-packed.gif`; angled breath files end in `-three-quarter-packed.gif`.
They are under the v3 folder and indexed by `packed-review-verified-gifs.json`
and `packed-flame-three-quarter-verified-gifs.json`. Each packet pins raw frame,
render manifest, source, helper, profile and actual model hashes. Captions state
that teleport transport/hide are not simulated and flame motion is a study,
not emulator footage. Parent review accepts this first source/packed phase.
Native matched installation/build, stage-aware transport and lifecycle tests,
then user-operated gameplay/balance review remain separate required work.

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
