# Near-completion movement review

The resumed two-worker pool is finishing Jack Skellington and NFL Blitz before
moving to other actionable polish work. All candidates below are private. The
qualified full29 SRAM96 delivery `fddb18d7dfc2...` remains unchanged.

## Jack Skellington

The private movement/runtime candidate reduces run/dash/air speed modestly,
separates grounded and airborne Up B, and preserves jump height and the authored
hill entrance. Its compiled ROM `5744b3024bd3...` passed 53 matching controls and
the complete 68-resource audit. These controls do not establish movement feel.

Actual front/side source boards expose floating feet during grounded Up B and
repeated pedaling in the jump takes. Five new Actions are being authored in a
separate scene, retaining all 65 original Actions and the entry scene. Source
and native output remain paired; no package has been installed.

Two strict source candidates failed before saving. The first exposed a 6.45 mm
foot solver error: reachable targets were aligned to nominal joint Y rather
than the real child-origin vector. The second fixes that private solver and
keeps foot support within the unchanged two-unit limit, but fails fractional
world-geometry agreement at grounded Up B tick 2.25 (3.225006 units).

The native-packet witness reproduces the second failure with all 68 generated
files and all 104 endpoint-code checks exact. Its worst corner belongs to the
right hand. Ideal unrounded native endpoint interpolation already differs by
3.295557 units; rounding is not the main cause. Replacing only that hand's
rotation at this corner reduces the error to 0.695461. Its integer native upper
body channels are unchanged from the original packet. A new-take-only source
curve correction will preserve all integer poses and packet bytes, followed by
the original full geometry, support, join and save/reopen gates.

Useful local evidence is under `artifacts/skellington/movement-source70-*`,
`ground-support-tick0-witness-20261209-v1`,
`ground-fractional-geometry-witness-20261209-v1`, and
`ground-prefix-packet-delta-20261209-v1.json`. None is gameplay acceptance.

The third take preserves all 68 second-take packet bytes and clears the first
hand failure, then fails grounded tick 7.25. A complete no-save diagnostic now
covers all 797 observations, 153 support checks and ten joins: 170 geometry
failures across five takes, 28 ground support failures, all ten joins passing.
Its receipt is `e43c5c9f49c1...`; it explicitly records `pass_all: false`.
Every integer observation passes. Cached analysis finds rapid multi-axis local
rotation rather than a native Euler wrap or pointer fault. The next authored
family uses a single upright ground turn and restrained jump gather/coast/settle,
with the same acceptance bounds and all original Actions protected.

## NFL Blitz

The eight-Action draft was rejected because changing tackle entry alters native
Euler chart history inside the protected active tackle interval. Both tackle
packets remain byte exact. A six-Action successor retains the original 86
Actions, adds six movement takes and changes only the scene, bindings and six
packets. Model, Main, uniforms, moves, physics and 67 other packets stay exact.

Root reviewed every integer front/side source/decoded board for the second
draft and the dash/brake comparison boards. Dash and brake can advance to native
checks. The frozen kick used for fall and landing was rejected. The third draft
adds a balanced air-ready pose, restrained follow-through and landing
compression. Source/export checks pass (outer receipt `0c226620f849...`, scene
`af86babbb858...`); complete paired media and native transition review follow.

The first native status observer was deliberately run on a CSS-created actor.
Four native body captures pass, but the first battle status faults because CSS
has not published the common motion bank: the main-motion pointer is NULL and
the command offset is 0x8C. The normal native cache does not contain the missing
bank, and replaying a cache-publication API could null an existing model pointer.
This is a fixture-context failure, not evidence of a fighter source fault.
A fresh battle/file initialization is required. No pointer was filled by the
host and no status or command parser was trapped to force a pass.

That fresh battle actor has now executed successfully on private ROM
`043b6562f562...` (ID 0x4D). Native initialization publishes Main, motion bank and
model through the real File cache, then constructs the actor and its six
processes. All twelve direct SetStatus/first-PlayAnim observations have exact
initial and first-update setup-joint rotation words, including four chart jumps
over pi; 13,500 native pose writes are recorded. Context receipt
`9ba4efd105dc...` and Step receipt `32893f525b64...` retain every boundary. This
does not execute the actual player transition schedule or prove movement feel.

The same ROM passes all 18 existing compiled callback controls, the 77-resource /
73-animation identity audit and boot checks. Root and worker reviewed all sixteen
third-draft boards; root additionally reviewed same-camera Fall ticks 3 through 4
around the measured worst fractional discrepancy. The new acting is accepted to
continue qualification. A portable 92-Action source profile and complete fresh
83-output export are next, followed by actual scheduled tackle entry/return.

The standard preview's historical hardcoded Action lookup also needs to use
active bindings once the appended Actions are adopted. The deferred proposal
has four focused selection regressions passing, including refusal to fall back
to a retained legacy Action when the active Action is missing.

Useful local evidence is under `artifacts/blitz/movement-polish-study-20261209-v3`,
`movement-polish-source-decoded-preview-20261209-v2`,
`movement-polish-join-quarter-preview-20261209-v1`,
`movement-polish-compiled-20261209-v2/native-Step-observer-v1`, and
`movement-polish-CSS-context-gap-20261209-v1`.

Heavy work uses the existing shared lease, two threads and below-normal priority.
No emulator session, save, dependency lock or unrelated package was changed.
