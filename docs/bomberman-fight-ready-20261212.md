# Bomberman fight-ready finishing pass — December 12, 2026

## Player-visible changes

- The live bomb mesh doubles from radius30 to radius60. At the same camera and
  fuse scale its visible diameter is twice R6's. The explosion mesh is unchanged.
- Thrown and kicked bombs use the native fighter/shield contact callback to enter
  the existing 12-damage explosion. A stationary Down B bomb remains timed.
  Kicked bombs retain their fuse and timed terrain behavior.
- The larger bomb has matching map bounds `[210,-106,-106,106]`, contact radius96,
  140-unit placement clearance and 130-unit vertical kick acquisition. The last
  correction came from a genuine native test: the old65-unit kick scan accepted
  the small bomb but refused the enlarged grounded bomb.
- Eleven movement clips are refined: Idle, Dash, Run, Brake, Turn, RunTurn,
  JumpSquat, Jump, AerialJump, Fall and Land. They add a ready idle, visible
  upper-body run drive, clearer braking/turning and continuous takeoff/landing.
- Dash speed changes54→50 and run speed44→40. Jump height and attack timing are
  unchanged.

## Matched source and export

The active source is `extra_characters/Bomberman/finishing_source/bomberman-finishing80.blend`,
SHA256 `ac1d5c5ebab2821061d7b80bfbab2cb1212602ba2af7f4d04ee9080a5abdb4ef`.
It has80 saved Actions. All69 prior Actions, the25-descriptor rig, original Hero
mesh/textures and costumes are preserved by exact source records. There are199
physical motion packets;193 unique resources are bound by reachable Main actions.

Fresh and independent repeat exports each reproduce all288 physical source files,
including the optional backup. Eighteen owned packets replay from the saved scene;
the other181 packets are preserved. The doubled-bomb resource is independently
regenerated and matches SHA256
`1437b8a149460d208335515e09e53315cacfa0fb0abd28cd22a70813e4d4c61c`.

## Motion audit

| Coverage | Evidence | Offline verdict |
| --- | --- | --- |
| All193 bound resources, plus six unbound reference clips | Complete packed front/side render:198 clips,7,248 poses,14,496 view frames;60Hz GIF timing | Acceptable offline within CPU-preview scope |
| Changed11 movement clips | Separate240-pixel front/side all-frame boards and60Hz GIFs | Ready stance and body participation improved; no missing geometry or new visible pop |
| Idle/Run/Fall loops | Decoded endpoint comparison | Exact loop closure |
| Brake/Turn to Idle | Decoded endpoint comparison | Within0.05 world units |
| JumpSquat to Jump | Decoded endpoint comparison | Exact; removes the earlier50.83-unit join |
| Jump/AerialJump to Fall; Fall-start to Land | Decoded endpoint comparison | No more than0.05 world units |
| Combat, grabs/throws, Jet, reactions, ledge/KO/rebirth and presentation | Complete render and11 family overview boards; unchanged paired/native evidence remains applicable | No new material defect found |

Evidence is under `artifacts/bomberman/finishing-20261212/`:
`packed80-complete198-v6`, `packed80-changed-final`, `motion-overview-v1` and
`join-metrics-v2.json`. CPU previews do not establish native transition blending,
opponent contact, controller feel or GPU appearance.

## Bomb and native validation

-22 compiled callback checks pass on the final scoped ROM. They cover both
  facings, kick eligibility, one release, contact detonation, timed floor landing,
  fuse preservation, blast lifetime and stale/foreign callback rejection.
- Genuine native source-event kick passes: actual placement, grounding, read-only
  DownB kick selection, one mode3 kick, preserved fuse, fighter-only contact
  arming and continued movement. Evidence: `native-source-kick-v2`.
- Genuine native Hyrule Castle impact passes: real fighter hurt geometry and
  hit-log, one applied12-percent blast commit, six visual phases, three damaging
  updates, natural retirement and a clean suffix. The preliminary one-damage
  contact candidate is discarded and produces no positive damage commit.
  Evidence: `final-native-impact`.
- Genuine native timed placement/self-hit passes: no damage through the180-update
  fuse,12-percent explosion damage, owner clearing, sound call and natural
  retirement. Evidence: `final-native-ground-selfhit-v3`.
- Native heap and owned dependency-graph checks pass on the same ROM.

These tests found no item/stage lifecycle memory fault on Hyrule Castle. They do
not render the stage on the N64 GPU, so Jack's reported Castle visual corruption
remains a named-build hardware check rather than a claimed closed visual bug.

## Candidate and remaining acceptance

Final scoped ROM:
`artifacts/bomberman/builds/20261212-162424-233544/ssb64asm_extra.z64`.
SHA256 `d8f1cbdd54205cb84dbf35bbdbfa7cf848e26740a6447fe4593ad3f7f5372b73`;
fighter ID0x4D. Canonical `src/InputDelay.asm` is preserved.

The delivered full29 R7 ROM is
`Playtest/EXTRA29-20261212R7-BOMBERMAN-SRAM96.z64`.
SHA256 `c87c7e0ae377fd1ca981191d804c15a96a2beaa711544cbfd09f4d9b9cdedba1`;
84,088,876 bytes; Bomberman fighter ID0x4F. Qualification SHA256:
`ba2948592e0314bf40b55d81f496bc27f68a0432f7714066144255207b89f9d2`.
It passes79 full-roster regressions,126-fighter sizing,22 full-ROM callback
checks and native impact/source-kick on the full29 ROM. Exactly13 native Files
change from R6 (Main,bomb and11 motions); the other8,338 are byte-identical.

For manual acceptance, use SRAM96 and Start Game / STD. Throw and kick bombs into
a second fighter from both sides, then repeat an explosion on Hyrule Castle.
Try idle→dash/run→brake/turn→jump→land. Two-controller play, live movement feel
and Castle GPU appearance remain manual acceptance gates.
