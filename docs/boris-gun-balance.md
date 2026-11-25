# Boris gun differentiation — 2026-11-22

Each gun now has separate startup, burst spacing and recovery. This replaces
the shared 42-tick neutral-B commitment. Weapon order, Down-B switching,
hand-local muzzle positions, hitbox sizes, projectile trajectories,
knockback tuning, knife throwing and keyboard Up-B retain their prior behavior.
**This is an offline-verified first balance pass; live acceptance is pending.**

The crouched hip-fire pose was subsequently rejected. All gun variants now use
the original standing, one-handed aim; see [boris-upright-firing.md](boris-upright-firing.md)
for the current source/build and verification. The tuning table below is retained.

## Tuning and roles

All times are 60 Hz animation ticks measured from entry at frame 0. Recovery
is the time from the last shot to the normal return to idle/fall. Total is the
complete commitment, including startup and all shots. Damage is per projectile;
burst totals depend on spacing, spread and whether each round connects.

| Gun | Damage / round | Shot ticks | Recovery | Total |
| --- | ---: | --- | ---: | ---: |
| RC-P90 | 2% | 6, 8, 10 | 16 | 26 |
| Klobb | 1% | 4, 8, 12 | 10 | 22 |
| PP7 | 3% | 6 | 12 | 18 |
| AR33 | 4% | 11, 18, 25 | 23 | 48 |
| KF7 | 3% | 8, 13, 18 | 18 | 36 |
| Sniper | 10% | 18 | 38 | 56 |
| Moonraker | 4% | 5 | 15 | 20 |
| Rocket Launcher | 14% | 22 | 46 | 68 |
| Golden Gun | 18% | 26 | 54 | 80 |

- **PP7:** the shortest commitment; a quick poke with modest damage.
- **Moonraker:** a responsive, fast laser with slightly more commitment than
  PP7. Its native absorbability remains a distinct counterplay option.
- **Klobb:** the fastest startup, low damage, wide spread and repeated pressure.
  Its three shots deliberately scatter at **−22°, +14°, −10°**, preserving the
  GoldenEye Klobb accuracy joke. Keep this inaccurate pattern when retuning
  cadence or damage; facing reverses horizontal travel while the up/down
  spread stays intact.
- **RC-P90:** tight, rapid bursts for close/mid-range pressure.
- **KF7:** stronger medium-speed bursts, with its broader vertical pattern.
- **AR33:** accurate, higher-damage bursts, with slower startup and recovery.
- **Sniper:** a fast-moving, narrow single shot with substantial commitment.
- **Rocket:** slow projectile, area denial and explosive punishment, with
  a long recovery. Existing blast/direct-hit de-duplication remains intact.
- **Golden Gun:** an 18% single hit with the longest windup and recovery;
  a deliberate punish, not an instant KO.

Projectile speeds also differ: RC-P90 240, Klobb 175, PP7 220, AR33 280, KF7
220, sniper 360, Moonraker 300, rocket 70 and Golden Gun 320 native units/tick.
Lifetimes are unchanged. The knife remains 6%, speed 110, and retains its own
release/rearm timeline and 34-tick action. No new audio assets are included.

## Authoring and runtime contract

`weapons.json` declares `firing.shots` and `firing.recovery`. Every saved gun
Action must have the corresponding duration and Action pose markers. Export
rejects mismatched schedules, missing ground/air pairs, malformed timings,
insufficient recovery for the final flash, cropped/retimed event bindings,
and existing rig/resource violations. Routine builds do not author animation.

RC-P90 retains the `NSP_GROUND/AIR` slots and native E4/E5 statuses. The other
eight guns use `NSP_<WEAPON>_GROUND/AIR` slots and sixteen native statuses
EF–FE. Explicit package-local action declarations reserve those slots through
the existing appender. Assembly asserts the actual IDs against the generated
contract. Native Captain dispatch and actions remain unchanged.

The immutable 0x50-byte weapon record retains its old projectile/display ABI.
Its former reserved words now hold two action-ID halfwords at 0x48 and a firing
table pointer at 0x4C. Each firing table contains duration, event count, and
show/actual-shot/hide events. Single-shot guns have no dummy later shots.
Knife uses E8/E9 and a zero firing-table pointer; its dedicated callbacks never
read a gun schedule. No shared missing-resource guard or InputDelay edit was
introduced.

