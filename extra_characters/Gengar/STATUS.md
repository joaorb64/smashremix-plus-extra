# Gengar status

## Phase 2 structural Mewtwo clone (2026-08-18)

Phase 2 is implemented and stops at the unchanged-Mewtwo boundary. The active
package now uses a matched native Mewtwo main/character pair, Yoshi's primary
`0x0F6` ABI, Mewtwo's shield and auxiliary resources, all 209 standard action
parameter overrides, 15 existing action callback rows (including the two entry
rows), four Teleport parameter records, six added Teleport states, ten menu
actions, Mewtwo moveset labels, Shadow Ball/Teleport/Disable entry tables,
rapid-jab tables, lifecycle cleanup, AI, Kirby-copy, charge-smash, DK-mode,
environment-color and tag-team integrations. The old `GengarSpecial.asm` is
removed from the Phase 2 candidate; it remains recoverable from the committed
rollback baseline.

Native donor extraction from `original.z64` used Mewtwo file IDs `0xB7B` and
`0xB7C`:

- `main.bin`: 2,192 bytes, offsets `01C0 / 0000`, SHA-256
  `8306E10A1AA1619B6F28F78868E7B8887D8B918E990917F60BC883C31EE259B8`;
- `character.bin`: 99,552 bytes, offsets `0004 / 3FFFC`, SHA-256
  `CB44CF23A4DBD4BB3F2B2EAD1D2CE7E2552A8703D4B46150F8745E97053C0C9F`.

The final clean focused build completed in 2:14, reported fighter ID `0x4D`,
and produced a 65,536,000-byte ROM at 2026-08-19 02:38:58 UTC with SHA-256
`4E14809111571B1D642980BE63965AD4B1645D95A4EAB358361A5E8261CB80FC`.
`src/InputDelay.asm` was restored from the canonical Remix copy before that
build; both hash to
`A7BF31D8878F167F6038B6847D9A2F455515E92D619D2F78A7E4752CFE4F80D6`.

### Runtime gates and evidence

Passed with positive visual evidence:

- CSS: the GENGAR slot displays the unchanged Mewtwo model; final clean-build
  evidence `artifacts/phase2-final-css-confirm.png`, SHA-256
  `9D2A0F6ECBC001302837198FE8298BE50B8B2EB2DF9DC8930500404CB1804CB7`;
- VS spawn: unchanged Mewtwo model spawned on Peach's Castle against a CPU and
  Project64 remained responsive; final clean-build evidence
  `artifacts/phase2-final-vs.png`, SHA-256
  `0434B63857C6DDE30522B446BA0B8FB932655952DA6F301B62130B18B11A62DF`;
- movement/jumping and representative attacks/aerial input executed without an
  exception (`artifacts/phase2-movement-normals.png`);
- damage, four deaths, respawns and the results screen completed normally;
- Disable produced its target electrical/stun interaction and remained
  responsive (`artifacts/phase2-disable-mid.png`);
- Shadow Ball entered charge with the attached blue projectile visible and
  survived interruption/death cleanup (`artifacts/phase2-shadowball-release2.png`).

Unverified or ambiguous rather than claimed:

- unobstructed Shadow Ball release/travel: release input was issued and the
  attached ball disappeared without an exception, but the projectile was not
  caught in a frame clear enough to prove travel;
- Teleport: ground/aerial attempts remained responsive, but CPU interaction
  and offstage movement obscured the begin/move/end sequence;
- grab/throw, rapid-jab loop/end, items, shield/roll, ledges, Kirby copy,
  tag-team swap, data screen and the full AI behavior matrix were not isolated
  reliably by the current harness;
- the legacy CSS/VS launchers still assert a dense purple Gengar model and
  therefore report failure for the intentional Mewtwo visual. Manual staged
  captures were used; those launcher failures are not runtime crashes.

No Project64 exception screen or emulator hang occurred, so the two-crash
limit was never consumed. Phase 3 model retargeting has not begun.

## Current project direction: structural Mewtwo clone (2026-08-18)

