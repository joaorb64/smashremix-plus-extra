# Gengar status

Last updated: 2026-08-16

## Current baseline

Gengar is a gameplay-first vertical slice using a matched native Dedede
`main.bin` and `character.bin`. This deliberately displays Dedede: the custom
GoldenEditor model is research material and is not part of the shippable
package because it crashes during fighter load.

- Base action ABI: Captain Falcon
- Model/animation container: native Smash Remix Dedede
- Main offsets: `026C / 0000`
- Character offsets: `0008 / 3FFFC`
- Costumes: six valid Dedede donor costumes
- Shared runtime files modified: none
- Build selection: always discover the fighter ID from the current
  `output.log`; IDs change with build composition

The package contains Mewtwo-inspired attacks and specials plus six decaying
aerial jumps. A successful build does not prove that those actions work in a
match.

## Verified

- A scoped Gengar package build has completed successfully.
- The clean scoped ROM boots through the Remix disclaimer to Mode Select in
  Project64 with no temporary harness.
- Gengar registers in the character table and appears in character select.
- Project64 can be driven with scan-code input using the repository workflow
  skill at `.codex/skills/develop-smash-remix-character`.
- Native Dedede donor files avoid the imported model's relocation and
  hidden-part crashes.

## Not yet verified

- Correct-current-ID spawn in a live VS match after a fresh scoped build
- Walking, running, normals, aerials, grabs, throws, damage, death, and respawn
- All six aerial jumps and their height decay
- Neutral special charge/release, up special, and down special
- Release ROM rebuilt after all temporary testing is removed

Do not describe Gengar as playable until these checks pass in the emulator.

## Next action

1. Run the skill's `build-character.ps1 -Character Gengar`.
2. Use the reported fighter ID; do not copy an ID from this document.
3. Launch the freshly built ROM with `project64.ps1 launch`.
4. Enter a match and exercise the checklist in the skill's
   `references/emulator.md`.
5. Record the result and rebuild once more with no temporary harness.

## Custom-model boundary

The preserved custom model experiments are intentionally outside this minimal
package. The last useful diagnosis was a hidden/withheld-part metadata mismatch
inside `ftMainUpdateHiddenPartID` (`0x800E6BA8`). Future visual work must produce
a matched main/model pair covering hidden-part roots, parent/joint mappings,
hurtboxes, shield pose, and relocation chains. Do not patch shared
`extra_imports/StaticPart.asm` to hide malformed model data.

The detailed build, emulator, GoldenEditor, and crash-triage lessons live in
the repository skill so agents do not have to reconstruct them from this file.
