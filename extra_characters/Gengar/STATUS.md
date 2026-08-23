# Gengar status

## Stadium lighting-normal correction (2026-08-23)

The rigid Stadium body's 1,262 existing vertex normals are now rotated 180
degrees around Y to match the earlier presentation rotation applied to vertex
positions. This corrects the strong facing-dependent lighting inversion seen
most clearly on the green costume. Source normal smoothing is preserved; no
normals are recalculated.

## Palette costumes implemented (2026-08-23)

The first-pass palette recolor system is implemented and live-validated.
Gengar now supports standard purple, Game Boy black/lavender, pink, red, blue,
yellow, Slimer green, and white while retaining the rigid Stadium geometry and
CI texture indexes. C-left/right cycles costumes and C-up/down retains the
stock shade behavior. See `COSTUMES.md` for the architecture, IDs, palette
values, regeneration procedure, and verification hashes.

## Gameplay idle facing alignment (2026-08-22)

Gengar now uses `animations/IDLE.bin`, a Gengar-owned copy of Mewtwo's native
idle animation with only joint 1's Y rotation cleared. The complete rigid
Gengar body is attached to joint 1; Mewtwo's roughly +50-degree idle yaw made
the body face partly toward the camera when facing left and partly away when
facing right. All 31 joint-1 `RotY` events are now zero, while every other
animation component remains byte-identical to the native idle.

`scripts/create_gengar_idle_animation.py` deterministically extracts native
file `0xB7E`, verifies its SHA-256, applies the scoped edit, and regenerates the
committed animation. A focused build passed with fighter ID `0x4D` and ROM
SHA-256 `A54084299268911395D99CA707D633F60E43FA4E6DE6AC1F1B4A79AEBD1FBDA0`.
The automated VS launcher stopped on CSS because of its documented
false-positive behavior, so final in-match visual confirmation remains
pending; the build result is compilation evidence only.

## Character-select presentation correction (2026-08-22)

Gengar's rigid Stadium body is now centered on the character-select rotation
axis and placed on the spotlight without changing gameplay animation or model
data. The correction runs only for Gengar's menu action 0 and only while part
1, the rigid body attachment joint, is animated. It preserves Mewtwo's stable
32-joint animation, then sets the CSS body translation to X/Z `0.0` and Y
`50.0`, and clears the inherited X/Y/Z joint rotation.

The correction extends the existing joint-animation hook in
`src/Slippy/Slippy.asm`; the Gengar character ID, menu-action, and part-1 checks
run before any transform is changed, so Slippy and gameplay actions retain
their original behavior. The obsolete 26-joint Gengar CSS animation must not
be used with this 32-joint Mewtwo-based package because it crashes when the CSS
model loads.

A focused build completed with fighter ID `0x4D`, and the checked CSS launcher
reached and captured Gengar without an emulator fault. The user verified that
the rotation axis and final spotlight placement are corrected.

## Phase 3B replaced by rigid visual milestone (2026-08-22)

The articulated body-plus-jab-arm approach is rejected research. Its useful
findings are retained in `PHASE3_MEWTWO_MODEL_INSPECTION.md`: the Mewtwo
hierarchy/arm-chain mapping, the part-0 coordinate-space correction, and the
evidence that reconstructed materials inherited unsafe render state. No
articulated candidate remains active.

The package was restored to the exact Phase 2 rollback baseline before the new
work: main SHA-256
`8306E10A1AA1619B6F28F78868E7B8887D8B918E990917F60BC883C31EE259B8`
and character SHA-256
`CB44CF23A4DBD4BB3F2B2EAD1D2CE7E2552A8703D4B46150F8745E97053C0C9F`.
Native Jab 1 remains
`8CCCA28B8CE06B56D7F1778521DCF2F6D8730F2B92BE651372D2E2837C338E2E`.

