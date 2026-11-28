The original Dragonite source export42b16324 passed, but emittercb308df2 failed
at the first1→2 retention boundary. The selected785 vertices/1554 faces and32
authored frames are unchanged. Removing redundant material identity alone does
not solve the cache: even exact `(owner, packed16VTX)` identity requires62 live
owner1 values and reaches128 total, beyond23 retained slots with MIN9.

Worker2's measured plan306d3bcf uses the existing native two-list drawing path.
Independent read-only reviewe9fa29ec reconstructed every2343 material pass and
7029 ordered packed corners, then checked all64 matrix contexts and every live
load/consumer. It confirms270 load episodes in23 reload contexts, peak22 retained
values and at least10 free slots, without adding DObjs or moving triangle draw
nodes. This is a static feasible schedule, not emitted or native acceptance.

The primary native default routine800F1E60 draws flags1 `dls[0]` before
`gcPrepDObjMatrix` under the parent's current stack matrix, then `dls[1]` under
the current DObj matrix (primary source lines790–805). Electric800F21B4 uses the
same sequence at884–899. Main modelpart descriptors have a separate outer
high/low pair; each chosen descriptor's flags1 then selects a pre/current DL
pair. These are distinct from DObjDLLink layer arrays.

New character-local emitter/audit successors preserve all old44 helpers and the
twelve motion helpers. The emitter derives all VTX bytes from the actual source
payload through the unchanged native packer, emits each original material pass
once, reloads retained vertices only under their actual parent/current owner,
and uses the existing triangle writer in scratch slots0..8. It emits owned pairs
for all32 commonpart descriptors, both high/low variants and all three electric
forms. Exact authored parents/local TRS,24 distinct source owners, source colors,
mixed eleven CI4/thirty-three CI8 tiles and83,168 indexed/palette bytes remain.
Matched Main overlays retain the earlier study's setup/locks/helper/foot/Size2.5
contract and cleared inline-material expression routes. Donor physics, collision
extents, callbacks and guide shield are still unaccepted.

The independent audit reads actual pair pointers and relocated GBI bytes. It
flattens pre lists under each actual descriptor parent and post lists under the
current frame; the generic two-list decoder alone would assign both to one
owner. It checks all64 contexts, ordered2343 triangles/material passes,270
retained episodes, cache32/MIN9, alpha cleanup, native File/relocation limits,
all44 actual indexed/TLUT/ST/F2 tiles and45,719 native5551 pixel comparisons.
Int16/Float32 surface error must remain at most2 native with Size2.5 applied
once. No emitted candidate or audit has yet run.

Native acceptance remains explicitly held after an emitted-byte/cache pass.
The next bounded native proof must construct the actual candidate's32 DObjs
through the real constructor, retain its setup/locks/hidden behavior and test
both detail selections and default/electric drawing. It must observe actual
pre/current calls and world matrices, prime native matrix caches, test actual
matrix modes/procedural helper updates, and poison scratch/retained state before
independent draws. No fabricated static32 graph or forced flags/mode0 qualifies.

HIDDEN skips a node and its descendants; NOTEXTURE or a NULL pair suppresses
both lists while descendants can still draw. Thus skipped preloads can expose
stale foreign corners. Actual native modelpart hide/NULL/NOTEXTURE controls,
sibling/subtree behavior and fresh/repeated/scrambled draws must be measured.
A visible descendant consuming an absent preload is an honest failure; the
emitter/audit does not waive it or invent a visibility policy. Full source/native
motion578, emitted front/side review, complete Files/heap, GPU and gameplay also
remain pending. No source/owner seam reassignment has been adopted.
