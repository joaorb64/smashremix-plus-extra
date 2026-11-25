# Boris standing firing restoration — 2026-11-22

The user rejected the crouched hip-fire approach because the gun read as being
held at the pelvis and the body motion looked like thrusting. This revision
restores the preserved standing, one-handed firing pose for every gun.

## Result

- All eighteen ground/air gun Actions use the original raised gun pose.
  The barrel sits near chest height and the free arm hangs at the side.
- Pelvis, spine, head, thighs, shins and feet stay at standing idle for the
  whole Action. Only the firing arm aims, recoils and returns. No crouch,
  pelvis shift or thrust remains in the firing bank.
- Weapon damage, shot ticks, recovery, speed and trajectories are unchanged
  from the gun balance pass. Klobb retains its deliberately inaccurate
  **−22°, +14°, −10°** scatter. Down-B selection behavior is unchanged.
- The slimmer body, low melee strikes, knife, taunt, locomotion and keyboard
  Up-B are preserved. Rig names, rest transforms, UVs, textures, meshes and
  hand-local muzzle coordinates are untouched.

This restores the higher, original firing pose. Short-target reach is a
separate future tuning topic; do not reintroduce hip-fire or hidden spawn
offsets to address it.

## Authored source and preservation

The source remains `extra_characters/Boris/boris.blend`. The one-time operation
is recorded in `scripts/boris/restore_upright_firing.py`. It appends only the
two original firing Actions from the preserved pre-crouch source:

- Reference: `artifacts/boris/polish-audit/before/boris.blend`
- Reference SHA256: `39FC2381D58414A09CA8946FE3F649E9E8FD93DB37B40C7738559C6DC15B67E4`

They are retained in the current source as
`BORIS_NSP_GROUND_UPRIGHT_REFERENCE` and `BORIS_NSP_AIR_UPRIGHT_REFERENCE`.
Their original startup, shot contacts, recoil and recovery are sampled onto
each gun's existing timing. All shot contacts match standing aim; both
endpoints still join idle, and ground/air resources remain phase-matched.

The rejected active Actions and old hip-fire cadence references are replaced.
The previous complete source is retained at
`artifacts/boris/upright-fire/before/boris.blend`, SHA256
`9FB222BE542AA161E0D0D8EBEA926ED27B2E3CF1AD58D6A2DF5CDC37AF2B38A4`.
Unrelated authored blocks are checked by fingerprint before the candidate is
saved. Builds read the saved scene and export model/animation resources
together; no binary is patched by hand.

## Offline review

`tests/blender_boris_firing.py` now rejects the old hip-fire style. It checks
all eighteen Actions, standing reference contacts, decoded muzzle fidelity,
hand height, exact standing-body stability at every frame, idle joins,
ground/air parity and installed animation bytes. `blender_boris_polish.py`
keeps the low melee checks and expects the restored standing muzzle height.

Candidate review passed for all eighteen Actions, with **zero pelvis/torso/leg
drift**. PP7 and RC-P90 previews show the upright stance from front/side views.
Evidence, previews, authoring report and final build/check records are under
`artifacts/boris/upright-fire/`.

- ROM: `artifacts/boris/builds/20261123-015822-163-Boris/Boris.z64`
- Matching symbols: the same build directory's `symbols.log`
- ROM SHA256: `131F305DCB94D3903576FEB612E397F862397DCDF54575DCDFA985CC3EA480C6`
- Source SHA256: `04E275E0FCEFFC1242A8BCF0FF83551EB3AE887174B54F022118259B4D2A3512`
- Export manifest: `artifacts/boris/exports/20261123-015825-fw4mti2k/export.json`

Offline verification passed: **15 targeted Python checks**, **four Blender
suites** (all firing variants, polish, melee and model), and **150 compiled-ROM
checks across twelve suites**, using this ROM and matching symbols. All 87
outputs were exported together. Exactly the eighteen firing animation binaries
differ from the previous balance build; every other exported asset is identical.
The native InputDelay and all package/build hashes were checked together.

Heavy work is coordinated with the Gengar, Blitz and Skellington chats using
the shared exclusive `C:/Users/jack/.codex/resource-locks/smashremix-heavy.lock`.
Boris jobs use below-normal priority, two logical CPUs, Blender thread limit 2,
BLAS thread limits 2, and one heavy process at a time. The lease is released
between source review and build, and between individual verification suites so
short jobs from the other tasks can interleave. No other task's process is
stopped or altered.

The user runs the emulator manually. No emulator is operated during this work;
offline verification does not establish live gameplay acceptance.
