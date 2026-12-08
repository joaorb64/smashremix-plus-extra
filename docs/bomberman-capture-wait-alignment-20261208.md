# Bomberman private capture alignment

The private278 candidate fixes the inherited one-frame CaptureWait turn inside
Bomberman's own callback. Canonical275 remains unchanged. It retains the real
native alignment helper and the existing sprite ensure callback; it writes no
constant yaw, fighter position or facing field. Source55 and all198 packet
bytes, models, audio, physics and resource requests remain unchanged.

The overlay passes17.7s. It adds BombermanCaptureAlignment.asm and changes only
main.asm/source-manifest.json over the actual matched277 parent. The new full278
ledger is separate from the old producer and its235 managed files are verified.
The scoped compile/readback passes323.9s. All5659 stored native File payloads,
dependency records, descriptors and own resources match the actual parent.
Both shared generated inputs are restored, canonical275/InputDelay are exact.
ROM0b613847e0c7a46e530323c7ede6cfe3361556372c1f6b87a0d539f1ccc8fa60;
symbols298a4ed0075698fa5a1300b3660000ae0077ebfa0d2f215d7f20a589c4a3f036.

Actual native two-fighter construction, input, geometry, capture, three paired
hold updates and abort/eight-update suffix pass96.6s. Eight actual callbacks
retain exactly one sprite ensure each. Only the genuine171-to172 transition
runs one extra A5F0. Its actual GObj/TopN rotation/scratch/stack arguments,
callee-saved registers and RA match the declared ABI. Position, facing, links,
clock, scale, status and descriptorless motion remain exact through the hook.
A5F0/C9A38/EDA0C/ED3C0 execute untrapped with the matching ROM mapping.

The extra call commits65 observed stores:62 native-stack stores and exactly
three RDRAM stores to target TopN rotation30/34/38. Only Y changes, from -pi/2
to the real native +pi/2 result. This was an actual warm-cache transition; it
is not a general cold-cache purity or allocation guarantee. Root independently
compares all seven paired snapshots/362 nonNULL joint slots: that one target
root rotation at tick18 is the only local TRS difference. Status, motion, clocks,
mode words and model IDs also remain exact. Native control28cf64ec and root
reviewf02f8ba2 are retained in the matching artifact folder.

Eighteen isolated native guard controls use copies of the genuine callback-entry
RAM/register/FPU image. Only declared diagnostic guard fields change in copies;
the accepted native scene is untouched. Unrelated action/status, NULL or wrong
self/root/child/captor/attribute/joint, nonlive captor, bad reciprocal links,
out-of-range indices and NULL callback FP all skip A5F0, retain one ensure,
preserve callee registers/SP, and write only their native stacks. Unexpected
services fail closed. The seed regions and per-case ledgers remain local evidence.

This qualifies private combined-posture/packet feasibility. It does not install
the runtime, accept GPU/gameplay, or fix original captured-pose overlap. Preserve
all55 existing Actions while appending the reviewed torso90/neck15 take into a
combined source56. Packed/native whole-mesh clearance must be measured directly
under the corrected actual carrier; the previous0.629-unit margin cannot be
proved by a generic2-unit codec budget. Single-player/sprite regressions, new
contact visuals and the outgoing R30/DK miss remain open. No emulator is run.

Evidence: artifacts/bomberman/capture-wait-alignment-overlay-20261208-v1,
capture-wait-alignment-build-20261208-v1 and capture-wait-alignment-native-20261208-v1.
