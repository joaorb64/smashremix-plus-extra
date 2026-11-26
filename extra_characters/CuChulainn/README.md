# CÃº Chulainn signature kit

The first coherent group implements Neutral B GÃ¡e Bulg, required Down B mounted
chariot charge and Up B rising CrÃºadÃ­n. Source/ABI work is frozen for the final
matched-stage/native/captured-ROM checkpoint. Live gameplay remains unobserved.
The current verification and exact visual-owner handoff are in
[cu-chulainn-validation.md](../../docs/cu-chulainn-validation.md).

The actor remains the original temporary Irish-warrior interpretation, with
copper hair, green cloth/leather and bronze trim. It is not a game rip or a
historical reconstruction. The separately requested visual redesign will
replace the actor only after the coordinator releases the frozen kit. Actual
CC0 Quaternius horse geometry/Run and selected Lotnik wheel/axle/board surfaces
supply the two-horse/two-wheel open chariot adaptation. Missing original wood
pixels are recorded; cart wood/bronze finishes are explicitly original.
[Source credits](../../docs/cu-chulainn-prop-sources.md) distinguish every source.

The editable scene keeps the original warrior, spear/shield, native26 rest
rig/profile and idle exact, plus11owned signature Actions and retained source
horse rigs/Run/wheel motion. A charge-only lance derives from the original
spear surfaces at axial1.30. CrÃºadÃ­n is an original double-edged sword. Original
spear, lance and sword have distinct hand variants. The round shield's own
sweep/reflection and bronze-hurley/spear A-attack groups remain later passes.
All17ranked alternatives are not a mandatory simultaneous moveset.

| Input | First-pass behavior |
| --- | --- |
| Neutral B | Physical spear release12/38ticks,12damage,48tick native lifetime; reflect/shield enabled, absorption disabled |
| Down B |20tick startup/show6,36tick ground charge, stronger16damage actual lance head/weaker8damage body,24tick vulnerable dismount/hide8 |
| Air Down B / floor loss | Finite unmounted air whiff or immediate horse removal and finite air dismount |
| Up B | Sword launch5, blade active7â€“20, one committed recovery, native helpless/special landing |

The chariot shares normal fighter health through an actual temporary native
pelvis hurtbox. Grounded charge uses native facing-relative velocity and
non-mutating native terrain queries; it adds no armor or persistent ECB edit.
Root/hand render-only display changes restore pointers within the same call.
Projectile model, physical head, native map diamond and initial hit positions
are derived from actual packed geometry, size and facing.

```powershell
& ./scripts/build-cu-chulainn.ps1
```

The wrapper obtains the existing shared heavy lease once, uses two threads and
below-normal priority, and does not install/upgrade dependencies. Routine
exports read the saved source and preserve its Actions. Source/main/model,
12animations, spear data, native move data, residency requests and metadata
install as one22file matched set with rollback. `-SkipExport` builds that set.
The complete native model is4082triangles/173624bytes; the original1416triangle
actor/spear/shield baseline still reconstructs exactly within it.

Five source-motion GIFs and corrected mounted views are retained under
`artifacts/cu_chulainn/authoring/signatures-v1/` and `signatures-v2/`. They show
editable actor/prop motion, not an emulator, native travel or flying spear
simulation. Actual decoded native-phase/projectile projections, captured tests,
current ROM/ID and user-operated gameplay gates are recorded in the validation
note. The older November25ROM is historical baseline evidence only.
