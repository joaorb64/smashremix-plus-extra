# Gengar special animation integration

Historical integration notes follow. The authored ghost animation bank now
supersedes these pose exports, and [the dedicated lick](LICK_STATUS.md)
supersedes all Disable/down-B gameplay and pose descriptions below. Original
source actions and unused auxiliary attachment provenance remain preserved.

12 of 12 mapped package destinations are integrated and validated offline. Runtime-only checks remain pending.

The supplied blend contains 11 original actions. `GENGAR_NEUTRAL_B`, `GENGAR_UP_B`, and `GENGAR_DOWN_B` provide the special-move material. No separately named begin/hold/shoot/end or ground/air variants, and no Side B action, were supplied. All original actions remain unchanged; accepted phases are explicitly named `*_ABI_V1` derivatives.

`GENGAR_SHADOW_EMERGE` remains **blocked on gameplay assignment**: it is a separate 0–60 sink/reappearance one-shot, but neither its data nor current package references establish entry versus teleport use. It was inventoried and rendered; its original action is preserved without export or installation. No unrelated entry behavior changed.

## Source preservation

- Original animation blend SHA-256: `e5f6e34bc7fa4b00850db2e42ab0f4d6198eacb2d9539cd8a5bf5f4f2d22c7df`.
- Current animation blend SHA-256: `1b30f6cb2d50a1693b60269bceb2858bc91e25e26e8c3f77b308a01dfe51d2a8`.
- Backup: `artifacts\gengar-model-v1\special-moves\source-backup\e5f6e34bc7fa4b00850db2e42ab0f4d6198eacb2d9539cd8a5bf5f4f2d22c7df.blend`.
- Immutable model semantic fingerprint: `485aee6779326e478b96fe0503cb1bdf0fa9cdda483156df5f238c9fe9bb5a74`.
- Canonical model blend, contract, character binary, mesh/material data, weights, ownership, bone names/parents/rest matrices, scale, and root orientation are unchanged.
- Previous package animations are retained under `artifacts/gengar-model-v1/special-moves/package-backup/`.

## Original actions

| Action | Source frames at 24 FPS | Result |
|---|---|---|
| `GENGAR_DOUBLE_JUMP` | 0–36 | preserved_out_of_scope |
| `GENGAR_DOWN_B` | 0–36 | integrated_offline_validated_via_derivatives |
| `GENGAR_IDLE` | 0–90 | preserved_out_of_scope |
| `GENGAR_IDLE.001` | 0–90 | preserved_out_of_scope |
| `GENGAR_JUMP` | 0–42 | preserved_out_of_scope |
| `GENGAR_LAUGH` | 0–48 | preserved_out_of_scope |
| `GENGAR_NEUTRAL_B` | 0–45 | integrated_offline_validated_via_derivatives |
| `GENGAR_RUN` | 0–24 | preserved_out_of_scope |
| `GENGAR_SHADOW_EMERGE` | 0–60 | blocked_gameplay_assignment |
| `GENGAR_TONGUE` | 0–48 | preserved_out_of_scope |
| `GENGAR_UP_B` | 0–36 | integrated_offline_validated_via_derivatives |

## State and file mapping

Each row names the derived Blender action. Complete SHA-256 values, original file hashes, state IDs, moveset timings, render evidence and per-gate results are in `special-animation-progress.json`. A duration of N means N animation-frame intervals and N+1 sampled poses, at 60 animation FPS. Scene FPS remains 24.

| Derived action → installed file | Source interval | Scene interval | Animation frames | Loop | SHA-256 prefix | Status |
|---|---|---|---|---|---|---|
| `GENGAR_NSPG_BEGIN_ABI_V1` → `NSPG_BEGIN.bin` | 0–18 | 0–7.2 | 18 | no | `7cf1dbb33cc03cca` | integrated_offline_validated |
| `GENGAR_NSPG_CHARGE_ABI_V1` → `NSPG_CHARGE.bin` | 18–14 | 0–3.2 | 8 | yes | `f3e4ac5ffae60a21` | integrated_offline_validated |
| `GENGAR_NSPG_SHOOT_ABI_V1` → `NSPG_SHOOT.bin` | 18–45 | 0–9.6 | 24 | no | `2e437c784a7e97a9` | integrated_offline_validated |
| `GENGAR_NSPA_BEGIN_ABI_V1` → `NSPA_BEGIN.bin` | 0–18 | 0–7.2 | 18 | no | `7cf1dbb33cc03cca` | integrated_offline_validated |
| `GENGAR_NSPA_CHARGE_ABI_V1` → `NSPA_CHARGE.bin` | 18–14 | 0–3.2 | 8 | yes | `f3e4ac5ffae60a21` | integrated_offline_validated |
| `GENGAR_NSPA_SHOOT_ABI_V1` → `NSPA_SHOOT.bin` | 18–45 | 0–9.6 | 24 | no | `2e437c784a7e97a9` | integrated_offline_validated |
| `GENGAR_USPG_BEGIN_ABI_V1` → `USPG_BEGIN.bin` | 0–9 | 0–3.2 | 8 | no | `1ca0f921874f4679` | integrated_offline_validated |
| `GENGAR_USPG_END_ABI_V1` → `USPG_END.bin` | 9–36 | 0–12 | 30 | no | `75ddaa1bf7aacf51` | integrated_offline_validated |
| `GENGAR_USPA_BEGIN_ABI_V1` → `USPA_BEGIN.bin` | 0–9 | 0–3.2 | 8 | no | `1ca0f921874f4679` | integrated_offline_validated |
| `GENGAR_USPA_END_ABI_V1` → `USPA_END.bin` | 9–36 | 0–6.4 | 16 | no | `503393811c2948fa` | integrated_offline_validated |
| `GENGAR_DSPG_ABI_V1` → `DSPG.bin` | 0–36 | 0–16 | 40 | no | `0f510aa18cee0bc5` | integrated_offline_validated |
| `GENGAR_DSPA_ABI_V1` → `DSPA.bin` | 0–36 | 0–16 | 40 | no | `0f510aa18cee0bc5` | integrated_offline_validated |

