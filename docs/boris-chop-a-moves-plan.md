# Boris downward-chop A-move plan

Prepared 2026-09-22 from live gameplay feedback: Boris is too tall, and his A
moves whiff against short characters. Only down tilt and down smash connect
reliably; neutral A (jab), forward smash, dash attack, forward air and neutral
air all pass over shorter fighters' heads. This plan re-choreographs those
moves as downward karate-chop motions and reworks neutral air into a lingering
sex-kick-style attack that keeps its hitbox out while Boris falls. To be
implemented on `codex/boris-foundation`. See the Slapper A-move work in
[boris-slapper-a-moves-plan.md](boris-slapper-a-moves-plan.md) and the build
record in [boris-validation.md](boris-validation.md).

## Why the moves whiff

Every Boris hitbox is attached to the striking hand bone (right hand engine ID
16, left hand engine ID 10) with a bone-local offset of `[41,0,0]` (normal) or
`[65,0,0]` (smash) — see `extra_characters/Boris/melee.json` and the generated
`extra_characters/Boris/melee_data.asm`. Vertical hitbox placement is therefore
entirely determined by where the animation puts the hand; there is no separate
height value to tune.

The authored contact heights in `scripts/boris/create_melee_actions.py` explain
the whiffing exactly:

- Most strikes (jabs, tilts, mid forward smash) contact at Blender height
  **1.48** (~493 native units) — chest height on a tall fighter, over the head
  of a short one.
- Dash attack contacts at 1.36; forward air at 1.35 with a downward finger
  direction `(0,-.75,-.35)` — already the most chop-like move.
- Down tilt and down smash contact at **0.72–0.79** — precisely the two moves
  the user reports as working.

Because hitboxes ride the hand joint, **lowering the hand pose at the hit
frames lowers the hitbox automatically**. If marker timings stay put, no
`melee.json`, asm or hitbox-data change is required for the choreography pass.

## Move direction

Keep every move's current duration, hit-frame markers, damage, angle and
knockback for the first pass. A downward animation does not automatically imply
a spike; launch behavior remains an explicit tuning decision after live review.

| Move | Slot(s) | Hit window (ticks) | Proposed motion | Contact target |
| --- | --- | --- | --- | --- |
| Jab 1 / 2 / 3 | `JAB1`, `JAB2`, `JAB3` | 5–9 / 4–8 / 5–10 | Downward diagonal palm chops (right, left, stronger right), striking down onto short opponents | 1.48 → ~0.95 |
| Dash A | `DASH_ATTACK` | 6–14 | Running lunge into a downward chop instead of a level chest-high thrust | 1.36 → ~0.90 |
| Forward smash (mid) | `FSMASH` | 16–24 | Big windup into a heavy overhead-to-down karate chop | 1.48 → ~1.00 |
| Forward smash (low) | `FSMASH_LOW` | 16–24 | Steeper version of the same chop | 1.13 → ~0.85 |
| Forward smash (high) | `FSMASH_HIGH` | 16–24 | Keep as the deliberate upward-angled anti-air variant | unchanged |
| Forward air | `FAIR` | 7–15 | Deepen the existing downward chop: lower contact, steeper finger direction | 1.35 → ~1.00 |
| Neutral air | `NAIR` | see below | Rework: extend the arm into a held outward chop pose and keep it out while falling — see "Neutral air rework" | ~1.10 held |

Targets are Blender units; the 0.72–0.79 down-move band is the proven "hits
short characters" reference, and the chop targets sit just above it so the
moves still read as standing strikes rather than ground sweeps. Do not go below
the down-tilt band on standing moves, or the choreography collides with
DTILT's role.

Out of scope for this pass: forward tilt (already has five authored angles
including FTILT_LOW at 1.13 and FTILT_MIDLOW at 1.30 — review after live
testing whether the mid angles also need lowering), rapid jab, up/down tilt,
up/down smash, back/up/down air, get-up and ledge attacks.

## Neutral air rework (lingering hitbox)

Current `NAIR` is two discrete 4-tick hits (right hand ticks 5–9 at 7%, left
hand ticks 14–18 at 8%) followed by dead air until `LANDING_OFF` at tick 28
(`melee_data.asm:286-310`). The requested behavior is the classic sex kick, as
used by Wolf's and Dr. Mario's nairs in the base roster: a strong early
hitbox, then a weaker hitbox re-issued on the same bone that simply stays out
until just before landing.

Concretely, within the existing generator contract (up to four ordered,
non-overlapping `HIT_n` windows, `scripts/boris/melee.py`):

- **Hit 1**: right hand, ticks 5–9, 7% (unchanged strong hit).
- **Hit 2**: re-issue on the **same right hand**, ticks 9–34, reduced damage
  (~5%) — the held late hit that connects while Boris falls.
- **Animation**: `BORIS_NAIR` extends the right arm into the chop pose by tick
  5, **holds that extension through tick ~34**, then retracts into recovery by
  ~tick 40. No more two-slap alternation; the visual is one long held strike.
