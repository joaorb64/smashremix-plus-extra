# Initial Tag Team File and heap observations

The replacement preflight does not establish that an initial fighter fits its
fixed 0x4C000-byte heap. The initial `_use_this_heap` path selects the port's
heap directly. The dependency ledger also predicts over-capacity families for
some fighters. Neither fact alone is a captured initial-loading failure.

`tests/tagteam_initial_native_files_witness_v1.py` observes the actual initial
hook, native File recursion and native allocator using the immutable f85d6b1c
all28 capture. Seven fresh fixtures cover DK, Blitz and Gengar individually,
then DK/Blitz and DK/Gengar in both initial-player orders. There is no union of
prior cold-load results and no source, ROM, package or heap-size change.

Each fixture uses the existing native File test setup. It executes the captured
common-File fragment at 800D745C through 800D74C4, then the actual Tag Team
initial hook, full per-kind File loader and alternate-heap reset/variant hook.
The VS descriptors and queue are explicit inputs. Native lookup, relocation,
allocation, initial heap construction, preload iteration and File publication
are not replaced by services. Existing ROM I/O, VPK decoding and particle-bank
registration boundaries remain. The script records actual heap bounds, current
pointers, cache counts, alternate-heap selection and reset, plus fault context.

This is a bounded observation, not a whole battle initialization. The initial
task heap is the existing fixture's seed; stage allocations, fighter/parts-pool
allocation, actor construction, animation-heap reserve, object retirement and
8MiB match high-water are absent. A recorded exception is not automatically
classified as a game crash or capacity failure. `completed` means the seven
observations were recorded; individual completion, bounds and faults must be
reviewed separately. No fit, gameplay or hardware acceptance follows from it.

The detached job and exact capture manifest are recorded under
`artifacts/tagteam-initial-native-files-20261129/root-job-v1`. Shared native
helper bytes are archived there before execution and checked afterward. The
existing resource helper serializes this job with character renders and tests.
The script is prepared and queued; this document contains no result claim.
