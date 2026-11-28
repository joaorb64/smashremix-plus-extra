# Achilles spear attacks, charge, shield and anger evidence

The owned Neutral B charging spear, Down B native projectile reflector and
damage-linked strength/red anger are implemented in the source/runtime group
below. Source/packed review,35 combined captured checks,43 exact processed resources
and native boot/DMA/CRC checks pass. The baseline ROM below is historical only.
Spear jabs/tilts/smashes, five aerials and five landing clips are installed.
Physical rising recovery and native forward/back throws are installed and
verified offline. Source visual refinement and presentation remain subsequent groups.
The user operates the emulator; no live gameplay acceptance is claimed.

## Installed recovery and native throws

The new matched group is an original physical rising-spear Up B and ordinary
native catch/pull/hold/forward/back throws. Source candidate
`artifacts/achilles/recovery/recovery-v1.blend` has SHA-256
`f8ed98d3be7595dca0e673f37a2f6948767a4ccf19655defd05c2a2acf3feed1`.
All32 reviewed native animation files, all33 previous editable Actions,
actual acquired body/packed textures, original spear/shield, weights and native26
rest profile remain exact. Nine new actor-only Actions have exact phase matrix
boundaries (maximum error0) and source grounded foot drift below
`1.826e-7m`. Victim animation, native attachment and world trajectory are omitted
from source previews; these are not source-game motions or live gameplay.

- Up B:38ticks, one launch at6, forward14/up60 native velocity, physical spear
  tip10/shaft6 active8..13, then native helpless with.65drift. Its source landing
  lasts24ticks. Actual attribute maximum jumps is committed as a byte after
  every owned SetAir, including prelaunch floor loss; genuine SetGround resets
  it. No Falcon grab/fire effect or incoming armor is part of this move.
- Grab:22ticks, native shield-hand capture search6..9; pull12ticks into a held
  pose. Native GrabWait has no descriptor and holds terminal GrabPull. The saved
  24tick GRAB_WAIT loop matches that pose and is retained as an editable study;
  no shared Idle alias is overwritten. Native common timeout/button/stick logic
  selects only forward/back throws. Forward release16/base8damage, backward
  release18/base9damage; stronger outgoing anger/staling remains the existing
  central native path. Both descriptors include a no-damage interrupted-release
  record. No up/down throw input is added.
- New grab/pull/throw flags explicitly enable the existing fourth hidden part
  with `0x10000001`; profile hidden29,parent4,initialize_matrix1 is unchanged.
  Actual captured native hidden-mask instructions create/eject entry3 only
  with bit`0x10000000`. Flags1 omit it, and the real CatchPull callback then
  requests nodeNULL. This is established by the read-only native probe rather
  than inferred merely from setup bits.
- A second concrete baseline counterexample executes real native takeover:
  the old actor retains ThrowF and motion flag2 value1 while native ownership clearing
  sets catch=NULL. Its subsequent native throw update faults at`0x8014AB6C`,
  read`0x74`. Character-owned callbacks validate live reciprocal pairs and abort
  only their own stale state. No global capture or throw patch is added.
- Victim physics executes the actual native pulled/thrown transform with a
  synchronous hand-L slot substitution, conditionally restored while the same
  GObj/FP and temporary slot are still owned. Native damage/release/status
  loaders run only after restoration. Terminal/skip clocks can release once;
  a missing release event separates the real pair without damage. Native
  takeover and KO behavior remains native. Captured lifecycle tests pass;
  terrain queries and live stage acceptance remain separate boundaries.

Probe evidence is retained under
`artifacts/achilles/recovery/recovery-v1/native-capture-counterexamples.json`
and `native-capture-probe-4.{stdout,stderr}.log`. It uses the previous frozen
combat ROM and verifies relevant pinned compiled/stock words match. Earlier
probe fixtures/logs are retained: one lacked the native delay-slot flag mask
register; another lacked the actual copied FTAttributes. The corrected probe
executes native selection/takeover/throw code with explicit allocation,
status-resource, initial terrain/position and AV boundaries. It never patches
the ROM or claims emulator acceptance.

