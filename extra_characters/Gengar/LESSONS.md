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
