# Humanoid foundation

## Scope and acceptance

A rigid articulated human mannequin on a verified native Captain Falcon
skeleton. The delivered Blender scene owns mesh, materials and Actions. A
donor-derived profile owns the runtime skeleton and compatibility metadata;
the Blender armature is generated from and validated against that profile.
Model and animation binaries are generated outputs.

Acceptance requires editing both a mesh and an Action in the delivered scene,
exporting, rebuilding, and observing both changes in game without manual binary
edits or animation-specific corrections. Preserve ordinary fighter lifecycle,
attachments and visual variants. No Gengar assets. Required donor integration
uses the existing package-additions mechanism, with behavior restricted to
Humanoid; tracked upstream runtime sources remain unchanged.

## Milestones

1. Preserve existing work; create isolated upstream branch; qualify native
   baseline and matched unmodified donor clone.
2. Qualify required human articulation and direct Blender animation export on
   donor model, including looping, one-shot and native/custom transitions.
3. Construct mannequin around proven pivots; export geometry and animations
   from the same Blender source; verify joint integrity and visual variants.
4. Verify fresh-process regeneration, source-edit round trip, and clean-ROM
   lifecycle; deliver source scene, profile, package, entry point and guide.

Use one diagnostic motion with independent and combined head, torso, shoulder,
hip, elbow, knee, wrist, ankle and pelvis movements. Check decoded transforms
against Blender within native quantization limits; live engine checks establish
timing, looping, transition and gameplay behavior.

## Boundaries

Format constants belong in format code. Verified donor mappings belong in the
profile. Authored motion belongs in Actions. Unsupported input fails explicitly.
Do not use per-action axis projections, fixed-foot rewrites, amplitude scaling,
guessed indices, silent matrix inversion fallbacks, or copied body offsets.

FK posing and rigid sections are the initial supported authoring surface.
Smooth skinning, retargeting, production moves, face/finger rigs and IK controls
are outside this foundation. Required gameplay attachments remain intact.

Native action-table inheritance is insufficient for Falcon clones: the shared
punch, kick and entry-effect selectors contain explicit character checks and
references to the original fighter's loaded resources. Humanoid must register
its own effect resources and verified native hand joint through package
additions. Do not hide missing joint/resource data with a shared null check.

## Baseline

- Branch: `codex/humanoid-foundation`
- Upstream +EXTRA: `43776c4192250bf6bec875c6d6e9949eddc9dc77`
- Smash Remix submodule: `5e04fe7fcd023cd43c71f25f89bb6e810d254d55`
- Earlier Gengar checkout remains preserved independently.

Runtime qualification is pending until recorded against the final built ROM.
