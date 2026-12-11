# Full29 R5 test ROM — December 11

[Download EXTRA29-FINISHING-R5-SRAM96.z64](../artifacts/near-completion-full29-20261211-r5/EXTRA29-FINISHING-R5-SRAM96.z64).
For EverDrive-64 PRO, select SRAM96 and Start Game / STD. Preserve earlier saves;
this continues the separate SRAM96 candidate namespace.

R5 adds Boris's qualified jab recovery animations to R4. Both jabs return to
his ready pose sooner; the selected GoldenEye model, rig, guns and other moves
are preserved. It retains the accepted Gengar startup, Blitz Ground93, Jack107,
Bomberman feedback and ninja appearance fixes. Private Boris runtime131 and
Blitz airborne94–96 studies are excluded.

All 79 fresh stability regressions passed. Native resource sizing covers 126
fighters and 28,136 requests; Bomberman's motion/menu heap remains 13,776 bytes.
Of 8,351 native File payloads, only Boris JAB1 and JAB2 changed, shrinking by
1,104 and 1,072 bytes. The other 8,349 payloads and symbol bytes match R4.

The original strict native-byte comparison stopped on ROM-relative references
shifted by that 2,176-byte reduction. Its failed receipt remains intact. A named
successor verified the exact audio/particle reference fields, resolved target
bytes and instruction contracts, and required every remaining native byte to
match. This changed qualification only; the assembled ROM was not modified.

This is offline qualification, not new hardware, full-match or gameplay
acceptance. No emulator was started or operated for this delivery. Zangief's
reported crash and other open playtest reports remain open.

- Source checkpoint: `7641984e8a20025619ede96b15a6175d40825b3a`.
- ROM SHA256: `4f54b163ab65f425316f46fd77b2784c43450c7c7347f277568849815d5b979d`.
- Size: 84,088,876 bytes. Boris's actual roster ID is `0x50`.
- [Qualification](../artifacts/near-completion-full29-20261211-r5/qualification.json)
  (`ed04d9eed2aafa9b1e743e9d888efad668a40a413055bef8b0f9308b2f76e21f`).
- [Native resource sizing](../artifacts/near-completion-full29-20261211-r5/motion-heap.json).
- [Exact typed-reference recheck](../artifacts/near-completion-full29-20261211-r5/native-ROM-rebase-recheck-v2.json).

The two-worker finishing queue continues with one shared heavy-job lease.
