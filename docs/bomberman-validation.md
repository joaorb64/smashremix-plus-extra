# Bomberman validation checkpoint

December 6, 2026. This checkpoint records a **rejected offline capture**. It is
not a gameplay handoff. The coordinator is fixing the owned menu producer and
Main relocation-chain head, then will export and assemble a fresh matched set.

The rejected capture is
`artifacts/bomberman/builds/20261206-170903-269086`, fighter ID **0x4D**.
Its immutable ROM SHA256 is
`8a8a39097b0ecc76d68d4d65e8a9d10e1f3515cb85b5e3e9780b064d489d40ad`;
symbols SHA256 is
`39c87d239dcb146472d3c77c645b67590c67f3d0819eb4fef5a5ac9d0294bb3d`.
The `source-inputs.json` SHA256 is
`56a225f4f79c8fa18174aa3eaa7f598bfc28d70fe78604d9a5cde60524580693`.
The raw 251 captured inputs remain exact. No generated build or ROM is in Git.

## Rejection evidence

The compiled FTData menu array is `0x804CA9F0`, with 15 allocated 12-byte rows.
Its count pointer is `0x804CAAA4`, immediately after those rows. The generated
row15 edit overwrote this count with Idle resource ID `0x15F8` (**5624**). Native
menu/animation-size initialization could scan beyond the allocated rows.
Passing the special callback tests does not qualify this table.

The compiled Main internal relocation-chain head `0x034C` is also the native
FTSprites stock-palette pointer field. The existing icon processor explicitly
refused that layout, so all five 8x10 stock icons and the 27x25 HUD emblem retain
donor art. The captured source HUD is 30x20. Actual native pixel comparisons fail
for every stock icon and the HUD. The coordinator's scoped fix rotates the owned
internal chain while preserving its exact field-to-target map, updates matched
metadata, and requires the normal icon processor preflight to succeed.

The machine-readable negative result is `resources-audit.json` in this capture.
It must remain negative; a new positive report must name a fresh ROM/hash.

## What the rejected capture does establish

All 196 owned appended resources exactly match the captured processed package.
All internal and external relocation chains terminate, target bounds are valid,
and their external resource IDs exist. These are the actual appended resources:

| Resource | Native ID | Decoded bytes |
| --- | --- | ---: |
| Main | 0x154F | 1,904 |
| Character | 0x1550 | 45,376 |
| Bomb | 0x1551 | 9,504 |
| Sprites | 0x1552 | 3,592 |
| Shield pose | 0x1553 | 7,076 |
| 191 animation files | 0x1554–0x1612 | per-resource report |

The Main header retains valid donor dependencies `0xCA`, `0x164`, and `0xCC` at
fields0/4/8. Its other external references resolve to the owned Character and
shield pose. Actual FTData file6/file7 are the owned Bomb/Sprites, and file8 is
the retained native `0x129`. Closure validation includes recursive dependencies,
not just the existence of the owned files: 201 total resources, including native
`0xC9` and `0x129` reached recursively. Main's complete recursively aligned
requirement is 65,600 bytes.

The audit reads **205 actual motion descriptors**, 15 physically allocated menu
rows, and 215 status bindings. It accounts for native no-motion sentinels -1/-2.
Their largest recursively aligned animation requirement is **13,776 bytes**,
descriptor29/file `0x156B`, bound to common status `0x23`. Unused animation files
do not define this maximum. This is a computed bound, **not a native allocation
pass**; the corrupted menu count prevents qualifying the native initializer.

Both CSS portrait and flash are exact RGBA5551 matches to the captured source
PNGs through their actual native pointers. Boot checks pass the SSB USA bootcode,
CIC6103 header CRC, entry point, compiled Expansion Pak DMA, and heap pointer.
CRC1/CRC2 are `FEDD9CF2/6F00AB22`. Canonical `src/InputDelay.asm` matches
`smashremix/src/InputDelay.asm`, SHA256
`a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6`.

The same ROM passes **24 compiled specials/entrance checks** and **11 compiled
sprite lifecycle checks**, without failures, errors or skips. These execute
captured MIPS callbacks and selected native code with explicit allocation,
stage, rendering and scheduling boundaries. They establish release-once timing,
finite fuse/blast/recovery, guarded ownership, kick selection/whiff handling,
cleanup and quiet entrance behavior within those boundaries. They do not
establish UI resource correctness, GPU output, stage feel or live gameplay.

## Fresh candidate gates

`scripts/bomberman/runtime/audit_capture.py --capture CAPTURE --output REPORT`
checks capture identity, resources, descriptors, menu count, native UI pixels,
canonical InputDelay and offline boot prerequisites. It is read-only and exits
nonzero on the rejected capture.

`scripts/bomberman/runtime/verify_native_heap.py --rom ROM --symbols SYMBOLS
--output REPORT` executes captured native initializer `0x800D6FE0`, selection
`0x800D7194` and animation malloc `0x800D78B4`, under the existing shared heavy
lease. It preflights exactly15 owned menu rows, compares the native maxima to
complete descriptor enumeration, and verifies FTData+0x74 and actual requested
allocation for flags1/2/3. Relocation size/DMA, malloc/bzero and menu lighting are
explicit fixture boundaries. This new Bomberman adapter is prepared, **unrun**.

`scripts/bomberman/runtime/audit_body_materials.py --capture CAPTURE --output
REPORT` extracts the actual compiled Main/Character pair with its native
relocation heads and reuses all five existing body-material regressions. Expected
OBJ/MTL/profile/texture inputs come from that same capture. It decodes hi/lo
body and all Jet variants directly, instead of trusting generated PNGs. Run it
under the shared heavy lease. This captured-resource adapter is prepared,
**unrun**.

The coordinator owns fresh export/build/test scheduling and preview review.
Manual emulator acceptance remains the user's step. No emulator was opened.
