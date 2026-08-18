# Gengar CSS model and animation workflow

This is the reproducible path for changing Gengar's CSS model without
reintroducing the crash on the bonus `+` slot.

## Safe model contract

Keep the runtime-proven `5474 / D874` character container. Do not replace it
with the rejected GoldenEditor `52AC / BDAC` export: that file contained
recursive display lists and crashed Project64 when the real Gengar slot loaded.

| Control | Engine representation | Command |
|---|---|---|
| body | ordinary model part 0 | animation keys |
| open eyes | body part 0 + empty eyelid variant 0 | `A0600000` |
| closed eyelids | special part `0x0C`, overlay variant 1 | `A0600001` |

Open-eye geometry remains in body part 0 so P2/CPU panels still have eyes when
they do not execute P1's menu command stream. Captain's existing special-part
table controls the eyelid overlay: variant 0 is empty and variant 1 is closed.
These are not fabricated Room0E/Room0F ordinary parts. The low command bits are
a real variant index; `0x7FFFF` is not a safe universal hide value.

## Rebuild the model patch

From the repository root:

```powershell
python .\scripts\restore_gengar_git_baseline.py
python .\scripts\patch_gengar_embedded_textures.py
python .\scripts\audit_gengar_display_lists.py .\extra_characters\Gengar\character.bin 0x5474
```

The patcher has an exact baseline-hash guard. It removes the tongue, keeps the
proven body-eye triangles, vertically corrects and enlarges their original CI8
artwork, installs an empty-open/closed-lid overlay pair in the existing part
`0x0C` variant slots, rebuilds the relocation chain, and rejects invalid or
cyclic calls. After editing eye colors, UVs, eyelid shape, or vertex placement,
rerun all three commands.

## Rebuild the 90-frame body animation

```powershell
python .\scripts\create_gengar_css_animation_obj.py
python .\scripts\create_gengar_ge_rom.py
powershell -ExecutionPolicy Bypass -File .\scripts\launch_goldeditor.ps1
```

The first command writes
`artifacts/agent-workflow/gengar-css-body-loop.obj`, retains the accepted
26-joint hierarchy, and keys part 0 only. Frames 0 and 89 are neutral; the
middle reaches a 1.5%-of-height lift, about one degree of rock, and 1.01 scale.

In GoldenEditor, actually use **Choose ROM**; changing its visible path field
does not reload the ROM. Open Captain Falcon in Model Editor, import the file
with **Import Animation Obj**, then export **Animation Bin** to
`extra_characters/Gengar/animations/CSS.bin`. Sparse keys are intentional:
part 0 carries the motion, while parts 1 and 12 only need frame-zero bind
identity. The known-good output is 908 bytes, SHA-256
`F55B5BA7C091D4BD13EC206DC32F63143201D029F8C0092CE34FBE7B6BC68E20`.

`main.asm` assigns menu action 0 to CSS.bin. Its independent blink stream uses
open eyes through frame 47, closed eyes for frames 48-50, and open eyes through
frame 89.

## Add more states or joints

For another face state, first create a genuine extra reference in special part
`0x0C`, inspect the resulting table, and use its actual variant index. Never
guess command words. Extend the hash-guarded patcher only after the container
passes the display-list audit.

For another moving joint, preserve the same 26-joint order, add sparse keys for
that existing part to the OBJ generator, and recompile CSS.bin. Add one joint
at a time. Variants control geometry visibility; animation keys independently
control translation, rotation, and scale.

## Validation gates

1. Build the focused Gengar ROM.
2. Require zero invalid display-list targets and zero cycles.
3. Enter the actual bonus `+`; verify the `GENGAR` nameplate, visible model,
   and a responsive Project64 process for several complete loops.
4. Inspect screenshots. A neighboring character or automation exit code is not
   evidence that Gengar loaded.
5. Start a VS match separately and inspect the spawned fighter before claiming
   gameplay success.
6. Record exact hashes and evidence paths in `STATUS.md`.

If Project64 exits as Gengar begins loading, diagnose the model resource first.
More heap can fix allocation overflow, but cannot repair recursion or invalid
variant pointers.

## What failed, and why

- Replacing the proven container with GoldenEditor's `52AC / BDAC` 26-room
  export produced recursive display-list calls. GoldenEditor ended with stack
  overflow/access violation, and Project64 exited as the real `+` slot loaded.
  Do not promote an editor export merely because it can be reopened.
- Enlarging the CSS heap removed an allocation diagnostic but did not repair
  malformed display lists. Heap workarounds must not be used as model-integrity
  fixes.
- Treating `0x7FFFF` as a universal hide sentinel was wrong. Model commands
  select real variants owned by the part table; derive indices from the actual
  resource.
- Removing body-eye triangles before proving the special face part rendered on
  every player panel created literal holes. The red P1 panel initially made
  those holes look like red eyes. Always inspect the same model against a gray
  CPU/P2 panel or another neutral background.
- Procedural eye redraws and global UV remaps distorted the face. One attempt
  folded both eyes together with `abs(x)`; another produced black polygons.
  The accepted result preserves the original mesh, normals, UVs, palette, and
  artwork, changing only vertical orientation and uniform artwork scale.
- Automated CSS navigation sometimes landed on a neighboring bonus character.
  A successful process or screenshot is not evidence unless the frame visibly
  says `GENGAR` and shows Gengar in the actual bonus panel.
- The VS helper can miss title-screen input and time out while Project64 remains
  healthy. Separate harness/input failures from emulator/model crashes.

## What worked

- Start from the exact runtime-proven `5474 / D874` main/character pair and
  make a narrow, deterministic, hash-guarded binary patch.
- Keep open eyes in body Part00 so P1, P2, and CPU panels always render them.
  Use Captain's real special part `0x0C`: variant 0 is an empty eyelid overlay
  and variant 1 supplies closed lids.
- Keep body animation and model-part commands independent: CSS.bin owns the
  subtle joint motion; `CSS_LOOP` owns the three-frame blink timing.
- Audit the relocated resource after every patch and require zero invalid
  targets and zero cycles before launching Project64.
- Rebuild a fresh focused ROM, use its newly reported fighter ID, restart the
  emulator, and validate the exact Gengar panel visually.
