# Skellington first-pass validation — 2026-11-21

Historical first-pass checkpoint. The user's later Mac animation return and the
current ROM are recorded in [the return integration record](skellington-animation-return-2026-11-21.md).

Status: first-pass model, animation, build and compiled-ROM checks passed offline.
Live gameplay has not been tested by the agent. The user runs the emulator.

## Source and base

- Independent repository: `C:/Users/jack/smashremix-skellington`.
- Branch: `codex/skellington-foundation`.
- Base: updated upstream `main`, `62fef3ba4dae68f7fd157e33787784e83ff26a85`.
- Pinned Smash Remix submodule: `5e04fe7fcd023cd43c71f25f89bb6e810d254d55`.
- Humanoid rig foundation: `16aeaa2`; all 26 joint names/rest transforms retained.
- Authored source: `extra_characters/Skellington/skellington.blend`.
- Source SHA-256:
  `28ED401BEE199EE8497549DD559E67128D153E0939CA55185DAD54CE7F852859`.
- Source asset ZIP SHA-256:
  `385b66dd3534ec2309d87a8994dfc9b3c5453da71ef3359e75ed7038c51cbadb`.

The initial trial of the main checkout's Gengar development merge was excluded:
its custom submodule contained unconditional `Character.id.GENGAR` references
and could not build an independent Skellington package. The final branch uses
today's upstream main and its official pinned submodule. No shared guard or
missing-resource workaround was added. Boris, Humanoid and the main checkout's
uncommitted Gengar work were left intact.

Blender 5.2.0 LTS on this Windows PC performed fitting, animation authoring,
native export and CPU rendering. No Mac step was required. Dependencies were
copied from the existing locked environment; no packages were installed,
upgraded or relocked. `Pipfile.lock` remains the upstream version.

## Model and animation evidence

The final model has 5,010 exported triangles: 3,502 body, 748 held head and 760
scary head. It uses eight packed 64×32 RGBA16 texture tiles, 4,096 bytes each.
`character.bin` is 244,360 bytes, with 11,640 bytes below the 256,000-byte working
budget. No simplification was required. The normal head geometry is reused by
the projectile; it is not copied into another graphics resource.

Source SMD V coordinates were checked against the companion OBJ and inverted
during one-time preparation. UV clipping preserves each atlas tile's appearance.
Source regions are fitted to the original rig, with rigid ownership and joint
caps. Images are packed in the saved `.blend` for portability.

All 48 bound Actions export successfully, producing 43 distinct native motion
files. The final source preserves markers/durations and loop endpoints. The two
neutral-special Actions were refined to keep the held skull's face readable
from both gameplay sides. All 21 A-attack contact poses, four signature motions,
and the corrected idle/model silhouette were visually inspected.

Evidence is retained locally under `artifacts/skellington/`:

- `source/archive-audit.json` and `source/fitting-v5/model-import.json`: original
  archive, fit report and packed-texture preparation.
- `pipeline/v5-model/`: actual model serialization and measured head bounds.
- `pipeline/v5-model-contract.*`, `pipeline/v5-textures-contract.*`: actual-source
  mesh/pixel/UV edit round trips, restoration, native texture parity and rejection
  of unsupported input; no source saves.
- `pipeline/final-animation-contract.*`: final source, 48 Actions, marker/pose/
  loop checks and unchanged source hash.
- `pipeline/final-python-tests.log`: 41 passing format/profile/model/texture/
  binding/atomic-install checks. Compiled checks are run separately.
- `animations/v5-inspection/`, `v5-contacts/`, `v5-signatures/`, `v6-proof/`:
  model and animation renders, with per-render manifests.
- `animations/skellington-head-toss.gif`: Blender motion preview; no native
  projectile or particle effects are simulated in this GIF.

The native head has local bounds `[-46,-8,-38]` through `[46,82,64]`, center
`[0,37,13]`. The weapon attributes encode diameter 110 for native radius 55,
including the fit margin. The projectile remains upright so the off-center
shared head display and measured map/attack bounds stay aligned. Native reflect
velocity logic is retained. An explicit native deletion callback clears the
original owner's active-head handle.

