# Boris throws and presentation polish

The saved source now owns a two-handed forward shove and an awkward rear toss,
with a low reaching grab and pull into a held grip. Forward throw deals 9%,
releases on tick 13 and recovers through tick 34. Back throw deals 11%, releases
on tick 20 and recovers through tick 42. The shove launches at 32 degrees
(growth 70 / base 45); the toss launches backward at 45 degrees (80 / 55).
These are first-pass tuning, pending the user's manual gameplay assessment.

`BORIS_GRAB`, `BORIS_GRAB_PULL`, `BORIS_THROW_F` and `BORIS_THROW_B` are editable
Actions in `extra_characters/Boris/boris.blend`. `CATCH_ON/OFF` and `RELEASE`
markers own runtime event timing. Builds export the saved Actions and
`lifecycle_data.asm` together. Native CatchWait has no motion descriptor and
holds Pull's final pose; the extra `BORIS_GRAB_WAIT` Action is an unbound
authoring reference. It is deliberately not installed via an invalid shared
descriptor edit.

The native grab search opens on ticks 6–9, centered on hand.R, radius 160.
Native capture, throw input, release, damage, interruption and collision remain
in charge. Throw physics uses native ground friction instead of Falcon's hidden
translation lunge. All grabs and throws use ordinary bare hands, preserving the
selected gun for immediate restoration after the action.

Captured opponents follow the existing item-heavy DObj. The source bone remains
immutable with its original name/rest transform. The exporter samples the
midpoint of both authored wrists and emits native local-coordinate tables.
The Boris-only branch at the native capture matrix query interpolates those
samples onto that runtime DObj. Other fighters follow the native path; no
missing-resource null checks are introduced. The native capture/throw semantics
were checked against [the matching decompilation](https://github.com/VetriTheRetri/ssb-decomp-re/tree/main/src/ft/ftcommon),
with relevant reference files retained in ignored local evidence.

The existing action-change hook passes the previous status through both Boris
callback layers. Exiting any grab/throw state restores the carry joint's exact
profile rest translation, including on damage, breakout and falls. Transitions
within the capture sequence retain the current sample. This prevents a held
opponent's position from leaking into a later heavy-item action.

Presentation now includes:

- BORIS name art for character select, single player and boss introductions.
- A model-rendered 32px portrait and selection flash, plus progress/boss icons.
- A hand-authored 16px CI4 stock portrait with his round glasses, swept hair and
  checked shirt. Six native costume palette entries resolve to this icon;
  the D-pad indicator uses the same art. The icon is exported through the
  validated native sprite pointer graph, alongside the model.
- A glasses-adjusting stage entrance without Falcon's vehicle. Its local
  callback uses the native appear update and final spawn/facing restoration,
  without hidden TransN movement. It uses Boris's existing dedicated E0/E1
  entry slots; generic Entry shares Idle's descriptor and is left unchanged.
- A glasses/fist selection reaction, three result poses (flex, glasses adjust,
  raised fist) and a restrained looping loser clap. These replace the inherited
  menu animations and Falcon voice scripts.
- The supplied “I am invincible!” voice replaces the “Bonus Character” selection
  and results call. A dedicated spoken “Boris!” recording and bespoke victory
  music remain optional future assets; neither was synthesized.

The stock source is `stock_icon.png`; UI sources are ordinary package PNGs.
`scripts/boris/create_identity_art.py` records the UI authoring operation, using
the actual rendered model and existing game glyphs. `create_lifecycle_actions.py`
records motion authoring. Neither authoring script runs during routine builds.
The normal build hashes all PNG inputs; the exporter separately guards the
stock image against edits during model export.

Original meshes, materials, packed textures, rig/rest data and every previous
Action are fingerprinted and preserved. Upright gun poses, weapon tuning,
Klobb's intentional scatter, low A attacks, keyboard Up B and slimmer waist
remain intact. Native InputDelay remains canonical.

Evidence, including the pre-pass source, authoring fingerprints, low-resolution
renders, source checks, build attempts and matching-ROM checks, is retained
under `artifacts/boris/identity-throws/` and excluded from Git. Heavy jobs use the
shared exclusive `smashremix-heavy.lock`, BelowNormal priority, two CPUs, two
Blender threads, and releases between phases/suites. Other character tasks were
notified and their processes left untouched. No emulator is operated.

Offline verification and final build identity are recorded in that directory's
`checks.json` and `final-verification.json`. Live gameplay and actual N64 UI
composition remain unverified until the user tests the delivered ROM.

## Verified candidate — 2026-11-24

ROM: `artifacts/boris/builds/20261125-021547-678-Boris/Boris.z64`.
SHA256: `484507ECA7B5B5E0D2D5350B78ECE96807B5478C33456FE811B3DC9D80F9A4CF`.
Matching symbols are `symbols.log` in that immutable build directory.

Passed 21 focused Python checks and 160 compiled-ROM checks across fourteen
suites. The compiled checks execute actual native throw release and entry
completion for both facings, verify all menu resources and exact CSS image
bytes, decode every native stock palette, exercise fractional/clamped carry
samples, and test carry cleanup across normal and interrupted state changes.
The existing gun, projectile, display, movement, knife and melee suites pass.

Five Blender suites passed for this saved source. Lifecycle and firing were
rerun against the final export. The three already-passed polish, melee and
model suites were reused after proving identical `.blend`, stock source,
relevant exporter code and all pose/model outputs. The only generated change
between those validations and the final export is `lifecycle_data.asm`, which
was freshly validated. This avoided redundant heavy work during another
task's live diagnosis. `checks.json` records each fresh/reused result and the
two manifests used for the reuse proof.

The final package contains 98 matched outputs. Every prior animation remains
byte-identical; only `character.bin` changes among the previous 87 outputs,
and that change is confined to the stock sprite and its palettes. The model
is 255,688 bytes, within the 256,000-byte working budget. ROM/symbol/source/
package hashes, the CIC-6103 checksum and canonical native InputDelay were
checked in `final-verification.json`. No emulator was operated for Boris.
