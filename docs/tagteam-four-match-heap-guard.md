# Tag Team four-match-heap guard

Prepared2026-11-29; no worker build, native execution, tests or emulator actions.
This is separate from the other coordinator's completed CSS lifetime correction.
The immutable all28 CSS ROM and the user's emulator remain untouched.

## Persistence and exact scope

`src/TagTeam.asm` is ignored generated output. `character_appender.py:241–277`
deletes/recreates `src`, then applies tracked `smashremix_overwrite` files. Root
authorized a **TagTeam-only override** at `smashremix_overwrite/TagTeam.asm`,
based on exact canonical `smashremix/src/TagTeam.asm` SHA
`5ed84884de0199754d453617913a3a16a84197c61837da54cc9f9d34efc4fa85`.
The submodule source is unchanged. The generated mirror receives the same
reviewed delta and retains every existing generated extra preload and passive
reset. The appender continues to insert the next build's own configured preloads
through its existing `process_preloads()` insertion point; no generator/CSS
hook was changed. Baselines, unified delta and transition records are preserved
under `artifacts/tagteam-match-pool-fix-20261129/preparation-v1`.

Match setup recognizes **four** heaps. The eight owner-history bytes mean four
previous plus four current rendered CSS slots; they do not authorize match
slots4..7. New `MATCH_HEAP_COUNT=4` names the unchanged match domain.
`MATCH_HEAP_SIZE=0x4C000` names the unchanged capacity; it is not a size fix.
The original eight owner/alias records and both four-byte history words still
reset. File counts reset with their owner metadata so CSS history cannot be
mistaken for a new match's allocation ledger. Native cache isolation still uses
heap_struct0..heap_struct3, with no six/eight-buffer substitution.

## Search and failure behavior

Previously `load_next_char_` destroyed the old fighter, then searched without
an upper bound. Simply returning after a failed bounded search would leave the
native rebirth continuation holding a destroyed actor. New `find_match_heap_`
is a read-only preflight before display-list reset, destruction, published match
ID changes, Sonic classic-mode changes, heap reset, File compaction and spawning.

It searches exactly0..3. An existing target is accepted only when its primary
or one of four alias IDs belongs to that slot **and** its actual Main pointer
lies in that allocated match heap. A nonzero Main not owned by0..3 is refused;
this includes stale CSS4/5 data. Fully preloaded Main outside all four heaps is
conservatively unsupported by this new fast path until separately proved.

For replacement, the current port is **virtually** assigned the incoming ID;
the real match record remains unchanged. Other ports retain their real IDs.
Every candidate is protected by primary/four-alias ownership and the virtual
players' actual FTData File roots: Main, main/sub motion, model, direct shield
pose, and four specials. The direct shield field versus pointer-cell distinction
follows local primary `ftmanager.c:300–332`; malformed compiled structures still
fail closed. NONE/Random are not valid target resources. Invalid port/ID input
does not justify eviction. A zero/unallocated allocator extent is never chosen.
The extent must remain inside the existing8MB RDRAM boundary used by the
allocator expansion hook, and its cursor must remain within it.

An occupied slot's existing contiguous File-table reclamation is checked
**before** teardown: bounded live count/capacity, exact aligned-floor entry,
whole span within live count and every address within that heap. Missing floor
or foreign entries cannot become an address-zero copy. A zero-File slot skips
compaction. The successful path uses the preselected slot; the unbounded scan
is removed. This relies on the normal nonconcurrent destroy path not inserting
new File entries between preflight and reclamation; real lifecycle proof is
still required. No generic native result or renderer trap establishes that.

On no-fit, the override returns the **original** actor to the existing native
`ftCommonRebirthDownSetStatus` continuation. No replacement, allocator, File,
actor identity, queue cursor, HUD or Sonic flag is changed beforehand; only the
hook's normal stack saves/return values occur. Primary
[ftcommonrebirth.c](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/ft/ftcommon/ftcommonrebirth.c)
identifies entry0x8013CF60, calls `ftManagerInitFighter` on the same actor at the
ordinary rebirth path, then initializes the halo/status/velocity. This fallback
adds no stock decrement and avoids returning a destroyed actor or hanging.

