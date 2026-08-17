# Gengar status

Last updated: 2026-08-17

## Working VS baseline

Gengar now enters and remains active in a VS match against a CPU without an
exception. The active fighter uses the complete Pokémon Stadium 2 Gengar mesh
and textures, not a donor character model.

- focused-build fighter ID: `0x4D` (rediscover after every build);
- active visual pair: Stadium 2 Gengar GoldenEditor main/character resources;
- main offsets: `0164 / 0000`;
- character offsets: `5474 / D874`;
- active `character.bin` SHA-256:
  `4e8dd1eb350a4172d87c83bc699146feb297e9ded8ccc58005de352dc32a29fa`;
- parent gameplay ABI: Captain Falcon;
- custom Gengar/Dedede action layer: retained in `main.asm`, temporarily
  disabled while its spawn corruption is isolated.

The model is currently rigid and uses the safe parent action table, so visual
deformation and move behavior are not polished. The important verified
milestone is that the on-screen fighter is Gengar and can spawn, move, take
damage, attack, and continue a VS match without crashing.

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

## Deterministic validation

Run from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\launch_gengar_vs.ps1
```

The script clean-launches Project64, verifies Gengar's purple model on CSS,
selects Gengar as P1, enables a level-3 CPU as P2, selects Peach's Castle,
waits through fighter spawn, captures the live match, and rejects the known
exception-screen pattern.

Verified live on 2026-08-17:

1. Gengar appeared on CSS with the `GENGAR` nameplate.
2. Gengar and a CPU spawned on Peach's Castle and reached `GO!`.
3. Gengar accepted movement/attack input.
4. CPU combat continued with Gengar at 53% damage.
5. Project64 remained responsive with no TLB exception.

## Next restoration order

Keep this working visual/runtime combination as the baseline. Reintroduce the
disabled action layer incrementally: foundational action parameters first,
then attacks, jumps, and specials one group at a time, with a live VS spawn
test after each group. Do not replace the active Gengar visual with a donor
model and call that a completed character.
