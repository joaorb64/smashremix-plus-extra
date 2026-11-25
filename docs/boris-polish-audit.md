# Boris polish audit — 2026-11-22

Follow-up: the user rejected the hip-fire approach. Standing aim has been
restored for every gun; see [boris-upright-firing.md](boris-upright-firing.md).
The hip-fire measurements below are historical evidence, not the current pose.

This pass responds to standing Jigglypuff being missed by neutral A and some
guns, the Moonraker feeling ineffective up close, and Boris's bulky silhouette.
The user approved slimming the shirt/waist while retaining his height and the
GoldenEye style. **Live gameplay qualification is still required.**

## Changes delivered

- Jabs 1–3 now chop at a 0.80 authoring-unit wrist height, down from 0.95.
  Normal forward tilt, its two downward angles, and the rapid slaps now also
  strike in the low band. The high forward tilts, up attacks and deliberately
  high forward smash retain their anti-air role.
- Rapid-start, loop and recovery share a lower guard with exact pose joins.
- Neutral B now bends the knees, leans forward and fires from the hip. The
  free hand comes up alongside the waist. Both ground and air Actions use
  the adjustment, preserving continuity during their existing transitions.
  Both endpoints still join idle; feet remain planted in model space.
- The firing hand moves down 0.675 authoring units at the shot markers.
  Every projectile still spawns from its weapon's actual posed muzzle; no
  hidden spawn offset, target seeking, larger projectile or further downward
  trajectory correction was introduced.
- The shirt is up to 10% narrower and 18% shallower through the waist, fading
  toward the lower hem and shoulders. Only 122 existing body vertices move.
  Coincident seam positions receive the same deformation. Topology, UVs,
  textures, rigid ownership, weapons, hands, rig names/rest transforms and
  overall standing height are preserved.

The saved `.blend` owns these edits. `scripts/boris/polish_source.py` records
the one-time authoring operation and refuses to overwrite its input or apply
the revision twice. Routine builds export the saved scene. All unrelated
authored blocks, including the existing keyboard Up-B, fingerprint-match the
source present when this audit began.

Damage, knockback, hitbox radii/offsets, move durations, Action markers and
gun balance are unchanged. The model and all animations were exported together
through `scripts/build-boris.ps1`.

### Measured contact bands

Values below are in native model units before fighter/stage transforms. The
melee value is the first active hitbox's bottom edge. These explain the
direction of the change; they are not a simulation of Jigglypuff's moving
hurtboxes, collision sweep, hurtbox scaling or spacing.

| Attack / measurement | Before | After |
| --- | ---: | ---: |
| Jab 1–3 hitbox bottom at contact | 235 | 185 |
| Rapid slap hitbox bottom at contact | 414 | 191 |
| Level forward tilt hitbox bottom at contact | 457 | 191 |
| Low forward tilt hitbox bottom at contact | 351 | 167 |
| Working down tilt reference, unchanged | 199 | 199 |
| Moonraker muzzle height | 494 | 269 |

The Moonraker's muzzle is approximately 46% lower. Its existing 40-unit
projectile radius and -4-degree trajectory remain intact. The crouch also
lowers the other guns; the sniper's longer barrel and narrower projectile
still give it different close-range coverage. No live hit is claimed here.

`tests/blender_boris_polish.py` checks every active tick of the revised low
attacks, decoded animation/hit-center agreement, Moonraker muzzle height at
all three shot markers, foot stability, idle joins, installed animation parity,
and preservation of unrelated source assets. The existing melee suite checks
all 33 Actions, hand-volume enclosure and intersections.

## Remaining gun polish

Follow-up: the cadence/damage pass below is now implemented in
[boris-gun-balance.md](boris-gun-balance.md). This section records the original
audit findings and pre-balance values.

The arsenal has distinct projectile families and some meaningful damage,
speed, spread and knockback differences. The principal sameness is **cadence**:
all nine guns use the same 42-tick action, first shot at tick 12, with automatic
weapons using the additional shared shot markers at ticks 17 and 22. A
single-shot PP7 or Moonraker therefore has the same overall commitment as an
automatic burst. Knife throwing has its separate action and release schedule.

| Weapon | Damage per projectile | Projectiles per use | Speed, units/tick |
| --- | ---: | ---: | ---: |
| RC-P90 | 3 | 3 | 200 |
| Klobb | 2 | 3 | 200 |
| PP7 | 2 | 1 | 200 |
| AR33 | 3 | 3 | 240 |
| KF7 | 2 | 3 | 210 |
| Sniper | 8 | 1 | 320 |
| Moonraker | 5 | 1 | 260 |
| Rocket | 12 | 1 | 70 |
| Golden Gun | 12 | 1 | 280 |
| Throwing Knife | 6 | 1 | 110 |

