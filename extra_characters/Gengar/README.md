# Gengar Model ABI v1

The [down-B lick](LICK_STATUS.md) replaces Disable with a large forward tongue
strike in both ground and air states, with explicit retraction and cleanup.

The [flight posture follow-up](FLIGHT_POLISH_STATUS.md) adds the forward-leaning,
kite-like glide and independently trailing wrists requested after the first pass.

The [polish implementation status](POLISH_STATUS.md) records the ghost animation
bank, five airborne lifts and presentation changes. Audio assets stay pending.
The [animation, flight and presentation plan](ANIMATION_AND_FLIGHT_PLAN.md)
records the intended direction and acceptance criteria.

The [repair status](REPAIR_STATUS.md) records the implemented animation mapping,
special-move and hovering repairs, the tested build, and remaining live checks.

The November 22 [gameplay and architecture audit](AUDIT.md) records the current
repair sequence. It identifies action-dependent animation-slot mapping errors,
disconnected tongue cleanup, surviving Mewtwo model variants and donor attachment
placement. The model qualification described below remains a separate gate.

Gengar now has one generated, animation-free Model ABI v1 **candidate**. It
uses Mewtwo's fixed 32-joint runtime hierarchy and gives each emitted triangle
one rigid runtime owner. The Blender scene and `character.bin` are generated
from the same mesh partition and bind contract.

This candidate is not frozen or runtime-qualified. Static bind, topology,
ownership, relocation, display-list, Blender parity, deterministic regeneration
and all five ordered offline mechanical stages pass for the current model pair.
The final ledger after regression collection is 19 passed, 7 pending and 0
failed gates. GoldenEditor, CSS/spawn, arm and leg runtime mechanics,
full-model runtime diagnostics, the fighter lifecycle, and the freeze tag are
still pending; see `VALIDATION.md`.

## Source of truth

`model-abi-v1.json` is the sole source of truth for Model ABI v1. It pins all
32 joint indices, stable names, parents, descriptor metadata, bind-local
transforms, classifications, pivots, geometry regions, allowed animation
channels, offline-qualified ranges, model-root transform, ownership policy, cut planes,
boundary loops, cap construction, material sources and expected counts.

Both generators consume that manifest:

- `scripts/build_gengar_articulated_model.py` emits `character.bin`.
- `scripts/create_gengar_runtime_blend.py` emits
  `Gengar_Stadium2_Assets/gengar_model_v1.blend`.
- `scripts/gengar_mesh_partition.py` supplies their shared no-weld triangle
  partition and cap geometry.
- `scripts/gengar_model_geometry.py` supplies their shared coordinate,
  transform and local-s16 quantization rules.
- `scripts/gengar_runtime_layout.py` is a compatibility view of the manifest;
  it is not an independent contract.

The Blender candidate contains one armature, one rigid-preview mesh, exactly
32 runtime bones, 1,424 triangles, 4,272 duplicated runtime vertices, one
full-weight owner per triangle, and zero actions. It intentionally contains no
IK or control rig. Future Blender-only controls must never become runtime
joints.

## Immutable runtime skeleton

Within Model ABI v1, the parent graph is:

```text
null,0,1,2,3,4,5,2,7,8,9,2,11,12,13,1,
15,16,17,1,19,20,21,22,23,1,25,26,27,28,29,0
```

Joint classifications are:

- Visible geometry: `1, 3, 4, 5, 11, 12, 13, 15, 19, 20, 21, 25, 26, 27`
- Invisible structural: `0`
- Gameplay/attachment: `2, 6, 8, 14, 16, 17, 18, 22, 28, 30, 31`
- Reserved compatibility: `7, 9, 10, 23, 24, 29`

Joint 31 remains the light-item attachment. The heavy-item attachment is
engine joint 36 / descriptor 32 and deliberately remains outside the fixed
32-joint array. Gameplay references, including hurtbox, slope-foot, effect,
hitbox and model-part consumers, are recorded per joint in the manifest.

The model-root orientation is zero radians. Stadium source coordinates map to
runtime axes `(x, z, -y)` at scale `8.25`; the body joint's bind-world position
is `(0, 255.41999053955078, -12.62258529663086)`.

## Geometry contract

The 680 Stadium source triangles retain complete source lineage, and the
partition performs no global weld. Both arms are clipped symmetrically by
absolute source X at the exact upper-arm/forearm plane `U = 25.443329` and
forearm/hand plane `W = 27.6`; there are no source-triangle owner exceptions.
Leg triangles are clipped at source Z `3.5` and `1.0`. Clipping produces 1,010
rigid surface triangles. Twelve two-owner boundary fans add 414 cap triangles,
for 1,424 runtime triangles and 4,272 N64 `Vtx` records.

