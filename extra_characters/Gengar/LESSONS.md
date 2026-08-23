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

The body-plus-jab-arm experiments found useful Mewtwo joint mappings, but
reconstructed materials inherited unsafe render state and the candidates were
not production-ready. Full articulation is a new architecture project, not a
small extension of the rigid milestone.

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
- Do not weaken shared validation to accept malformed character data.
- Do not add a second speculative fix before observing the first change live.
- After repeated equivalent failures, revert to the last proven gate and
  record the finding here instead of accumulating another active prototype.
- Never reuse a fighter ID, ROM hash or screenshot from an older build.
