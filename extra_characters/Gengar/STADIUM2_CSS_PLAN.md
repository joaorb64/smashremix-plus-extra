# Stadium 2 Gengar CSS plan

## Goal

Replace the current blockout with the Pokémon Stadium 2 Gengar mesh and its
original textures, with acceptance limited to a correct, stable appearance on
the Character Select Screen (CSS).

Gameplay, custom animations, costume variants, generalized model tooling, and
unrelated Gengar behavior are out of scope for this milestone.

## Constraints

- Keep the current working `main.bin`, `character.bin`, dependency lists, and
  offsets together as the rollback baseline.
- Perform GoldenEditor work in a disposable ROM, never the production ROM.
- Import and extract `main.bin` and `character.bin` as a matched pair.
- Do not weaken shared runtime checks to make malformed model data load.
- Add scripts only when they replace a repeated or error-prone manual step.

## Plan

### 1. Prepare the Stadium asset

- Import `Gengar_Stadium2_Assets/gengar.dae` into Blender.
- Use `gengar.smd` to verify the 37-bone hierarchy and rigid vertex assignments.
- Confirm the model still has 680 triangles, six materials, correct UVs, and
  the six supplied 32x32 textures.
- Correct only scale, orientation, and obvious import problems. Do not remodel
  or optimize unless GoldenEditor requires it.

Output: one clean Blender scene and GoldenEditor-ready model/texture files.

### 2. Retarget to the existing donor skeleton

- Map Stadium body regions to the Dedede-compatible joints used by Gengar's
  current animation files.
- Collapse or ignore Stadium helper bones that have no required Smash joint.
- Keep every vertex assigned rigidly to one target joint.
- Preview the CSS/select pose in Blender and correct only severe separation or
  deformation.

Output: a retargeted model using the joint contract expected by the current
Gengar package.

### 3. Import one complete candidate

- Create the disposable GoldenEditor donor-slot ROM.
- Import the rig, save, close, and reopen the ROM.
- Import the mesh and all six textures, answering **No** to normal
  recalculation prompts.
- Extract GoldenEditor's updated main and character resources together.
- Generate matching dependency lists and record their required offsets.

Output: one candidate `main.bin`/`character.bin` pair. Do not create parallel
textureless and textured pipelines unless the complete candidate fails.

### 4. Validate and stage the candidate

- Check that both relocation chains terminate and remain within file bounds.
- Check that dependency-list lengths match their relocation chains.
- Stage the candidate pair, offsets, and dependency lists together.
- Run the focused Gengar build and use the fighter ID reported by that build.

If the build or CSS load fails, diagnose only the failing compatibility layer
(relocations, joints, hidden parts, or display-list pointers), change one layer,
and retry. Do not build a general-purpose container framework for this task.

### 5. Verify Character Select

- Restart Project64 with the freshly built ROM.
- Navigate to CSS using `scripts/launch_gengar_css.ps1` or the documented
  stepwise controls.
- Select Gengar and capture the panel.
- Confirm the emulator remains responsive while the model animates and rotates.

## Acceptance criteria

This milestone is complete when all of the following are true:

1. The focused Gengar ROM builds successfully.
2. CSS opens without a model-load exception or hang.
3. The Pokémon Stadium 2 Gengar mesh appears in Gengar's player panel.
4. The supplied Stadium texture set appears correctly on the model: purple
   body, shaded details, eyes, mouth, and teeth are mapped to their intended
   surfaces without obvious corruption, swapping, or UV misalignment.
5. The model remains visible and Project64 remains responsive while the CSS
   model animates and rotates.
6. A screenshot records the passing CSS result.

Entering a match is explicitly not required for this milestone.

## Result

Completed on 2026-08-16. The focused build reported fighter ID `0x4D`, the
clean CSS launcher passed, and Project64 remained responsive through a full
rotation sequence. The shipped matched resources use main offsets
`0164 / 0000` and character offsets `5474 / D874`.
