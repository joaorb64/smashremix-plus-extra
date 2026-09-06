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
the Blender pose at every game sample and writes tracks for the body and both
arm sockets.

Important timing and loop rules:

- Smash evaluates animation at 60 Hz. The authored Blender action is 30 fps,
  so sample Blender at `game_frame / 2`. Mapping one Blender frame to one game
  frame makes the result play twice as fast.
- Gengar inherits Mewtwo's 200-frame idle-cycle boundary. The 90-frame Blender
  motion occupies game frames 0-180; hold its closing pose through frame 200.
- FigaTree opcode 13 is a relative branch, not a generic `loop` marker. Its
  signed argument is relative to the argument field itself. To return to the
  beginning of a track, write `-(bytes_before_opcode_13 + 2)`. Copying a donor
  value such as `-100` into a larger baked track loops only its final bytes and
  looks exactly like a frozen animation.
- Validate every populated track independently: `opcode_13_argument_address +
  signed_argument` must equal that track's pointer-table start address.

`Action.Idle` is the in-match standing animation. Menu action `0x0` is the CSS
idle. Gengar's entry actions `Action.Entry` and `0x006` also use the custom idle
so the first visible pose is consistent. All four references currently point
to `File.GENGAR_ANIM_IDLE_CUSTOM`.

The repeatable workflow is:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' `
  --background '.\extra_characters\Gengar\Gengar_Stadium2_Assets\gengar_runtime_custom_idle.blend' `
  --python '.\scripts\export_gengar_action_figatree.py' -- `
  'GENGAR_IDLE.001' '.\extra_characters\Gengar\animations\IDLE_CUSTOM.bin'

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
