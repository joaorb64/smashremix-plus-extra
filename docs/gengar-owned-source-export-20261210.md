# Gengar owned source and export

The installed jump startup keeps the incoming crouch and rejoins the original
animation at frame 4. The selected Stadium mesh, textures, 32-joint rig,
physics and other active animations are unchanged. This is a bounded startup
correction; broader jump acting and manual gameplay acceptance remain open.

The source has 185 saved Actions: all 184 historical Actions plus one new take.
There are 162 named authored Actions, 161 active clips and 229 bindings.
The current marker is `owned_source.json`, SHA256
`40000f504b0ed4922115ea0ae65705efb2fb4d5605806e4799d56073f67a1437`.
Its required source is 506 files. Six explicitly named existing Blender backups
are optional and are retained locally, making the current physical count 512.
Backups and generated evidence stay out of Git.

Run the owned exporter with the existing locked Blender bundle, from this
checkout. Use a fresh output path under `artifacts`; do not install dependencies
or add the workspace venv's site-packages to Blender's Python path.

```powershell
.venv/Scripts/python.exe -B scripts/heavy_resource.py --task Gengar-owned-export --timeout 900 -- "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background extra_characters/Gengar/Gengar_Stadium2_Assets/gengar_ghost_polish.blend --python scripts/gengar/export_owned_jump_startup_v1.py -- --source-package extra_characters/Gengar --output artifacts/gengar-owned-export-new
```

The exporter freshly regenerates all 161 clips and checks every required source
byte, all 185 complete Action identities, the exact frame 4–36 quarter-sample
tail, original translation/scale restrictions, existing 161/229 validator and
four unchanged limb tests. It reads the owned scene, recipe and locked helpers;
historical qualification hashes are metadata, not artifact file dependencies.
The old generator command refuses an owned marker before writing and points to
this exporter. Its recipe functions, serializer and original thresholds remain
unchanged. Historical no-marker behavior is preserved.

The protected install receipt is
`artifacts/near-completion-queue-20261209-r1/Gengar-owned-source-report-refreshed-install-default-checks-v3/qualification.json`,
SHA256 `a5a1b2faab6ed64594c1f6ab6ef0916da0c979ad2c40e9e404a9fcbb2a1e03ea`.
All 149 existing tests pass. The installed full-bank repeat is `ffa104ed5c52…`.
Root reviewed all 20 normal saved-source/decoded front/side previews: Idle0,
Landing5 and Jump0/2/4. These are offline visual checks, not GPU or gameplay.

Five payloads and the marker changed: the authored scene, jump packet, pose
book, Action metadata and runtime report. The initial four-payload trial caught
a stale animation hash in `runtime-report.json` and rolled back to the exact
original 511 files. Independent report regeneration changed only the jump
inventory hash; all model, contract, geometry, material and evidence fields
remain exact. Both refreshed core506 and physical512 exports then passed.

Git attributes also preserve the inherited payload bytes on checkout. Two
already mixed-line-ending files, `SPECIAL_ANIMATIONS.md` and `model-abi-v1.json`,
are stored raw; their working source bytes and content are unchanged. The
staged checkout is checked against all 506 required manifest hashes.

Normal scoped parity `eeab8be1…` reproduces the private qualified ROM
`411b50f4…` and symbols `d9859a5f…`, actual scoped ID `0x4D`, Boot DMA `0x2C`.
The final report/marker refresh changes only publication metadata relative to
that scoped build. All other 504 payloads are exact. A fresh full-roster SRAM96
build was the next delivery gate; the older R3 ROM does not include this startup.
Native direct-update evidence is documented in
[the movement report](gengar-finishing-movement-20261210.md).

That delivery gate now passes in [full29 R4](near-completion-rom-r4-20261210.md),
ROM1573513026cc and qualification32a4cb72. Actual Gengar ID is0x57, distinct
from the scoped0x4D. All79 regressions,126-fighter native sizing and complete
8351-File comparison pass. Only the same-size jump payload changes againstR3;
all other native payloads, program/data and symbols are exact.
