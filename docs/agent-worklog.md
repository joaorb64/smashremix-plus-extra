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

Recorded eight new fighters in user order: Scorpion, Sub-Zero, Dr. Mundo,
NBA Hangtime Dennis Rodman, Zangief, Cú Chulainn, Achilles, and Ludwig von Mises.
Preserved the complete Cú Chulainn ranked table and design notes in
docs/cu-chulainn-concept.md. Achilles's damage-based strength/anger, spear charge,
shield reflection, and Marth-inspired A-attack direction are recorded.

Iconic moves/taunts/audio are required identity work. Scorpion's Neutral B must
be the spear pull with his signature callout; Sub-Zero must shoot ice. Pending
signature moves are not represented as completed donor defaults.

## Active first passes

- Scorpion subagent owns its package, scripts, tests, and docs. A low-poly
  Mortal Kombat Gold source page was found, but archive download encounters a
  Cloudflare browser challenge; local browser use is disabled. Proceeding with
  a clearly labeled original temporary ninja mesh and an eventual source-import
  route. Parent granted the first heavy-work turn.
- Sub-Zero subagent owns its separate package, scripts, tests, and docs. A
  PSP Mortal Kombat Unchained source page was found, with the same archive-access
  issue. Preparing a clearly labeled original temporary ninja baseline while
  waiting for Scorpion to release the heavy turn.
- Parent owns roster/design notes, shared integration/commits, and source
  research for the remaining six. No site challenge or browser setting is
  bypassed. A source page is not evidence that its model has been obtained.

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

Finish and verify the first two editable, native-compatible candidates, then
continue down the new-character list. Preserve clear source/proxy labels and
distinguish pending iconic mechanics from inherited baseline behavior. Keep
expensive programs serialized. Existing-fighter fixes remain in their priority
file; Gengar's extra red Lick structure is a concrete visual bug, while who should
move upward needs clarification before that separate change.

For each implemented task, add changed files, verification, source commit,
remaining manual checks, and the next action here. Keep verbose logs and
build evidence under ignored artifacts.