Gengar's production target is now a **structural clone of Mewtwo**. The first
new baseline should behave and animate exactly like Mewtwo, including normals,
aerials, grabs, throws, rapid jab, Shadow Ball, Teleport, Disable, damage,
items, death, and respawn. Only after that complete clone passes should the
Stadium 2 Gengar model, presentation assets, altered movement attributes, and
selected custom animations be migrated onto it.

This supersedes the previous plan to extend the current Captain-derived hybrid
one subsystem at a time. Do not continue independently porting Mewtwo charge or
Teleport callbacks onto the Captain parent, and do not promote the failed
Captain-rig vertical slice. The existing committed package remains the rollback
and asset-recovery baseline, not the desired final architecture.

The appender does not currently accept `MTWO` as `base_character`; Mewtwo is
itself defined on Yoshi's primary contract and supplies a comprehensive action,
animation, moveset, and special override layer. A Gengar clone must therefore
reproduce that matched Mewtwo layer for Gengar's ID (or add narrowly scoped
tooling support for it), including behavior that explicitly checks
`Character.id.MTWO`. Changing `config.yaml` alone is not sufficient.

The migration gates and acceptance matrix are in
`MEWTWO_CLONE_MIGRATION.md`.

### Superseded research

`RUNTIME_RIG_AUDIT.md`, `RIG_CONTRACT.md`, the Captain-derived Blender rig
prototype, and the one-arm vertical-slice scripts are retained as historical
research only. Their mesh analysis may be reusable, but their runtime joint
mapping is not authoritative for the Mewtwo-clone production model.

## Stock icon and VS emblem (2026-08-18)

- `stock_icon.png` is the authoritative 16x16 source for Gengar's CI4 stock
  sprite. `scripts/patch_gengar_stock_icon.py` installs its indexed texture
  and palette into the runtime-verified character container without changing
  model geometry.
- The stock payload is at `character.bin:0x11188`; its six costume palettes
  begin at `0x111D8`. The percent-HUD emblem is `ftSprites + 0x08`, represented
  by the cross-file resource pointer at `main.bin:0x3A8`. The patch appends
  Pikachu's self-contained Poké Ball texture/footer to `character.bin`, adds
  its two pointers to the relocation chain, and retargets that resource.
- Patched SHA-256 values are character
  `2d5065e8367c3ea39530f20aeee6804cc0c00af5908ac3df70b16660605e1cc3`
  and main
  `1e017db4fcfc5261cdcb3b2ab4fcdb04b301d10407412410f413f89f96577085`.
- A focused build reported fighter ID `0x4D`. Live VS validation on Peach's
  Castle shows four Gengar face stocks and Pikachu's Poké Ball behind the
  large damage percentage. Evidence is `artifacts/gengar-pokeball-confirm.png`.

### What worked and what to avoid

- Worked: trace the live `attributes + 0x340` `ftSprites` pointer. Its first
  two fields identify the stock footer/palette array, while `+0x08` identifies
  the damage-HUD emblem. Matching Captain's known stock texture from the
  shared stock-icons file located Gengar's real payload deterministically.
- Worked: convert the authored 16x16 image into the native 8x16 CI4 storage,
  whose visible window is 8x10, and update every costume palette.
- Worked: transplant Pikachu's complete 24x24 Poké Ball image/footer and
  rebuild the relocation chain instead of borrowing a pointer to an unloaded
  character file.
- Avoid: `character.bin:0xFEB8` is unrelated sprite data. Recoloring it can
  make Captain's helmet look superficially Gengar-like without changing the
  stock silhouette.
- Avoid: `attributes + 0x344` / `main.bin:0x47C` is not the HUD series emblem.
  Changing its first word did not produce a Poké Ball and was reverted.
- Avoid: a successful build is not visual proof. Inspect a magnified VS HUD
  capture; the stock silhouettes are subtle and the percentage obscures much
  of the emblem.

## CSS model fix (2026-08-18)

- The crashing `52AC / BDAC` GoldenEditor replacement remains rejected. Its
  recursive display lists caused the real `+` hover access violation.