| Joint | Region | Surface | Caps | Runtime |
|---:|---|---:|---:|---:|
| 1 | body, head and face | 398 | 42 | 440 |
| 3 | right upper arm | 52 | 28 | 80 |
| 4 | right forearm | 44 | 40 | 84 |
| 5 | right hand | 34 | 20 | 54 |
| 11 | left upper arm | 52 | 28 | 80 |
| 12 | left forearm | 44 | 40 | 84 |
| 13 | left hand | 34 | 20 | 54 |
| 15 | tongue | 54 | 0 | 54 |
| 19 | left upper leg | 44 | 32 | 76 |
| 20 | left lower leg | 48 | 42 | 90 |
| 21 | left foot | 56 | 24 | 80 |
| 25 | right upper leg | 44 | 30 | 74 |
| 26 | right lower leg | 49 | 43 | 92 |
| 27 | right foot | 57 | 25 | 82 |

The exact source-space interface loops are:

| Interface | Edges | Source centroid |
|---|---:|---|
| 1-3 | 8 | `(20.452500125, -7.481910125, 38.51284575)` |
| 1-11 | 8 | `(-20.471839, -7.453565375, 38.5118565)` |
| 1-19 | 14 | `(15.291382428571428, -5.304397285714286, 12.394544142857143)` |
| 1-25 | 12 | `(-15.858423833333333, -3.939410083333333, 13.03992325)` |
| 3-4 | 20 | `(25.443329, -5.65575545, 29.511936600000002)` |
| 4-5 | 20 | `(27.6, -6.03792945, 28.434297700000002)` |
| 11-12 | 20 | `(-25.443329, -5.4984723, 29.4636718)` |
| 12-13 | 20 | `(-27.6, -5.7580507, 28.3868676)` |
| 19-20 | 18 | `(16.612242722222224, -5.042403444444444, 3.5)` |
| 20-21 | 24 | `(16.738708374999998, -4.733701333333333, 1.0)` |
| 25-26 | 18 | `(-16.715495777777775, -5.089963944444444, 3.5)` |
| 26-27 | 25 | `(-16.71237924, -5.17095784, 1.0)` |

Every interface is one connected degree-2 loop. Each owner receives a cap fan
centered at the exact loop centroid, with reversed adjacent-surface winding,
inherited material and edge-midpoint UV. The 207 rim edges therefore produce
414 caps. When clipping a quad, the generator deterministically chooses the
diagonal that first maximizes the minimum nearest-local integer cross squared,
then the total cross squared, with the original fan diagonal as the stable tie
break. The complete leg geometry retains the contract's 1.3 length scale below
the hip boundary.

All six source textures are 32x32 and hash-pinned in the manifest. Material 0
(`Texture_0`, CI4) covers body and limb joints; materials 1-3 cover tongue
joint 15; materials 4-5 provide body details on joint 1. The manifest pins each
CI4/CI8 format, palette size and permitted runtime-joint set, while
`runtime-report.json` inventories the generated CI and palette byte streams.

Runtime positions use nearest local signed-16-bit quantization with shared
source-position keys. Plain nearest rounding collapses 32 triangles: 16
surface triangles and 16 caps. The contract records the exact minimum set of
14 adjacent-lattice overrides that removes those degeneracies, plus 3 further
individually necessary minimum-error adjacent overrides that keep the packed
elbow/wrist rims as distinct degree-2 cycles. The decoded display audit proves
all 17 one-coordinate, one-unit changes are declared and necessary. The final
payload has zero degenerate triangles, minimum integer cross squared one, and
all 414 owner-side rim edges closed across the 24 capped owner loops.

## Current candidate fingerprints

These values are pinned for drift detection while the manifest still has
candidate status. A candidate pin is not evidence that editor or runtime gates
passed, and it does not freeze the ABI:

- Source SMD SHA-256:
  `e80025a850afbea560daa27bdf91b93df7a16aa435cbd80c14a3d2430c09673e`
- Pinned Mewtwo donor resource `0xB7C`: 99,552 bytes, SHA-256
  `cb44cf23a4dbd4bb3f2b2ead1d2ce7e2552a8703d4b46150f8745e97053c0c9f`
- Contract-definition SHA-256:
  `74eb086bffd8a7e8979e83f48852e2034a3ba86be18f466e62692ae47dbd556a`
- Generated `character.bin`: 183,416 bytes, SHA-256
  `c8eab35271e9f5e697a8609209261044a2f48df48bba5a223075c2b7196bc5e7`
- Geometry semantic SHA-256:
  `f9b0877d6d3ffd2feb0e212a49cb0cb571c3a856535d6201fd4b8163bb013b71`
- Ownership semantic SHA-256:
  `dd71607823ae76541e5d0022bcf137128967e54c29eb03c22c3eaafb68d5bb15`
- Bind-local semantic SHA-256:
  `7cac5fc93bf469eace2e78db426ad1737b0f8a684a9ad398becad6857921ea2c`

The manifest also pins the current raw `.blend` at 184,986 bytes with SHA-256
`3256b5fb549606e4204693db83b6e0859d2a7112634be746a4902250e395cbc1`.
That value identifies only this checked-in candidate file. Blender can vary raw
container bytes between processes because of non-semantic session metadata.
Semantic regeneration is established by the Blender audit's exact bone, bind,
triangle, owner, material, UV, position and normal comparisons. These pins must
be rechecked at freeze; their presence does not change the current candidate
status.

