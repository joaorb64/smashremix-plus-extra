# Gengar status

Last updated: 2026-08-16

## Current baseline

Gengar now uses the Pokémon Stadium 2 mesh and its six original textures on
the VS character-select screen. The complete model was imported through
GoldenEditor as a matched main/character resource pair and verified live.

- Base action ABI: Captain Falcon
- Visual container: Pokémon Stadium 2 textured GoldenEditor pair
- Main offsets: `0164 / 0000`
- Character offsets: `5474 / D874`
- `character.bin` size: 70,832 bytes
- Character relocation chains: 612 entries at `0x5474`, 4 at `0xD874`
- Character compression level: 0
- CSS geometry correction: 1.65x scale, 180-degree yaw, Y offset `-400`
- Corrected `character.bin` SHA-256: `4e8dd1eb350a4172d87c83bc699146feb297e9ded8ccc58005de352dc32a29fa`
- CSS bonus order: Gengar is index 0 in `CharacterSelect.bonus_chars`
- Build selection: always discover the fighter ID from the current
  `output.log`; IDs change with build composition

The CSS model retains all 680 Stadium triangles, its six material assignments,
original UVs, and the supplied purple-body, shaded-detail, eye, mouth, and
teeth textures. Gameplay remains unverified.

## Verified

- The focused Gengar ROM builds successfully.
- A clean Project64 process boots through the Remix notice to Mode Select.
- The script can enter VS setup and reach character select without manual
  input.
- Gengar loads and rotates continuously while Project64 remains responsive.
- A clean focused build and clean emulator launch verified the Stadium model
  and all intended face/body texture regions on CSS.
- The corrected model is character-sized, faces forward with intact facial
  geometry, and places its feet directly on the CSS spotlight.

Reference captures:

- `artifacts/gengar-stadium2-css-passing.png`

The conversion and import procedure is documented in
`STADIUM2_MODEL_INTEGRATION.md`.

The post-import presentation correction is reproducible with
`scripts/adjust_gengar_css_geometry.py`. It is guarded by the SHA-256 of the
verified GoldenEditor binary and patches the complete 1,262-record Stadium
vertex stream. Transforming only the 1,210 exact SMD-coordinate matches leaves
52 seam vertices behind and visibly tears the eyes and mouth.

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

Keep the verified Stadium CSS pair fixed while diagnosing the separate VS
match crash. Use the fighter ID from each new focused build.

## Custom-model boundary

Earlier regenerated GoldenEditor containers were unsafe. The Stadium pair is
the first complete textured regeneration validated on CSS; preserve its two
binaries, dependency lists, and offsets as one unit. The older blockout tools
remain rollback/research-only:

- `scripts/map_stable_gengar_vertices.py` maps Blender vertices into the stable
  binary.
- `scripts/polish_stable_gengar_face.py` applies the current face polish and
  validates file size and relocation chains.
- `scripts/restore_verified_gengar_visual.py` is rollback-only; running it
  replaces the polished `character.bin` with the older stable blockout.

Do not patch shared `extra_imports/StaticPart.asm` to hide malformed model data.
