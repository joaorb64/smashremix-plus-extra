# New character list

New fighter ideas and build progress go here. Fixes and refinements for existing
fighters stay in [CHARACTER_PRIORITIES.md](CHARACTER_PRIORITIES.md).

## Characters to build

Use the most recognizable moves, taunts, sounds, and presentation for each
character. Signature mechanics are core requirements, not optional polish.
The list below follows the user's order. Research and independent first passes
may proceed in parallel while heavy programs take turns.

### Scorpion

- Must have **Neutral B spear/rope pull** with the iconic **"Get over here!" /
  "Come here!"** callout. Find the authentic line; the user is not insisting on
  one wording from memory.
- Favor the recognizable classic ninja identity and signature attacks/taunts.
- Current pass: model/source research and first baseline delegated.
- Model candidate: [Mortal Kombat Gold Scorpion](https://models.spriters-resource.com/dreamcast/mortalkombatgold/asset/347930/).

### Sub-Zero

- Must **shoot ice**. Neutral B ice projectile is the recorded first-pass input
  choice; preserve recognizable freeze/ice identity.
- Choose other iconic attacks and taunts rather than generic donor behavior.
- Current pass: model/source research and first baseline delegated.

### Dr. Mundo

- Build the League of Legends character, with his most iconic mechanics,
  attacks, personality, and taunts. Research his kit before assigning inputs.
- No further custom moves were specified; choose reversible first-pass defaults
  faithful to the character and record them.
- Current pass: source/model research.

### Dennis Rodman — NBA Hangtime

- Preserve **NBA Hangtime's Rodman** identity and exaggerated basketball feel.
  Research recognizable dunks, basketball attacks, animation, audio, and taunts.
- Check what the game actually supplies before calling any asset a 3D extraction.
  If another Rodman/game model is used, record the actual source and the Hangtime
  adaptation separately.
- Current pass: source/model research.

### Zangief

- Prioritize his iconic wrestling/grappling identity, including the spinning
  piledriver and lariat direction. Verify source moves and presentation before
  finalizing Smash inputs.
- Current pass: source/model research.

### Cú Chulainn

- Mythological Irish hero; user spellings included "Cu Chulainn" and
  "Cu Chailainn." Preserve the weapon-rich concept rather than assuming an
  unrelated same-name character.
- User supplied a ranked 17-option weapon/move table and a **Down B mounted
  chariot charge** concept. Full notes and scores are preserved in
  [Cú Chulainn's concept notes](docs/cu-chulainn-concept.md).
- Strongest ranked directions: Gáe Bulg spear launch, bronze hurley swing with
  sweet spot/reflection, razor shield sweep, and rising Crúadín sword cut.
  These rankings do not assign every option to a fixed input.
- Current pass: source/model research. Check suitable mythological game models
  and retain the actual game/design provenance.

### Achilles

- Spear and shield; relatively straightforward attacks.
- **Gets stronger as his damage increases.** Show growing anger visually,
  such as becoming redder. Exact scaling and thresholds are first-pass tuning.
- **Down B:** shield projectile reflection.
- **Neutral B:** charging spear strike. Charge details can be tuned during play.
- **A moves:** similar in feel to Marth's Melee attacks, adapted to Achilles's
  spear rather than treated as a requirement to copy sword geometry.
- Current pass: source/model research. The requested hero is mythological
  Achilles, not an unrelated character sharing the name.

### Ludwig von Mises

- Build Ludwig von Mises, the economist. No move-specific notes were supplied.
- Research a recognizable appearance/model starting point. Establish the
  baseline; record any proposed original attacks or taunts as design choices,
  since he has no supplied canonical fighting-game moveset.
- Current pass: source/model research.

## How to work this list

When the user adds a character, record their ideas faithfully and start with
asset research and a functional first pass. A fully specified moveset is not
required to begin. Make reasonable, reversible choices, label placeholders,
and keep enough notes for another agent or a new chat to continue.

Follow the [new-character checklist](.codex/skills/develop-smash-remix-character/references/new-character.md):
find source assets, build a functional fighter, add custom moves and major
animations, refine specials/A attacks/throws/motion, then polish presentation.
Repeat passes where useful. The user adds their own fix priorities after playing.

Search the web for a starting model first, especially
[The Models Resource](https://models.spriters-resource.com/). Check related game
assets, textures, animations, and [voice/sound sources](https://sounds.spriters-resource.com/)
when useful. Extraction from locally available game files is another route.
Record actual source links and credits; do not call an approximation an exact rip.

Delegate independent character tasks to subagents. Source searches and separate
edits can run in parallel; expensive local programs take turns. Keep all fighter
packages in this repository and preserve their distinct source and export data.
Use the user's stated order, or list order when none is supplied.

For each real character entry, keep the user's concept, selected source links,
current pass, and next step. No elaborate tracking format is needed. Save shared
progress in [the work log](docs/agent-worklog.md).