The52file matched stage
`artifacts/achilles/exports/20261126-201448-297637/staged/` is installed after
review of all five full actor-only sequences and front/side contacts. Source
GIFs are under `artifacts/achilles/recovery/recovery-v1/`:
`achilles-recovery-usp-ground-side.gif`, `achilles-recovery-usp-air-side.gif`,
`achilles-grab-chain-side.gif`, `achilles-recovery-throw-b-side.gif`, and
`achilles-recovery-landing-special-side.gif`. The grab-chain explicitly includes
the matching GRAB_WAIT source study; actual native Wait holds terminal Pull.

Actual packed review used the existing deterministic model-files RSP/UV/RGBA16
reader, cross-checked all2383faces with the strict Achilles display walker,
verified all16 original texture tiles and decoded all nine contact poses into
18 front/side images. Evidence is
`artifacts/achilles/recovery/recovery-v1/packed-review/native-review.json`.
This is nearest-sampled raw unlit texture/color with a per-pixel Zbuffer,
not native VI or gameplay. Existing shoulder/armor/body seams remain pending.
Actual hand-L versus helper29 separation is442..501native units in these poses,
so the attachment correction is material. Captured native tests also supply the
full actor TopN translation/facing/scale and a nonzero victim TransN/scale through
the explicit joint-matrix service boundary; the real native RotateScale/world
transform executes. No victim mesh/motion is composited in the images. Fresh
captured callbacks, all43 resources and boot/CRC verification pass below.

First new-group capture `artifacts/achilles/builds/20261126-202919-696628/`
assembled successfully and passed the prior22 checks. Its new12check suite had
three fixture failures: zero DObj.anim_speed prevented motion-event progress;
direct fixture SetStatus retained Grab's flag1 rather than running real native
ThrowSetStatus; and a stock-only block expectation omitted the existing named
`DKShared.cargo_hold_fix_2` patch. The corrected fixture executes the actual
native throw initializer, initializes the real DObj speed and reconstructs only
that exact existing hook while checking all other native bytes.

The separate read-only `captured-callback-trace.json` and
`captured-failure-trace-2.{stdout,stderr}.log` retain a real ownership failure:
replacement of the actor FP during the explicit joint-matrix boundary made a
late abort clear replacement actor fields184/840. The runtime correction carries
the original actor FP as a token through native calls and returns without any
abort/release/status/write when ownership changes, including a same-kind active
replacement. Pointer restoration still requires the original GObj/FP and exact
temporary slot. The new regression snapshots the entire replacement FP with
only its externally supplied reciprocal owner allowed to change. Source/model
and all41 clips are unchanged. Fresh35 combined captured checks (22 prior plus
13 recovery/throw checks), resource verification and boot/CRC now pass on the
fresh capture below. The first capture remains failed validation evidence and
is not the final candidate.

Final capture is `artifacts/achilles/builds/20261126-203715-210491/`:

- ROM `Achilles-charge-shield.z64`, fighter ID`0x4D`, SHA-256
  `872b01ee5a920b691c3ac05ae75158b656f52c16f6a7b34876fae8ac3cb5c459`.
- Matching `symbols.log` SHA-256
  `824166d3d2c429bc22793558756c3ad7c215f1fd6af4a1ae63a69f2e7164ce76`.
  Independently verified CIC6103 CRC`AEFFA5F3 / EF1F454A`.
- Prior22 checks pass in `callbacks.stderr.log`. New13 pass in
  `recovery-callbacks-loader-corrected.stderr.log`; its JSON records test SHA
  `1a70d90084fc56b6341416615b04b21eae530b013a8aba13aa32e576e31c76a0`.
  Original loader-failure logs remain. The corrected loader maps the actual
  no-command sentinel toNULL; inherited Wait/Fall relative event loading is an
  explicit boundary. Every own recovery/catch/throw event still executes the
  actual native parser; unexpected unresolved formats fail.
- All43 injected resources exactly match the captured processed package;
  `verification.json` also passes native boot/DMA/heap/CRC. Raw `source-inputs/`,
  processed `package/`, `File.asm`, build metadata and source/runtime hashes are
  retained together. Model and all41 clips are unchanged by the token fix.