The gameplay limitation is exact: **it skips the requested queued replacement
for this life**. Before preflight, the existing hook derives queue index from
`initial_stock_count - stocks_remaining`, with its original LAST/stolen-stock
adjustments. It does not advance a persistent match cursor here; on the next
death the normal stock change selects the later index. No pending-request retry
is invented. This safety fallback is not faithful full Tag Team acceptance.
Same-character costume-only paths retain their original flow. Successful
replacement, passive initializer, ownership transfer and animation-heap reuse
remain the existing code after the new preflight.

## Capacity remains a separate measured gate

The CSS Sonic example is **not** a match heap-size proof: table325736 +4096
request329832 (0x50868), aligned329840 (0x50870), versus fixed311296 (0x4C000).
Tag Team has its own queue preloads, full Main dependencies, ordered variant
loads, shared Main cells and outside particle resources. No size is increased
and no match capacity or entire four-fighter heap pass is claimed.

`tests/tagteam_match_dependency_ledger.py` is a root-only read-only compiled-ROM
ledger. It uses actual stored request lists/payload sizes and the primary native
recursive16-byte File-size rule (`lbreloc.c:220–272`, also used by the existing
animation heap verifier). It enumerates every actual fighter and ordered family,
including shared Main-cell skips, with both a cold closure and its exact own
queue-preload closure outside the slot. Its output identifies actual isolated
queues exceeding0x4C000. It does not guess allocation from a CSS model table.
It is metadata evidence, not execution of File DMA or full four-player loading.

If that ledger finds a larger necessary closure, root must review a distinct
capacity/budget transition. Required later evidence includes real Tag Team
initial-load/replacement/variants/preload File order, four largest animation
heaps, particle banks, fighter/parts/item/projectile/UI headroom and actual native
allocator high-water. Returning the old actor is a no-fit safety policy, not a
waiver of these capacity gates. No initial-load budget guard is claimed without
that measurement; the fixed-size initial loader remains unqualified for the
expanded roster until it is audited.

## Root-only verification

The readiness contains exact helper/source/baseline hashes and commands; all
compiled/test/dependency/native/full-TagTeam pins are `None`.

1. Root may run the four source-contract tests through the existing lease.
2. Compile a fresh outside-package candidate from the tracked override and
   current selected packages, using the ordinary locked-dependency appender/
   assembler flow. Preserve the CSS ROM and existing package bytes.
3. Set `TAGTEAM_TEST_ROM` and `TAGTEAM_TEST_SYMBOLS` to that same fresh capture,
   then run `tests.test_tagteam_match_pool_runtime`. All **ten** compiled
   methods must actually run with zero skips:0..3 ownership/reuse, virtual
   current-port replacement, all slots busy/4..7 refusal, four variant bytes,
   nine cached File roots, bounded reclamation/zero/missing/foreign spans,
   no-fit rebirth boundary with actor/roster/HUD/cache/heap/Sonic state exact,
   invalid input/allocator extents/cursors, and the actual initial-loader selection
   boundary rejecting CSS4/5 for each port. They execute the compiled
   helper; no stub returns its
   result. Mutable fixture FTData/players are explicitly synthetic controls.
4. Run the dependency ledger against that actual ROM/symbols before claiming
   the unchanged0x4C000 capacity sufficient.
5. Actual initial match setup, real native destruction→replacement→rebirth,
   File DMA/cache roots, stock/queue/HUD behavior, allocator limits and manual
   Tag Team play are further gates. The ten focused methods do not establish
   them. Existing CSS22 and character/public tests remain separate and unchanged.

The source fix and tests are reviewable now; no future result has been filled in.