- The fix preserves the runtime-proven `5474 / D874` container and patches it
  deterministically. Its pre-HUD-patch SHA-256 values were main
  `242d411a5f22f6ac689dd9e39114d75f22b08309919b6debb724fd5f50621368`
  and character
  `cd8da768fa24fe76d584dcf909f016eff080c5754bc8f2d7829d26a884513c2e`.
- Tongue triangles are disabled. Corrected open eyes remain in body Part00 so
  panels that do not run P1's command stream cannot expose a face hole. The
  accepted eye pass preserves the original mesh/UVs and vertically corrects
  and enlarges the original indexed artwork.
- Body and the always-visible open eyes are model part 0. Special model part
  `0x0C` uses empty overlay variant 0 and closed-lid overlay variant 1,
  selected by `A0600000` and `A0600001`.
  `0x7FFFF` is not a universal hide sentinel and must not be used here.
- `animations/CSS.bin` is 908 bytes, SHA-256
  `f55b5ba7c091d4bd13ec206dc32f63143201d029f8c0092ce34fbe7b6bc68e20`.
  It keys body part 0 for a 90-frame, 1.5%-height rise, one-degree rock, and
  maximum 1.01 scale. The independent command stream displays open eyes for
  frames 0-47, closed eyes for 48-50, and open eyes for 51-89.
- The final display-list audit reports zero local `DE` calls, 38 valid
  segment-`0E` calls, zero invalid targets, and zero cycles.
- A clean focused build entered the actual bonus `+`, displayed the GENGAR
  nameplate/model for 70 consecutive captures, and left Project64 responsive.
  Evidence is `artifacts/gengar-final-blink-contact.png`. This specifically
  replaces the earlier invalid tests that drifted to another character.
- The accepted eye correction, without the rejected heap override, was rebuilt
  as ROM SHA-256
  `9e06ee1d0b23693966511836d7aac5f55542058a64ffab0b4140f9293d88128d`
  and live-verified at `artifacts/gengar-clean-commit-css.png`. A later
  face-space atlas experiment was rejected and is not present.
- The current `launch_gengar_vs.ps1` run timed out at the title screen because
  its Start input did not advance; Project64 remained responsive. Do not
  report that harness timeout as either a model crash or a VS-pass result.

The repeatable implementation and extension procedure is in
`CSS_MODEL_ANIMATION_WORKFLOW.md`.

Last updated: 2026-08-18

## Working VS baseline and partially restored moves

The active fighter uses the complete Pokémon Stadium 2 Gengar mesh and
textures, not a donor character model. The focused build, CSS model load,
manual VS spawn, and fixed-strength neutral-B are verified. The automated VS
launcher can still return success while on CSS, so gameplay claims require
inspection of the captured frame rather than its exit code alone.

- focused-build fighter ID: `0x4D` (rediscover after every build);
- active visual pair: Stadium 2 Gengar GoldenEditor main/character resources;
- main offsets: `0164 / 0000`;
- character offsets: `5474 / D874`;
- active `character.bin` SHA-256:
  `2d5065e8367c3ea39530f20aeee6804cc0c00af5908ac3df70b16660605e1cc3`;
- parent gameplay ABI: Captain Falcon;
- custom normal-move command scripts: wired to the Captain-compatible action
  table while retaining the known-good parent animation IDs;
- fixed-strength Gengar-owned neutral-B: active and live-verified;
- copied charge, Teleport, and custom-animation layers: retained as inactive
  reference code while their dependencies are audited incrementally.

The model is currently rigid, so it cannot visibly articulate even when a
custom command script controls hitboxes and timing. Current verified gates are
a successful focused build, current fighter ID discovery, CSS load, VS spawn,
normal CPU interaction, and the fixed-strength neutral-B checks below.

## Move wiring restored on 2026-08-17

The following authored `moveset/*.bin` scripts are now active without changing
the parent animation field: jab 1, dash attack, three forward-tilt angles, up
tilt, down tilt, three forward-smash angles, up smash, down smash, all five
aerials, and neutral/forward aerial landing scripts. Focused build fighter ID
was `0x4D`; ROM SHA-256 was
`831D673CB823DEEB04BC5F2E56F3617621D2A51967A1706A33027EC546E881A2`.

