# Bomberman — Hero first pass

This package uses the user's original Bomberman Hero N64 mesh and textures.
The 31 files in `source/` are byte-identical to the supplied archive; provenance
and hashes are in `model_sources.json`. The archive contained no rig or animation.
`bomberman.blend` is the editable, packed-image source for the fitted 25-joint
fighter and 48 authored Actions. Model, motion, moves and auxiliary resources
must be exported together.

## Implemented passes

- Base: original segmented body, pink boots, source face expressions and three
  camera-facing source quads; owned portrait, stock and HUD artwork.
- Motion: restrained idle, measured Hero-inspired walk/fast-run cadence,
  jumps, landings, crouch, damage, dizzy, quiet entrance and menu poses.
  The distressed eyes and four spiral phases use the supplied textures.
- Normals: punches and kicks for jabs, tilts, smashes, dash attack and aerials.
- Neutral B: throw an owned black bomb with a fuse and explosion.
- Down B: place a bomb; repeat near an owned grounded bomb in front to kick it.
  The kick preserves the remaining fuse. A missing kick target whiffs.
- Up B: finite Bomber Jet recovery, steerable thrust, paired green-topped pods,
  exhaust, interruption cleanup and special landing/fall.

First-pass defaults: three live bombs per fighter, 180-update fuse, 12-damage
explosion and 44-unit kick speed. These are tuning choices, not Hero physics.
The Jet props are authored approximations. No authentic Bomberman voice has
been installed. Five costume entries currently share the white design.

## Source and compatibility boundaries

45 authored clips are bound to fighter/menu states. Three grab/throw studies
remain unbound; native compatibility motion handles grabs/throws. Another
143 status-specific native motions retain donor rotations with translations
fitted to Bomberman's proportions. These are explicit placeholders.

Hero videos, the manual and a read-only original-ROM study informed timing,
face sequence and motion intent. The source game's 38-node animation curves
have not been retargeted into these authored Actions. See
[`docs/bomberman-animation-research.md`](../../docs/bomberman-animation-research.md).

## Rebuild and review

From the repository root, run `./scripts/build-bomberman.ps1`. It uses the existing
locked environment and shared heavy-resource lease. `-SkipExport` builds an
already matched package. Do not nest this wrapper inside another lease.
`scripts/bomberman/export.py` checks the saved source against every packed
integer pose and checks strike direction and flat-floor boot contact before
installing the complete set. `source-manifest.json` records those exact outputs.

Build and captured native-code evidence are recorded separately from gameplay in
[`docs/bomberman-validation.md`](../../docs/bomberman-validation.md). The user
operates the emulator. Stage movement, sprite rendering, bomb interactions,
recovery feel and balance still require manual acceptance.
