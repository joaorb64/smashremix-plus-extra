# Cú Chulainn first pass

This is an **original temporary Irish-warrior interpretation**, built for the
user's mythological hero and weapon-rich concept. It is not a game rip or a
Fate/anime adaptation. Copper hair, green cloth/leather, bronze trim, a spear
and a round shield are reversible appearance choices. Their shapes/colors are
not presented as a historical reconstruction. Research and exact source
distinctions are recorded in `source-provenance.json`.

The canonical editable scene is `cu_chulainn.blend`; it owns the original body,
separate spear and shield meshes, static solid-color materials, verified native
26-joint Falcon-compatible rig, and the owned idle Action. Spear follows
`hand.R`; shield follows `forearm.L`. Source authoring is a one-time operation
which refuses to overwrite an existing scene. Routine exports only read it.

## Gameplay scope

The meshes are **visual props only**. Native Falcon combat, movement, grabs,
throws and effects remain temporary compatibility behavior. This pass does not
implement spear hits, Gáe Bulg projectiles, shield reflection/sweeps, hurley or
sword attacks. **Down B mounted chariot charge remains required and pending.**
Inherited Falcon Kick does not fulfill that requirement. Preserve all ranked
weapon alternatives in `docs/cu-chulainn-concept.md` for later moveset passes.
No full seventeen-weapon implementation is claimed.

Six costume slots currently share the original colors. Battle voices are muted;
the announcer is the generic extra-character fallback. All presentation art is
derived from the original scene. Custom animation, timing, sounds, taunt and
presentation polish remain separate passes.

## Build and acceptance

```powershell
& .\scripts\build-cu-chulainn.ps1
```

Use the existing locked environment and invoke the wrapper directly from the
current PowerShell host. The wrapper preserves that host, obtains the existing
shared heavy lease once, limits work to two threads and below-normal priority,
then exports/builds without installing dependencies. `-SkipExport` compiles the
existing matched set. Model/main/idle files install together only after their
hashes validate; a failed install rolls back previous binaries. Detailed
per-vertex model evidence remains in ignored staging; the package manifest
contains compact statistics, bindings and hashes.

Read `docs/cu-chulainn-validation.md` for actual export/build evidence and
remaining user-operated gameplay gates. No emulator is launched by this
pipeline. Offline checks and compilation do not establish live gameplay.

The first source/export pass produced 1,416 triangles and a 77,584-byte native
model; all seven focused package/install checks pass. The 143,352-byte scene
remained unchanged through export and preview rendering. Body/face previews
are in `artifacts/cu_chulainn/exports/20261125-222619-727882/identity/` and show
the coarse original spear/shield warrior. Further facial/clothing/articulation
refinement is required. The scoped ROM and independent captured checksum/native
boot-contract audit pass; live gameplay is unobserved.

Candidate: `artifacts/cu_chulainn/builds/20261125-222706-045/ssb64asm_extra.z64`,
scoped fighter `0x4D`. SHA-256:
`27784dbcdf4d6b7efbb68b878082889ed41aea722aa4725882ad04b293dac650`.
