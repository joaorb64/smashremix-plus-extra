# Bomberman owned auxiliary resource dependencies

The installed dependency pass fixes a concrete cold-loading gap. The previous
R7 ROM's native File setup published NULL for File6 (bomb) and File7 (hand
sprites). Neither had a packed dependency parent; their explicit preloads were
in the TagTeam-only path. This was observed before the unsupported non-CSS
fighter constructor, not inferred from a build or presented as a hardware crash.

The repair uses the existing character processor: source Main stays1904 bytes,
the exact41 source requests gain FILE6/FILE7, and `extend_main_reqlist=2` asks the
stock processor to materialize the anchors. The processed Main is1912 bytes;
its42 previous compiled requests, including stock HUD conversion, become44.
All old targets/order and payload bytes are preserved except the former final
external next link. Both new fields target the actual owned File bases, and the
ten-file forward closure has no cycle. File8129 already loads through a shared
dependency and receives no extra root.

The two producer runs pass86.9s:224 payloads and manifest repeat RAW exactly,
including all196 motion packets. All222 payloads outside config/request list are
unchanged. Isolated compilation passes101.4s. ROM
`0eac62985fb7fa061d80ce9b06f311f57a1e1a2dcffe64978cda7ba704f48085`,
fighter0x4D, has matching symbols477cfe6e. All seven matched regression groups,
31 callback cases,24 Gfx-state cases and native suit assets pass97.7s.

Fresh native File sizing, FT allocation and lookup-only publication pass20.3s,
without an explicit auxiliary load or pointer seed. Bomb and sprites resolve
to8025B7E0 and80261970; their relocated pointers and nonpointer bytes match.
File8129 resolves correctly. The worst aligned Main closure grows77504 to106096
bytes. Actual Main malloc is104000 because native FT allocation already loaded
2096 bytes of commonC9; the shared allocation remains unchanged. New resources
fit the actual Main allocation. Native status peaks are11/120 and0/7, all four
guards remain intact, and three repeated setups add no allocation or ROM I/O.

The first expanded fixture incorrectly required already-resident commonC9 to
live inside Main's new allocation. Its failure is retained; the corrected check
requires preexisting dependencies to retain their genuine old allocations and
new dependencies to fit the actual newly requested span. No ROM changed.

Native local material construction tests all five suits and0/4/0 recreation
with stable bomb/sprite publication, cache population and resource bytes. Three
CSS File-loader contexts (screens10,11,14) each use61008/329840 bytes, leaving
268832 bytes in the ordinary slot; DK resources survive and repeat loading adds
no I/O. These inputs explicitly supply kind/port descriptors and do not run full
CSS actors or scene startup. A separate fresh Demo fighter constructor/destroy
passes24.7s and returns its FP to the actual native free pool.

Installation backs up all267 physical files and changes only config, request
list and manifest, with manifest last. The public canonical entry selects v9
from the explicit deferred-root contract and repeats224 payloads plus manifest
RAW exactly in47.3s. The fireball schema remains R7: its visual resource, scene,
model, motions, Jet, shaders, fuse, cap and damage timings do not change. Public
selection rejects partial/unknown roots and already processed Main inputs.

Local manual candidate is `artifacts/bomberman/SmashRemix-EXTRA-Bomberman-v7.z64`.
That historical candidate is now blocked for gameplay: a subsequent real Item
factory run exposed the old root-only tree. See the later
[native Item tree correction](bomberman-native-item-tree-20261207.md).
Earlier candidates/all28 files and user emulator/save sessions are preserved.
This scoped one-character build retains legacy32; full28 builds require banked96.
InputDelay remainsa7bf31d8. Evidence is under `aux-root-trial-20261207-v1`,
`aux-root-native-20261207-v2` and `aux-root-install-20261207-v1` in the Bomberman
artifact directory. Old cold-NULL and constructor camera-context failures remain.

Bomberman remains **Advanced features / polish**. Genuine ItemManager/factory,
stage collision/attack dispatch and natural retirement are the next pass.
Full battle startup, warm fighter costume changes, capture, GPU appearance,
hardware/gameplay acceptance and authentic audio are still open. CPU animation
previews and previous full visual reviews apply to the byte-identical R7 assets;
this dependency pass makes no new visual or gameplay acceptance claim.
