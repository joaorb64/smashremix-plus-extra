# Scorpion first-pass baseline

`scorpion.blend` is an **original yellow/black masked-ninja proxy**, with an
editable native-compatible rig and packed gold fabric texture. It is not a
downloaded Scorpion rip. The authored shoulder panels, mask, tabard, shin guards,
eye band and hood give the baseline a recognizable classic-ninja direction.

The source is generated explicitly once by `scripts/scorpion/create_source.py`.
Ordinary exports read the saved scene and do not recreate it. The model has
1,112 rigid triangles on the verified 26-joint Falcon skeleton. Package resources
and lists are exported/installed together; the scene and pair hashes are in
`source-manifest.json`.

## Current behavior

The first pass retains native Captain animation and basic combat. The custom
Scorpion spear, pull, iconic callout, teleport, character-specific A moves,
taunt and victory acting have **not** been implemented. In particular, Neutral B
still performs the inherited donor action; this is not the finished Scorpion
move. Inherited actor voice and crowd are muted, and the name announcement is
the generic extra-character placeholder. Costume slots currently share one look.

The mandatory next move pass is **Neutral B spear/rope pull with the authentic
"Get over here" or "Come here" identity callout**, as requested by the user.
Keep this requirement visible when iterating; do not declare the character
complete with a donor special.

## Source search

The inspected preferred mesh is [Scorpion from Mortal Kombat Gold on Dreamcast](https://models.spriters-resource.com/dreamcast/mortalkombatgold/asset/347930/),
uploaded by **dad34853**. Its page lists OBJ, MTL and one PNG texture (239.39 KB).
The archive was not acquired: the download returned a Cloudflare browser
challenge, while local browser use was disabled. No challenge or setting was
bypassed. A [Mortal Kombat 4 N64 mesh](https://models.spriters-resource.com/nintendo_64/mortalkombat4/asset/348275/)
is an alternative to inspect when normal downloads become available.

The original proxy is a reversible first-pass fallback. Source-game geometry
can replace it later without changing the package's native skeleton contract.
Do not label this proxy as Mortal Kombat Gold or MK4 extracted geometry.

## Export and build

From the repository root, run `scripts/build-scorpion.ps1`. It uses the existing
locked `.venv`, serializes through `scripts/heavy_resource.py`, exports the saved
scene, runs structural tests, appends only Scorpion, assembles, and captures a
fresh ROM/symbol pair in `artifacts/scorpion/builds`.

Use `-SkipExport` only to compile the installed matched package. Do not nest the
wrapper inside another heavy-resource wrapper. The low-level pipeline accepts
`--create-proxy` for initial authoring only and refuses to overwrite an authored
scene. No dependency installation is performed.

The user operates the emulator manually. Compilation and structural checks do
not establish live selection, spawn, movement, combat, or visual acceptance.
Use the captured candidate and fighter ID recorded by the current build.

## Validation checkpoint

Source authoring and matched export passed, and all four structural package
tests passed. The first scoped assembly attempt is currently blocked by an
existing shared `CharEnvColor.asm` reference to `Character.id.GENGAR` when
Gengar is excluded from a single-character build. No shared source was changed
by this package. There is no successfully assembled Scorpion candidate yet;
see `docs/scorpion-validation.md` for exact evidence and next action.
