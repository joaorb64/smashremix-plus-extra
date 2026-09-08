# Gengar

Gengar is an articulated visual clone of Remix Mewtwo. It preserves Mewtwo's
32-joint hierarchy and gameplay ABI while replacing the visible model with the
complete Pokemon Stadium 2 mesh. The current candidate divides both arms and
legs into intentional rigid upper/lower/end regions, with closed interfaces at
shoulders, elbows, wrists, hips, knees and ankles.

This is the baseline for custom animation work. The initial articulated model
was committed as `dd74f80`; corrected anatomical limb sockets were committed
as `9db0006`.

## Runtime model contract

- The 32 native joints, their order, parents and descriptor layout are
  immutable. Hurtboxes, hidden-part logic and auxiliary data depend on that
  ABI. Every action and menu animation reference is Gengar-owned so the
  animation bank can normalize transforms that are incompatible with the
  visible six-island model.
- All 680 Stadium source triangles are retained. Continuous head, face, mouth
  and torso geometry belongs to runtime joint 1.
- Right arm geometry belongs to joints 3/4/5 and left arm geometry to
  11/12/13. The tongue uses joint 15.
- Central hip geometry stays on joint 1. Left leg geometry belongs to joints
  19/20/21 and right leg geometry to 25/26/27. The mesh remains lengthened 30%
  below the fixed hip loops.
- `GENGAR_ARTICULATION_TEST` is a neutral/pose/neutral Blender action targeting
  all eight elbow, wrist, knee and ankle controls. Taunt is temporarily mapped
  to it for user-run visual validation.
- Joint 15 installs a one-command hidden display by default. Its visible tongue
  display follows immediately; the joint index, hierarchy and animation ABI are
  unchanged.
- Smash 64 transforms a whole display-object triangle with one joint; it does
  not support the SMD's per-corner skinning. Never split a continuous surface
  across runtime joints by vertex weight or triangle-majority alone.
- The shoulder and hip interfaces are capped on both sides with 84 generated
  triangles. Posing a limb therefore reveals a closed attachment
  surface instead of the background.
- Limb pivots come from the geometric centers of those cut loops. Using the
  nearest SMD bone pivot makes the arms orbit above their shoulders and appear
  uneven or detached.
- Mewtwo joint 2 is a structural spacer for Gengar. Its donor rotation and
  translation are locked to Gengar's bind transform in owned animations
  because both arms descend through it while Gengar's visible torso remains
  on joint 1.

The generators and exporter share `scripts/gengar_runtime_layout.py`; this is
the source of truth for joint names, hierarchy, descriptors, geometry
ownership, pivots and display parts. The Blender scene and N64 generator share
`scripts/gengar_mesh_partition.py` for actual triangle/cap construction.
Blender assigns all three corners of a triangle to its runtime owner, so the
authoring preview cannot conceal a seam that will tear in game.

## Important files

- `character.bin` is the generated articulated model on Mewtwo's native ABI.
- `Gengar_Stadium2_Assets/gengar_runtime.blend` is the canonical editable
  Blender scene with the 32 runtime bones, eight generated starter/validation
  actions, and the preserved custom idle action.
- `animations/*.bin` contains the complete owned action/menu animation bank.
- `main.asm` assigns those owned animation resources to their actions.
- `scripts/gengar_mesh_partition.py` defines triangle ownership, attachment
  topology and cap construction.
- `scripts/build_gengar_articulated_model.py` retargets pivots, emits display
  lists and relocation metadata, and audits all 1,106 candidate triangles.
- `scripts/create_gengar_gameplay_animations.py` discovers the complete native
  Mewtwo animation ABI, retargets its timing-safe FigaTree streams, and
  neutralizes incompatible spacer transforms in every generated action.
- `scripts/create_gengar_runtime_blend.py` regenerates the Blender scene from
  the same partition and runtime descriptors.
- `scripts/report_gengar_runtime.py` reports model, display-list, texture and
  animation costs plus animation/geometry ownership mismatches.

Treat `character.bin`, the Blender file, the animation bank, `main.asm` and the
three generator scripts as one matched system. Do not replace one in isolation.

## Regeneration

From the repository root:

```powershell
python scripts/build_gengar_articulated_model.py
python scripts/create_gengar_gameplay_animations.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python scripts/create_gengar_runtime_blend.py
python scripts/report_gengar_runtime.py --json extra_characters/Gengar/runtime-report.json
powershell -ExecutionPolicy Bypass -File .codex/skills/develop-smash-remix-character/scripts/build-character.ps1 -Character Gengar
```

The static model audit must report:

- 680 input triangles, split into 812 rigid surface triangles at joint planes;
- 294 cap triangles;
- 1,106 total triangles;
- populated joints `[1, 3, 4, 5, 11, 12, 13, 15, 19, 20, 21, 25, 26, 27]`;
- twelve validated shoulder, elbow, wrist, hip, knee and ankle cut interfaces.

Use the fighter ID printed by the current build. A successful build proves
compilation and injection only; follow `VALIDATION.md` for runtime gates.

## Current limitations

- The tongue is intentionally hidden by default. Future animation work should
  reveal it selectively during moves such as forward air, then hide it again
  on completion or interruption. The current `forward_air_main_` experiment is
  not connected because forward air (`0xD2`) is a shared action and
  `Character.edit_action` rejects shared-action callback overrides. Mewtwo's
  withheld/special-part data must also be reconciled before enabling the tongue;
  its `0x10000000` animation flag can expose donor geometry such as Mewtwo's head.
- Each region is rigid, but the arms now articulate at shoulders/elbows/wrists
  and the legs at hips/knees/ankles. Donor fallbacks retain their native command
  streams and supply timing only; blanket child-track rewriting is prohibited.
  Blender-authored actions are the source of intentional child articulation.
- Mouth and eyes are presently part of the torso/head island. Independent
  facial motion will require overlays, material animation or another closed
  geometry design rather than splitting the face surface.
- Many owned animations are bounded retargets of native Mewtwo timing, not
  finished hand-authored Gengar motion.
- Every gameplay and menu state uses an owned retarget. Mewtwo's joint-2 chest
  spacer is neutralized throughout the bank, so it cannot pull the complete
  arm islands away from Gengar's joint-1 torso during any punch or transition.
- Hitboxes, grabs and item attachment still use Mewtwo's underlying gameplay
  skeleton and need move-by-move visual validation.
- Costume recolor generation predates the articulated resource and must not be
  run against this model until it is updated for the new display lists.

## Credits

The model uses the supplied Pokemon Stadium 2 Gengar mesh and its six original
32x32 textures. Pokemon Stadium 2 and Gengar are copyright Nintendo, Creatures
and Game Freak; they are included for this noncommercial project. The project
owner supplied the 16x16 stock icon. The VS damage-HUD Poke Ball comes from
Pikachu's native Smash 64 resources.

Motion reference links, not vendored assets:

- https://www.pokemon.com/us/pokedex/gengar
- https://play.pokemonshowdown.com/sprites/gen5ani/gengar.gif
- https://play.pokemonshowdown.com/sprites/gen5ani-back/gengar.gif
- https://sketchfab.com/3d-models/gengar-018a67de11e1432eb0288e776f6a63d9