An earlier Shadow Ball integration was rolled back after live testing found
that neutral-B moved Gengar below terrain and crashed, while the extended
Captain action table also made up-B crash. The replacement fixed-strength
neutral-B described below supersedes that failed attempt. Up-B still uses the
stable Captain parent behavior. Grabs/throws, rapid jab, charging, copied
Teleport, down-B, and the remaining utility scripts are not active.

The attempted vertex-only gameplay-facing corrections were also rolled back.
The rigid root-attached CSS model does not follow fighter facing correctly;
fixing that requires a gameplay model attached to the proper facing/animated
joint hierarchy, not another destructive rotation of the shared vertex data.

## Gengar-owned fixed Shadow Ball restored on 2026-08-17

Neutral-B now uses Gengar-owned action IDs `0xEF`-`0xF4`, explicit Gengar
state, a Gengar file-8 pointer, a root-joint-compatible spawn offset, an owned
projectile descriptor, and owned begin/release/cleanup flow. The live path does
not change Gengar's character ID and does not call the Mewtwo or Samus fighter
special routines. It continues to use generic engine functions for action
changes, projectile creation, collision, physics, and idle/fall transitions.

The active milestone is deliberately fixed-strength. Charge action IDs remain
inert padding, Teleport is not registered, and the copied charge/Teleport
source remains reference code only. The temporary animation records clone a
finite Captain Jab3 record; custom animations remain deferred.

Focused clean build evidence:

- fighter ID: `0x4D` (rediscover after every build);
- ROM SHA-256: `41AFF35C01D2687507F1E627222B229990791CF64AFA1AFAC6CC039CFA7CA116`;
- `src/InputDelay.asm` matches the canonical `smashremix` copy;
- Gengar and a CPU visibly spawned on Peach's Castle;
- grounded Shadow Ball visibly spawned and traveled horizontally;
- repeated neutral-B inputs remained responsive;
- being hit/interrupted did not leave an attached projectile or crash;
- aerial neutral-B use and subsequent landing remained responsive;
- projectile creation and clipping/collision ran without a TLB exception.

Screenshots for this run are under the ignored
`build/emulator-control/final-*.png` paths and are validation artifacts, not
source assets.

## Root cause

The Stadium visual pair was originally combined with a large set of Dedede
animation parameters and custom Gengar action callbacks in one step. Those
layers were not ABI-compatible during fighter initialization:

- a mismatched Captain model plus Dedede actions faulted in hurtbox processing
  at `0x800E8A8C`;
- a native Dedede pair plus the same custom spawn/action layer corrupted map
  collision state and faulted near `0x800F5F84` in
  `mpCollisionCheckCeilLineCollisionSame`;
- the Stadium Gengar pair with the custom action layer disabled spawns and
  plays successfully.

This proves the immediate VS crash was in the custom action/animation
integration, not an unavoidable failure of the visible Gengar mesh.

## Validation workflow and caveat

Run from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\launch_gengar_vs.ps1
```

The script clean-launches Project64 and verifies Gengar's purple model on CSS,
but its subsequent navigation is intermittent: it can capture CSS and still
exit zero. Do not treat its exit code alone as a VS-spawn or move-execution
gate. Inspect the output frame and use staged manual captures when it misses.

Manually captured and verified on 2026-08-17 with the clean build recorded
above:

1. Gengar appeared on CSS with the `GENGAR` nameplate.
2. Gengar and a CPU spawned on Peach's Castle and reached `GO!`.
3. Gengar accepted movement/attack input and survived CPU interaction.
4. Fixed-strength Shadow Ball spawned, traveled, and cleaned up.
5. Repeated and aerial neutral-B use remained responsive with no TLB exception.

## Next implementation order

Do not add another feature to the Captain-derived package. Wind down the failed
rig experiment, inventory Mewtwo's complete dependencies and ID-specific
branches, and build a separate unchanged Mewtwo clone in the Gengar slot. The
clone is the first promotion gate; importing the Gengar model, adjusting
physics, restoring Gengar presentation, and authoring animations are later
independent gates described in `MEWTWO_CLONE_MIGRATION.md`.
