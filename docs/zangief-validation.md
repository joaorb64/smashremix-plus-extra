# Zangief first-pass validation

Date: 2026-11-25. This is an acquired-model/native-rig baseline. Spinning
Piledriver and Double Lariat remain unimplemented. Existing native Falcon
combat, movement and recovery are temporary; no live gameplay was observed.

## Source and package

Source: [CadNav model 22670](https://www.cadnav.com/3d-models/model-22670.html).
The actual OBJ/MTL/BMP archive was acquired and hashed before conversion.
Original game/platform/revision and original ripper are unverified. Credit:
CadNav.com. `scripts/zangief/source-lock.json` pins the original inputs.

The editable `extra_characters/Zangief/zangief.blend` contains the acquired
mesh, four packed reduced skins, a verified native 26-joint rig, and the owned
idle Action. Source fitting/reduction is a one-time step; routine exports
preserve that scene. The native contract and all dependency lists are passed
explicitly to existing helpers, preserving other character pipelines.

- Original triangles: 14,526; reduced: 1,670; native seam caps: 224.
- Exported triangles: 1,894; character resource: 125,728 bytes.
- Main: 2,000 bytes; idle: 1,100 bytes; each RGBA16 skin: 4 KiB.
- Scene SHA-256: `d1fc7c7480b474b3776e7ef20684b8920d89d3a1a97807655e74b1c90d6cd2bf`.
- Export/previews: `artifacts/zangief/exports/20261125-221335-053538`.
- Six focused tests passed with `python -m unittest tests.test_zangief_package -v`.

Preview inspection found recognizable acquired Zangief geometry, red trunks,
boots and intact limb fitting. Face/skin detail and joint shaping need a later
refinement pass. The source UV integer V offset was normalized before native
EXTEND sampling. The original textures and mesh remain in ignored source
storage. All six costume slots currently use the same skin. Voices are muted;
the announcer is the generic extra-character fallback.

The first appender attempt correctly rejected a 26-color stock icon before
assembly. The owned identity helper now quantizes it to fifteen opaque colors
plus transparency, checked against the actual native CI4 color function.

## Scoped build

The corrected direct current-host invocation passed:

```powershell
& .\scripts\build-zangief.ps1 -SkipExport -TimeoutMinutes 12
```

Capture: `artifacts/zangief/builds/20261125-221648-983/` contains the ROM,
matching assembly symbols, output/appender/assembly logs, `build.json` and
independent `verify.json`. The scoped assembly identifies `ZANGIEF`, fighter
ID `0x4D`.

- ROM: `ssb64asm_extra.z64`, 65,536,000 bytes.
- ROM SHA-256: `1790b9bb01975df3f63eacd98f30fd8bbd243e85bf516daaf58585752115ada1`.
- Symbols SHA-256: `0363662c528e2efda58344b2ea88690a0f9be34dfc85ee2ac0567d5c95cdc364`.
- CIC-6103 CRC: `FFF62EA4 / 076155FE`, independently recalculated and matched.

`scripts/zangief/check_build.py` confirmed the captured ROM matches its build
manifest and its log identifies Zangief. It calls the existing common boot
audit with explicit ROM/symbol paths to verify the USA bootcode, entry point,
native loader hook, Expansion Pak DMA bounds and custom-heap pointer. This
reuses no Blitz move or package defaults. Both heavy phases used the existing
resource helper without nesting, two threads and below-normal priority. The
heavy slot was explicitly released after verification.

Compilation and these offline integrity checks do not establish successful
selection, spawn, animation playback or combat in the emulator.

## User-operated gameplay gates

- Select, spawn, respawn, shield and receive hits without missing resources.
- Check front/back orientations, hands/feet, limb seams and ground contact.
- Walk/run, jump/fall/land, grab/throw, and exercise inherited special effects.
- Confirm portrait/stock readability and note deformation or camera issues.
- Treat the baseline as temporary until actual SPD/lariat mechanics, matching
  animation and heavy-wrestler balance receive their own implementation pass.
