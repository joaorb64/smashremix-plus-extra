# Gengar Model ABI v1 validation

Validate this candidate in order. A later gate cannot repair or substitute for
an earlier one: build success is not spawn evidence, a Blender pose is not
Project64 evidence, and one clean frame does not prove a full articulation
range.

Current status: the contract, regenerated static pair, bind/topology/parity
audits, and all five ordered offline mechanical stages pass. The final ledger
after regression collection is 19 passed, 7 pending and 0 failed gates.
GoldenEditor, CSS/spawn, arm and leg runtime mechanics, full-model runtime
diagnostics, the fighter lifecycle, and the freeze/tag gate remain pending.
The manifest must remain `status: "candidate"`; its exact status string for the
motion envelope is
`offline-static-and-blender-qualified-runtime-unverified`, and the
qualification ledger records `runtime_qualified: false`.

## Gate 1: source and bind contract

From the repository root:

```powershell
python scripts/update_gengar_model_contract_bind.py --check
python scripts/validate_gengar_model_v1.py
```

Acceptance requires:

- `model-abi-v1.json` validates as `gengar-model-abi-v1` with candidate status.
- Exactly 32 joints have the fixed Mewtwo order, parents, kind/depth words,
  44-byte descriptor stride and high/low descriptor offsets `0x42D0` and
  `0x88C8`.
- Joint 31 remains the light-item attachment; dynamic heavy-item engine joint
  36 / descriptor 32 remains outside the fixed array.
- All 32 generated bind-local transforms equal the manifest in both descriptor
  tables.
- The source SMD, six material PNGs and 99,552-byte Mewtwo donor resource match
  their manifest hashes.
- The structural and gameplay/attachment joints own no visible geometry.

## Gate 2: geometry, ownership and N64 output

The same static audit must prove:

- 680 input triangles with complete source lineage;
- 1,010 partitioned surface triangles and 414 cap triangles;
- 1,424 runtime triangles and 4,272 duplicated `Vtx` records;
- geometry only on joints
  `[1, 3, 4, 5, 11, 12, 13, 15, 19, 20, 21, 25, 26, 27]`;
- exact per-joint runtime triangle counts
  `{1:440, 3:80, 4:84, 5:54, 11:80, 12:84, 13:54, 15:54,
  19:76, 20:90, 21:80, 25:74, 26:92, 27:82}`;
- exact per-joint surface counts
  `{1:398, 3:52, 4:44, 5:34, 11:52, 12:44, 13:34, 15:54,
  19:44, 20:48, 21:56, 25:44, 26:49, 27:57}` and cap counts
  `{1:42, 3:28, 4:40, 5:20, 11:28, 12:40, 13:20, 15:0,
  19:32, 20:42, 21:24, 25:30, 26:43, 27:25}`;
- all 12 contract boundary graphs are one connected degree-2 cycle;
- every cross-owner surface edge has total incidence two with one incident
  triangle from each owner;
- both owners have one reversed-winding cap per rim edge, for 414 cap triangles
  across 24 closed owner-side rims;
- arms use exact symmetric absolute-source-X double clipping at
  `U = 25.443329` and `W = 27.6`, with no source-triangle owner overrides;
- clipped quads choose a diagonal deterministically by maximum minimum
  nearest-local integer cross squared, then maximum total cross squared, then
  the original-fan diagonal tie-break; legs remain clipped at source-Z `3.5`
  and `1.0`, and no global weld is performed;
- the generated display lists decode to the exact contract-derived positions,
  normals, UVs, materials and owners;
- exactly 17 declared adjacent-lattice overrides are the only quantization
  deviations: 14 are necessary to eliminate all 32 nearest-rounding
  degenerates (16 surface and 16 cap), and 3 are separately necessary to keep
  the packed elbow/wrist rims as distinct degree-2 cycles; the selected payload
  has zero degenerate runtime triangles and minimum integer cross squared one;
- both descriptor tables point each populated joint at the same valid display;
- the relocation chain keeps the donor chain as a prefix and terminates at the
  no-resource sentinel `0x3FFFC` where required; and
- two independent `character.bin` builds are byte-identical to each other and
  to the checked-in 183,416-byte candidate.

The boundary edge counts and exact source centroids are:

```text
1-3     8  (20.452500125, -7.481910125, 38.51284575)
1-11    8  (-20.471839, -7.453565375, 38.5118565)
1-19   14  (15.291382428571428, -5.304397285714286, 12.394544142857143)
1-25   12  (-15.858423833333333, -3.939410083333333, 13.03992325)
3-4    20  (25.443329, -5.65575545, 29.511936600000002)
4-5    20  (27.6, -6.03792945, 28.434297700000002)
11-12  20  (-25.443329, -5.4984723, 29.4636718)
12-13  20  (-27.6, -5.7580507, 28.3868676)
19-20  18  (16.612242722222224, -5.042403444444444, 3.5)
20-21  24  (16.738708374999998, -4.733701333333333, 1.0)
25-26  18  (-16.715495777777775, -5.089963944444444, 3.5)
26-27  25  (-16.71237924, -5.17095784, 1.0)
```

