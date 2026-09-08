# Lessons from Gengar development

Git tag `gengar-rigid-pre-cleanup` preserves the complete pre-cleanup files and
history. The rules below are the useful result of the removed experiments.

## Paths that worked

- Start with an unchanged, matched native donor pair and prove CSS, spawn,
  movement, damage, death and respawn before changing visuals.
- Keep model hierarchy, animations, hidden parts, hurtboxes and auxiliary
  pointers compatible. Change one layer at a time.
- Prefer a structurally coherent donor over mixing attractive pieces from
  unrelated characters.
- Preserve exact hashes, relocation chains, bounds and expected display-list
  termination in binary generators.
- Use the human operator for emulator confirmation. Automate clean launching,
  capture and input delivery, but not interpretation beyond what is observable.
- Keep experimental changes inside the character package until shared runtime
  support is demonstrated to be necessary.

## Failed paths to avoid

### Custom Blender animation export

Gengar's proven custom-idle path is now a direct Blender-to-FigaTree bake,
implemented by `scripts/export_gengar_action_figatree.py`. Use the action on
`GengarRuntimeRig`; do not hand-convert a few visible keyframes or layer pose
offsets onto a donor animation and call that an import. The exporter evaluates
the Blender pose at every game sample, discovers animated `jNN_*` bones, and
writes rotation plus authored local-translation tracks only where needed.

Do not export `PoseBone.location` or Blender's pose-local matrix directly.
The Blender rig and runtime descriptor have different oriented bind spaces.
For each sampled joint, first calculate Blender's evaluated deformation as
`pose_matrix @ blender_bind_matrix^-1`, apply that deformation to the runtime
bind-world matrix, then recover the runtime local matrix relative to the
already-converted parent. Finally calculate the animation basis as
`runtime_bind_local^-1 @ desired_runtime_local`. Export rotation from that
basis and translation from `desired_runtime_local`. This reproduces the
evaluated rigid-island motion, including the counter-motion authored to keep
the feet planted, without applying the model bind rotation twice.

Important timing and loop rules:

- Smash evaluates animation at 60 Hz. Read Blender's actual scene FPS and use
  `source_frame = start + game_frame * source_fps / game_fps`; do not assume
  the scene is 30 fps. The current custom-idle scene is 24 fps, so its 90-frame
  action naturally occupies 225 game frames.
- Derive duration from the action range by default. Use `--game-duration` only
  when an action intentionally needs a longer hold; never silently truncate.
- The runtime Blender generator defines the rotation conversion as
  `game_units / 512.0`. Export with the exact inverse, `radians * 512.0`.
  The original-game `ftAnimGetTargetValue` decoder independently confirms
  rotation `/512`, translation `/4`, and scale `/4096`.
- FigaTree opcode 13 is a relative branch, not a generic `loop` marker. Its
  signed argument is relative to the argument field itself. To return to the
  beginning of a track, write `-(bytes_before_opcode_13 + 2)`. Copying a donor
  value such as `-100` into a larger baked track loops only its final bytes and
  looks exactly like a frozen animation.
- Validate every populated track independently: `opcode_13_argument_address +
  signed_argument` must equal that track's pointer-table start address.

`Action.Idle` is the in-match standing animation. Gengar's entry actions
`Action.Entry` and `0x006` also use the looping custom idle so the first visible
pose is consistent. Menu action `0x0` is the CSS idle and intentionally points
to the separate, non-looping `File.GENGAR_ANIM_IDLE_CUSTOM_CSS`. Do not point
the CSS entry back at the looping gameplay file.

The repeatable workflow is:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' `
  --background '.\extra_characters\Gengar\Gengar_Stadium2_Assets\gengar_runtime_custom_idle.blend' `
  --python '.\scripts\export_gengar_action_figatree.py' -- `
  'GENGAR_IDLE.001' '.\extra_characters\Gengar\animations\IDLE_CUSTOM.bin' `
  --loop --plant-feet --leg-articulation-scale 2.0

& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' `
  --background '.\extra_characters\Gengar\Gengar_Stadium2_Assets\gengar_runtime_custom_idle.blend' `
  --python '.\scripts\export_gengar_action_figatree.py' -- `
  'GENGAR_IDLE.001' '.\extra_characters\Gengar\animations\IDLE_CUSTOM_CSS.bin' `
  --plant-feet --leg-articulation-scale 2.0

python -c "from pathlib import Path; from scripts.create_gengar_gameplay_animations import validate_pointer_chain; p=Path(r'extra_characters/Gengar/animations/IDLE_CUSTOM.bin'); validate_pointer_chain(p.read_bytes())"

powershell -ExecutionPolicy Bypass -File `
  .codex\skills\develop-smash-remix-character\scripts\build-character.ps1 `
  -Character Gengar
```

Pointer-chain validation proves structure, not correct playback. A human must
still verify speed, visible motion, the loop boundary, CSS idle, and in-match
`Action.Idle` in the emulator.

### Captain/Dedede hybrid

The Stadium visual pair was combined with Captain and Dedede actions,
animations and custom callbacks. These contracts were incompatible during
hurtbox and map-collision processing and caused runtime faults. Do not revive
this package or port Mewtwo specials onto it incrementally.

### Direct skeleton/model replacement

GoldenEditor replacements with a 26-joint Gengar hierarchy crashed when used
with Mewtwo's 32-joint animations and hidden-part expectations. Correct
relocations alone do not make mismatched skeletons safe.

