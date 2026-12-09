# Training preview heap overflow - December 9, 2026

The user reproduced `ML ALLOC OVERFLOW 65537` immediately on entering Training
with `EXTRA29-GROUND104-C7EBF877-SRAM96.z64` (SHA256
`6b1c6e14f7ae1268befa0e072306a73269eeec08ffecd3f88d4fc74e99e720f6`).
That candidate is withdrawn. Its previous 72 passing checks did not establish
safe scene entry because they explicitly mocked particle registration.

## Cause and regression

Native `syMallocSet` prints its heap ID, rather than the requested byte count.
65537 is `0x10001`, the CSS heap reserved for the shared Kirby/J Kirby File
closure. Actual cold File allocations consume all 485104 bytes. Real particle
bank registration also consumed 2080 bytes there in normal mode. The following
6992-byte J Kirby allocation then exceeded the ceiling by `0x820`.

The existing Tag Team hook suspended the alternate fighter heap for both
particle allocations only in Tag Team mode. Normal-mode CSS initialization
used that same temporary heap without the suspension.

The exact shipped ROM fails the native cold-preload test on all five CSS
screens in normal mode. The five Tag Team controls pass. The regression uses
actual native File recursion, both allocators, particle allocation/relocation,
and native 120/7 File-status capacities. ROM DMA/VPK and GObj registration
are explicit service boundaries. Early attempts with missing particle BSS or
overlay mappings are retained as fixture failures, not crash-cause evidence.

Negative evidence: `artifacts/training-slot0-stability-20261209-v1/`, especially
`repro-particles-v5.json` and `old-ROM-regression.json`.
Primary sources: [syMallocSet](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/sys/malloc.c)
and [efParticleGetLoadBankID](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ef/efparticle.c).
Exact retrieved source bytes and hashes are preserved with the evidence.

## Changes

Commit `24714b3f` always suspends the fighter/File alternate heap across both
particle bank allocations, then restores the exact previous pointer. Particle
banks consequently belong to the scene and survive preview-buffer recycling.
Arena reset also clears the temporary `TagTeam.load_all_files_.always_load`
override so a previous match cannot force unrelated full loads on CSS entry.

The regression fixture now has an explicit `real_particles=True` path. New
compiled checks cover cold registration on all five CSS screens in normal and
Tag Team modes, every concrete preview kind, bank pointers outside recycled
preview arenas, bank capacity, and cleanup of the stale File override.

## Replacement build

`artifacts/training-stability-20261209-r1/EXTRA29-TRAINING-FIX-SRAM96.z64`

- SHA256: `bf71b805293fddc80ba9bfa1db15719d76a3e89998aaadafa01ffd62183ffc34`
- CRC: `458CFB46-C777C5B2`; source checkpoint: `24714b3f`.
- Fresh append/assembly and boot/DMA/CRC checks pass.
- All 75 matching controls pass with zero failures or skips (230.370 seconds).
- All 5453 tracked character/stage inputs and captured shared build inputs are
  unchanged across the build. All 29 character packages remain installed.
- Compiled Bomberman 199 and Sub-Zero 61 motion resources and processed Main/model
  pairs match the installed source. No private character trial was adopted.
- Save format and canonical InputDelay remain unchanged. No dependency changed.
- The new save namespace is separate; no existing save or emulator was opened,
  reset, migrated, or otherwise modified.

## Native scene qualification

Nine actual native Story/Training/VS CSS startup and teardown cycles pass
(203.1 seconds). Matching current Boot code calculated all 126 animation-size
rows; old roster sizes were not reused. Actual object pools, fighter/UI
constructors, destructors, and particle banks execute compiled instructions.
The task update/render loop, ROM DMA/VPK, audio, kernel/controller services,
lighting, and libc zeroing are explicit fixture boundaries.

Each scene returns to exactly the same heap endpoint on every repetition:

| CSS | Heap endpoint | Active-region headroom |
| --- | --- | --- |
| Story | 0x8079557C | 436868 bytes |
| Training | 0x807C6870 | 235408 bytes |
| VS, four mixed previews | 0x807CCC0C | 209908 bytes |

All six measured active object pools are empty at the eight inter-scene
teardowns. Evidence:
`artifacts/training-stability-20261209-r1/native-scenes-r3/`.
Helper SHA256: `2e86ba24c698cb00c8e98c0e78849019dfa41ec0c068a1ad437442593562c1d5`.
Matching Boot sizing SHA256:
`62c13acab6d73dab145803fd00e5da627cfb2091dc35cbc352a3daa357238945`.
Earlier attempts preserve a missing music symbol and an observer that stopped
before the existing main-heap expansion hook could run; neither establishes a
game defect. The corrected observer retains native main-heap expansion.

A further native Training stress pass completes in 142.3 seconds. It starts
with a human on physical controller 3 and DK CPU on controller 0, then runs
20 replacements across Sub-Zero, DK, Bomberman, Zangief, Dr. Mundo, Scorpion,
Kirby, J Kirby, MRGAWTHREED, and Random. Each replacement uses native puck,
costume, selected-pose, and animation paths. Every actor keeps physical port 3.
All 20 settled heap endpoints are `0x807C6DAC`, retaining 234068 bytes in the
active heap region. All six measured active object pools are zero after exit.
No second-sequence heap growth occurs. Real particle registration remains
enabled throughout. Evidence: `native-training-churn/` in the candidate folder.
Helper SHA256: `58c32f0b00689c7048aaf3d78a3d37808a90a33beba65bf1dfaf2d14e48d8b31`.

The final `qualification.json` binds the ROM, matching symbols, build checks,
native fixtures/results, and Boot sizing by SHA256. The old candidate README
is marked withdrawn while its ROM bytes remain preserved. All owned heavy
jobs finished and the shared lease is released. These CPU fixtures are not
GPU, EverDrive, or manual gameplay acceptance; separate character display
and animation issues remain open.

EverDrive-64 PRO launch contract remains SRAM96 with Start Game/STD. Keep the
replacement filename distinct from the withdrawn test candidate.
