# Full29 R4 test ROM

R4 includes the installed Gengar crouched jump startup over the qualified R3
roster. It retains Blitz Ground93/compact122, Jack107, Bomberman feedback68,
both ninja texture-edge repairs, CSS names and native particle accounting.
Private Boris recovery82 and Blitz AIR94 studies are excluded. The finishing
queue continues with the two existing workers.

The local ROM is
`artifacts/near-completion-full29-20261210-r4/EXTRA29-FINISHING-R4-SRAM96.z64`.

| Identity | Value |
| --- | --- |
| ROM SHA256 | `1573513026cccf03e63698bb27e093249cd12851b6bb3470672661976fbccdcd` |
| Bytes | 84,088,876 |
| Source checkpoint | `4ed5f913789e054151a7711e7007af5ac802c6b5` |
| Symbols SHA256 | `4fbee5f7ed8977339e406b4a6d85165a984a296136d86ee48cc8be82472c8ea7` |
| Gengar / Bomberman / Blitz / Boris IDs | `0x57` / `0x4F` / `0x4E` / `0x50` |
| Roster / resources | 29 extras, 126 fighters, 8,351 native Files |
| Save profile | `banked96`; EverDrive PRO: SRAM96, Start Game / STD |
| Boot | CIC6103, DMA `0x3C00000`, CRC `458CA4DA / 55236AEF` |

The build and qualification ran sequentially under one shared lease. Both
InputDelay copies, shared build/test sources and 5,462 tracked package/stage
inputs stayed exact. Gengar's entire physical512 source stayed exact too,
including all 506 required inputs and six optional existing editor backups.
Prior ROMs and saves were not changed, and no emulator was operated.

All 79 fresh regressions pass in 260.155 seconds. These include native CSS
relocation and Story resource loads, simultaneous preview dispatch, names,
actual particle allocation, Tag Team, SRAM96 and the ninja texture controls.
The fresh actual native motion-size sweep checks all 126 fighters and 28,136
size requests. Bomberman's complete motion/menu heap remains 13,776 bytes.
This audit is distinct from executing every move or a complete match.

The complete R3/R4 resource comparison finds exactly one changed File:
`GENGAR_ANIM_HOVER_JUMP`, File `0x19AB` (6571), still 11,436 bytes.
The other 8,350 resource payloads are byte-exact. Native high program/data,
all six checked native overlay spans and symbols are also byte-exact; no
ROM-reference rebase or exception was required.

The final qualification is
`artifacts/near-completion-full29-20261210-r4/qualification.json`, SHA256
`32a4cb729b0dd8fc26f571fa2e774af91956c1c29a4501fc56e4438a08595416`.
Its linked build, resource-delta and motion-heap receipts are `a410f8da…`,
`ae8032d4…` and `9fc212da…`. Matching generated sources, processed packages,
source snapshots, symbols and logs are preserved beside the ROM, outside Git.

Gengar's [owned-source qualification](gengar-owned-source-export-20261210.md)
adds all149 existing tests, complete161 default repeat, reviewed normal20 and
full integer/quarter media. Prior scoped direct native Knee5→Jump0→1..4
evidence is retained with exact packet identity; it was not relabeled as a new
full29 controller/display run. Broader jump acting remains a separate pass.

Manual hardware, natural input, GPU appearance and full-match acceptance remain
open. The useful next trials are:

- Cycle original/extras simultaneously on the CSS and check each displayed name.
- Enter Training, VS and Story repeatedly, including mixed original/extra slots.
- Try Gengar's ground jump and the retained Bomberman bomb/punch behavior.
- Check both ninjas' complete legs/head during ordinary movement and attacks.

Use a compatible SRAM96 backend for this build. The generated Project64 profile
has its own SHA-qualified name; creating that profile is not a new emulator
compatibility or gameplay pass.
