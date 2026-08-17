# Gengar status

Last updated: 2026-08-16

## Current baseline

Gengar now has a custom low-poly visual model that loads reliably on the VS
character-select screen. It uses the exact verified container structure from
the stable visual blockout; polish is applied by changing vertex coordinates
in place without regenerating hierarchy, display-list topology, pointers, or
relocation tables.

- Base action ABI: Captain Falcon
- Visual container: verified Gengar blockout pair
- Main offsets: `0164 / 0000`
- Character offsets: `1054 / 7654`
- `character.bin` size: 43,744 bytes
- Character relocation chains: 503 entries at `0x1054`, 4 at `0x7654`
- Character compression level: 0
- CSS bonus order: Gengar is index 0 in `CharacterSelect.bonus_chars`
- Build selection: always discover the fighter ID from the current
  `output.log`; IDs change with build composition

The current CSS model has a purple spiked silhouette, broad angular red eyes,
and a white grin. The package also contains Mewtwo-inspired attacks and
specials plus six decaying aerial jumps, but gameplay remains unverified.

## Verified

- The focused Gengar ROM builds successfully.
- A clean Project64 process boots through the Remix notice to Mode Select.
- The script can enter VS setup and reach character select without manual
  input.
- Gengar loads, animates/rotates, and remains responsive on character select.
- Two consecutive clean emulator launches loaded and visually confirmed the
  current Gengar model.
- Container-preserving visual edits do not reproduce the former
  character-select crash.

Reference captures:

- `artifacts/gengar-css-clean-run-8.png`
- `artifacts/gengar-css-clean-run-9.png`

## Project64 interaction

For the complete Gengar CSS check, run from the repository root:

```powershell
& .\scripts\launch_gengar_css.ps1
```

The launcher performs the required workflow:

1. Stops every existing `Project64` process so an orphan cannot steal focus.
2. Launches `ssb64asm_extra.z64` in a clean Project64 instance.
3. Waits for the initial title sequence and sends the two required Start
   inputs around the Remix notice.
4. Selects VS Mode, enters VS Start, and opens character select.
5. Moves P1's token to the bonus bookend.
6. Captures the player panel and checks for Gengar's purple model; it corrects
   the final analog cursor position if the first pulse lands on an adjacent
   character.
7. Writes `artifacts/gengar-css-latest.png` and fails if Project64 stops
   responding or Gengar is not detected.

For individual inputs use `scripts/control_project64.ps1`. It first brings
Project64 forward **and clicks inside the emulated framebuffer**, then sends
scan-code input. The click is essential: foregrounding the top-level window
alone does not reliably focus Project64's DirectInput render surface. Short
synthetic inputs sent without that click can be ignored, leaving the title to
enter attract mode and making later inputs appear to crash or navigate
randomly.

Bindings: arrows = analog stick, Enter = Start, X = A, C = B, Z = Z,
A = L, S = R, and Home/End/PageDown/Delete = C buttons.

Capture and inspect transitions before sending another input. Character-select
movement is analog and frame-polled, not a discrete grid; one-millisecond
pulses can be missed and long blind pulses can overshoot. On the bonus bookend,
holding Z/R cycles backward/forward through `bonus_chars`.

## Not yet verified

- Entering or playing a VS match; the known versus-mode crash is explicitly
  outside the completed CSS visual milestone
- Correct-current-ID spawn in a live match after a fresh focused build
- Walking, running, normals, aerials, grabs, throws, damage, death, and respawn
- All six aerial jumps and their height decay
- Neutral special charge/release, up special, and down special
- Release ROM rebuilt after all focused testing is removed

Do not describe Gengar as playable until the gameplay checks pass.

## Next action

Keep the current model/container pair fixed while diagnosing the separate VS
match crash. Use the fighter ID from the new build's `output.log`, enter a match
with a minimal scoped ROM, and work through the gameplay checklist in
`.codex/skills/develop-smash-remix-character/references/emulator.md`.

## Custom-model boundary

Fully regenerated GoldenEditor containers remain unsafe. They crashed when
Gengar was selected because their hierarchy/runtime metadata did not match the
engine's expectations. The accepted workflow is to preserve the verified
binary layout and patch mapped vertex coordinates only:

- `scripts/map_stable_gengar_vertices.py` maps Blender vertices into the stable
  binary.
- `scripts/polish_stable_gengar_face.py` applies the current face polish and
  validates file size and relocation chains.
- `scripts/restore_verified_gengar_visual.py` is rollback-only; running it
  replaces the polished `character.bin` with the older stable blockout.

Do not patch shared `extra_imports/StaticPart.asm` to hide malformed model data,
and do not replace the active pair with a newly generated GoldenEditor pair
without separately proving its hierarchy, hidden parts, joint mappings,
display lists, and relocation chains.
