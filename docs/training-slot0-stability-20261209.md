# Training preview heap overflow — December 9, 2026

The user reproduced `ML ALLOC OVERFLOW 65537` immediately on entering Training
with EXTRA29-GROUND104-C7EBF877-SRAM96.z64, SHA6b1c6e14f7ae1268befa0e072306a73269eeec08ffecd3f88d4fc74e99e720f6.
The old72-control suite is not sufficient evidence of safe scene entry.

Native syMallocSet prints its heap ID.65537 is CSS heap0, reserved for the
shared Kirby/J Kirby File closure. Actual cold File allocations consume the
entire485104-byte heap. Real particle-bank registration also consumed2080
bytes there in normal mode. The following6992-byte J Kirby allocation then
ends0x820 beyond the ceiling. Exact ROM reproduction uses native allocators,
File relocation, bank allocation/relocation, actual120/7 status capacities;
only ROM DMA/VPK and GObj registration are services. Initial diagnostic
attempts with missing particle BSS/ovl0 mappings are preserved as fixture
failures and supply no crash-cause evidence.

The exact shipped ROM fails all five CSS screen controls in normal mode.
The same ten-case test passes the five Tag Team isolation controls. Actual
negative receipt: artifacts/training-slot0-stability-20261209-v1/old-ROM-regression.json.
The old fixture trapped both particle registration functions, hiding these
allocations. The expanded fixture has an explicit real_particles mode.

The fix always suspends the fighter/File alternate heap across both particle
bank allocations, then restores its exact previous value. Scene-owned bank
pointers cannot occupy recycled preview/match model buffers. Arena reset
also clears Tag Team's temporary always_load File-cache override. No model,
move, save format, dependencies or canonical InputDelay change is made.

New compiled controls cover real cold registration on five CSS screens in
both VS modes, all concrete preview kinds with bank relocation/lifetime
checks, and reset of the stale File override. Fresh compiled verification,
full native Training startup and a replacement ROM are pending at this
checkpoint. No hardware, GPU or manual gameplay pass is claimed.
