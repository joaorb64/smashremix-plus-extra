# Cú Chulainn first-pass validation

2026-11-25. Original Irish-warrior model baseline; native source/export,
scoped assembly and independent captured-ROM integrity checks pass. Live
gameplay and custom weapon/chariot mechanics remain unobserved/pending.

## Source choice

The existing [mythological source scout](mythological-fighter-source-scout.md)
was read before authoring. A bounded follow-up found no ordinarily obtainable,
suitable human-form mesh archive. The [official SMITE page](https://www.smitegame.com/gods/cu-chulainn/)
was opened but supplied no mesh download in the retrieved content. An
[Ancient Warrior marketplace listing](https://www.artstation.com/marketplace/p/369pW/ancient-warrior)
could not be fetched, so its geometry was not inspected or acquired. A search
result for [Hystrix's Gáe Bolg](https://sketchfab.com/3d-models/gae-bolg-cu-chulainn-b92555eef0b2433d81e72ef8dd038c3d)
explicitly describes Fate/Stay Night; it was not adopted. No site challenge,
account requirement or disabled browser setting was bypassed.

The fallback is an original copper-haired warrior in green cloth/leather with
bronze accents, an original spear and a round shield. This is a reversible
appearance, not a historical reconstruction or borrowed game's costume.
`extra_characters/CuChulainn/source-provenance.json` records authorship and
research. No external mesh, texture or audio is used.

The native Falcon main/model pair supplies only the verified Smash skeleton,
resource ABI and temporary compatibility gameplay. All source scene/profile,
animation bindings, exported files, config, resource hooks and build entry
points are character-owned. Shared native helpers receive explicit arguments;
other character defaults are preserved.

## Required gameplay after this baseline

The visible spear and left-arm shield are rigid attachments only. Gáe Bulg and
the other ranked weapon attacks remain pending. **Down B mounted chariot** is
the user's required mechanic: spear-tip sweet spot, weaker chariot-body hit,
visible startup and vulnerable dismount. No native Falcon move is claimed to
implement it. Retain the full [weapon concept](cu-chulainn-concept.md), including
hurley reflection/sweet spot, razor-shield sweep and rising Crúadín sword cut,
for coherent later passes rather than forcing seventeen weapons into the
first baseline.

## Evidence and manual gates

The source, matched export and body/head render completed successfully in
17.5 seconds. Export evidence is in
`artifacts/cu_chulainn/exports/20261125-222619-727882/`.

- Editable scene: `cu_chulainn.blend`, 143,352 bytes.
- Scene SHA-256: `635c6d6c71ebbd74256ce5f41bea97b131e65d5e9821a2dfdd430718ff72607b`.
- Exported triangles: 1,416, including the separate 80-triangle spear and
  112-triangle shield; the exporter verified every prop vertex's rigid owner.
- Native model: 77,584 bytes; main: 2,000 bytes; owned idle: 1,028 bytes.
- The scene hash remained unchanged through export and preview rendering.
- The 2,926-byte committed export manifest omits packed per-vertex evidence;
  the full report remains in ignored staging.

All seven focused checks pass: matching source/output hashes, native joint and
pointer-chain contract, actual spear/shield ownership, stock CI4 budget,
corrupt-stage rejection, interrupted-install rollback, and compact-manifest
preservation of full staging evidence. Run with the existing environment:

```powershell
& .venv\Scripts\python.exe -m unittest tests.test_cu_chulainn_package -v
```

The source previews show the intended original spear/shield warrior silhouette
without exploded geometry. Face, clothing, posture and articulation are coarse
and need further animation/visual refinement. No screenshot or native resource
check establishes actual in-game attachment/clipping behavior.

## Scoped build and captured verification

The direct current-host command completed successfully in 118.7 seconds:

```powershell
& .\scripts\build-cu-chulainn.ps1 -SkipExport -TimeoutMinutes 12
```

`artifacts/cu_chulainn/builds/20261125-222706-045/` contains the captured ROM,
matching symbols, source/appender/assembly logs, `build.json` and independent
`verify.json`. The fresh assembly identifies `CUCHULAINN`, fighter ID `0x4D`.

- ROM: `ssb64asm_extra.z64`, 65,536,000 bytes.
- ROM SHA-256: `27784dbcdf4d6b7efbb68b878082889ed41aea722aa4725882ad04b293dac650`.
- Symbols SHA-256: `1825c40b23e681789f1796102029699b2eb2f6a0712cdf2127a7572461299e95`.
- CIC-6103 CRC: `0002B304 / CF604FBF`, independently recalculated and matched.

`scripts/cu_chulainn/check_build.py` confirmed the ROM matches its capture
manifest and the assembly log's character identity. It calls the existing
common native boot audit with explicit ROM/symbol paths; no other fighter's
move/package defaults are used. USA bootcode, entry point, loader hook, heap
pointer and Expansion Pak DMA bounds passed. Canonical InputDelay and the
authored scene hash remained unchanged. Heavy phases used the existing lease
one at a time, two threads and below-normal priority; the heavy slot was
explicitly released after verification. No emulator was launched.

## User-operated gameplay gates

- Select, spawn, respawn, shield and take hits without missing resources.
- Check weapon orientation and clipping through native movement/throws/effects.
- Check hands/feet, joint seams and ground contact during jumps and landings.
- Assess portrait/stock readability and basic combat, with inherited behavior
  still clearly temporary.
- Implement and test actual weapon mechanics and the required Down B chariot
  before treating the signature moveset as complete.

These gameplay results remain unobserved. Compilation and offline checks do
not establish successful selection, spawn or combat. The user operates the
emulator manually.