The replacement Phase 3B milestone is rigid. It keeps both native 32-joint
descriptor hierarchies byte-identical, disables 58 high/low native Mewtwo
display payloads in place, and retargets only high/low part 1 to a complete
copy of the runtime-proven Stadium payload from commit `29343c0`. The donor
character SHA-256 is
`CD8DA768FA24FE76D584DCF909F016EFF080C5754BC8F2D7829D26A884513C2E`.
Its original body display list, all 680 triangles, vertices, UVs, normals, six
materials, textures, palettes, and 616 relocation fields are copied intact and
rebased by `scripts/build_gengar_rigid_visual.py`.

The deterministic static candidate is 170,384 bytes, SHA-256
`F71304B466A9340F3782F0E717739DE26F6B02BCDFF2C051D0350FB13401FDC5`.
It appends at `0x184E0`, retargets part 1 to `0x1D8D8`, validates 57 reachable
body dependency pointers, terminates at the expected transplanted `DF`, and
passes the full relocation/bounds/hierarchy audit.

The rigid Phase 3B gate **passed**. A fresh focused build reported fighter ID
`0x4D`; the resulting ROM SHA-256 is
`1D5FC1410B624A5760D3D314A835975B541267E2498B2A118B925A2A734C2EE5`.
Project64 showed one complete, correctly textured Stadium Gengar on CSS and in
VS with no visible Mewtwo geometry. The payload remained intact through
movement, ten repeated jabs, continuous CPU damage interruption, four deaths
and respawns, and the results screen. The ten-jab run raised Mario from 28% to
38%, confirming the unchanged native jab hitbox remained functional. Shadow
Ball charge produced its projectile and representative Up-B and Down-B inputs
remained responsive; Project64 never faulted or stopped responding. The user
accepted the model and textures, noting only minor orientation issues. Those
are deferred to presentation; no limb-articulation claim is made.

Roadmap order is now: rigid visual, presentation, physics, root/body animation
authoring loop, then optional advanced articulation. Articulation is not part
of the current milestone and no limb-motion claim will be made.

## Phase 3B Stage 1 flat-color diagnostic (2026-08-22)

Stage 1 passed on Candidate 7. The final flat geometry retained the full
TopN-space reconstruction, displayed one contiguous compact Stadium body with
the colored arm sections meeting at the shoulder, and retained the already
observed native Jab 1 articulation/return on unchanged chain 11–14. Character
SHA-256 was `D6FEC095F3F7B2AC323D14C34904282F4EF5B186CB114AE676077CDFA68AEA41`;
ROM SHA-256 was `332A0E033CA40ED568A0E142CA6F4984094242D81E215EF67F5A5A481C287774`.
Stage 2 begins with body `Texture_0` only; arm sections remain flat.

The first purple-only candidate had character SHA-256
`94E3A0A2AF0C1F1F5C0D900B8E209F06E57B6ADA4EAA11B30D71086742EE9C64`
and ROM SHA-256
`E552C043A1EF5D49E3F32AB147907917A9FB20399BE300DB064A4546A9CFFD65`.
The user positively selected the correct slot; Project64 remained responsive,
but the imported body was bright green. This rejects inherited shaded texture
modulation. The next candidate changes only the self-contained material state:
unlit `G_CC_DECALRGBA`, followed by explicit texture/lighting restoration.

Candidate 4 tested only the omitted-part-0 hypothesis. It used full TopN-space
cumulative binds, passed reconstruction at `0.500000` units, built as fighter
`0x4D`, and produced character SHA-256
`6584B21FDEA609BF6C17CFAE848B57AFF0EA11E84E15997E1110F509A1098E8F`
and ROM SHA-256
`96B1A36FB141E0CD5A754B853D57D5FC96B9AFD7BFE5087956445A17536E6434`.
Runtime supported the hypothesis: the correct slot loaded, the imported purple
body moved to the fighter's ground-relative position, VS spawned, and death and
respawn remained responsive. Stage 1 did not pass because preserved native
descendants overdraw most of part 1, preventing a clean continuity/shoulder
judgment. The next flat candidate changes only diagnostic depth isolation.

