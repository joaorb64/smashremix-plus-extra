# Ludwig von Mises original first move group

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
verified native 26-joint Falcon-compatible rig, preserved idle Action and six
new owned Actions. The separate original closed book follows `hand.L` and now
provides the actual physical Neutral B strike geometry. It was not extracted
from the photograph. Routine exports read the saved source without recreating
or saving it.

## Gameplay scope

The first signature group is **fictional original game design**, with no claim
of authentic historical attacks, quotations or voices.

- Neutral B, ground/air: a 36-tick held-book strike, active at ticks 12–15,
  dealing 6 damage. The sphere follows the 48 actual packed book faces; no
  projectile is created. Landing/walking off keeps the current strike schedule
  and victim record.
- Up B, ground/air: a finite 38-tick book-assisted hop, launching once at tick 6
  with forward velocity 8 and upward velocity 70. It is nondamaging, consumes
  available jumps and finishes in owned helpless/landing animations. Native
  Falcon catch behavior is removed from this move.
- Down B, A attacks, grabs/throws and remaining movement retain explicit
  native Captain compatibility pending subsequent original passes.

These are reversible first-pass timings and tuning. Current-action/identity
guards, valid startup frame zero, interruption cleanup and post-SetAir jump
accounting are checked against the captured compiled callbacks.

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
All 13 source/model/main/animation/move outputs and the compact export manifest
install together only after the source lock, actual packed foot/book audit,
bindings and runtime hashes pass, with complete rollback on replacement failure.
Tracked text identities normalize line endings; fresh-stage and captured inputs
retain exact raw byte checks. Detailed evidence remains in ignored staging.

Read [validation](../../docs/mises-validation.md) for evidence and remaining
manual gates. The source model is still 1,249 triangles and 75,368 bytes;
original body, book, profile, main and idle bytes are unchanged. The current
254,912-byte editable scene SHA-256 is
`b82287921de1b40d6bd72a817dee3ddfebc13dfda9f624fe1f87c58041207cce`.
Earlier corrected likeness/source and rejected motion/render attempts remain
recoverable in Git and ignored evidence.

Reviewed source front/side, saved acting and six verified packed-motion GIFs
are under `artifacts/mises/signatures-20261126/`. The accepted v3 manifest
checks all 26 bones, all 1,249 native faces and repeated frame order. It shows
poses without simulated stage travel/effects; no emulator footage is claimed.

Current candidate: `artifacts/mises/builds/20261126-195539-340/ssb64asm_extra.z64`,
scoped fighter `0x4D`, SHA-256
`b9a5a400ae19534d4b1de54eb8184c65160b254d4e1e323d8e38c48a0a94ed97`.
CIC-6103 CRC is `FFF2D560 / F13A74EA`. Native boot/raw-input checks, all nine
captured resources byte-for-byte and all twelve compiled callback checks pass.
These establish offline evidence. User-operated selection/spawn, interruption,
stage reach, hit feel, clipping and balance remain unobserved; likeness, acting
and the remaining original kit need further passes.