These are configured per-projectile values, not guaranteed burst totals. A
rocket's separate blast behavior is also relevant to actual damage.

Recommended next balance pass: give the PP7 a quick, low-damage commitment;
make Moonraker a responsive laser option; distinguish the automatics by burst
spacing and spread; preserve heavier commitment for sniper, rocket and Golden
Gun. This needs a weapon-owned cadence contract, animation/recoil alignment,
and corresponding ground/air/event-catch-up checks. It should be tuned after
the new low shot is tested, so reach and cadence feedback stay interpretable.

Most bullet weapons also reuse the same shot sound. Distinct GoldenEye shot
recordings would help communicate their roles before changing damage again.

## Audio and presentation assets needed

**Required for the reported announcer issue:** a clean recording of the
announcer saying **“Boris!”**. There is no name call installed. Boris's only
authored audio is `sounds/i_am_invincible.wav`; `config.yaml` has no
`announcer_fgm`, so the appender deliberately selects
`FGM.announcer.names.BONUS_CHARACTER`.

WAV is convenient; a clean original recording in another format can also be
converted with the existing tools. Provide an isolated voice without music,
clipping or baked-in reverb. The game adds announcer reverb itself. Keep the
original recording so trimming, levels and the encoded result can be reviewed.
The final native source will be mono PCM at the chosen supported sample rate,
encoded by the locked build tools.

Once supplied, register a fresh placeholder in `sounds`, set `announcer_fgm`
to that placeholder, and verify both character select and the single-player
name-call delay in the compiled ROM. Do not reuse the invincibility taunt as
the name call or invent a missing recording.

Optional next assets, in useful order:

1. Short damage grunts, normal KO and star-KO lines, to replace inherited
   Captain voice attributes.
2. A victory line/pose and selection pose. The selection plan already exists
   in `docs/boris-selection-plan.md`, but the current bindings do not install
   a dedicated menu Action.
3. A CSS portrait and nameplate, single-player/boss nameplates, and a victory
   theme if desired. The package currently has no corresponding image/music
   files. The appender retains default presentation assets, including its
   Mario portrait and single-player nameplate fallbacks.
4. Distinct weapon shot recordings, especially PP7, automatics, sniper and
   Moonraker.

## Verification and handoff

Local evidence, preserved input, candidate iterations, renders and logs are
under `artifacts/boris/polish-audit/`. The final source SHA256 is
`382B7322BFAE6C7C2E9FE254C7554740A0F189F2961A183897FF7BEC24DC7AFD`.

- Build: `artifacts/boris/builds/20261122-181240-258-Boris/Boris.z64`
- Matching symbols: the same directory's `symbols.log`
- ROM SHA256: `4303B1D7D8E3BA1CF8854E817355E22D94B9B477C1159793067B1CD2466B7143`
- Export manifest: `artifacts/boris/exports/20261122-181241-bprwvuwl/export.json`
- Final melee and pose checks: `melee-final.json`, `polish-final.json`
- Compiled check record: `runtime-checks.json`

Offline verification passed: **98 Python checks** (244 discovered, with the
146 compiled checks skipped by discovery and run explicitly), **146 matching-ROM
checks across 11 suites**, and **seven Blender suites** (model, textures,
weapons, Slapper, neutral B, melee and low-coverage polish). All 33 melee Actions
match their installed binaries, with no reported geometric intersections and
a maximum decoded hand-vertex error of 0.9311 native units. The native InputDelay
matches the canonical source. The model remains 255,560 bytes.

The older Blender model, texture, weapon, Slapper and neutral-B fixtures now
explicitly supply the existing keyboard prop registry, matching normal package
export. Compiled lifecycle/display checks now expect the existing owned Up-B
dispatch and keyboard presentation, including selection preservation and no
Falcon catch registration. The strict exporter still rejects missing/unregistered
resources. These fixture updates address pre-existing stale expectations, not
a change to Up-B gameplay in this pass.

Live review, performed by the user:

1. Against standing Jigglypuff, try the first jab at close and outer-hand
   spacing, then the full jab chain, held rapid slaps, and level/down-angled
   forward tilt. Repeat in both facings.
2. Test Moonraker and PP7 close, medium and far; then the automatic bursts and
   sniper. Judge barrel/bolt alignment, floor clearance, platform edges and
   the intended close-range limitations of a long barrel.
3. Walk into a shot, shoot repeatedly, leave a platform during firing, land
   during firing, and interrupt the move. Look for foot drift, pose pops and
   weapon restoration.
4. Judge the slimmer shirt and crouch at actual gameplay camera distance.
5. Preserve a short clip or precise spacing/action description for any miss.

No emulator was operated. Offline checks establish source, export and compiled
resource behavior; they do not establish gameplay acceptance.
