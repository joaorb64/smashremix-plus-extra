# Gengar audit and repair sequence

Audited November 22, 2026 in `smashremix-plus-extra`, branch
`codex/gengar-model-abi-v1`, commit `39ab3b4` plus the existing uncommitted
special-animation repairs. This audit changes documentation only.

Gengar is recoverable without rebuilding his rig. The useful foundation is the
generated model, its explicit 32-joint contract, and the repaired special-move
animation directory. The major defects lie at the boundaries between that model,
the animation bank, and inherited Mewtwo behavior. Those boundaries need a common
action contract before further animation polish.

## Findings

### 1. The legacy retargeter confuses animation slots with model joints

**Priority: repair the animation pipeline before installing more animations.**

[`create_gengar_gameplay_animations.py`](../../scripts/create_gengar_gameplay_animations.py)
always edits directory slot 1 as the body and slot 2 as the chest spacer. Its
translation and limb-rotation edits similarly use descriptor indices as animation
directory indices. The engine's directory follows the live part tree, which
changes with each action's flags.

Using the existing independent readers in
[`ssb64_model/figatree.py`](../../scripts/ssb64_model/figatree.py) and
[`shieldpose.py`](../../scripts/ssb64_model/shieldpose.py), the current package
produces these orders:

| Action flags | Live directory | Body slot | Chest spacer slot |
|---|---|---:|---:|
| `0` | 32 model parts | 1 | 2 |
| `0x40000000` | TransN, then 32 model parts | 2 | 3 |
| `0x80000000` | XRotN, then 32 model parts | 2 | 3 |
| `0xA0000000` | XRotN, 32 model parts, YRotN | 2 | 3 |
| `0x10000001` | 32 model parts, then the auxiliary part | 1 | 2 |

Both aerial jumps use `0x40000000`. Consequently, the retargeter's chest reset
lands on the visible body. Independent decoding confirms that installed
`JUMP_AERIAL_F.bin` slot 2 has zero translation and rotation in its initial
samples, while the retargeter treats slot 1, actually the structural root, as the
body. Run-turn has the same mismatch. **48 of 212 explicit gameplay action
bindings have an ordering different from the retargeter's fixed assumption.**
This counts exposed bindings, not 48 separately reproduced visual failures.
None of those 212 bindings has a truncated directory in this audit.

All four installed jumps, run, fall and aerial fall reproduce byte-for-byte from
the legacy donor retargeter. The separately authored `GENGAR_JUMP`,
`GENGAR_DOUBLE_JUMP` and `GENGAR_RUN` clips are not their installed sources.

The newer special serializer correctly reserves 33 slots for the model plus the
projectile part. That repair is valuable, but 33 slots do not define a universal
joint mapping: an inserted root and an appended attachment need different
orders. Exporting a new double jump with that serializer and leaving the old
action flags would require an explicit mapping decision first.

### 2. Tongue cleanup is disconnected

**Priority: repair visibility and interruption handling alongside neutral B.**

In [`main.asm`](main.asm), `forward_air_main_` calls `show_tongue_`. The local
`gfx_routine_end_` would hide it on action changes, but the character's
`gfx_routine_end` table points directly at `Mewtwo.charge_gfx_routine_`, bypassing
that wrapper. There is no connected caller of `hide_tongue_` in the package.

This provides a concrete route from forward-air to a tongue remaining visible
during neutral B, landing, damage, or another action. Tongue joint 15 also
inherits donor tail motion in parts of the animation bank, making an exposed
tongue behind the body plausible. This audit establishes the missing cleanup;
it does not establish that every reported neutral-B contortion has that cause.

Neutral B is currently Shadow Ball; the tongue is explicitly exposed by the
forward-air wrapper. Repair the cross-action leak before treating its presence
on neutral B as an intended animation feature.

The existing `test_specials_do_not_use_stale_hidden_part_contracts` asserts the
direct Mewtwo callback, so it currently protects the bypass. Replace that
expectation with checks for correct cleanup and preserved charge behavior. Any
replacement must respect the engine callback's register/stack convention.

### 3. Down B explicitly selects an untouched Mewtwo head

**Priority: repair model variants, not just the down-B pose.**

Both down-B actions run `Mewtwo.DSP`. Its binary script contains
`A0600001` at byte offset `0x08`, after the frame-11 event, and restores
`A0600000` at `0x8C`. The repository's model-part event encoder identifies this
as variant 1 of descriptor joint 8, engine joint 12, the donor head.

The package still contains that alternate head. Its high-detail display begins
at `character.bin:0xB9A8`; its low-detail display begins at `0xC808`. The first
128 bytes of each match the original Mewtwo resource exactly and start with
live drawing commands. The default head display at `0x2EC0` is terminated.
This directly explains how the normal Gengar appearance can coexist with a
Mewtwo head during the move.

