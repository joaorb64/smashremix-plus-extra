# Zangief SPD / Double Lariat validation

2026-11-26: grounded Neutral B now uses real native catch, held-victim and
landed-throw functions. Up B uses owned ground/air Double Lariat Actions and
rising recovery physics. Live gameplay is unverified. The fresh signature ROM
and captured native callback checks pass; visual seam acceptance is unfinished.

## Preserved source and matched export

Actual acquired OBJ/BMP source:
[CadNav model 22670](https://www.cadnav.com/3d-models/model-22670.html).
`scripts/zangief/source-lock.json` pins archive/member hashes. Original
game/platform/revision and original ripper remain unverified. Credit CadNav.com.
No source-game animation was acquired or claimed.

The author compares source vertices, groups, faces, UVs, packed images, rig
rest transforms and original idle export before/after. Native26 profile/rest
rig, acquired geometry/textures and original idle bytes are preserved.
`character.bin` remains 125,728 bytes /1,894 triangles, SHA-256
`6b6327d61f073e813576ee23b5c8b50a2679d8de0d5b2908fecf1e431e821bd4`.
Previous scene SHA was
`d1fc7c7480b474b3776e7ef20684b8920d89d3a1a97807655e74b1c90d6cd2bf`;
scene with eight new editable Actions:
`b1815d561baa2f56df81fd64d430442cc4d27f83fe0fc08d4e07906164fd3ad2`.

Authoring evidence:
`artifacts/zangief/exports/20261126-152349-798748/authoring/authoring.json`.
Matched installed export:
`artifacts/zangief/exports/20261126-153501-396993/`.
The manifest hashes main/model, original idle, eight signature clips, move data
and editable scene. Installation validates staged bytes and rolls back on
failure. Routine exports retain saved Actions and do not refit the body.

The first author attempt rejected actual lariat recovery endpoints. Correction
blends34–44 back to exact rest while retaining both active spins; the strict
guard remains. Subsequent exports rejected real packed arm/grab coverage.
Canonical source stayed intact until corrected coverage passed.

## Mechanics and reversible defaults

[Capcom's Street Fighter IV FAQ](https://news.capcomusa.com/lets/browse/street-fighter-iv-faq)
identifies Screw Piledriver, Double Lariat and Flying Power Bomb. It supports
move identity, not source-mesh game provenance or these Smash timing choices.

| Input/phase | First-pass behavior |
| --- | --- |
| Ground Neutral B | 28-tick start, zero-damage grounded native catch on6/off10. |
| Air Neutral B | Explicit28-tick whiff; no air catch or damage pull. |
| SPD hold | Native capture/Thrown2 victim; lift6/drop24; actual floor contact after24 commits one22-damage native throw, angle80/base70/scale65. |
| SPD failure | Early landing, floor loss before lift, interruption, missing victim or64-tick deadline release without percent damage;20-tick recovery. |
| Ground/air Up B | 44-tick lariat; launch5,4-damage window8–15,7-damage window22–29; no added armor/invincibility. |
| Recovery | Native helpless,0.6 drift; owned landing at0.6 speed gives20 ticks. |

SPD uses actual velocity+68 then−85, native gravity/terrain and native held
attachment. No position teleport or source-root fake ascent. Up B's rise,
finite windows, numbers and inputs are reversible Smash adaptations. Other
basic combat remains inherited for a later heavyweight kit/balance pass.

Actions (all prefixed ZANGIEF_): SPD_START, SPD_AIR_WHIFF, SPD_HOLD,
SPD_RECOVERY, LARIAT_GROUND, LARIAT_AIR, FALL_SPECIAL, LANDING_SPECIAL.
Markers bind grab6/10, lift6/drop24, lariat launch5/hits8/16/22/30 at60Hz.
Only FALL_SPECIAL loops; original IDLE bytes are unchanged.

## Native ABI and ownership

Native research is pinned to
[ssb-decomp-re572a747](https://github.com/VetriTheRetri/ssb-decomp-re/tree/572a747d8171137718fad472c5d7473dc7309ffd/src/ft/ftcommon).
Ignored `artifacts/zangief/research/native/sources.json` pins exact C/header URLs
and hashes. Actual calls: Catch init80149BA8, CatchPull80149F04,
CapturePulled8014A860, SetCatchParams800E80A4, Thrown2 setter8014ACB4,
Thrown physics8014AB64/CapturePulledRotateScale8014A5F0, landed native damage
release8014AFD0, and zero-damage abort release8014B5B4.

Pair validation checks bounded live-list membership before pointer dereference,
then kind, original FP stamp, native reciprocal links and owned callback/action.
Reused GObj/new FP/new kind and foreign capture links are untouched by stale
victim callbacks. Missing-owner cleanup releases only the old victim. Owner or
victim interruption removes the owned relationship; status cleanup does not
nest an owner status transition. Initial0 is valid; terminal0 after progression
and negative EOF abort safely. Guards account for native SetStatus publishing
new status before calling old cleanup.

Native attachment selects captor heavy-item joint29. During the synchronous
native held-physics call only, owner FP+0x95C is substituted with wrapping-hand
pointer FP+0x928, then restored from the stack before return. All failure paths
precede substitution. No global joint patch/external owner cache is used.
The four owned held-victim motion-event cursors are terminated after native
Thrown2 entry so inherited deferred flags cannot overwrite exact-owner stamps
at FP+0x17C/0x180. Skeletal animation remains active. Native next SetStatus
reinstalls its own event streams.

## Actual packed pose coverage

The pure-Python audit decodes exported FigaTree rotations and actual quantized
vertices. Every active lariat tick checks188 left/231 right upper-arm,
forearm and hand vertices against spine232 plus two hand150 native spheres.
Worst outside distance is−0.7999638 in both clips: all tested vertices are
inside. All volumes share group0/native victim interaction records, preventing
overlap from triple-hitting within a window; they clear between windows.
Native root4 already has bind Y444.73. Corrected grab local(0,0,150), radius140
contains real hand centers at6–9, maximum distance61.911. The earlierY330
volume was above the hands and was corrected. Exact packed inputs and rich
per-vertex evidence remain in export artifacts.

## Evidence and unfinished visual pass

Seven focused source/data/package checks pass. The fresh captured suite passes
14/14 checks (one data and13 compiled), executing actual native catch, pulled,
thrown, hand-transform and damage/no-damage release functions. Explicit harness
boundaries: status/animation loading, world-matrix construction, terrain,
audiovisual IO, damage-state initialization, knockback calculation and
battle-stat storage. This does not establish emulator behavior for every
victim skeleton.

Tests cover initial/terminal0, negative EOF, whiff/air/floor loss,
launch/drop consumption, early/timeout/owner/victim interruption, missing or
replaced owners, foreign links, synchronous joint restoration, stale callbacks,
lariat helpless/landing, and independent compiled catch/hit windows/groups.

Actor-only GIFs/contact sheets:
`artifacts/zangief/signatures/zangief-spd-hold.gif` and
`artifacts/zangief/signatures/zangief-lariat.gif`; original PNGs and source
identity manifests are in their spd-hold/lariat directories. They intentionally
omit the victim and native world ascent/descent. No coupled-victim visual
claim is made.

Coordinator inspection of full lariat frame005 and hold frame003 found real
shoulder/elbow wedges and torso/hip splitting exposed by the wide signature
poses. The acquired baseline is preserved, but visual acceptance has NOT passed.
Its rigid centroid ownership and unverified fan caps need a bounded cut/seam
refinement using the acquired surfaces/skins, preserving rest rig and Actions.
Read-only `scripts/zangief/audit_seams.py` evidence in
`artifacts/zangief/signatures/seam-diagnostics.json` confirms224 near-coincident
rest boundary pairs: posed separation reaches125.09native at the shoulder and
172.39native at pelvis/thigh. Right forearm has59 source triangles/zero old
caps; several boundary graphs branch rather than close into simple rings.
A geometry-only acquired-surface clipping/overlap candidate is the active next
pass; canonical source remains this mechanics checkpoint until review.
A mechanics checkpoint does not close this actionable visual pass. Face/skin
detail and remaining presentation also need refinement.

Subsequent arm candidate `artifacts/zangief/refinement/arms-v6.blend` repairs
the actual source reduction:1762 identical-position UV vertices weld at zero
distance before reduction, preserving corner UVs/materials. Shoulder/elbow
sections are closed source rings; concave wrist components use exact-area
triangulation without joining components or a centroid fan. All nine native
Actions, rest profile and packed skins remain exact. The staged2779-triangle
model is148256B. Lariat/SPD and inherited contacts show improved connected
arms; hip/trunks/leg gaps remain visible and the combined repair is active.
No geometry candidate is installed. Strict coverage currently fails by2.214
native units; candidate-only torso235/hand153 spheres cover all tested arm
vertices, worst margin0.786native. Canonical timing/damage/group/extents remain
unchanged until combined geometry and matched export review. Actor study GIFs
are under `refinement/arms-v6/`. Two original cuff boundary loops per forearm
remain recorded separately; the entire original arm is not claimed watertight.

## Build and manual gates

Run `scripts/build-zangief.ps1` directly; `-SkipExport` compiles the installed
matched set. It reuses the locked environment and shared heavy lease without
nesting, at most two threads/below normal priority. No dependencies install.
Fresh scoped capture includes current fighter ID, ROM/symbol/source-manifest
hashes, callback and native boot/CRC checks.

Fresh capture: `artifacts/zangief/builds/20261126-155011-430729/`.
ROM: `Zangief-spd-lariat.z64`,65,536,000 bytes; current fighter ID`0x4D`.
ROM SHA-256:
`05d9741b7a934b0ceee7700e20edf79436bd59867bdd6060d56b52219dab735e`.
Matching `symbols.log` SHA-256:
`ce95dbfe0e476dbd435558a536177124fa50698d399663b810ae6417b953b064`.
Source export-manifest SHA-256:
`8d578921678f1fb432bbfa7b3b802fe6e83f6b4f248cf9419c3ea3642c3e9ff7`.
CIC6103 CRC: `0007FEA4 / BD140348`. `build.json`, `callbacks.stdout.log`,
`callbacks.stderr.log`, `verify.json` and parent `verification.json` retain
matching evidence. All11 injected model/main/animation resources independently
match installed package bytes; native boot/DMA/custom heap checks pass.

The first two captures intentionally retain failed landed assertions. Those
found a preexisting shared Pokemon-announcer throw hook restoring stack0x10
(angle80) into the damage argument where native code restores0x50 (damage22).
A generated-src-only correction was overwritten by the appender. The durable
fix now lives in `smashremix_extra/smashremix/pokemonannouncer.py`, called by
`character_appender.edit_src_files`; the submodule is unchanged. The fresh ROM
executes actual native landed damage22, native percent22 and one release.
A regression also executes the actual throw hook and real toggle for both
normal and Pokemon branches with distinct angle/damage stack words. Only
Pokemon audio-selection services are bounded; the native release is executed.

The user operates the emulator manually. Pending: selection/spawn/respawn;
varied-size victim native catch/held inversion/world travel; shield/immunity,
team and simultaneous capture; landed damage once, whiff, interrupt either
participant, platform/ledge/KO cleanup; ground/air lariat steering, windows,
helpless/landing/recovery limits. Later passes cover full heavyweight kit and
balance, coupled-victim visual acceptance, acquired-mesh seams/face/skins,
costumes/audio/presentation. Six costumes share one skin, voices are muted,
announcer generic. Offline compilation is separate from manual acceptance.
