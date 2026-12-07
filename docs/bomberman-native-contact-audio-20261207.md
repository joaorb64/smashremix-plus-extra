# Bomberman native contact and source-event checkpoint

The unchanged scoped ROM `bc805ffb8df621129caf22a3f447084a75355244655d8854f6e88ef93d4f3ed6`
(fighter0x4D) now passes an attributed native12-damage contact, a separate
geometric miss, the grounded kick, and the ground-throw source event. These use
the corrected context3 initialized/BSS contract. The267-file package and all196
animation packets remain unchanged at this checkpoint.

## Applied contact and controlled miss

`probe_native_bomb_contact_v5.py` executes actual native geometry, hit-log,
damage-selection, parameter and commit paths. In the contact receipt, geometry913
leads to candidate914, native Item-class3 hit-log slot0 in search epoch183,
Stats915, Params916 and commit917. The damage queue changes0→12, the actual
public commit returns percent0→12, and Params consumes the queue12→0. One
positive queue contribution and one positive commit are observed;210 queue
stores are observations, not210 hits. Knockback source acceptance remains open.

The separate miss changes the bomb's actual MapSpawn input while preserving
the victim constructor descriptor. All33 own fine-geometry queries are false
across three active searches. Broadphase admitted those fine tests. There is no
own candidate, hit-log insertion, positive queue contribution or damage commit.
Both cases run180 fuse and18 blast updates, three damaging updates, natural
retirement and an eight-update suffix without stale bomb callbacks. File guards
and native Item-pool restoration pass.

`audit_contact_receipts_v1.py` independently replays the raw typed hit-log and
versioned queue ledger. The two immutable receipt hashes are:

- Contact: `41810a99f09952f33b0b8230937cec9c5936959e9518fa6697f211ef60cb98c3`.
- Miss: `8b8a54fc5e185cfa3db2a62b3db8ecc2c9a8e435aa4c2fe904ef29de71f516d3`.

Evidence: `artifacts/bomberman/native-bomb-{contact,miss}-dispatchV5-20261207-v1`
and `native-contact-miss-independent-audit-20261207-v1.json`.

## Fighter-owned kick and source throw

The grounded-kick receipt passes45.55s. A real Man-Bomberman places a bomb;
two natural updates produce a grounded opportunity within85 horizontal units.
Mode2 accepts without persistent writes or allocation. Mode3 changes only the
native bomb's velocity and integer facing fields, to44 and+1. Three actual
updates move the bomb with native drag while the fuse advances178→175. No
position, ground flag, timer or fuse is forced. This is one facing/ground case,
separate from the already qualified three-bomb/fourth-refusal cap.

The source-throw receipt passes41.52s. Actual ground-throw initialization selects
statusDF. The native animation flag setter writes1 at logical8; the registered
fighter process consumes and clears it before one actual native factory birth.
The factory receives source-relative position(+85LR,+165,0) and velocity(43,24,0).
Thirty actual updates include native Wait reset and at least sixteen updates
after release without a second birth. No source clock, flag or fighter fields
are driven by the fixture. Controller routing, aerial throw, full thrown-bomb
trajectory, owner self-hit, stock replacement and capture remain open.

Evidence: `native-owner-kick-context3-20261207-v1` and
`native-source-throw-20261207-v1` under `artifacts/bomberman`.

## Private CPU scope

The contact path reaches real libultra cosine double arithmetic and native
interrupt-mask calls. Character-local finite-double and Status/IE models have
independent byte/instruction witnesses, including eight actual-ROM cosine cases.
The dispatch observer covers public first-J entries and real delay-slot fetches;
typed hit-log rows preserve byte-sized player fields and signed player numbers.
Region lookup caching retains mutable memory references and invalidates on map.
Shared `tests/blitz_mips.py` is unchanged.

Only declared CP0 Status/IE operations are modeled; there is no interrupt
delivery or thread switching. The outgoing controller-thread command API is a
recorded service boundary while the native rumble manager runs. ROM DMA, VPK
decompression and audio queuing remain explicit boundaries. This is native CPU
integration evidence, not full SC/video/RDP orchestration or hardware gameplay.
Earlier incomplete observer/CPU attempts are retained with their failure logs.

## Authentic Hero explosion audio

Read-only extraction from the owned USA Bomberman Hero ROM identifies the normal
explosion event as Hero sound29 using pinned `bmhero` source commit
`a07c57e1ee9bd20d054a7180017d30f5aa86d70f`. Its3078 ADPCM bytes and predictor book
are preserved in a derived AIFC archive, nominal effective8000Hz/5472samples.
This archive is not claimed to be an original Hero AIFC container.

The stock Remix path supports16000/32000Hz. An explicit deterministic linear2x
derivative produces10944samples at16000Hz, preserving0.684s duration with no
gain, trim, loop or additional pitch scale. Two encoder runs match exactly;
decoded whole/even-grid SNR is29.36/29.78dB against a predeclared25dB threshold,
with no decoded saturation rails. The playback payload is reencoded, not
lossless. Source and derivative audition WAVs are retained separately.

Evidence: `Hero-normal-explosion29-20261207-v1` and
`Hero-explosion29-stock16-trial-20261207-v1`. Public V11 export, compiled
payload/book/rate readback and symbolic binding are the next audio gates.
Audition acceptance and actual RSP/mixed playback remain pending. Bomberman stays
**Advanced features / polish**; GPU and user gameplay acceptance are pending.