## Reproducible generation and static validation

Run from the repository root:

```powershell
python scripts/update_gengar_model_contract_bind.py --check
python scripts/generate_gengar_model_v1.py
python scripts/validate_gengar_model_v1.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' `
  --background --python scripts/validate_gengar_model_v1_blend.py
python scripts/report_gengar_runtime.py `
  --json extra_characters/Gengar/runtime-report.json
```

`generate_gengar_model_v1.py` is non-mutating by default: it builds both files
in a temporary directory, audits them, and requires the generated
`character.bin` to equal the checked-in candidate byte-for-byte. Use
`--refresh-canonical` only while intentionally replacing this still-unfrozen
candidate. Once the contract is frozen, structural changes require an explicit
ABI revision rather than an in-place refresh.

The static character audit independently validates contract/source/material
hashes, complete source lineage, hierarchy and descriptor parity, both bind
tables, relocation-chain integrity, display wrappers, decoded `Vtx` bytes,
triangle ownership, boundary topology, quantization and deterministic binary
regeneration. Static success is not editor or gameplay evidence.

## Articulation evidence boundary

Mechanical qualification has a strict collision gate independent of seam and
inheritance checks. For every evaluated packed pose, a BVH broad phase audits
all visible-owner pairs except the 12 declared adjacent articulation
interfaces and deliberate body/tongue contact. The evaluator then checks
strict interior segment-triangle crossings, positive-area coplanar overlap,
supported closed-part containment and every intermediate packed one-unit step
for open-owner pairs.

The qualification runner completed, in order, `right_arm`, `left_arm`,
`right_leg`, `left_leg`, and `full_model`. Across their exact packed one-unit
sweeps, all 18,415 samples passed with zero failures. The supported offline
rotation envelope is:

| Chain | Right | Left mirror |
|---|---|---|
| shoulder Z | `[-8°, 60°]` | `[-60°, 8°]` |
| elbow Z | `[-45°, 20°]` | `[-20°, 45°]` |
| wrist Z | `[-20°, 30°]` | `[-30°, 20°]` |
| hip X | `[-70°, 70°]` | `[-70°, 70°]` |
| knee X | `[-15°, 120°]` | `[-120°, 15°]` |
| ankle X | `[-60°, 45°]` | `[-45°, 60°]` |

The manifest status string is
`offline-static-and-blender-qualified-runtime-unverified`, and the tracked
qualification ledger deliberately records `runtime_qualified: false`.
The superseded right shoulder `-25°` and mirrored left shoulder `+25°` remain
rejected because they penetrated the body. Offline qualification does not turn
these ranges into gameplay or lifecycle evidence.

## Candidate history

Nothing from the exploration phase was deleted. Provenance and exact hashes
live in `model-abi-v1.json`:

- `gengar-rigid-pre-cleanup` is the legacy runtime-tested control: 630 measured
  displayed triangles and character SHA-256
  `c0368d89f5fcc3f19489900494c1642191c5d0b0449f093318cfc454a17e8b44`.
- The 922-triangle pair at `d0e12da` is a legacy candidate, not a current or
  canonical asset.
- The 1,106-triangle pair at checkpoint `98616d7` is a legacy candidate, not a
  current or canonical asset.
- The tracked Blender experiments and ignored diagnostic binaries are an
  inventory for comparison only. Their labels, byte sizes and hashes are in
  the manifest.

The complete experimental dirty state is preserved at commit
`98616d7a697463fe22cfb69f2f11c77a3e0b64a7` on branch
`codex/gengar-model-foundation-experiments-20260908`.

## Scope and limitations

- The Model ABI candidate is animation-free. Files under `animations/` are a
  separate package layer and do not change what the Blender/model-pair gate
  proves.
- Rotation ranges are supported by deterministic static/Blender packed-pose
  evidence only. They are not runtime-supported until the corresponding live
  gates pass.
- Project64 is not a substitute for the reproducible static and headless
  Blender audits. Per the current workflow preference, avoid emulator-driven
  visual confirmation unless it is the last available way to establish a
  genuinely runtime-only gate; those live gates remain pending in the
  meantime.
- Tongue geometry belongs to joint 15 and is hidden by default. Visibility and
  move-specific tongue behavior are outside this foundation gate.
- Hitboxes, hurtboxes, grabs, effects, slope-foot logic and item attachments
  retain donor-facing indices and still require lifecycle validation against
  the new visible geometry.
- Costumes and expressions use the separate, actor-owned file-6 resource
  described in [PRESENTATION.md](PRESENTATION.md). Its validation is separate
  from the unchanged Model ABI foundation.

## Credits

The model uses the supplied Pokemon Stadium 2 Gengar mesh and its six original
32x32 textures. Pokemon Stadium 2 and Gengar are copyright Nintendo, Creatures
and Game Freak; they are included for this noncommercial project. The project
owner supplied the 16x16 stock icon. The VS damage-HUD Poke Ball comes from
Pikachu's native Smash 64 resources.