The model generator blanks normal donor displays by walking the two common
skeleton descriptors. It does not sanitize every display reachable through
`main.bin`'s alternate model-part tables. Active donor variants also survive at
descriptor joints 3 and 14. Mewtwo's entry script uses the same head-swap event,
so entry belongs in the regression checks for this repair.

Handle all alternate displays and their reset/default entries explicitly in the
generator. Preserve the compatible table structure and required gameplay parts;
do not remove hidden-part metadata indiscriminately or hand-patch only the
generated canonical binary.

### 4. Shadow Ball attachment is preserved as donor motion

**Priority: verify and repair the charge and release origin with neutral B.**

The shared `MewtwoNSP.ball_position_fix_` routes Gengar to the same attachment
lookup as Mewtwo: the part at player-struct offset `0x0978`. The special exporter
preserves that extra part's native animation stream separately from the 32
authored model joints. Current tests enforce exact preservation of those donor
bytes. That establishes format and provenance, not alignment with Gengar's body.

The preserved September `final-neutral-charge.png` visibly places the charge
ball behind a right-facing Gengar. The pre-audit root ROM has the same SHA-256
recorded for that later repair build. This is matching historical evidence,
not a fresh gameplay observation.

Give the attachment a Gengar-specific trajectory or origin while retaining its
required runtime part and release semantics. Check the charge ball and fired
projectile separately, in both directions, on ground and in air, including
charge cancel, ground/air transitions and interruptions. Exact donor-byte
identity must cease to be the acceptance criterion for an intentionally changed
attachment.

### 5. Floating requires coordinated visuals and movement

**Priority: after the slot mapping and special-move defects.**

`main.bin` is byte-for-byte identical to native Mewtwo resource `0xB7B`.
`config.yaml` provides no movement-attribute overrides. For example, its gravity
is approximately `2.4`, maximum fall speed is `42`, and jump count is `2`.
These are inherited values, not a tuned Gengar movement profile.

The installed locomotion bank is donor-derived. In addition, the special
adaptation deliberately held grounded body/legs fixed and reused several of
those poses in air. It therefore cannot establish the continuous hover identity
the character needs. Fixing the double-jump slot error is necessary before
judging how much physics tuning is needed.

Treat the visual hover and fighter trajectory as separate layers. Author a
consistent hovering idle/run, readable takeoff, first jump, second jump, fall
and landing. Keep visual body bob separate from actual fighter/root movement;
check attack and hurtbox alignment when the body moves. Then measure and tune
gravity, fall speed and air control as needed. This proposal assumes hovering
presentation and floaty jumps; it does not introduce a new held-button flight
ability.

### 6. Release polish and remaining donor behavior

| Area | Current evidence | Later work |
|---|---|---|
| CSS name | `nameplate.png` is a readable 72x16 image. The processor imports it as IA8. Source inspection does not establish the reported in-game corruption. | Inspect the exact built panel, font, dimensions and packed texture. Existing PNGs take precedence over nameplate generation. |
| Entrance | Base entry uses custom idle, while the additional appearance states still run Mewtwo's entry script and animations. | Give entry a coherent Gengar sequence; consider the preserved `GENGAR_SHADOW_EMERGE` after assigning it deliberately. |
| Taunt | Still uses `ARTICULATION_TEST`. | Replace the diagnostic with the authored laugh or another finished taunt. |
| Costumes | Eight selections are configured, but `apply_costume_` immediately returns. Legacy recolor offsets describe an older rigid model. | Rebuild recolors for the articulated display layout; check two different costumes simultaneously. |
| Combat | Most hitbox scripts, effects, shield pose, AI and move behavior remain donor-derived. | Check their alignment with the visible Gengar model and revise only the mismatches. A renamed animation file alone does not establish this. |
| Status documents | `SPECIAL_ANIMATIONS.md` describes an older offline checkpoint. `RECOVERY_PLAN.md` acknowledges later repairs. | Tie accepted results to exact assets and builds; do not treat an offline integration label as gameplay approval. |

## Architecture to retain and change

Retain the fixed model hierarchy, the shared geometry/bind manifest, reproducible
model generation, the 33-part special crash repair, and useful Mewtwo state
machines. `base_character: YOSHI` is intentional: Remix Mewtwo itself is an
override layer on Yoshi. Changing that identifier alone is not a repair.

Expand the contract around **actions**. Each installed action needs a recorded
source/derivative, flags, resulting runtime traversal, model-joint-to-directory
mapping, root-motion policy, required auxiliary tracks, visible model variants,
attachment placement, tongue state, moveset timing and exit behavior. Keep this
manifest outside the flat `animations/` binary import bank.

Reuse the existing flag-aware `ssb64_model` readers to derive or independently
check those mappings. Do not create another fixed-index retargeter or another
rig to compensate. Keep visual and move-specific fixes in Gengar's package or
its generator where possible; retain shared support only for behavior that
actually requires an engine hook.