Candidate 5 tested that isolation with generic F3DEX depth words. Character
SHA-256 was `28CDA8196A134584E27E8DCCEE3C3E40A21DB4A258DC5F59F4D23EC59600A564`;
ROM SHA-256 was `5F2F7D68FE3FA199B011C347D3E1B260AD04435BE41544E7F7EB8901DDD12E13`.
It remained responsive through CSS, VS, death and respawn, but native pieces
still overdrew the flat body, so the hypothesis was rejected. Native Mewtwo
uses `E2001E01 00000001` and render mode `E200001C 00553048`; the next
candidate changes only those diagnostic words and their pixel-depth restore,
preserving Candidate 4 geometry.

Candidate 6 used the corrected native depth-source encoding. Character SHA-256
was `ECB8E522FA8F7E578BAEDCF87885C83C0BFA526C0BFF32F6043E4BF2DAA6DCD9`;
ROM SHA-256 was `19CD874565F6571B0F8FBC11B674CB33B9FBA0D1BB52E26ED06AD5F482C923FA`.
It loaded responsively but did not prevent descendant overdraw. The tested
native render word lacks depth update; Candidate 7 changes only that word to
the opaque Z-compare/Z-update mode while retaining the corrected opcode.

The earlier stable visual-failure stop was revoked; neither candidate crashed.
Stage 1 now isolates coordinate spaces from materials. A texture-free
primitive-color candidate has passed static reconstruction for part 1 and arm
parts 11–14 with maximum signed-16 quantization error `0.500000` model units.
Exact local/cumulative/inverse matrices and source/local/reconstructed bounds
are recorded in `PHASE3_MEWTWO_MODEL_INSPECTION.md`. Runtime evidence is
pending; Stage 2 textures have not begun.

## Phase 3B candidate 1 model-load failure (2026-08-22)

Candidate 2 added only the two missing RDP tile syncs per texture setup. Static
audit passed; character SHA-256 was
`81308BD057C85A424024AC8D26AC7610E44C23FD7B2D835BE77BE8BEF91E88E2`,
fighter ID was `0x4D`, and ROM SHA-256 was
`B77997293694258904BF5FA954380BE9693BA6407C93CB5DE87D19494481A4BD`.
The correct GENGAR slot still rendered compact fragmented green geometry among
the preserved Mewtwo pieces. After two visual failures through the same direct
display-list encoder approach, the Phase 2 binary baseline was restored and no
third candidate was produced. Neither attempt crashed, so the crash budget
remains unconsumed. Phase 3B is **not passed** and Phase 4 was not started.

The Windows generated-build cleanup defect was fixed and committed separately
as `b8bfd72`; its three focused regression tests pass. The unchanged Phase 2
clone then rebuilt with fighter ID `0x4D` and baseline ROM SHA-256
`4E14809111571B1D642980BE63965AD4B1645D95A4EAB358361A5E8261CB80FC`.
Fresh Project64 evidence passed CSS, VS spawn, ten jabs, damage interaction,
and Shadow Ball charge.

The first deterministic Phase 3B candidate passed its static audit and loaded
without an exception, but the correct slot showed a fragmented bright-green
payload among the preserved Mewtwo pieces rather than coherent purple Gengar
geometry. Character hash
was `6D5FB2AADBF94207AD99A240A8E873A0682A00FE73093AE480A50F0BBD752B9D`;
ROM hash was `EDCE071582F5A3701C37EBEF97CCFBCF6BC65367FB85AB8B7146E7121D25F1EA`.
The exact five pointers and audit/runtime evidence are in
`PHASE3_MEWTWO_MODEL_INSPECTION.md`. Candidate 2 is restricted to restoring
the omitted, runtime-proven RDP tile syncs. Phase 3B is not yet passed and
Phase 4 has not started.

