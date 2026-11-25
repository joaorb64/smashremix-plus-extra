# Humanoid candidate validation — 2026-09-19

Historical evidence from the separate humanoid checkout. Boris's current
package and build evidence are documented in `boris-validation.md`.

The implementation is a **candidate undergoing user-run emulator validation**.
The user's first screenshot shows the mannequin in a match, but special moves
such as B caused a TLB load exception. Full runtime acceptance remains pending;
the profile is still marked `candidate`.

## Special-move crash

The reported exception is `PC=0x800EDF40`, `VA=0x00000004`. The faulting instruction
is `lw t6,4(a0)` inside `gmCollisionGetFighterPartsWorldPosition`: the incoming
joint pointer is null. Falcon's shared punch selector recognizes specific
fighter IDs; the new Humanoid ID fell through to Kirby's engine joint 30.
Humanoid's native skeleton has engine joints 4–29, and the correct right-hand
joint is 16 (`fp+0x928`). This is missing donor integration, not a Blender pose
or mesh deformation problem.

The repair uses the repository's existing package-additions mechanism to
register Humanoid in five selectors: punch joint, punch/kick/entry effect
descriptors, and entry's direct file pointer. The three effect descriptors use
Humanoid's own loaded native resource slots instead of Captain's global cells.
Build-time guards reject missing additions. Other fighters retain their
existing branches and fallbacks. Native special actions remain enabled.
The configuration also preloads native effect files `0x14D` and `0x15E` for
Tag Team, matching Falcon's resource-persistence requirements.

The bounded source audit also confirms the down-B attachment joint exists and
up-B's catch action creates its required hidden joint. Live retesting must
cover neutral B and down-B on ground and in air, up-B both hitting and missing,
entry/respawn, and special effects across character swaps in Tag Team.

## Verified

- Clean branch from +EXTRA `43776c4192250bf6bec875c6d6e9949eddc9dc77` with its
  pinned Smash Remix submodule `5e04fe7fcd023cd43c71f25f89bb6e810d254d55`.
- Native baseline and an untouched matched Captain Falcon donor clone compile.
- The native skeleton profile reproduces both descriptor tables, dependency
  chains, hand variants and electrical-effect display references.
- All 23 Python format, profile and model tests pass.
- Blender integration checks pass: editing an Action changes its animation
  binary; editing mesh vertices changes the model; restoring source geometry
  restores identical output; export preserves the skeleton and source file.
- Invalid weights, cross-joint triangles, hierarchy/rest edits, unsupported
  deformation settings and animated materials fail explicitly. Exporting
  Actions from Rest Position is rejected instead of producing static output.
- Decoded animation poses agree with evaluated Blender poses within native
  quantization bounds. The starter loop contains 60 intervals; the articulation
  one-shot contains 160. Each has all 26 joint tracks.
- Blender renders of the delivered mannequin show the bind pose, deep limb
  bends, overhead reach, torso/head rotation, raised knees and crouch/reach.
- Fresh Blender exports reproduce the four generated package binaries.
- Full export, character append, assembly and CRC generation pass. Extracted
  ROM action entries point to the exact generated idle and taunt bytes with
  the required joint-unlock flag and preserved native moveset scripts.

The source is `extra_characters/Humanoid/humanoid.blend`: 1,004 triangles,
16 visible rigid body sections, and a native-compatible 26-joint armature.
Blender 5.2.0 LTS was used. The existing Python dependency lock is unchanged.

## Build evidence

Build artifacts are local, ignored outputs. Paths below are relative to the
worktree `C:/Users/jack/smashremix-humanoid`.

| Build | Local evidence | SHA-256 of ROM |
| --- | --- | --- |
| Native baseline | `artifacts/humanoid/native-baseline/build.json` | `7EFEC9E0983656BB0219A23C511CD1505A5F84D524E50AD4284DC1C7EB4D1403` |
| Matched untouched clone | `artifacts/humanoid/builds/20260919-163121-251-Humanoid/build.json` | `E1EA0F2B938F8760DC3ABF70499F83D87D965240E06635F6E9BD1A867636D814` |
| Initial mannequin (special-move crash) | `artifacts/humanoid/builds/20260919-164807-203-Humanoid/build.json` | `E0DD8891EC239FB7E3FE431B3A7EAC781A1D1B22F4802DD486D856086DC099C3` |
| Special-move repair; awaiting user retest | `artifacts/humanoid/builds/20260919-180249-208-Humanoid/build.json` | `CBDE48BD02025F3CFCF30AF0C0673DAEC8A8E37DB872D2D94F39B7298E604964` |

The initial build resolves Humanoid to fighter ID `0x4D`. Each scoped build folder
contains an immutable `Humanoid.z64` snapshot and logs. Its manifest links to
the export report with exact source/profile/output hashes. The native baseline
ROM is `smashremix/ssb64asm.z64`.

The repair build also resolves Humanoid to `0x4D`. It includes its matching
immutable `symbols.log`; the manifest hashes package assembly/addition files
as well as binary assets. The `.blend`, profile, mesh and both animation
binaries are unchanged from the initial candidate, so authoring work can
continue on the same Blender file once the runtime checks pass.

All five compiled-ROM regression checks pass for this repair build; evidence
is `artifacts/humanoid/builds/20260919-180249-208-Humanoid/runtime-tests.txt`.
They execute the real selector instructions and verify the profile's right
hand, Humanoid-owned native effect descriptors/resource slots, constructor
calls, register restoration, and the terminated Tag Team preload list
`[0xEB, 0x14D, 0x15E, 0]`. Other fighters' selections and Kirby copy cases
match the previous immutable ROM after accounting for symbol relocation.
All 23 existing Python tests also pass. Six isolated assembler guard checks
verify that a complete hook set compiles and omitting any one hook fails.
These checks establish the compiled repair, not observed gameplay success.

After final exporter validation and locking changes, a fresh standalone export
at `artifacts/humanoid/exports/20260919-165913-24lku55p/export.json` reproduced
all four package hashes from the initial ROM manifest. Targeted orchestration
checks cover both build/export lock directions, lock release, rejected tool
versions, conflicting arguments and preservation of package files when staged
outputs are missing or disagree with their recorded hashes.

## Remaining acceptance gate

Follow the live checklist in `extra_characters/Humanoid/README.md`, using the
recorded ROM snapshot and fighter ID. First qualify the native baseline and
untouched clone. Then test the mannequin's loops, one-shot return, native/custom
transitions, attachments, visual states, damage, death and respawn. Finally
edit both a mesh and an Action, rebuild, and observe both changes in game.

Record the final ROM hash and observed results before freezing the profile.
Build success, byte-level validation and Blender images do not replace that
gate. There is no runtime qualification or frozen skeleton claim in this
candidate.