- Source discovery46 checks:18 pass,28 capture-only skips. Actual native
  first0, search window, F/B selection, scale/facing/victim offset, once-only
  anger/staling damage, terminal/skip/missing release, helper restoration,
  different/same-kind replacement, takeover/KO and post-SetAir jump byte paths
  are covered. This remains bounded offline evidence, not live gameplay.

## Reviewed signature source and matched stage

- Saved source `artifacts/achilles/signatures/signatures-v1.blend`, SHA-256
  `23b3e1b699b63ad50d414560d5f954776caae301a463669b57c17dd0f472cda1`.
  All original body/prop geometry, material/UV/packed diffuse bytes, rigid
  weights, native26 rest rig and diagnostic curves are exact. The inherited
  native Idle remains bound; the source articulation check is not installed.
- Ten editable 60fps Actions: spear wind/hold/release and shield brace/recoil,
  each ground/air. Exact phase endpoints and ground foot guides pass; maximum
  actual source foot-joint drift is `2.3000462413479583e-7m`. Actual active
  shield front normal dot forward is at least `0.9956283569335938`.
- Strict stage `artifacts/achilles/exports/20261126-184332-766465/staged/`
  contains all18 matched files and `native-pose-evidence.json`. Actual model is
  byte-identical to the acquired baseline: 2383tri /165520B, SHA
  `f315b7b4fec3b67ee05110e230e18991c0a05309b78c4559500cea52da2791c7`.
  Actual native decoded boot-vertex delta is at most1.1362native units.
- Actual packed source spear head/shaft and shield triangles are independently
  decoded from native display lists and compared to the authored props. Every
  active ground/air pose, both facings and optional Size0.7/1/1.3 is covered;
  spear maximum outside is−3.0437 and shield−2.8137native units. The long shaft
  also has a continuous convex-surface proof using three spheres. Actual
  hand-joint-to-shaft grip distance is8.323native units. These are the actual
  authored props, not a football/helper default.
- Normal melee radius does not inherit native FTAttributes.size; default1.05
  is baked once into spear radii, then optional Remix Size scales once. Shield
  descriptor remains unscaled hand-local; native special-collision vec_scale
  applies actor size. Centers use actual complete native joint transforms.
- Four full source sequence GIFs and contact sheets are under
  `artifacts/achilles/signatures/signatures-v1/achilles-<sequence>.gif` for
  spear-ground/air and shield-ground/air. They show real saved Actions; the
  brace-to-recoil study illustrates a successful transition without compositing
  a projectile. Source model/weapon readability was inspected. Baseline rough
  armor, angular face and shoulder/elbow cut seams remain a later visual pass.

## Reversible native mechanics defaults

Neutral B winds12ticks, then holds B for up to60additional ticks. Early release
is latched; three bands below30/30–59/60 produce tip10/15/20 and shaft6/9/12
damage, with one shared hit group active release6–9, clear at10 and finite
recovery through32. All hit volumes follow the actual right-hand spear.
There is no inherited Falcon punch/fire/electric event in these owned scripts.

Down B has ordinary native NONE-type special collision active6–25 of42ticks.
A real successful native reflector reaction enters one finite16tick recoil
with reflection active0–7. Further contacts cannot extend that recoil. Native
80damage overload and normal projectile reflectability remain; this uses no
CUSTOM type that would force normally unreflectable shots to reflect. There
is no armor or incoming damage reduction. Status cleanup clears only the
owned descriptor and never overwrites a different installed native descriptor.

At50/100/150damage, outgoing direct fighter-hit/throw base damage scales once
by1.1/1.2/1.3 before native staling, capped at1.3. The central native damage ABI
is guarded by original ROM words; incoming `damage_mul` is untouched. The
bounded live GObj scan requires reciprocal ownership and exactly one matching
live actor on the attacking port. Duplicates, another fighter, replaced owner
or cyclic/overlong lists fail closed. No cached TagTeam attacker is used.

Visible anger uses native per-actor color1 RGBA `(224,20,10,38/76/115)` during
that actor's synchronous draw. Original textures, palettes and other costumes
are unchanged. Existing native damage/invincibility color1 overlays take
priority, and both RGBA and flags restore immediately after drawing. Native
fog-RGBA calculation is included in captured tests; optional source-shader
illustrations are labeled and do not claim exact N64 fog/VI appearance.

