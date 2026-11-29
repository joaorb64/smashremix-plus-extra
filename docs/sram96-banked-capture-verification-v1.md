# SRAM96 capture verification

This additive verifier accepts only an explicit banked96 capture. It leaves
SSB.py, the committed SRAM source9 and every character verifier unchanged.
Source4 passed under the coordinator; compiled8, backend paths and Pro hardware
acceptance remain pending. No save file or device is opened by this helper.

The actual manifest must pin the ROM, matching symbols, generated File.asm,
sram-layout.json, ExtraSRAMLayout.asm, Character.asm, Bonus.asm, Toggles.asm and
InputDelay.asm, plus canonical InputDelay and the original baseline ROM. All
paths and RAW SHA256 values are mandatory. Capture these generated sources
before a later appender invocation can replace them. Use an external fresh
result directory; the captured generated source tree is not an output target.

The manifest's File_table.ROM_offset is the value of the actual compiled ROM
word at0x41F08. File_table.count is the value reconstructed from the actual
instruction pair at0x527E8/0x527F8, using the unchanged SSB.NALEnum contract.
No new assembler symbol is required. The verifier compares both values to the
ROM before calling SSBtbl.fromROM(N64(raw), pos=offset, num=count). It checks
table extent, ordered spans, payload lengths and terminal marker first. ED40
is never changed to version0, and automatic region/revision detection is not
used. Parsing inventory alone does not qualify each character's Files.

The checks also require the distinct20-byte title, ED40/US header, unchanged
manufacturer/unknown/country bytes, exact generated banked profile and F8/layout
identity, the56-byte resident write gate with startup target0, the adjacent
native read/function bytes, and all16 bounded inline save descriptors. Full
six-byte Bonus records and Bonus3 remain present. The verifier reuses the exact
SramRom address mapping and BLOCKS list from the compiled8 controls; it executes
no MIPS instructions. It compares captured InputDelay to its pinned canonical
copy and recreates the layout identity from captured sources and ordered roster.

Six prepared metadata controls cover missing actual pins/counts, old or changed
headers, wrong capacity/profile or unproved hardware claims, the explicit table
API on a clearly synthetic two-File fixture, pointer/count/extent/terminal
mismatches, and a RAW hash mismatch before parsing. They are not compiled8 or
actual ROM evidence. Root executes them through the existing resource helper.

The readiness contains a deliberately incomplete manifest template and exact
root-only commands. A named actual manifest with all literal paths/hashes and
table values must replace it after the coordinator captures the opt-in build.
Neither template nor elapsed build time is authority. Actual capture metadata,
compiled8 zero-skip results, complete all28 File/CSS/boot checks, separate save
namespace observation and Pro roundtrip remain distinct gates. A title/ID or
SDK enum does not prove automatic Pro ED-header parsing or save-path isolation.