## Phase 3B stopped at mandatory baseline (2026-08-22)

Resume attempt: the target resolved to
`C:\Users\jack\smashremix-plus-extra\build\ssb-decomp-re`, strictly inside the
disposable workspace `build` directory. No Git, Python/appender, Project64,
GoldenEditor, or other build-tree process was active. The one authorized
unchanged-build retry reproduced the same `WinError 5` on the exact pack index.
Windows Restart Manager reported no process holding that file, and
`openfiles.exe` could not inspect local handles because system object tracking
is disabled. A read-only check found the index marked `ReadOnly, Archive`; its
ACL grants the user full control. Because no lock holder could be identified
safely, no process was terminated and the post-release retry was not performed.
This remains an environment blocker, consumes no model/runtime crash attempt,
and leaves the Phase 3B gate not passed.

Phase 3B did not begin model conversion. The required read-only inspector
passed and reproduced the immutable Phase 2 hashes, 32-joint hierarchy, parent
order, part-1 body owner, and jab chain `11 -> 12 -> 13 -> 14`. The subsequent
fresh focused Gengar build failed before character injection because the
appender could not recreate its disposable `build` directory:

```text
PermissionError: [WinError 5] Access is denied:
build\ssb-decomp-re\.git\objects\pack\pack-e96df310763fddcfc0a34ee98be7332d3be40a74.idx
```

This was a mandatory baseline failure, so the basic VS baseline was not run
and no model resource, candidate ROM, or Phase 3B conversion script was
created. No current fighter ID or fresh ROM hash was produced. The rollback
resources remained byte-identical after the failed build: `main.bin` SHA-256
`8306E10A1AA1619B6F28F78868E7B8887D8B918E990917F60BC883C31EE259B8`
and `character.bin` SHA-256
`CB44CF23A4DBD4BB3F2B2EAD1D2CE7E2552A8703D4B46150F8745E97053C0C9F`.
Native Mewtwo Jab 1 file `0xBEE` remained
`8CCCA28B8CE06B56D7F1778521DCF2F6D8730F2B92BE651372D2E2837C338E2E`.
The Phase 3 vertical-slice gate is **not passed**; Phase 4 was not started.

## Phase 3 Mewtwo-model inspection attempt (2026-08-18)

Phase 3 was stopped before modifying model resources because Mewtwo's complete
joint/part/attachment mapping could not be positively exported and Captain
indices are explicitly invalid for this migration. A fresh focused build and
Project64 reproduction passed the unchanged-Mewtwo CSS, VS spawn, movement,
damage/respawn, jab, and Shadow Ball charge gates. The bounded Shadow Ball
travel and Teleport captures remained ambiguous without a crash. Fighter ID
was `0x4D`; the ROM SHA-256 remained
`4E14809111571B1D642980BE63965AD4B1645D95A4EAB358361A5E8261CB80FC`.

No production model binary was changed, no experimental ROM was promoted, and
Phase 4 was not started. The Phase 3 gate is **not passed**. Exact evidence,
inspected native offsets, editor behavior, hashes, and unresolved mapping fields
are recorded in `PHASE3_MEWTWO_MODEL_INSPECTION.md`.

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
# Focused Phase 3 body/jab-arm inspection (2026-08-18)

Native binary inspection now proves 32 created Mewtwo model joints beneath
TopN, body geometry owner part 1, and Jab 1 striking-arm chain
`11 -> 12 -> 13 -> 14` with animation tracks 11(null), 12 (`+0x4E8`), 13
(`+0x5CC`), and 14 (`+0x680`). Display-list ownership and the bounded
two-piece disposable import plan are recorded in
`PHASE3_MEWTWO_MODEL_INSPECTION.md`. The Phase 2 binaries remain unchanged; no
candidate ROM/model was produced and Phase 4 was not started.