Native kinetic transitions preserve current phase, charge and animation time;
landing/floor loss cannot reenter attacks or recharge. New phases always reset
their own lifecycle flags. Ten literal added action pairs are counted by the
existing appender, with a hard exact10slot guard and build rejection of action
allocation warnings. Other native recovery/throws and A attacks remain the
recorded compatibility baseline until their own groups.

## Current spear combat candidate

Capture `artifacts/achilles/builds/20261126-193543-252726/` contains the current
`Achilles-charge-shield.z64`, fighter **0x4D**, SHA-256
`69abab4ac1f7f9b26afb3b9d6a8391c91c2cb72511cddcae4bf82599c52f7567`.
Matching symbols SHA-256 is
`9073f46684f6b8a85b4cc8321f8e871724ba4f007fc2ab5c15e3a222eba3ed13`;
recalculated CIC6103 CRC is **AEF1AE8D / 5D55FD41**. All34 processed resources
match the captured inputs; the original acquired model and all17 previously
reviewed animation bytes remain exact. The33-check source suite passes16 with
17 capture-only skips. All22 captured checks pass (17 compiled plus five data).

The current source `8dbbb5c6846b3206cf227dcd59ebdc6a7e2ffb58e76daad8ab194431f2540d7a`
adds15 Actions to the previous17: three forward-smash angles, up/down smash,
five aerials and five owned12–18tick landings. Actual packed head/grip directions
prove forward/back/up/down intent and a front/rear neutral-air sweep; all active
poses/facings/Size variants retain the actual spear surface inside its spheres.
Ground and landing boot drift remains at most1.1362native units. Full nine source
GIFs and front/side active/landing contacts are reviewed under
`artifacts/achilles/combat/combat-v1/`. These omit game trajectories and effects.

The finite double sweep has separate front/rear windows. Down-air tip uses270
degrees while its shaft sends upward. Actual native aerial landing/autocancel
and attack reset execute, without Link's donor bounce. Optional native charged
smashes use source gather frames10/8/10; the default uncharged path is retained.
Captured checks exercise the actual60tick native hold, clock restoration and
once-only Size/anger damage. Initial landing fixture used a word for the byte
`jumps_used`; corrected fixtures execute actual `sb zero,+0x148` and verify the
three adjacent sentinel bytes remain unchanged. ROM/runtime bytes were unchanged.
`callbacks-byte-fixture1.stderr.log` retains all22 named successes. Matched
stage193400, immutable source inputs/File.asm/processed package and boot/resource
verification are retained beside the ROM. Manual play and balance remain pending.

## Earlier spear jab/tilt candidate

Capture `artifacts/achilles/builds/20261126-190644-010076/` contains the current
`Achilles-charge-shield.z64`, fighter **0x4D**, SHA-256
`2dd3afec92748888862ee1e539998f68ec3ef36ddfb7e50ede9c6e15b92afc58`.
Matching symbols SHA-256 is
`911bf6b048fc4fc1e05799f4d09efca4413867e520ee7a15288b77a87a82e610`;
recalculated CIC6103 CRC is **AED40B9D / 02D7CA20**. All19 processed resources
match; the original acquired model and all ten signature animation bytes remain
exact. The28-check source suite passes14 with14 capture-only skips. All19
captured checks pass (14 compiled plus five data), including actual normal
event parsing/Size/anger and native jab buffering/second-jab/disabled rapid paths.

The installed source `06226eed5fa0ebadc7d5968425dcbb15bc8b16206b5d7da800f2dcec98d2ae3b`
adds seven owned Actions: Jab1/Jab2, three forward angles and up/down tilts.
Tip damage4/6/9/8/7 exceeds the corresponding shaft damage; all four spheres
share one victim group. Jab1 enables native followup at12, after its exact
rest endpoint. Native third-jab and rapid-jab table entries are disabled for
Achilles only. All five forward inputs explicitly select the three owned poses.
Source phase/endpoints, two-view contacts, full jab/tilt GIFs and actual decoded
packed spear/boot coverage were reviewed. Current armor/joint seams remain rough.