Current observed semantic digests are:

```text
definition 74eb086bffd8a7e8979e83f48852e2034a3ba86be18f466e62692ae47dbd556a
geometry   f9b0877d6d3ffd2feb0e212a49cb0cb571c3a856535d6201fd4b8163bb013b71
ownership  dd71607823ae76541e5d0022bcf137128967e54c29eb03c22c3eaafb68d5bb15
bind-local 7cac5fc93bf469eace2e78db426ad1737b0f8a684a9ad398becad6857921ea2c
character  c8eab35271e9f5e697a8609209261044a2f48df48bba5a223075c2b7196bc5e7
raw-blend 3256b5fb549606e4204693db83b6e0859d2a7112634be746a4902250e395cbc1
```

The checked-in files are 183,416 bytes for `character.bin` and 184,986 bytes
for the raw `.blend`. These are pinned candidate fingerprints, not a
frozen-status, articulation or runtime verdict.

## Gate 3: Blender parity

Run the paired, non-mutating regeneration followed by the independent Blender
audit:

```powershell
python scripts/generate_gengar_model_v1.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' `
  --background --python scripts/validate_gengar_model_v1_blend.py
```

Acceptance requires one mesh and one armature, 32 runtime bones with the exact
parent graph and bind matrices, no extra control bones, no actions, 1,424
triangles, 4,272 vertices, one full-weight owner per triangle, and exact
contract parity for material, UV, quantized position and stored normal.

Do not use raw `.blend` equality as the regeneration test. Blender may change
non-semantic container/session bytes between processes. The raw hash identifies
the checked-in candidate file; the audit proves semantic equality. Reconfirm
both the raw checked-in container and semantic pins at final freeze.

## Gate 4: GoldenEditor bind pose

First validate the installed editor without opening a ROM:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/launch_goldeditor.ps1 -CheckOnly
```

After a fresh scoped build, create a disposable original-slot mirror. Never
edit the production ROM directly and never commit the mirror, editor backups,
screenshots or reports:

```powershell
python scripts/prepare_gengar_goldeditor_rom.py `
  --report artifacts/goldeditor/gengar-model-v1-report.json
