# Explicit banked96 candidate for EverDrive-64 PRO

Prepared only. No worker assembler, tests, ROM build, device/emulator/firmware
operation or save-file access. Existing ROMs and saves remain untouched.

The all28 layout ends at0xA020. All original records remain, including both
exact3-byte time/count halves,33 stages/all125 slots and every score/toggle
block. No packing, clipping or prefix-write fallback.

Explicit --sram-profile banked96 selects this candidate. Default legacy32
includes the byte-exact SRAMLegacy.asm and original header/code/capacity/warning.
Tracked ExtraSRAMLayout.asm defaults legacy, so builds remain usable before
appender integration. The artifact-only appender patch adds only one import,
one post-source-edit emitter call and the optional CLI choice. The emitter
writes profile/identity constants and build/sram-layout.json. No live appender
was edited. The first proposal is preserved; v2 includes the current CSS parent.

Banked logical capacity0x18000 uses32KiB windows with physical(bank<<18)|offset,
splitting EVERY0x8000 boundary. Whole logical/RAM range, overflow and even
alignment are checked before any DMA. Chunks retain native syDmaCopy80002A90,
handle80045048 and stack+10 direction ABI. Custom reads use bank chunks; native
reads of first0x5EC remain unchanged. Every write uses the resident native
write-entry dispatcher80002DE0..2E17, with initial target DATA pointer0 at
80002E10. Zero returns without custom fetch/DMA, even before custom-load.
Boot changes only that pointer after validation; no instruction rewrite or
I-cache transition. The raw DMA path never recursively calls the writer.

Primary syMainThread5 initializes SRAM PI then reaches the634 custom-DMA hook
before scene-manager/backup calls. The resident gate independently handles an
earlier write. Native lbBackupWrite/default-initialization calls reach it too.
Original Remix's second mirrored0x5EC write remains disabled. Actual native
checksum/first0x5EC/extended-save route is included in compiled controls.

The16-byte header holds has_saved, versionF8 and ONE64-bit identity in two
32-bit spare words. The build-time identity hashes final generated Character,
Bonus and Toggles source plus ordered roster. Boot hashes no overlays/pointers.
A matching header authorizes writes. Otherwise ONLY a uniform whole96KiB blank
(00/FF/AA) is initialized. Unknown/nonblank data leaves ALL writes blocked and
skips custom loads/initialization. All9 score blocks (including RemixBonus3),
all6 toggle blocks through real existing Menu.export_, then identity LAST are
persisted. A simulated interrupted native initialization before the last header
is followed by a fresh check that refuses writes and preserves partial data.
Original DMA has no reported device-error result; no hardware atomicity or
power-loss guarantee is claimed beyond the explicit header-last policy.

Candidate title REMIX EXTRA SRAM96, two-byte cartridge ID ED and header config40
create distinct identity hints; manufacturer/unknown bytes/country remain.
External ED header convention and official Pro DEV_BRM_SRM96K enum4 /
DevCfg.brm_size0x18000 are SEPARATE facts. Automatic Pro/menu ED parsing is
unproved. Manual/backend acceptance must record the actual96KiB profile and
separate DEV_PATH_BRM/backup path. A different ROM basename alone does not prove
Project64 save isolation; title/GoodName/settings and actual path need checking.
No old save is renamed/copied/converted or automatically reset. Migration needs
known old layout/stable IDs/backend and untouched backup; previously lost bytes
cannot be invented. A nonblank incompatible candidate remains save-disabled.
A new physical namespace may need a deliberately prepared blank96KiB backup;
unknown battery RAM is never erased automatically.

Prepared4 source and8 compiled controls execute real gate/range/split/identity,
initialization/menu-export and backup-checksum code against an explicit in-memory
PI backend. Its independent Project64 bank rule checks all request ABI/bounds.
Whole-save sentinels, both boundaries,16 blocks, Bonus3, mismatch, early gate
and interrupted init are covered. Require fresh matching SRAM96_TEST_ROM and
SRAM96_TEST_SYMBOLS,8 executed/zero skips. This is not actual device/file I/O.

SSB.py is untouched. ED40 File inventory must use its existing explicit pos/num
API from matching compiled metadata; never fake version0 or weaken autodetection.
Whole File/CSS/boot, legacy compiled byte parity, namespace and real Pro save
roundtrip remain separate pending gates. Root owns all execution/integration.