Matched stage `exports/20261126-190940-611806/staged` corrects two stale status
strings from the captured stage190245. `annotation-equivalence.json` proves
all24 other files byte-identical: main/model,17 clips, both move scripts, source
scene and dependency lists. Only `animation_sources.json` and its manifest hash
changed. The immutable ROM/inputs remain valid; no runtime or resource was
rebuilt or altered for that annotation correction.

## Signature-only capture and reproduction

Capture `artifacts/achilles/builds/20261126-184919-920252/` contains the current
`Achilles-charge-shield.z64`, fighter **0x4D**, SHA-256
`e2be2c80b4eb448cb6e5ea296594ce844857c7952e031c89e48e9324a9139047`.
Matching symbols SHA-256 is
`5c48dec7464df5fbe2e33695af2f21206fff04d3c4c19f5837f6e33f9b996178`;
independently recalculated CIC6103 CRC is **AEDF7CC7 / C72593F8**.
All12 main/model/animation resources match processed inputs byte-for-byte,
including the exact unchanged acquired model. Source inputs, processed package,
File.asm, logs, hashes and `verification.json` are retained beside the ROM.

The24-check source suite passes12 with12 capture-only skips; the captured suite
passes all17 (12 compiled plus five data checks). The initial capture exposed
incomplete fixture TopN/attribute pointers, missing declared writable parser
tables and an incorrect expected native staling factor. Only those fixtures
were corrected; the compiled ROM/runtime was unchanged. Exact direction64B,
FGM32B, hitlag32B and DI32B table initial bytes come from the captured ROM.
`callbacks-worker-2.stderr.log` retains all17 named successes. Status, terrain
and renderer IO remain the explicit boundaries described below.

Routine `scripts/achilles_pipeline.py` reads the saved installed scene and
exports the complete matched set atomically (currently42files); it never reauthors Actions. For candidate
review use `--source-scene <saved.blend> --stage-only`, then
`--install-staged <reviewed/staged>`. Both run under the existing heavy lease.
The scoped wrapper is `scripts/build-achilles.ps1 -SkipExport` after install.
It captures the ROM, symbols, source hashes and actual native tests before
marking callbacks passed. Do not nest heavy wrappers.

`tests/test_achilles_signatures.py --rom <capture> --symbols <capture>` tests
actual native stale queue, melee event parser/Size, shield sphere collision,
weapon reflect hit-record/owner/overload, NONE dispatcher, reflected facing and
native fog RGBA. Status/animation loading, terrain and display-list IO are
explicit boundaries. Own phase/charge/recoil/interruption paths execute compiled
callbacks. No native reflection/damage/collision calculation is replaced by a
Python approximation. Captured tests prefer frozen `source-inputs` so future
character passes cannot silently change the source used for these checks.