powershell -ExecutionPolicy Bypass -File scripts/launch_goldeditor.ps1
```

Use the actual file picker, not the Model Editor's cached ROM textbox. Inspect
the mirrored matched main/model pair. Acceptance requires an intact bind-pose
model, expected materials, all visible regions present, no displaced child
geometry, and no malformed resource/relocation behavior.

Status: **pending**.

## Gate 5: fresh focused build, CSS and spawn

Confirm the input-delay source is clean, then build only Gengar:

```powershell
if ((Get-FileHash src/InputDelay.asm).Hash -ne `
    (Get-FileHash smashremix/src/InputDelay.asm).Hash) { throw 'InputDelay mismatch' }

powershell -ExecutionPolicy Bypass -File `
  .codex/skills/develop-smash-remix-character/scripts/build-character.ps1 `
  -Character Gengar
```

Acceptance requires exit code zero, `Added Character: GENGAR`, a fighter ID
parsed from this build, and a newly written 65,536,000-byte ROM. Record that
ROM's hash and do not reuse an ID, hash or screenshot from an older build.

Only when these genuinely live-only checks become necessary, restart
Project64 before each run and validate CSS, then spawn, inspecting each capture
before advancing. Gengar's name and visible model must be present; a responsive
bonus-slot panel showing another fighter is not evidence. Project64 is a last
resort for this candidate, not a default validation path.

```powershell
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 launch
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 `
  select-character -Character Gengar
```

The bind gate passes only when Gengar is intact on CSS and after match spawn,
with no exception, missing region, displaced structural child, open socket or
material corruption.

Status: **pending**.

## Gate 6: right arm only

The deterministic evaluator ran against the exact pinned `.blend` in the
required order `right_arm -> left_arm -> right_leg -> left_leg -> full_model`.
Each report records the contract definition, Blender and qualification-tool
hashes and the packed FigaTree values evaluated. Non-target joints return to
bind between isolated shoulder, elbow, wrist and combined poses.

The collision gate audits every visible-owner pair except the 12 declared
adjacent articulation interfaces and deliberate body/tongue contact. Its BVH
broad phase feeds strict interior segment-triangle crossings, positive-area
coplanar overlap, supported closed-part containment, and packed one-unit
open-owner sweeps. Attachment continuity, cap-center agreement and a visually
plausible still do not substitute for these results.

The right arm supports shoulder Z `[-8°, 60°]`, elbow Z `[-45°, 20°]`, and
wrist Z `[-20°, 30°]`. The left mirror supports `[-60°, 8°]`, `[-20°, 45°]`,
and `[-30°, 20°]`, respectively. Eight right-arm and eight left-arm poses each
passed 2,090 packed sweep samples with zero failures. The superseded right
shoulder `-25°` and mirrored left shoulder `+25°` remain rejected because the
forearm/hand penetrated the body.

If later runtime-specific confirmation is necessary, the package Taunt
diagnostic is the phase-local carrier; its action flag must allow the normally
locked shoulder channel to evaluate. For each endpoint, inspect the anatomical
rotation center, axis and direction, child inheritance, cap attachment,
ownership boundary, intersection/orbiting and exact return to neutral. If a
cut or pivot fails, change the manifest and regenerate both model outputs
before changing animations.

Status: **offline right-arm and mirrored-arm mechanical gates passed; runtime
arm mechanics pending**.

## Gate 7: right leg, then mirrored side

The right leg supports hip X `[-70°, 70°]`, knee X `[-15°, 120°]`, and ankle X
`[-60°, 45°]`. The left mirror supports hip X `[-70°, 70°]`, knee X
`[-120°, 15°]`, and ankle X `[-45°, 60°]`. Isolated endpoints, combined
hip/knee motion and airborne chains passed the same matrix, attachment,
crossing, coplanar, containment and swept-path gates. Nine poses on each side
passed 5,014 packed sweep samples, for 10,028 samples and zero failures. This
proves offline mechanical articulation, not foot planting or runtime behavior.

Status: **offline right-leg and mirrored-leg mechanical gates passed; runtime
leg mechanics pending**.

## Gate 8: full model and fighter lifecycle

The full-model stage passed bind, both arms extended, both elbows bent,
crouched legs, one leg raised, combined limbs and the maximum supported
articulation envelope. Its seven poses contributed 4,207 packed sweep samples
with zero failures. Across all five ordered stages, 18,415 packed sweep samples
passed with zero failures. This passes the full-model Blender mechanical gate;
it does not pass the following runtime lifecycle sequence:

1. CSS
2. Entry/spawn
3. Idle
4. Ground movement
5. Jump/fall
6. Shield
7. Damage and interruption
8. Death
9. Respawn

The progressive helper captures these stages and records hashes and inputs:

```powershell
powershell -ExecutionPolicy Bypass -File `
  scripts/validate_gengar_runtime_lifecycle.ps1 `
  -RomPath .\ssb64asm_extra.z64 `
  -ExpectedRomSha256 <fresh-build-sha256> `
  -FighterId <fresh-build-id> `
  -ThroughStage Css
```

Advance `-ThroughStage` only after inspecting the prior evidence: `Spawn`,
`Idle`, `Movement`, `JumpFall`, `Shield`, `Articulation`, `Damage`, then
`DeathRespawn`. Screenshots and `run.json` belong under `artifacts/` and must
not be committed. Movement, articulation, damage, death and respawn require
runtime-specific judgment; process responsiveness alone cannot prove them.
Project64 should be the last-resort tool for those genuinely live-only
questions, not a substitute for deterministic static, packed-pose and headless
Blender validation. Per the current workflow preference, leave live gates
pending rather than relying on emulator-only visual confirmation.

Status: **offline full-model mechanical gate passed; full-model runtime
diagnostics and lifecycle pending**.

## Freeze gate

Only after every gate above passes:

- change the manifest status from `candidate` to `frozen`;
- reconfirm or update the exact checked-in Blender and `character.bin` byte
  sizes and SHA-256 values;
- reconfirm the geometry, ownership and bind-local semantic digests;
- record the fresh build ID, ROM hash and editor/runtime evidence outside
  tracked source artifacts;
- rerun the complete static, Blender and lifecycle regression suites;
- confirm `src/InputDelay.asm` equals its canonical project copy;
- ensure no ROM, log, screenshot, build tree or editor backup is tracked; and
- tag the exact frozen commit.

After freeze, animations, exporters and Blender-only controls may evolve, but
runtime joint indices, parents, bind pose, pivots, geometry ownership and
topology require an intentional Model ABI v2.

## Historical evidence boundary

The runtime-tested rigid control at `gengar-rigid-pre-cleanup` and the older
922- and 1,106-triangle articulated candidates remain useful provenance. None
of their CSS, spawn or lifecycle observations qualifies this 1,424-triangle
candidate. Exact legacy hashes and paths are preserved in `model-abi-v1.json`.