- Neutral: `ShadowBallStart[/Air]` → BEGIN; `ShadowBallCharge[/Air]` → CHARGE; `ShadowBallShoot[/Air]` → SHOOT. Startup retains FSM 1.25. Projectile release remains moveset frame 8.
- Teleport: `TeleportStart[/Air]` → USP BEGIN; `TeleportEnd[/Air]` → USP END. `Teleport[/Air]` travel remains invisible, intangible, and timer-driven for 12 updates, with no animation destination.
- Disable: `Disable[/Air]` → DSP. The 40-frame one-shot retains hitboxes from moveset frame 15 until removal at frame 21.
- Side B has no supplied action, state, or destination.

## Adaptation and intentional sharing

- Neutral begin samples source 0–18 into 18 animation frames. Charge oscillates source 18→14→18 over 8 frames, with matching boundary poses and zero seam velocity. Shoot samples 18→26→30→45 at animation frames 0→8→12→24; the release landmark stays at the projectile trigger.
- Up begin derives a fade-in over source 0–9 into 8 animation frames. Recovery uses source 9–36 with fade-out over 30 ground / 16 air frames. These are one-shot transitions derived from the supplied hover cycle; no one-shot file loops.
- Down source 0→11→20→22→36 maps to animation frames 0→10→15→21→40, preserving the existing attack window.
- Ground/air Neutral phases, Up startup, and Down B intentionally share byte-identical poses. Frame-preserving kinetic-state switches otherwise caused a measured Neutral B vertex jump of up to 67.85 runtime units. Shared poses eliminate that discontinuity. Existing destination filenames and references remain in place.
- Grounded body and legs stay fixed because the original planting relied on forbidden hip translations/scales and multiple rotation axes. The shared aerial variants use the same pose. Up aerial recovery retains the supplied body translation, rotation, and scale with an intentional fade to neutral.
- Derived actions key `j01_body`, `j03_arm_r_socket`, and `j11_arm_l_socket`. Arm rotations are projected into permitted runtime-local Z rotation; only out-of-range signed amplitude is scaled. Derived limb translations/scales and other forbidden rotation axes are omitted. Unkeyed descendants inherit their unchanged parent bind transforms. No source action was renamed or deleted.

## Evidence and limits

- Final results: **66 tests passed**, model static audit **19 passed / 7 existing manual editor/runtime gates pending / 0 failed**, and scoped Gengar build succeeded with fighter ID **0x4D**. All three families passed pre-install and post-install scoped builds.
- The accepted timelines cover **496 source/decoded sample times** and **90 rendered frames**. Maximum cap-center separation is **0.593 runtime units** (limit 2); maximum export translation error is **0.183 units** (limit 0.25), and angular error **0.074 degrees** (limit 0.25). Planted feet and loop seam position/velocity are exact in decoded tracks.
- Every accepted export is generated twice through Blender and compared byte-for-byte before installation.
- Timeline checks sample source poses and decoded packed runtime tracks every animation frame and midpoint. They validate directory links, duration/loop commands, fixed root, supported channels/ranges, rigid translations/scales, parent inheritance, cap attachment, collision regressions, planted feet, and export parity. Renders include intermediate and attack-event frames.
- Half-frame collision sampling is deterministic offline evidence; it is not a mathematical continuous-collision proof. Existing model qualification and runtime gates are not upgraded by these animation checks.
- Unit tests, model validation and scoped Gengar builds are recorded per completed family. Fresh build fighter IDs and ROM hashes are in the JSON; builds prove compilation only.
- `runtime-report.json` was refreshed only for the twelve animation sizes/hashes and their total byte count. Movesets, action-table references, hitbox/projectile/effect timing, and shared gameplay code are unchanged.
- `model-abi-v1.json` and `character.bin` hashes remain unchanged. **Project64 was not used.**
- Runtime-only confirmation remains pending for spawn/lifecycle, actual projectile/effect and hitbox attachment, teleport visibility/travel, engine transitions/cancels/landing, and unrelated move regression.
- Native-format Fall/FallSpecial destination poses exceed the current offline decoder's supported format; their engine transitions remain explicitly unverified. The model's existing manual qualification gates were preserved.

## Reproducing an export

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' `
  'extra_characters/Gengar/Gengar_Stadium2_Assets/gengar_model_v1_animation.blend' `
  --background --python scripts/export_gengar_action_figatree.py `
  -- GENGAR_NSPG_CHARGE_ABI_V1 `
  artifacts/gengar-model-v1/animation-previews/GENGAR_NSPG_CHARGE_ABI_V1.bin --loop
```

Use `--loop` only for the two charge destinations. Adaptation, full inventory, decoded samples, validation utilities, logs, rejected candidates, checkpoints and renders are retained in `artifacts/gengar-model-v1/special-moves/`.
