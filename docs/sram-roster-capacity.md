# Expanded-roster save capacity

The November 29 all28 candidate allocates 40,992 bytes of save data against
the existing 32,768-byte format. This is a separate defect from the reported
CSS and Story crashes; no captured crash has been attributed to save I/O.

The read-only audit uses the immutable c58799ff ROM and matching symbols.
All sixteen compiled descriptors match the assembler's allocation log.

| Block | Logical start | Bytes | Exclusive end |
| --- | --- | --- | --- |
| Bonus target/platform records | `0x3D70` | `0x60AE` | `0x9E1E` |
| Bonus3 records | `0x9E20` | `0x1F4` | `0xA014` |

The final aligned end is `0xA020`, exceeding capacity by 8,224 bytes. The
target/platform matrix contains 33 stages, 125 fighter slots and six bytes
per pair of records. Removing rows would remove supported records.

The existing native DMA wrappers pass offsets directly. The reviewed
Project64 implementation maps a transfer starting at `0x9E20` to `0x1E20`,
inside another save block. This is a source-level backend counterexample;
the user's installed emulator version or physical cartridge was not tested.
The header contains manufacturer N, cartridge ID AL, country E and revision
zero. It declares no extended save convention.

Four-byte records would make the aligned layout fit at `0x7FF0`, but the
two independent target/platform timers each admit 18-bit values through
215,999. Their combined domain exceeds 32 bits. Five-byte records end at
`0x9010`; packing exactly 36 bits still ends at `0x8800`. No smaller timer
bound or lossy conversion has been adopted.

No save-format implementation changed during this audit. Compilation and
CSS control results remain useful evidence, while safe persistence requires
a complete format and target contract. A banked 96 KiB candidate can retain
all logical records using explicit 32 KiB transfer splits, but needs verified
backend/header behavior and a migration policy before any save write.

The fixed F7 save revision does not identify the enabled roster or record
layout. Changing roster sets can move records while preserving that revision.
A future format must identify its layout, preserve known existing records,
and initialize every declared block, including Bonus3. Existing user saves
were neither read nor modified by this investigation.

Exact local evidence is retained under
`artifacts/shared-sram-capacity-review-20261129/`: `worker-review-v3.md`,
`compiled-layout-v2.json`, `banked-transfer-plan.json`,
`bonus-four-byte-feasibility.md` and `bonus-four-byte-domain.json`. Earlier reports
remain preserved. No native DMA, save roundtrip or hardware acceptance is
claimed.
