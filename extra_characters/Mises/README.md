# Ludwig von Mises first pass

This is an **original older suited figure**, shaped from an inspected
historical photograph in [Margit von Mises's illustrated memoir](https://mises.org/online-book/my-years-ludwig-von-mises/illustrations).
The local original GIF is hashed, and the inspection copy was viewed before
authoring. The caption does not identify its photographer; no attribution was
guessed. `source-provenance.json` records the exact image URL, hash and credit.

The face/body are independently authored geometry with solid-color materials.
No photograph is mapped onto a front face, and no scan, game extraction or
downloaded print-model geometry is used. Light/receding combed-back hair,
a prominent nose, dark suit/lapels, white shirt/collar and dark tie reflect the
inspected reference. Colors, proportions and likeness are deliberately rough
reversible choices, not a reconstruction claim.

`mises.blend` is the editable canonical scene with the original geometry,
verified native 26-joint Falcon-compatible rig, and owned idle Action. The
separate plain closed book follows `hand.L`. It is an original visual choice,
not an object extracted from the photograph or an implemented attack.
One-time authoring refuses to replace an existing scene. Routine exports read
the saved source without recreating or saving it.

## Gameplay scope

The user specified no fighting-game kit. Native Falcon combat, movement,
throws, recovery and effects are temporary compatibility behavior. Custom
attacks, taunts, book behavior and lecturing gestures remain **pending original
design**; none is described as authentic historical fighting behavior. The
visible book does not implement a hitbox, projectile or special move.

All six costume slots share the same first-pass colors. Battle voices are
muted, and the announcer remains the generic extra-character fallback. Basic
portrait/stock art comes from the authored scene, not the reference photograph.

## Rebuild and acceptance

```powershell
& .\scripts\build-mises.ps1
```

Invoke directly from the current PowerShell host. The wrapper preserves that
host, uses the existing locked environment and shared heavy lease once, and
limits work to two threads/below-normal priority. No dependencies are installed
and no emulator is launched. `-SkipExport` compiles the existing matched set.
Model/main/idle files install together only after staged hashes pass, with
rollback on replacement failure. The committed manifest is compact; detailed
per-vertex evidence remains in ignored staging.

Read `docs/mises-validation.md` for actual evidence and remaining manual gates.
The corrected source/export has 1,249 triangles and a 75,368-byte native model;
all eight focused checks pass. The 137,823-byte editable scene SHA-256 is
`8d07d7914f84b87a23de3d1600ef26c3a91c441e97640b71b53c1d4037489bb8`.
Refreshed face/profile/body previews and basic identity art derive from this
corrected scene; evidence is in
`artifacts/mises/exports/20261125-223947-637666/`.

Only the nose was revised after review, with original source/evidence preserved
outside Git and body/book/rig/idle preservation checked. The source generator
shares the corrected short bridge/blunt-tip geometry. The final corrected
scoped build and independent SHA/CIC-6103/native boot-contract audit pass.
Face likeness, hair, joint shaping and acting remain rough.
Offline checks and compilation do not establish live gameplay or a finished
likeness.

Final candidate: `artifacts/mises/builds/20261125-224029-966/ssb64asm_extra.z64`,
scoped fighter `0x4D`. SHA-256:
`c3087bdba1c08b801a86fa7d28eaf2c2f8d93541104ac3aaf1234535839f229f`.
The earlier pointed-nose build remains superseded evidence only.
