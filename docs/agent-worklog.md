# Character work log

## Current state

- Date: November 25, 2026.
- Branch: codex/character-consolidation.
- Character consolidation: 60e548c. Gengar working checkpoint: 95817f8.
- Existing-fighter feedback is recorded in CHARACTER_PRIORITIES.md. New fighter
  ideas and build passes go in the separate NEW_CHARACTERS.md list.
- Workflow: simple delegated tasks, disjoint file ownership, one heavy job at
  a time, and saved checkpoints. The earlier launcher/scheduler proposal is
  superseded by the user's preference.

## Latest completed step

Added a separate new-character list and standardized the repeated build process
inside the existing character-development skill. A subagent wrote the reusable
checklist: source/model research, functional baseline, custom moves and major
animations, iterative attack/throw/animation refinement, then presentation polish.
The user will provide new character names and concept notes in their next message;
no names or new character packages have been invented.

## Existing character notes

Recorded the Gengar Lick visual issue, upward-movement idea, movement polish,
and punch direction; four NFL Blitz team jerseys; Boris A-attack concerns and
kick idea; and Skellington's curled-hill entrance concept. An independent
read-only subagent checked that the notes preserve uncertain ideas and do not
invent extra specifications.

Checked extra_characters/Skellington/audio_sources.json: battle voice clips
come from Kingdom Hearts (PS2); the name announcement uses synthetic Microsoft
Mark speech. No voice replacement was requested.

No character assets or gameplay were changed in this step.

## Next action

Record the incoming character names and ideas in NEW_CHARACTERS.md, then delegate
independent source searches and first-pass character work. Search for a model
before building from scratch; use reversible defaults and retain source credits.
Keep expensive programs serialized. Existing-fighter fixes remain in their
priority file; Gengar's extra red Lick structure is a concrete visual bug, while
who should move upward needs clarification before that separate change.

For each implemented task, add changed files, verification, source commit,
remaining manual checks, and the next action here. Keep verbose logs and
build evidence under ignored artifacts.
