# Cú Chulainn

The November 26 visual pass applies the user's three supplied illustrations in
two phases: a generated design sheet, then an original authored native model.
The user-feedback refinement gives the fighter slimmer curved limbs/wrists,
a softer face and swept blond hair, cobalt paint, an emerald sash and short
asymmetric hip cloth, loose stone-grey breeches and rounded leather boots.
Hard shoulder/shin plates and the rigid skirt are removed. Authored corner
colors are serialized into native vertex RGBA with explicit smooth shading;
the previous broad face-color bands are gone.
This is an original interpretation, not an acquired human mesh or game rip.
See [the design and review evidence](../../docs/cu-chulainn-visual-design.md).

The verified spear/chariot/sword kit is preserved: all twelve native Action
binaries and markers, native26 rig/profile, functional weapons and sourced
vehicle meshes/motions remain exact. Actual CC0 Quaternius horse geometry/Run
and selected Lotnik wheel/axle/board surfaces supply the open two-horse chariot.
Missing original wood pixels are recorded; the cart finish is original.
[Source credits](../../docs/cu-chulainn-prop-sources.md) distinguish the sources.

| Input | Current signature behavior |
| --- | --- |
| Neutral B | Physical Gáe Bulg release at tick 12; 12 damage, 48 tick lifetime, reflection/shield enabled, absorption disabled |
| Down B | 20 tick startup/show at 6; 36 tick ground charge; 16 damage lance head and weaker 8 damage body; vulnerable 24 tick dismount/hide at 8 |
| Air Down B / floor loss | Finite unmounted whiff or immediate vehicle removal and finite air dismount |
| Up B | Crúadín launch at 5, blade active 7–20, committed recovery and native helpless/special landing |

The chariot shares fighter health through the temporary native pelvis hurtbox.
It adds no armor or persistent collision-box edit. Original spear, charge-only
axial1.30 lance and sword retain distinct native hand variants. Shield sweep,
hurley reflection and further weapon A attacks remain later mechanics passes.

```powershell
& ./scripts/build-cu-chulainn.ps1
```

The wrapper obtains the existing shared heavy lease once, limits work to two
threads below normal priority, and uses existing locked dependencies. Routine
exports read the saved source and preserve Actions. Source/main/model, twelve
animations, spear data, move data, residency requests and metadata install as
a complete 22-file set with rollback. `-SkipExport` builds the matched set.

The refined native model is 6908 total triangles / 246040 bytes. Its
4174-triangle actor/spear/shield base has an explicit strict redesign proof;
the historical 1416-triangle baseline remains credited separately. Profile,
Action/marker and functional-prop guards remain hard. `visual-review.json`
ties the reviewed scene/model to its refreshed 32×32 portrait and CI4 stock.

Source front/side/head, weapon/mounted poses, 32 inherited native samples and
independently decoded native geometry with per-pixel depth were reviewed.
The latest comparison, source and actual packed movement views are under
`artifacts/cu_chulainn/visual-anatomy-20261126/`; the first visual pass is kept
in `visual-redesign-20261126/`. Current ROM, fighter ID and
captured checks are recorded in
[validation](../../docs/cu-chulainn-validation.md). Live gameplay and final
visual acceptance remain user-operated.