The common dispatcher catches up crossed events and consumes them before
dispatch. Repeated animation frames/hitlag cannot replay shots. Native action
changes cancel remaining shots and clean up hand/flash state. Ground/air
transitions choose the selected gun's paired status and preserve elapsed
frame, event cursor and original flash expiry. Rendering recognizes every
gun status, presents its flash only within the active shot window, and restores
native display pointers after each draw. Fired rounds retain their own data
when a later weapon switch commits.

`scripts/boris/author_gun_cadence.py` records the original timing pass.
`scripts/boris/restore_upright_firing.py` records its subsequent pose correction.
The standing references are `BORIS_NSP_GROUND_UPRIGHT_REFERENCE` and
`BORIS_NSP_AIR_UPRIGHT_REFERENCE`; rejected hip-fire references remain only in
local evidence. Startup and recoil now come from the standing motions. Single
shots enter final recoil/recovery directly, all pairs join idle exactly, and
the pelvis, torso and legs remain still throughout firing. All unrelated source
blocks fingerprint-match the pre-correction scene.

## Verification and manual handoff

Build with `scripts/build-boris.ps1`; it exports model, all animations,
projectile attributes and timing tables together. `scripts/boris/firing.py`
is included in export source hashes. No packages were installed or upgraded.
Local evidence, preserved input, source reports and logs are under
`artifacts/boris/gun-balance/`.

- Original balance ROM (superseded shooting pose): `artifacts/boris/builds/20261123-010946-679-Boris/Boris.z64`
- Matching symbols: the same build directory's `symbols.log`
- ROM SHA256: `F66FFD9C13E7EF37ECE095202CDCDD4C9D58EF5D5F395813A8DD8ED387D94CAD`
- Symbols SHA256: `3601658D34E071D85AEB56FCD7F2747E5251FCE61ADD4BDBDEAA80D00E977172`
- Source SHA256: `9FB222BE542AA161E0D0D8EBEA926ED27B2E3CF1AD58D6A2DF5CDC37AF2B38A4`
- Export manifest: `artifacts/boris/exports/20261123-010948-jyajdhy7/export.json`

Offline checks passed: **101 Python checks** (251 discovered, with the 150
compiled checks skipped by discovery and run explicitly), **150 compiled-ROM
checks across 12 suites**, and **eight Blender suites** (model, textures,
weapons, Slapper, neutral B, melee, low-pose polish and firing variants).
The final ROM/symbols reproduce the first verified build byte-for-byte.
Both fresh exports reproduce all 87 assets. Compared with the pre-balance
export, only the two RC-P90 firing binaries, `nsp_data.asm`, `weapons_data.asm`
and `bullet.bin` changed; sixteen gun-animation binaries were added. All other
exported assets, including model, melee, knife, taunt and keyboard, are identical.
The final package hashes match the build, and native InputDelay is canonical.

The source suite `blender_boris_firing.py` checks all 18 saved Actions against
the configured schedule, installed binaries, original muzzle contact poses,
decoded native tracks, ground/air phase parity and idle joins. The compiled
suite `test_boris_firing_runtime.py` checks native action/resource routing,
all-gun phase preservation and recovery completion. Existing neutral-B checks
execute the real projectile constructor and test repeats, skipped frames,
interruption, pool exhaustion, damage/speed, reflector behavior and PP7's
single shot. Display checks cover all gun statuses and restoration on exit.

Live review, performed by the user:

1. Compare PP7/Moonraker repeat shots, Klobb startup/spread, RC-P90 burst speed,
   KF7 mid-range pressure and AR33's stronger commitment.
   Klobb should visibly scatter downward, upward, then downward in both facings.
2. Confirm sniper, rocket and Golden Gun reward a clear opening and remain
   punishable when missed. Check shield pressure as well as damage.
3. Recheck standing Jigglypuff at close and medium spacing with PP7/Moonraker,
   then the rifles. Check spacing and floor/platform clearance at the restored
   standing height. Short-target reach is a separate tuning topic; retain
   upright aim rather than reintroducing hip-fire.
4. Shoot off a platform and land during startup, firing and recovery with
   several weapons. No second shot or recovery reset should occur.
5. Interrupt startup/bursts, switch immediately after recovery, and verify
   that old rounds keep their original damage/velocity and the selected weapon
   returns correctly. Test both facings and two Boris fighters.
6. Check the knife, taunt and keyboard Up-B after switching to a heavy gun.

No emulator was operated. These checks establish source and compiled resource
behavior, not match balance or live gameplay acceptance.