## Repair sequence and acceptance

1. **Preserve the current candidate.** Keep the existing uncommitted source
   blend, exporter, twelve special binaries, auxiliary assets and tests together.
   Record the source state and ROM hash for every trial. This audit saved the
   pre-build ROM and package hashes under ignored artifacts.
2. **Make animation mapping flag-aware.** Cover an ordinary action, TransN
   insertion, XRotN insertion, shield roots and the auxiliary projectile part.
   Verify the intended body/limb tracks reach those joints, not just that the
   pointer directory is long enough. Repair affected files selectively; the
   legacy whole-bank generator would overwrite the accepted special exports.
3. **Repair neutral B and down B together as a bounded gameplay milestone.**
   Reconnect verified tongue cleanup, sanitize reachable donor model variants,
   and align the Shadow Ball attachment. Exercise forward-air into neutral B,
   down B and idle, including landing, damage and respawn. Verify both facing
   directions and all ground/air special phases. Exit with no leaked tongue,
   donor head, detached principal effect, persistent distortion or crash.
4. **Install the hover and jump family.** Use the supplied animation blend,
   adapting named derivatives rather than replacing originals. Verify movement
   sequences in motion, including second-jump root motion and landing. Tune
   physics after the visual mapping is trustworthy. This takes priority over
   the laugh-first trial order in the older recovery plan.
5. **Qualify ordinary play.** Check normals/aerials, grabs/throws, shield, ledges,
   items, taking damage, death/respawn, results, mirror matches and rematches.
   Check both Gengar alone and the combined roster, since attachment preloads,
   IDs and shared support can differ. Follow the existing recovery plan's
   repeated-special and complete-match checks before calling it release-ready.
6. **Polish and audio.** Finish CSS presentation, entry, taunt, recolors,
   announcer and voice identity. Publish no release claim until the exact final
   ROM passes the corresponding checks.

## Audio assets to supply later

The game says **"bonus character"** because the character processor explicitly
uses that announcer fallback when `announcer_fgm` is absent. Gengar has no
`sounds/` bank or `sounds`/`announcer_fgm` config. This is an unconfigured asset,
not evidence of a broken audio encoder.

The first useful asset is a clean announcer clip saying **"Gengar"**. Optional
identity clips are a Gengar cry, laugh/taunt, attack exertion, damage and KO;
entry/victory clips can follow. Existing move effects can remain while these
are collected. None of these recordings blocks the gameplay repairs above.

Supply 16-bit PCM WAV files, preferably mono, with separate clips and little
leading silence. The current pipeline accepts mono/stereo, downmixes stereo,
resamples to the configured rate (16 kHz by default), and converts WAV to the
game's VADPCM AIFC format. It is not necessary to prepare N64 audio files.
Integration uses `sounds/<name>.wav`, `sounds`, `sounds_special`,
`announcer_fgm`, and the relevant attribute/moveset sound mappings. The current
Mewtwo crowd chant is another optional identity replacement.

## Verification and evidence boundary

- Fresh Gengar unit suite: **77 passed**.
- Fresh model audit: **19 passed, 7 pending, 0 failed**; candidate remains
  unfrozen. The model contains 1,424 triangles and no degenerate packed
  triangles. This does not qualify alternate-part behavior or live transitions.
- Independent action-order inspection: **212 bindings**, **48 fixed-index
  assumption mismatches**, **0 truncated directories**.
- Current model SHA-256:
  `c8eab35271e9f5e697a8609209261044a2f48df48bba5a223075c2b7196bc5e7`.
- Pre-audit ROM SHA-256:
  `eab94bb839692904521af05b571a1d6cf6a9d20c30bb32665b8b8b175b61983c`.
- Fresh scoped Gengar build: **passed**, fighter ID **`0x4D`**, ROM SHA-256
  `1bf94ccd78a4e0b5ced4d46ad3722665c558b10763a7cd499bf47cc535346aab`.
  This differs from the preserved historical ROM and carries no new gameplay
  qualification. The build log also reports an ignored edit of shared action
  `0xD2`; build success should not be read as proof that every requested action
  edit was applied.
- `src/InputDelay.asm` matches its canonical project copy. No test harness was
  installed for this audit.
- Read-only comparison found the combined checkout's Gengar `main.asm` and
  `character.bin` identical to this package. That does not establish whole-ROM
  or shared-engine equivalence.

Local inspection scripts, the full action-order inventory, decoded samples,
model-audit JSON and the preserved ROM are under
`artifacts/gengar-audit-20261122/`. Build output is under
`artifacts/agent-workflow/`, with a copy in the audit artifacts. No new emulator
gameplay result is claimed: the active emulator was
running the combined roster from a different checkout. The gameplay defects
remain open until repaired and verified in the exact candidate ROM.