The spin throw uses a package-scoped native attachment selector for Skellington's
forward-throw action. It selects the existing posed right hand instead of the
foundation's fixed compatibility joint, preserving the rig and native capture/
release ownership. All other characters/actions keep the original selector.

## Build and compiled checks

Use `scripts/build-skellington.ps1`. It exports model, animations and generated
move data together, then appends/assembles/CRC-fixes the ROM and captures matching
symbols and hashes. `artifacts/skellington/builds/latest-build.json` identifies
the latest successful capture; a failed build does not qualify the character.

Successful capture:

- Folder: `artifacts/skellington/builds/20261121-211144-842-Skellington/`.
- ROM: `Skellington.z64`; fighter ID `0x4D`.
- ROM SHA-256:
  `059D4970FDCC85E0E43C0D31A23AB10032DE9F59BC15D47BFCCFAB3F22469CDE`.
- Matching symbols: `symbols.log`, SHA-256
  `12B4C0EDD4DEE923238889B59AC6F61F792529B6E87F8B61773B468C5C78446E`.
- Source donor: `CF2E1875A9B136975E03799FEB1EF38D1C351EC153017CE077E3092C72627846`.
- Vanilla ROM: `15592E79D3C5295CEF4371D4992F0BD25BEC2102FC29644C93E682F7EA99EF3D`.
- Native InputDelay matches canonical SHA-256
  `A7BF31D8878F167F6038B6847D9A2F455515E92D619D2F78A7E4752CFE4F80D6`.
  The build guard remained enabled; no diagnostic bypass was used.

Checks against this exact ROM and its matching symbols:

- **15 Skellington compiled checks passed:** all 48 exact animation resources,
  six special dispatches, synchronous head display substitutions/restoration,
  once-only projectile release, measured attack/map bounds, native reflection,
  lifetime/deletion/owner cleanup, ground/air transition state, rising impulse/
  flames/helpless/landing, native forward-throw release and scoped attachment.
  `artifacts/skellington/validation/runtime.log` records the run.
- **Four inherited compiled selector checks passed.** One optional comparison
  against a prior custom-character ROM was skipped because no qualified prior
  Skellington ROM exists. `validation/inherited-runtime.log` records the run.
- **Six Python move/projectile contract checks passed**, in addition to the 41
  format/profile/model/texture/pipeline checks above.
- **Fresh-process reproduction passed:** all 52 generated outputs, all four
  source hashes and all 69 captured package inputs match the successful build.
  ROM/symbol hashes were checked again. Evidence:
  `artifacts/skellington/validation/reproducibility.json` and `.log`.

The bounded MIPS checks execute the compiled callbacks and the tested native
lifetime/throw paths. Rendering submission, allocation, particles and stage
geometry remain explicit test boundaries. This is offline verification, not
an emulator session or a claim of completed live qualification.

## User-run gameplay acceptance

Offline checks verify structure and the tested code paths. They do not establish
live rendering, controller feel, balance or complete gameplay acceptance.

1. Select Skellington; inspect portrait/name, spawn, both facings, normal model,
   idle/walk/run/stop/turn, short/full/double jumps, fall, landings and taunt.
2. Test Head Toss on ground/in air, repeated input, landing during the move,
   shields, reflection, stage impact, expiry, simultaneous players, owner KO and
   respawn. Confirm one projectile and an immediate normal-head return.
3. Test Pumpkin Burst from ground/air, hits and misses, walls/ceilings/ledges,
   interruption, helpless fall and special landing; confirm visible flames.
4. Test Fright from ground/air, hit/shield/whiff and damage interruption. Confirm
   one hit per target, ordinary hurtboxes and reliable normal-head restoration.
5. Test all punches/kicks/tilts/smashes/aerials, angle variants, hit reach,
   interruption, landing recovery/autocancel and jab continuation.
6. Forward-throw small and large opponents near both stage edges. Check wrapping,
   full spin, following attachment, exactly one release, damage and launch.
7. Check damage/capture/death/respawn, shields/items, ledges/get-up attacks and
   native inherited actions; test Tag Team if used.

The enlarged skull currently retains the source's grin. Other throw directions,
get-up/ledge attacks and ordinary lifecycle motion remain inherited. These are
explicit first-pass limits, not claims of bespoke animation coverage.
