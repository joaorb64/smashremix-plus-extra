# Bomberman native Item factory tree correction

The context-dependent native observations below were rerun with corrected ROM/BSS
initialization; see [the requalification](bomberman-native-context-requalification-20261207.md).
Historical receipt timings remain below for provenance.

The real native Item factory exposed a character resource bug that earlier
callback tests masked. It constructs a tree, then unconditionally removes its
temporary root. Bomberman's old bomb resource contained a single root with its
visible display list and no child. `lbCommonEjectTreeDObj` consequently faulted
at800C9458 reading address4. The old bc predecessor0eac/manualv7 is retained as
a negative subject and marked blocked for gameplay testing.

The installed correction appends a132-byte descriptor array: an identity
parent without a display list, an identity child reusing the exact flight display
list, and END. The native factory removes the parent and promotes the child.
Only the ITAttributes data target and former relocation tail change in the old
24976-byte prefix. Four byte offsets change:66,67,24740,24741. No vertices,
textures, display-list geometry, phases, timing, attacks, scene or motions change.
The old unused descriptor remains intact. No engine source change is needed.

Independent serialized auditing verifies all57 relocations, exact old targets
except the declared attribute, exact new descriptors and complete prefix byte
ledger. Resource e81797b9 is25108 raw/25120 aligned bytes. Its aligned15616-byte
growth over the9504-byte primitive leaves768 bytes in the original16KiB allowance.

Two fresh source53 exports pass88.7s with224 managed payloads and manifest RAW
identical, including all196 motion packets and222 unaffected outputs. The94.2s
scoped build produces ROM
`bc805ffb8df621129caf22a3f447084a75355244655d8854f6e88ef93d4f3ed6`,
fighter0x4D, symbols477cfe6e. Main is still1912 processed bytes with the previously
qualified two auxiliary anchors. Worst aligned closure106240 and observed Main
allocation104144 preserve2096 bytes of actual commonC9 reuse.

All seven matched groups pass, including31 compiled callback cases,24 stateful
Gfx cases, native resource/motion sizing and typed25 playback. Five groups that
had already passed on this exact ROM were retained by a hash-checked resume;
the two remaining gates ran without dropping assertions. Native suit assets,
five costumes and0/4/0 material/cache recreation pass. Three CSS File contexts
still use61008/329840 bytes, and fresh Demo fighter construction/destruction
passes24.2s. No full CSS scene or warm fighter costume acceptance is inferred.

The stronger27.4s native probe executes actual GC allocation, particle pools and
bank loading, default scene/battle copying, the real Settings hook and native VS
match-pointer publication. Complete MP, IT, GR, WP and EF initialization runs.
The GR constructor populates the actual Castle collision DObjs; no collision
answers, trees, Item pools or owner pointers are seeded. ROM DMA, VPK decoding
and libc zeroing remain explicit services; video/task scene startup is omitted.

The bomb then enters the real factory with a source-supported neutral parent
and actual native player0 map spawn. Before native root removal, the parent has
no DL and has the actual child. After removal, the same child is the Item's root,
its owner/sentinel and factory position/rotation/scale are correct, and the
discarded parent is recovered at the verified native DObj free head80046A30.
The factory registers all three native Item processes.

One real8016F534 dispatch naturally changes fuse180 to179 and Y1574 to1572.5
through real map code. Actual native destruction, including EF dust creation,
returns exactly the born IT slot. GR legitimately occupies one of the16 slots,
so the observed post-GR baseline15 becomes14 at birth and15 after cleanup.
Native File peaks remain22/120 and0/7 with all four guards intact. Effects may
outlive the Item; their existence is not treated as an Item leak.

The qualified install preserves a complete267-file backup and changes only
`bomb.bin`, its matching length include and the manifest. The public canonical
entry selects v10 from the explicit native-tree plus auxiliary-root contracts
and reproduces224 payloads/manifest RAW exactly in46.0s. Candidatev8 is saved
locally; v7 remains blocked, and all28 ROMs/emulator/save sessions are untouched.

Retained diagnostic failures distinguish product and fixture evidence. The old
root-only factory fault is the product counterexample. Subsequent fixtures
needed the strict new child selection, the actual free-head address, full GR
construction and a baseline after GR's stage Item. Native unaligned copies
required private big-endian LWL/LWR/SWL/SWR semantics, checked by16 independent
byte witnesses. Shared MIPS tests and engine code are preserved.

The166.45s real `gcRunAll` lifetime pass now succeeds. A stage-only tick runs
before birth; actual registered ground, particle, Item and effect processes stay
active. The born allocation generation receives180 fuse callbacks,18 blast
callbacks and198 native Item-main calls. Search and collision each run197 times:
the last priority3 update destroys the Item before its lower-priority processes.
Native retirement comes from8016F5A0 with fuse0, not a bounds/map fallback.
The same Item/DObj presents phases3/5/5/3/1/1 and three damaging updates. Its
post-GR free-slot baseline15 is restored, all own process generations unlink,
and eight further scheduler iterations contain no stale bomb callback.

No fuse, position, phase or process pointer is driven by the fixture. Native
File guards remain intact. Eighteen initial GObjs and11 registered processes
include legitimate stage objects. The global frame counter remains1, so these
are scheduler iterations, not a timed60Hz/GPU test. Sound queuing is an explicit
service boundary: native landing sound46 and placeholder explosion sound0 are
recorded. Natural retirement may leave its native dust effect alive.
The first lifetime run reached14 ticks before unsupported ABS.S; the private
finite instruction model has independent +/-1.5 and signed-zero witnesses and
rejects nonfinite inputs. Shared MIPS code and the ROM did not change.

Bomberman remains **Advanced features / polish**. Actual
attack delivery and fighter-owned spawn/cap/self-hit/capture boundaries remain.
Full SC frame/video orchestration, GPU appearance, hardware/user gameplay and
authentic audio are also open. Reviewed R7/Jet CPU previews apply to their
byte-identical draw data; this pass does not invent a new appearance review.

Evidence is under `item-tree-trial-20261207-v1`,
`item-tree-native-first-dispatch-20261207-v5`, `item-tree-install-20261207-v1`
and the ongoing native scheduler reports in `artifacts/bomberman`.
