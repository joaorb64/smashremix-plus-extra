# Ludwig von Mises first-pass validation

2026-11-25. Original portrait-referenced suited-figure baseline. The corrected
native source/export, eight focused checks, scoped assembly and independent
captured-ROM integrity checks pass. Custom combat and live gameplay remain
pending/unobserved.

## Source and identity

The existing [source scout](mises-source-scout.md) was read. No usable full-body
mesh was acquired; paid print busts and blocked listings were not fetched.
The actual historical reference was inspected locally before geometry authoring:

- [Margit von Mises memoir, illustrations](https://mises.org/online-book/my-years-ludwig-von-mises/illustrations).
- [The final favorite portrait](https://cdn.mises.org/publication/151668/en/pg131_2.gif),
  636×447 GIF, 247,859 bytes; local original and PNG inspection copy remain in
  ignored `artifacts/mises/source`.
- Verified original SHA-256:
  `e43e93bf242b576a43440a21c5a27048ac3bbf2c5dfeceb3991b036251f80bc7`.
- Credit: Margit von Mises memoir hosted by the Mises Institute; the caption
  does not name this photograph's photographer. No name was guessed.

The model uses original sculpted geometry and solid-color materials. The
inspected reference guides receding/combed-back light hair, prominent nose,
older face and formal suit/white collar/dark tie. No reference photograph is
mapped onto the face, and no scan, game rip or downloaded bust is claimed.
Exact likeness, colors and proportions remain a deliberately rough reversible
interpretation. The book is newly authored, plain and visual only; it was not
extracted from the portrait.

The native Falcon main/model pair provides the verified 26-joint skeleton,
resource ABI and temporary compatibility behavior. Each owned pipeline helper
passes explicit source/profile/native inputs, preserving other character
defaults. The source scene, idle binding, exports, package config and resource
hooks are character-owned.

## Gameplay scope

The user supplied no custom combat kit. Basic combat, movement, recovery,
throws and effects retain native Falcon behavior. Original custom attacks,
taunts, acting and book mechanics remain design choices for later passes.
No canonical Mises fighting moves or implemented book attack are claimed.
Six costume slots share the first-pass skin; voices are muted and the
announcer is the generic extra-character placeholder.

## Evidence and manual gates

The corrected export and all refreshed identity/body/profile previews are in
`artifacts/mises/exports/20261125-223947-637666/`.

- Editable scene: `mises.blend`, 137,823 bytes.
- Corrected scene SHA-256: `8d07d7914f84b87a23de3d1600ef26c3a91c441e97640b71b53c1d4037489bb8`.
- Exported triangles: 1,249, including the separate original 48-triangle book.
- Native model: 75,368 bytes; main: 2,000 bytes; owned idle: 956 bytes.
- Compact committed export manifest: 2,766 bytes; full packed per-vertex
  evidence remains in ignored staging.

A bounded saved-scene correction shortened the original pointed nose, using a
sloped bridge and a blunt tip. The editor identified only the old five nose
vertices/four triangles and replaced them with twelve vertices/twenty triangles.
It asserted that all other body geometry, group weights, material assignments, book,
native rig and idle assignment were preserved. The original scene/art and
superseded build remain in ignored evidence. The source generator now shares
the corrected shape, without regenerating the canonical scene. All face,
profile, body, portrait and stock art were refreshed from the corrected source.

Eight focused checks cover complete source/export hashes, native contract and
pointer chains, actual book ownership and original surface provenance, native
stock palette, short/blunt nose geometry, corrupt-stage refusal, interrupted
replacement rollback, and compact manifest retention of staging evidence. Run:

```powershell
& .venv\Scripts\python.exe -m unittest tests.test_mises_package -v
```

The reviewed source preview is an acceptable deliberately rough first pass.
Face likeness, hair/ear detail, joint shaping, formal posture and animation
acting need further refinement. Selection/spawn, movement, shielding/hurt,
throws, book clipping, native effects, respawn and portrait/stock readability
remain unobserved. The user operates the emulator manually.

## Final corrected scoped build

The direct current-host command passed in 115.5 seconds:

```powershell
& .\scripts\build-mises.ps1 -SkipExport -TimeoutMinutes 12
```

Final capture: `artifacts/mises/builds/20261125-224029-966/` contains the
corrected ROM, matching assembly symbols, output/appender/assembly logs,
`build.json` and independently generated `verify.json`. Its fresh assembly
identifies `MISES`, fighter ID `0x4D`.

- ROM: `ssb64asm_extra.z64`, 65,536,000 bytes.
- ROM SHA-256: `c3087bdba1c08b801a86fa7d28eaf2c2f8d93541104ac3aaf1234535839f229f`.
- Symbols SHA-256: `77caf8b5ea733ec8c6bf79cee6505c0f5dbfd38e17f1d53ae05a1a156db7d450`.
- CIC-6103 CRC: `0003652C / 75257FFF`, independently recalculated and matched.
- Corrected model SHA-256: `4b739c76422fe8a692bfd6d42dff1d19cabc60eba890068077c4982497d77edb`.

`scripts/mises/check_build.py` confirms the captured ROM matches its manifest
and character log, and pins the current matched corrected source/model/idle
and compact export-manifest hashes in the capture. It rejects superseded
captures. The existing common boot audit checks the USA bootcode, entry point,
loader hook, Expansion Pak DMA bounds and custom-heap pointer with explicit
ROM/symbol paths; it uses no other fighter's move/package defaults. Canonical
InputDelay remained unchanged. Heavy phases used one existing lease at a time,
two threads and below-normal priority. The slot was explicitly released after
verification. No emulator was used.

The earlier pointed-nose capture is preserved as superseded evidence and is
not the candidate above. Compilation, previews and boot prerequisites do not
establish successful selection, spawn or combat.

## User-operated gameplay gates

- Select, spawn, respawn, shield and receive hits without missing resources.
- Check face/body orientation, joint seams, ground contact and book clipping.
- Exercise movement, jumps, landings, grabs/throws and inherited native effects.
- Assess portrait/stock readability and record likeness/posture refinements.
- Choose original custom attacks, taunts and acting before implementing their
  mechanics; the current kit remains a compatibility placeholder.
