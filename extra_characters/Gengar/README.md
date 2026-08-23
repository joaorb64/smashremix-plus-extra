# Gengar

Gengar is currently a stable **rigid visual clone of Remix Mewtwo**. It uses
Mewtwo's 32-joint model and gameplay contracts, hides the native Mewtwo
geometry, and attaches the complete Pokemon Stadium 2 Gengar body to part 1.
The body does not articulate: attacks and hitboxes still follow the invisible
Mewtwo skeleton.

## Current implementation

- `main.bin` and the base of `character.bin` are a matched native Mewtwo donor
  pair extracted from Remix files `0xB7B` and `0xB7C`.
- `main.asm` maps Mewtwo's actions, specials, AI, cleanup, Kirby-copy and
  support tables to Gengar.
- `build_gengar_rigid_visual.py` transplants the proven Stadium body while
  preserving and auditing the Mewtwo hierarchy and relocation chain.
- `build_gengar_recolors.py` adds eight palette costumes without duplicating
  geometry. The committed `character.bin` hash is
  `C0368D89F5FCC3F19489900494C1642191C5D0B0449F093318CFC454A17E8B44`.
- `create_gengar_idle_animation.py` creates the owned idle animation used to
  correct the rigid body's facing.
- `config.yaml`, both binaries, both requirement lists, `main.asm`, movesets
  and animations are one matched package. Do not replace one in isolation.

Costumes 0-7 are standard purple, Game Boy, pink, red, blue, yellow, Slimer
green and white. C-left/right changes costume; C-up/down changes shade.

## Build

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .codex/skills/develop-smash-remix-character/scripts/build-character.ps1 -Character Gengar
```

Use the fighter ID printed by that build. IDs and ROM hashes from older builds
are not reusable. A successful build proves compilation and injection only;
use `VALIDATION.md` for runtime gates.

The current rigid and recolor generators contain strict hashes and structural
checks. The rigid generator obtains its proven intermediate donor from commit
`29343c0`; keep full Git history when regenerating it. The recolor generator
accepts the current committed output and deterministically reconstructs its
verified base before rebuilding.

## Known limitations

- The Gengar body is rigid and does not visibly follow Mewtwo's limbs.
- Hitboxes, grabs, item attachment and other joint-based behavior may not line
  up visually with the body.
- Multi-jump support is not implemented.
- Emulator navigation is not a reliable automated gameplay test.
- The extended validation items listed in `VALIDATION.md` remain unproven.

Do not resume the old Captain/Dedede hybrid or the rejected articulated-jab
prototype. See `LESSONS.md` before changing the model, action layout, jumps or
shared Remix runtime.

## Credits

The rigid body uses the supplied Pokemon Stadium 2 Gengar mesh and its six
original 32x32 textures. Pokemon Stadium 2 and Gengar are copyright Nintendo,
Creatures and Game Freak; they are included for this noncommercial project.
The project owner supplied the 16x16 stock icon. The VS damage-HUD Poke Ball
comes from Pikachu's native Smash 64 resources.

Motion reference links, not vendored assets:

- https://www.pokemon.com/us/pokedex/gengar
- https://play.pokemonshowdown.com/sprites/gen5ani/gengar.gif
- https://play.pokemonshowdown.com/sprites/gen5ani-back/gengar.gif
- https://sketchfab.com/3d-models/gengar-018a67de11e1432eb0288e776f6a63d9