- **Markers**: in the `BORIS_NAIR` Action, move `HIT_2_ON` to 9, `HIT_2_OFF` to
  34, and `LANDING_OFF` from 28 to ~36. The generator requires the landing
  window to cover every aerial hit's off-tick, so `LANDING_OFF` must be ≥ 34.
  Duration stays 50 ticks.
- **melee.json**: update the NAIR entry's marker hints and hit-2 damage/hand to
  match. Timing itself is owned by the Action pose markers; the JSON fields are
  authoring hints and the export reads the saved markers.

Re-issuing `HITBOX` on the same bone replaces that bone's hitbox (this is how
the early→late damage drop works natively), and the hitbox persists until
`END_HITBOXES` — so the generated script naturally produces the linger once the
markers move.

## Implementation approach

1. **Snapshot first.** Fingerprint the current authored source with
   `scripts/boris/source_snapshot.py` so the revision proves every untouched
   Action, mesh and rig block is intact, as `revise_slapper.py` and
   `revise_taunt.py` did.

2. **Re-pose the batch in `extra_characters/Boris/boris.blend`.** Either edit
   the `BORIS_JAB1/2/3`, `BORIS_DASH_ATTACK`, `BORIS_FSMASH`,
   `BORIS_FSMASH_LOW` and `BORIS_FAIR` Actions directly in Pose Mode on
   `HumanoidRig` and save, or write a one-time
   `scripts/boris/revise_melee_chop.py` in the `create_melee_actions.py` style
   (analytic two-link arm IK, `strike_pose` phases, LINEAR baked keys) that
   lowers only the `contact`/`follow` targets and points the fingers downward.
   A script is preferred for reproducibility and for keeping the windup/guard
   phases byte-identical. Rig contract is unchanged: rotation keys only except
   the pelvis, no bone scale, no marker renames. Keep the existing hit-frame
   markers where they are on these moves so no data change is needed.

3. **Rework neutral air** as specified above: re-pose `BORIS_NAIR` to hold the
   extended chop, move its `HIT_2`/`LANDING_OFF` markers, and update the NAIR
   entry in `melee.json` (hit 2 → right hand, ticks 9–34, ~5%).

4. **Do not hand-edit generated files.** `melee_data.asm` and the animation
   binaries regenerate together from the saved `.blend` via
   `scripts/build-boris.ps1`. Keep hitbox offsets, radii, damage angles and
   knockback untouched in this pass; reserve `melee.json` knobs (radius
   49 → larger, reach `x`, or a bone-local negative `y` offset) as explicit
   follow-up tuning if live review still shows whiffs after the choreography
   lands.

5. **Batch for review.** (a) Jab 1 + mid forward smash as the vertical slice,
   rendered at windup/contact/follow from both facings; (b) jab 2/3 and dash
   attack; (c) forward air; (d) neutral air rework with its marker moves. Check
   the lowered hands for body and floor clipping at contact in each batch, and
   confirm the chop reads as a chop at normal camera distance rather than the
   arm passing through the torso.

## Verification and completion

Render previews of the revised set without saving the source:

```powershell
& $manifest.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python scripts/boris/render_preview.py -- --melee --melee-slots JAB1,JAB2,JAB3,DASH_ATTACK,FSMASH,FSMASH_LOW,NAIR,FAIR --motion-sequence --output-dir artifacts/boris/chop/previews
```

Build and run the offline checks:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build-boris.ps1
.venv/Scripts/python.exe -m unittest discover -s tests -p 'test_*.py' -v
& $export.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python tests/blender_boris_melee.py -- --native-dir (Join-Path $export.stage 'donor')
& $export.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python tests/blender_boris_slapper.py -- --native-dir (Join-Path $export.stage 'donor')
$built = Get-Content artifacts/boris/builds/latest-build.json -Raw | ConvertFrom-Json
.venv/Scripts/python.exe tests/test_boris_melee_runtime.py --rom $built.captured_rom --symbols $built.symbols
```

The NAIR marker changes must show up in `tests/test_boris_melee_export.py`
(window ordering, landing coverage) and in the compiled-ROM runtime check
(early hitbox replaced by the weaker late hitbox on the same bone, cleared at
the new off-tick, landing flag cleared at the new `LANDING_OFF`). Rerun the
regression runtime set (model, walk, neutral-B, Down-B, projectiles,
locomotion, transitions, knife) against the same ROM and symbols.

Record the build and offline results in
[boris-validation.md](boris-validation.md), including the note that "whiffs
short characters" was the motivating feedback. Keep previews and logs local
under `artifacts/boris/chop/`. Report offline verification separately from live
results: the user runs the emulator manually to confirm the chops, dash attack
and fair now connect against the short roster members and that the held nair
hits during the fall without feeling unsafe on landing. Completion requires
that live review; a clean export alone is not gameplay acceptance.
