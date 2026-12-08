# Stock API counterexample and neutral-core study

Bomberman's stock/rebirth gate remains open. The native stock diagnostic reaches
a shared Stamina-hook fault before stock scoring; this is a counterexample at
the declared death-API boundary, not a reproduced normal gameplay crash.
Independent character work continues.

## Exact stock boundary

The unchanged751fe453 capture initializes real native MapSpawn0/1 Man actors,
the battle camera, and eight common HUD files using the actual compiled VS
list-size/allocation/list-load arguments. Native HUD constructors and GO run;
three real owned flight bombs are created. No File buffers are reset, resource
pointer is seeded, effect is suppressed, or actor/timer field is fabricated.

Calling native DeadDown8013C1C4 reaches its compiled DeadInitStatusVars path.
The native wait initializer writes45. Execution then faults at80515464 reading
0000000D. Registers at the fault are s0=8024C980 (the actual Bomberman FP),
s1=0, a0=3 and a1=5. The exact source hook is
`src/Stamina.asm`, `stamina_ko_prevent`, patched at8013C168:

```
bne a0,a1,_end
lbu a0,0xD(s1)       // executed branch delay slot, also in non-Stamina mode
```

The original native function establishes s0 as its FP; this hook reads s1.
The direct API fixture preserves the caller's valid arbitrary callee-saved s1
value, zero here. Normal gameplay callers may supply a different s1; their
contract still needs examination before attributing user crashes to this hook.
Using the established s0 is a candidate narrow correction for shared hardening
review. No shared Stamina source or captured ROM was changed by this pass.

The full counterexample is retained in
`artifacts/bomberman/native-stock-cycle-20261207-v4/actor.json`; its job directory
has exact wrapper/helper source and argv. Native common files allocate218304B;
all eight publications, real camera/CObj, HUD constructors and GO complete.
Stock decrement, rebirth, cross-stock cap, sprite cleanup and natural bomb
retirement are not accepted from this failed run.

The stock helper explicitly records its three fixture AST substitutions:
native target MapSpawn1, native battle camera, and the post-settling stock task.
It retains the qualified bootstrap's native initialization and120/7 File buffers.
Early module-registration, release-return-ABI and constant-symbol lookup
fixture failures are also preserved. They are not character defects.

## Independent body-spacing study

The actual packed neutral head/torso geometry measures a maximum gameplay-X
halfextent70.56000030040741 across the complete IDLE packet, high/low detail
and both facings. Corners use their actual native vertex owners, including
shared vertex-cache ownership. Selected core drawing joints are torso2/head8;
hands, Jet parts and effects are excluded. The actor's native root is observed
independently as Y rotation±π/2 and nominal scale1.12, applied once.

Current raw jostle halfwidth112.5 is inherited from Mario. A predeclared one
world-unit margin and upward integer rounding yield a **72-unit study**. That
value comes from core geometry, without fitting it to a DK collision result.
The glove radius30, animations, map diamond and all package bytes remain exact.

`scripts/bomberman/measure_neutral_core_v1.py` passes through the resource lease
in5.8s. Its complete rows and hashes are in
`artifacts/bomberman/neutral-core-measure-20261207-v1/measurement.json`.
This is a read-only C0 geometry study, not an installed physics correction.
All costume geometry/field consumers, named producer/repeat, normal same-kind
spacing and the fixed native capture opportunities still require qualification.
