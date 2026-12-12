# Full-roster playtest R5 · December 11

**Zangief’s grounded Neutral B can crash R5 when he catches an opponent.** This reproduces a specific fault on the named build. Jack’s earlier December 9 report did not identify his ROM or the exact trigger. [R5 capture fault](../artifacts/zangief-current43-capture-fault-review-20261211-v1/first-capture-NULL-review-v2.json)

In development build R6 (`856ba79a767d`), the recorded native test with Mario completed the catch, grounded release and cleanup of both fighters over 641 updates. This checks that interaction. Whole-build qualification and a two-controller console match have their own results. [R6 capture record](../artifacts/zangief-source44-R6-native-capture-20261211-v2/native-sc-two-Man-capture-v2.json) · [Whole-ROM comparison at the time of review](../artifacts/near-completion-full29-20261211-r6/whole-physical-SBK415-v3/coverage.json)

[Open the local R5 ROM](../artifacts/near-completion-full29-20261211-r5/EXTRA29-FINISHING-R5-SRAM96.z64). On EverDrive-64 Pro use SRAM96 and Start Game / STD. Keep the existing save separate. ROM and qualification links on this page point to files in the development checkout.

For a short two-controller playtest, pick Jack Skellington and Jigglypuff at the same time, then play on Dream Land. Throw Jack’s head at a standing Jigglypuff, finish the round, return to character select and swap fighters. Record the filename with any result.

From the checkout root, this read-only command identifies the exact ROM. Compare the result with the SHA256 below.

```powershell
Get-FileHash .\artifacts\near-completion-full29-20261211-r5\EXTRA29-FINISHING-R5-SRAM96.z64
```

## Build evidence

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
acceptance. No emulator was started or operated for this delivery. Further playtest reports remain open.

- Source checkpoint: `7641984e8a20025619ede96b15a6175d40825b3a`.
- ROM SHA256: `4f54b163ab65f425316f46fd77b2784c43450c7c7347f277568849815d5b979d`.
- Size: 84,088,876 bytes. Boris's actual roster ID is `0x50`.
- [Qualification](../artifacts/near-completion-full29-20261211-r5/qualification.json)
  (`ed04d9eed2aafa9b1e743e9d888efad668a40a413055bef8b0f9308b2f76e21f`).
- [Native resource sizing](../artifacts/near-completion-full29-20261211-r5/motion-heap.json).
- [Exact typed-reference recheck](../artifacts/near-completion-full29-20261211-r5/native-ROM-rebase-recheck-v2.json).