Primary native source is the pinned
[SSB decompilation revision572a747](https://github.com/VetriTheRetri/ssb-decomp-re/tree/572a747d8171137718fad472c5d7473dc7309ffd),
especially `ftparam.c`, `ftmain.c`, `ftdisplaymain.c`, `gmcollision.c`,
`wpmain.c` and `wpprocess.c`; ignored research files retain hashes/URLs.
The exact native ROM ABI and captured instructions are the final boundary.

Manual gates: charge feel/turn/landing/ledge/KO/respawn, ordinary reflectable
and unreflectable shots, overload, multi-fighter/TagTeam, actual red appearance
and native flash priority, costumes, inherited remaining moves and full match.

## Historical baseline before the signature group

The historical baseline used gamekorp's actual CC0 mesh/diffuse with
new spear/shield props. Native Captain gameplay/animation is inherited. Damage
strength/red anger, Down B reflection, Neutral B charging spear and Marth-like
spear A attacks are required next-pass work, not implemented behavior. No live
emulator test was performed.

## Source and native export

- Primary artist source:
  [gamekorp, Achilles Spartan Greek Warrior](https://opengameart.org/content/achilles-spartan-greek-warrior),
  CC0, published January 15, 2017. The package preserves the included license and
  credit. This is independent art, not a game/film extraction or historical claim.
- Actual ZIP acquired through its ordinary public attachment: 3,583,785B,
  SHA-256 `c0848c6b01331a1065b34185eb2063d7541953e39f5ee756300b63772d6b608e`.
- Archive has body OBJ 2768 vertices / 4848 triangles, one 2048x2048 diffuse, license
  and previews. No skeleton, weights or animations were supplied. The source
  preview weapons are not claimed as supplied archive meshes; spear and shield
  geometry are original here. Raw originals remain ignored under
  `artifacts/achilles/source/`, with fetcher and hashes in the owned script folder.
- OBJ SHA-256:
  `e171fbe0ac676bfda9ed5c409e4b7820f269f8da682047eae55088a9118adc3d`.
  Diffuse SHA-256:
  `a19707badf9bf5a21c392fa97986506b8bc212fc97d42c0f29f48eceadc9f117`.
- Explicit anatomy calibration fits the source to the unchanged native26
  contract. Per-region reduction and exact UV clipping onto 16 native 32x32 tiles
  preserve diffuse sampling. 49 triangles degenerate after native quantization
  were removed; body 2199 triangles plus 184 original prop triangles total 2383.
  Model 165,520B fits the 256,000B working budget; each RGBA16 tile 2048B fits TMEM.
- `extra_characters/Achilles/achilles.blend` is the packed editable source,
  274,689B. Source SHA-256:
  `629f1a29096b9b00ca2e5d126b26b84db2f448164da831c0af0af9648a7da555`.
  Character model SHA-256:
  `f315b7b4fec3b67ee05110e230e18991c0a05309b78c4559500cea52da2791c7`.
- Seven focused checks pass: valid native relocations/dependency chains,
  anatomical display streams/vertex-cache indices, shared variants, matched
  source/resource hashes, malformed OBJ rejection, original source counts/UV
  presence, and native tile hashes/size/opacity/TMEM budget.
- Detailed source/export evidence remains ignored in
  `artifacts/achilles/exports/20261125-223202-874080/`; the tracked package
  manifest retains only compact provenance, per-region counts and hashes.
- Source-only CPU preview: `artifacts/achilles/preview/first-pass.png`. Scene
  hash was unchanged by rendering. Parent inspected actual armor, helmet crest,
  tunic, sandals, spear and round shield as a readable rough first pass. Angular
  face/torso, joint seams and hand/weapon alignment remain visual review gates.
  This preview is not evidence of in-game rendering, hitboxes or motion.

## Historical baseline candidate

`scripts/build-achilles.ps1 -SkipExport` exited zero. Seven targeted tests passed
in 0.106 seconds; appender and assembler succeeded with fresh ROM/log/symbols.

- Current scoped fighter ID: `0x4D`. IDs vary with the selected fighter set.
- Captured ROM:
  `artifacts/achilles/builds/20261125-223257-153897/Achilles-baseline.z64`.
- ROM SHA-256:
  `e84c85fae2fe1bd4508b49ca9aa4219bd6c9e4894fa796a8031f0b7f87246251`.
- Matching symbols: the same folder's `symbols.log`, SHA-256
  `f80c9c0c871b5f160fa95b0c53b898661800975e7183103d7f58269b1a87f320`.
- CIC6103 independently recalculated header CRC: `000DC062 / 1A1AF6D5`.
- ROM/symbol/source-manifest hashes and canonical InputDelay bytes were
  independently verified. The same folder contains `build.json`,
  `verification.json` and unit/append/assembly logs.
- Blender, export, tests and build used the existing resource lease with at
  most two threads and below-normal priority. Heavy slot released after capture.

## Pending manual and custom gates

The user runs the emulator. Pending checks: selection/spawn, move/turn,
jump/fall/land, shield/hurt, jabs/tilts/smashes/aerials, owned specials,
grabs/throws, costume selection, KO/respawn and a complete match. Props follow
their hand joints under inherited motions; spear hitboxes, charging behavior
and shield reflection are now owned as described above. Native costume slots share the first
visual; final menu/stock/name art, announcer/voice/taunt and entrance/victory are
pending. No installs, emulator operation or changes to existing fighters were
performed.

Next refine the remaining movement/attack placeholders, source joint seams,
transitions and presentation. Live recovery/capture/release, spear attacks and
charge/reflection/anger checks remain manual.

## Quiet identity source study, 2026-11-28

The original quiet armed Idle/acknowledgment study passed source authoring in
20.0 seconds. `artifacts/achilles/identity-20261128/source-v1/achilles-identity.blend`
has SHA256 `ac8b66db2a749dcc018a038fb29b869d4456e95d49602a503f05e82c266aae9c`.
It adds two editable references while preserving the old41 native clips,
42 Actions, body, props, textures, rig and the complete83-file canonical set.
This is original fictional presentation; no source-game animation was supplied.

The actual full evaluated-source/packed audit passed722 quarter poses in
31.3 seconds, covering all6695 source vertices. Maximum native error is
1.5702439051 within the unchanged2-unit bound; source and packed foot drift
and minimum floor delta are all zero. The audit SHA256 is
`ab6dc6bc180639be9b7c2b7ffaf06a70d065fd3ad980aa1e73feea059c954902`.
The proven helpers are `identity_data.py`, `author_identity.py` and
`audit_identity.py` under `scripts/achilles`.

All four complete source front/side sequences passed, followed by the fresh
four-movie packed retry in270.7 seconds and source timing encode in3.3 seconds.
Root personally reviewed all14 complete RAW/decoded boards:364 source and364
packed labels,527 actual decoded GIF frames. The120-tick loop omits its duplicate
EOF; the finite60-tick salute uses ordinary samples with no encoder-added hold.
Source Taunt's61 RAW labels decode to45 GIF frames because identical poses
merge; its1020ms timeline remains exact. All83 canonical inputs remain unchanged.

Root review`23e21d956e2b5c17ae130fb63717285c5bdc9b7ebe52413359bf375ef489f57f`
accepts prospective matched native integration. The steady guard and restrained
spear/shield acknowledgment stay connected with planted feet. Packed previews
use raw unlit vertex colors and nearest RGBA16, so the darker shield rendering
does not establish native lighting/GPU appearance. Model/material bytes remain
exact. The first packed attempt stopped after91 frames with no exit and is
preserved as interrupted; only `packed-v2` is counted as passed.

The actual matched43-clip/56-generated-file export passed19.3 seconds, stage
`artifacts/achilles/exports/20261128-144237-648267/staged`, report SHA`857078e9`.
The copy-only complete86 composition then passed1.26 seconds, proof`3e6bb340`
under `artifacts/achilles/identity-20261128/complete86-first-v1`. Every expected
RAW file matches, including all79 protected inputs and all41 old clips. The
complete83 backup and current canonical83 remain exact; no install occurred.

Native Idle0xA→120-tick loop and Taunt0xBD→finite60, quiet event data, inherited
callbacks, canonical-only repetition, native tests and a fresh build remain pending.
The two new identity clips are not installed, and live acceptance stays manual.

Production43/86 adapters are prepared under readiness79865c90, with105 frozen
helpers (including all46 dynamic appender-package modules) and183 actual
inputs. All39 original case IDs,11 data/28 native and old discovery skips
remain unchanged. The identity branch captures every86 physical input,
requires all45 actual resources/all43 bindings, fresh native Idle240/Taunt60/
quiet controls, actual native allocation and boot before advancing latest.
Both original/current InputDelay files are pinned to the canonicala7bf31d8,
copied and checked before/after each step. Default production acceptance
remains unset until actual native identity plus complete original83 backup,
first86/installed86/canonical-only86 reproduction are reviewed.

Actual read-only processing preflightfa639eb3 proves the qualified Main differs
from raw source only at the eight configured02B7 audio halfwords. The entire
165520-byte model/stock remainsf315b7b4. The new reader preserves all77 Main
and4 model dependencies in exact order, including duplicates; six corruption
controls reject changed bytes/audio/model/order/removal/wrong identity. These
are structural/processing preparation checks; no new native suite, export,
install, build, heap or identity ROM qualification has executed. Current83
and all original41 clips remain exact.