### Reconstructed articulated body

The early body-plus-jab-arm experiments failed because they combined unsafe
render state with incomplete triangle ownership. The later production path
succeeded by preserving Mewtwo's exact 32-joint ABI, emitting self-contained
display lists and treating triangle ownership as a topology problem.

The Stadium mesh is continuously skinned, but Smash 64 transforms an entire
triangle with one DObj. Assigning corners or neighboring triangles to many
runtime joints created large holes as soon as those joints moved. The stable
design collapses continuous regions into six rigid anatomical islands and
caps both sides of every welded limb cut loop.

Blender must preview the same per-triangle ownership as the ROM. A per-vertex
armature preview can look correct while concealing runtime tearing.

Pivots must be derived from the actual attachment-loop centroids. Nearby SMD
bone pivots placed the arms roughly correctly at bind but made them orbit and
hang during animation. Also neutralize donor transforms on invisible spacer
joints when visible parent and child geometry no longer share that donor part;
Mewtwo joint 2 displaced both Gengar arms relative to the joint-1 torso.

The later capped knee/ankle and elbow experiments were also rejected after
live testing. They looked correct in the custom idle because that action only
drives joints 19/25 and 3/11. Inherited Mewtwo airborne animations then drove
the newly visible leg children and folded the feet into the body; fall, shield
and attack animations similarly distorted forearm geometry on joints 4/12.
Caps prevent holes, but cannot make an incompatible animation transform
anatomically correct. Keep complete legs on 19/25 and complete arms on 3/11
until every action that drives their children has a Gengar-owned replacement.

Do not fix the spacer mismatch with a short allowlist of visibly broken moves.
An audit of Gengar's remaining native references found joint-2 rotation tracks
throughout the donor action surface, including attacks, damage, movement, item
and menu states. Generate a complete Gengar-owned bank from the canonical
Mewtwo file table, preserve native timing and all valid limb-root motion, and
lock joint 2 to Gengar's bind rotation and translation in every file. Enforce
the boundary by rejecting any
`File.MTWO_` reference in `main.asm`.

Owning every animation file is not enough if a custom file omits newly visible
descendants. The first 19–21/25–27 leg build normalized all donor-derived files,
but `IDLE_CUSTOM` and `IDLE_CUSTOM_CSS` only contained tracks for 0, 1, 3, 11,
19, and 25. The CSS path consequently folded the visible feet. Rebuild custom
FigaTrees with explicit constant bind tracks for 20, 21, 26, and 27 whenever
those structural joints gain geometry; validate this invariant separately from
the donor-bank generator.

Once the legs are split, do not retain the old custom idle motion on 19/25.
Those hip tracks were authored for one-piece rigid legs and tuck the entire new
descendant chain under the body. For CSS/gameplay idle, replace all six visible
leg tracks (19–21 and 25–27) with explicit Gengar bind tracks; preserve the
custom torso and arm motion independently.

FigaTree damping must use the target model's bind orientation as its center.
The first articulated-leg pass damped excursions around each donor track's
first value, preserving absolute Mewtwo knee/foot rotations near 700–1,000
angle units. This shortened the legs at rest and folded the feet in air. Give
visible leg children neutral descriptor rotations and scale every donor key,
including the first, around that Gengar-local center.

The Stadium source leg is extremely compressed: its geometry extends only
about 12.6 source units below the hip. Lengthen both complete legs as one
continuous deformation anchored at the exact hip boundary. Moving individual
child joints opens or corrupts the internal seams; deforming the whole leg
preserves every shared vertex.

Do not equate Stadium leg bone ownership with anatomical sections. Bones 5–9
and 10–14 each influence triangles spanning nearly the full leg height, so
mapping individual source bones to upper/lower/foot creates interleaved hanging
strips. First identify the side from the source bone family, then assign whole
triangles by geometric height bands. A later geometric-band experiment removed
those strips but produced the same live CSS and double-jump corruption, proving
the remaining fault was the child runtime/DObj transform contract rather than
the cut topology. Keep complete legs on 19/25 for the production model.

### Multi-jump patching

Kirby's jump selector uses actions `0xDF-0xE3`; current Gengar uses that range
for Shadow Ball. Attempts to patch setup/selection hooks caused wrong actions,
teleporting, uncontrolled movement and crashes, then still failed to grant the
required jumps. Do not retry without live traces of action ID, jumps used,
maximum jumps and next selected action for both a known-good jumper and
Gengar. Resolve the action-ID conflict before changing shared jump logic.

### Emulator overclaiming

Reaching CSS, an exit code of zero, or a screenshot of Gengar high in the air
does not prove match spawn, a move, or multiple jumps. Inspect every transition
and require user confirmation for gameplay claims.

## Stop conditions for future agents

- Do not treat assembly or a ROM build as runtime proof.
- Do not split a continuous visible surface across independently moving rigid
  joints without caps or intentional overlap.
- Do not let Blender use skinning that the runtime representation cannot emit.
- Preserve the six-island ownership, cut-loop counts and geometric sockets
  unless a replacement design supplies equivalent closure guarantees.
- Do not weaken shared validation to accept malformed character data.
- Do not add a second speculative fix before observing the first change live.
- After repeated equivalent failures, revert to the last proven gate and
  record the finding here instead of accumulating another active prototype.
- Never reuse a fighter ID, ROM hash or screenshot from an older build.
