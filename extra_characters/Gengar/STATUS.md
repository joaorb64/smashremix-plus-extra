# Gengar status

Last updated: 2026-08-17

## Working VS baseline and partially restored moves

The active fighter uses the complete Pokémon Stadium 2 Gengar mesh and
textures, not a donor character model. The focused build, CSS model load,
manual VS spawn, and fixed-strength neutral-B are verified. The automated VS
launcher can still return success while on CSS, so gameplay claims require
inspection of the captured frame rather than its exit code alone.

- focused-build fighter ID: `0x4D` (rediscover after every build);
- active visual pair: Stadium 2 Gengar GoldenEditor main/character resources;
- main offsets: `0164 / 0000`;
- character offsets: `5474 / D874`;
- active `character.bin` SHA-256:
  `4e8dd1eb350a4172d87c83bc699146feb297e9ded8ccc58005de352dc32a29fa`;
- parent gameplay ABI: Captain Falcon;
- custom normal-move command scripts: wired to the Captain-compatible action
  table while retaining the known-good parent animation IDs;
- fixed-strength Gengar-owned neutral-B: active and live-verified;
- copied charge, Teleport, and custom-animation layers: retained as inactive
  reference code while their dependencies are audited incrementally.

The model is currently rigid, so it cannot visibly articulate even when a
custom command script controls hitboxes and timing. Current verified gates are
a successful focused build, current fighter ID discovery, CSS load, VS spawn,
normal CPU interaction, and the fixed-strength neutral-B checks below.

## Move wiring restored on 2026-08-17

The following authored `moveset/*.bin` scripts are now active without changing
the parent animation field: jab 1, dash attack, three forward-tilt angles, up
tilt, down tilt, three forward-smash angles, up smash, down smash, all five
aerials, and neutral/forward aerial landing scripts. Focused build fighter ID
was `0x4D`; ROM SHA-256 was
`831D673CB823DEEB04BC5F2E56F3617621D2A51967A1706A33027EC546E881A2`.

An earlier Shadow Ball integration was rolled back after live testing found
that neutral-B moved Gengar below terrain and crashed, while the extended
Captain action table also made up-B crash. The replacement fixed-strength
neutral-B described below supersedes that failed attempt. Up-B still uses the
stable Captain parent behavior. Grabs/throws, rapid jab, charging, copied
Teleport, down-B, and the remaining utility scripts are not active.

The attempted vertex-only gameplay-facing corrections were also rolled back.
The rigid root-attached CSS model does not follow fighter facing correctly;
fixing that requires a gameplay model attached to the proper facing/animated
joint hierarchy, not another destructive rotation of the shared vertex data.

## Gengar-owned fixed Shadow Ball restored on 2026-08-17

Neutral-B now uses Gengar-owned action IDs `0xEF`-`0xF4`, explicit Gengar
state, a Gengar file-8 pointer, a root-joint-compatible spawn offset, an owned
projectile descriptor, and owned begin/release/cleanup flow. The live path does
not change Gengar's character ID and does not call the Mewtwo or Samus fighter
special routines. It continues to use generic engine functions for action
changes, projectile creation, collision, physics, and idle/fall transitions.

The active milestone is deliberately fixed-strength. Charge action IDs remain
inert padding, Teleport is not registered, and the copied charge/Teleport
source remains reference code only. The temporary animation records clone a
finite Captain Jab3 record; custom animations remain deferred.

Focused clean build evidence:

- fighter ID: `0x4D` (rediscover after every build);
- ROM SHA-256: `41AFF35C01D2687507F1E627222B229990791CF64AFA1AFAC6CC039CFA7CA116`;
- `src/InputDelay.asm` matches the canonical `smashremix` copy;
- Gengar and a CPU visibly spawned on Peach's Castle;
- grounded Shadow Ball visibly spawned and traveled horizontally;
- repeated neutral-B inputs remained responsive;
- being hit/interrupted did not leave an attached projectile or crash;
- aerial neutral-B use and subsequent landing remained responsive;
- projectile creation and clipping/collision ran without a TLB exception.

Screenshots for this run are under the ignored
`build/emulator-control/final-*.png` paths and are validation artifacts, not
source assets.

## Root cause

The Stadium visual pair was originally combined with a large set of Dedede
animation parameters and custom Gengar action callbacks in one step. Those
layers were not ABI-compatible during fighter initialization:

- a mismatched Captain model plus Dedede actions faulted in hurtbox processing
  at `0x800E8A8C`;
- a native Dedede pair plus the same custom spawn/action layer corrupted map
  collision state and faulted near `0x800F5F84` in
  `mpCollisionCheckCeilLineCollisionSame`;
- the Stadium Gengar pair with the custom action layer disabled spawns and
  plays successfully.

This proves the immediate VS crash was in the custom action/animation
integration, not an unavoidable failure of the visible Gengar mesh.

## Validation workflow and caveat

Run from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\launch_gengar_vs.ps1
```

The script clean-launches Project64 and verifies Gengar's purple model on CSS,
but its subsequent navigation is intermittent: it can capture CSS and still
exit zero. Do not treat its exit code alone as a VS-spawn or move-execution
gate. Inspect the output frame and use staged manual captures when it misses.

Manually captured and verified on 2026-08-17 with the clean build recorded
above:

1. Gengar appeared on CSS with the `GENGAR` nameplate.
2. Gengar and a CPU spawned on Peach's Castle and reached `GO!`.
3. Gengar accepted movement/attack input and survived CPU interaction.
4. Fixed-strength Shadow Ball spawned, traveled, and cleaned up.
5. Repeated and aerial neutral-B use remained responsive with no TLB exception.

## Next restoration order

Keep this working visual/runtime combination and fixed-strength neutral-B as
the baseline. Add charging next with Gengar-owned state and a
skeleton-compatible attachment point, validating interruption and repeated use
after each state. Then audit and register the copied Teleport states one at a
time. Add custom animations only after both specials are stable. Do not replace
the active Gengar visual with a donor model and call that a completed character.
