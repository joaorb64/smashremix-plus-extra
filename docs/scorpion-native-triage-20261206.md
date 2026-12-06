# Scorpion native triage â€” December 6, 2026

The user's missing lower legs, damaged head and ineffective Neutral B remain open. No selected MK4 mesh, pixels, rig, scene, animation, package binary or shared runtime has changed in this pass. The source generator now corrects only the spear knockback scale0 to100; generated package/compiled validation is still pending. Both user emulators remain untouched.

## Actual CSS display evidence

The immutable all28 r3 ROM is `artifacts/full-roster-stability-20261129-r3/EXTRA28-STABLE3-SRAM96.z64`, SHA256 `901b9d14363da51b7cbeab0b247fbef689fd44a66e54656428a5e99a751694c5`; its matching Scorpion ID is **0x63**. This differs from the old scoped Scorpion capture's ID0x4D. Use matching symbols and the actual custom ROM-load source, not the older fixed custom-code ROM delta.

Actual `scripts/scorpion/probe_native_display_v4.py` ran in 15.37 measured seconds. Its result is `artifacts/scorpion/native-display-diagnosis-20261206-v4/native-display.json`, SHA256 `881bbe68d2b5f8061aae925a5bb9ab535fd0b1b16104b1e61937b250bd5f1908`. Genuine native task initialization, fighter construction, animation and CPU display construction execute. ROM I/O/decompression, particles, lighting, device commands and GPU submission retain their declared service boundaries.

All four actual task submissions contain **741 body triangles and49 owned VTX loads**, with valid per-corner joint/cache provenance and48 native fixed matrices. In every draw, head88, both shins57 each and both feet18 each are present. Their DObj visibility flags are0, FTParts modes0, and local scale words1. Both detail descriptors point to explicit complete own displays; Main common flags0 select direct lists, not pre/post pointer pairs.

The two observations with `selected=True` record the selection request. Their actual native status remains0x10000 at clock4: the native VS callback first rotates the preview toward the front before entering the selected Action. This is **not** proof that the120-tick selected packet ran. The unchanged current model is exercised through the actual ordinary CSS constructor/draw path only; no match/GPU visual acceptance follows.

Saved-data analysis reused `scripts/subzero/analyze_native_projection.py` explicitly as a read-only algorithm. Result `Scorpion-saved-native-projection-v1.json` in that same folder has SHA256 `8c285ff3acd193a23ea1eaaf3e350882bc63f86d781b7e80e2c152e6b87b2b37`. For head/shins/feet, captured Q16 matrices and actual VTX indices give positiveW4934â€“5151, no trivially outside or projected-zero-area triangle, both projected area signs, vertex alpha255, and native CULL_BACK0x400. This Float64 host diagnostic does not emulate RSP fixed arithmetic, texture sampling, depth/culling or the GPU. It finds no evidence for a source-geometry correction in this CSS sample.

The observed shared surface assumptions are explicit: source/packed still renderers did not establish runtime culling or actual native cache ownership. The native observer closes the submitted-part/cache inventory gap, not the user's appearance verdict. Do not clear the user report or change culling, scale, bindings or anatomy on these counts alone.

## Preserved diagnostic failures

V1 completed its native draw, then its host walker treated a segmented address as a physical pointer and failed. V2 was prepared but unexecuted. V3 used segment decoding but began at each buffer's reserved reset sublist, producing all-zero own counts; its process exit0 was not a body pass. Raw channel0 directly contained every body call beyond that sublist.

V4 captures the actual native 0x80005240 argument1. Primary `artifacts/css-stability-audit-20261129/taskman.c`, `func_800053CC`, builds a two-command tail wrapper (call reset list, branch into draw chain) and submits that pointer. The observer follows this real task root. No native draw list, flags, pose or cache was modified to obtain the result. Earlier failed versions/results stay local and are not relabeled positive.

The display reader comes from `scripts/subzero/native_draw_trace.py`, pinned SHA256 `e880d6befd3864b59d9d5664b10cc33463ff9ec883ff112efcdbd5633190b13d`. The exact CPU implementation and preserved initial RAM seed remain explicit local inputs under `artifacts/css-stability-audit-20261129/`; these ignored runtime inputs must be retained for reproduction.

## Neutral B: proven bindings, missing native contact chain

`artifacts/scorpion/native-spear-diagnosis-20261206-v1/static-bindings.json`, SHA256 `60fff95c68c0c6160b3e65512c202ecfd9f8c61f3dfb1cf232f8d5fcd9503685`, independently reads r3's actual compiled tables. Ground/air E4/E5 dispatch to the owned initializers, main/physics/collision callbacks and native weapon callback descriptor. This is byte/table evidence, with zero native execution and no hit/pull acceptance.

The old spear callback tests substitute0x801655C8, hand-world position and status loading, and seed victim attack records/attribution before contact. Their positive results therefore do not establish creation of a real spear, actual opponent overlap, damage application or the native callback scheduling chain.

Relevant primary native entries are:

- `wpManagerMakeWeapon`0x801655C8; `wpProcessProcWeaponMain`0x801662BC.
- `ftMainSearchHitWeapon`0x800E4ED4; `ftMainProcSearchHitAll`0x800E6178; `ftMainProcParams`0x800E61EC.
- `wpProcessProcHitCollisions`0x80166BE4, which invokes the weapon's hurt callback after actual damage notifications. The similarly named weapon search routine scans other weapons; it is not the opponent search entry.

Actual isolated check: `scripts/scorpion/probe_native_spear_spawn_v2.py`. Its result `artifacts/scorpion/native-spear-spawn-20261206-v2/native-spear-spawn.json` is SHA256 `aa630e19444d43bc9b0ed8fe2e3afebbf1f24d60a41e4d72261b77052072ebd5`; all four typed queues and their native store domains pass. Release occurs at actual clock12, with exactly one WP, damage5/radius120/count1, native reciprocal ownership and velocity100. First native update yields lifetime59/outbound timer15. Measured duration17.34seconds. V1 is retained as a host write-log boundary failure: its log snapshot mistakenly included three preceding environment-header declarations; V2 moves only that snapshot after the declarations, retaining the exact native queue writes/values. It executes actual owned air-NSP initialization/SetStatus, native animation and release, native WP pool allocation/constructor/COLLPROJECT/hit-position initialization and first weapon update. It does not trap point, WP constructor, staling, projection or collision results. The independent environment is an explicit typed non-team SCBattleState (0x1F0), four native-initialized24-byte queues with poisoned/write-domain controls, and a typed zero-line world. The owner was genuinely constructed in CSS, then actual InitFighter restores attribute size and a controlled position; its pkind remains demo. This isolates the real resource/callback path and is **not a full battle, real stage, opponent-hit or pull proof**. The first unexpected native failure must be retained, not converted to success.

Root-only command through the existing shared lease (900seconds; no nested wrapper):

```powershell
.venv/Scripts/python.exe -B scripts/heavy_resource.py --task scorpion-native-spear-spawn-v2 --timeout 900 -- .venv/Scripts/python.exe -B scripts/scorpion/probe_native_spear_spawn_v2.py --rom C:/Users/jack/smashremix-plus-extra/artifacts/full-roster-stability-20261129-r3/EXTRA28-STABLE3-SRAM96.z64 --output-dir C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/native-spear-spawn-20261206-v2
```

## Actual contact counterexample and narrow correction

The final old-byte observation is `scripts/scorpion/probe_native_spear_opponent_v5.py`. Its actual result `artifacts/scorpion/native-spear-opponent-centered-20261206-v5/native-spear-opponent.json` is SHA256 `e82dfb99786293715c443febcebe46d538d40e1a7639661cfdf49d24cce4f31f`.

A genuinely constructed stock0 opponent retains all11 native hurtboxes. Both actors run actual InitFighter, restoring TopN scales to attrs.size (Scorpion1.05, Mario1.12); this is not leftover CSS scaling. Stock Idle/damage events need the real gameplay MainMotion FileCA, absent from a CSS constructor. V3 loads that actual File through native size/malloc/relocation and executes original ftManagerSetupFilesKind publication. V4 additionally runs real `ftMainClearGroundElementsAll`0x800E1CF0 for the declared empty/no-hazard world. V2's NULL event root and V3's stale CSS hazard callback are preserved fixture failures, not gameplay defects. No hit record, hurt state, cache, damage result or victim velocity is supplied.

V5 then executes native SearchHitAll/ProcParams/weapon hit notification. The spear queues5 damage and its real attack record marks the victim hurt, but the native computed knockback is exactly0. The victim remains Idle0xA, percent0, hitstun0. The callback reaches phase1, then the next native spear update correctly rejects the ineligible victim and cancels pull. Thus a queued-hit boolean alone does **not** prove applied damage or pull.

The parsed WP fields are growth/scale0, fixed weight80, base0; both handicaps9 and battle damage ratio100 are normal. Primary `artifacts/scorpion/research/ftparam.c:1451` (`ftParamGetCommonKnockback`,0x800E9D78) multiplies the fixed-weight term by growth/100, then adds base. With both growth and base zero it returns zero. `ftMainProcParams`'s actual0x800E62D0 branch tests that computed knockback before applying hurt/damage status. This is a concrete native cause consistent with the user report.

`scripts/scorpion/spear_data.py` changes exactly the growth field0 to100. Damage5, fixed weight80, base0, radius120, angle180, source projectile geometry, release12/retract28/end56, velocities and all ownership/pull guards stay exact. `tests/test_scorpion_spear_data.py` independently decodes the bitfields and checks the fixed-weight formula's zero/nonzero distinction. The new method is additive to public discovery, not substituted for an old method. Actual regenerated/compiled/native results are still pending.

The old181 package's nested historical guards bind the original projectile bytes. Routine entry export protects that file and cannot silently adopt this change. A matched correction must explicitly distinguish current generated attributes from the immutable predecessor; no old proof or RAW preservation claim may be relabeled. Current canonical181 remains untouched. The uninstalled source generator/independent verifier is now `scripts/scorpion/export_spear_damage.py`; it never invokes the ordinary pipeline or claims the old layers approve modified bytes.

Root-only candidate commands, each under the existing resource helper (900seconds), with fresh absolute work path:

```powershell
.venv/Scripts/python.exe -B scripts/scorpion/export_spear_damage.py prepare --work-dir C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/spear-growth-candidate-20261206-v1
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --threads 2 --disable-autoexec --python-exit-code 1 --python scripts/scorpion/export_spear_damage.py -- source-export --work-dir C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/spear-growth-candidate-20261206-v1
.venv/Scripts/python.exe -B scripts/scorpion/export_spear_damage.py verify-stage --work-dir C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/spear-growth-candidate-20261206-v1
```

The candidate is `.../package`; source export and current verification reports stay outside it. Its complete181 files preserve179 RAW inputs; only generated projectile attributes and the explicit current correction manifest change. The verifier requires original manifest `da2b64bf...`, original projectile `f1432f1c...`, complete181 RAW-map digest `d5205d03...` and old native counterexample `e82dfb99...`. It reconstructs the actual old181 in a separate temporary directory and executes its unchanged verifier. It does not present the corrected file as an exact old reference. The coordinator can compile this candidate in an isolated artifact CWD with the existing appender/assembler; canonical installation/public contract transition remains a later explicit task after real fresh-ROM contact validation.

The fresh-build contact observer is `scripts/scorpion/probe_native_spear_opponent_v6.py`. It requires the matching captured ROM/symbols/full RAW source inventory, using the actual custom-code load source. `measure_native_animation_sizes.py` executes the current native all-fighter size scan and independently checks each resulting row. Its exact count*12 table replaces the old fixed125-fighter seed; no old1500-byte table is spliced into a shorter allocation. The fresh capture must supply `build.json` with character, captured ROM/symbol paths and SHA256s, source_inputs_sha256 and source_manifest_sha256; `source-inputs.json` must list every physical file under `inputs/` exactly. These are actual candidate capture fields, not a rewritten r3 receipt. The shared File fixture must likewise use its matching compiled roster extent.

Root-only inner commands, each through the existing shared resource helper with900seconds, after a fresh matched capture exists:

```powershell
.venv/Scripts/python.exe -B scripts/scorpion/measure_native_animation_sizes.py --capture CAPTURE --rom CAPTURE/ssb64asm_extra.z64 --symbols CAPTURE/symbols.log --output FRESH/native-animation-sizes.json
.venv/Scripts/python.exe -B scripts/scorpion/probe_native_spear_opponent_v6.py --control centered --capture CAPTURE --rom CAPTURE/ssb64asm_extra.z64 --symbols CAPTURE/symbols.log --animation-sizes FRESH/native-animation-sizes.json --output-dir FRESH/centered
```

Fresh centered acceptance requires actual percent+5, nonzero computed knockback, real native hurt status+hitstun **and** attributed pull. Separate fresh `miss` keeps percent unchanged with no queued hit; `natural` measures equal-root-Y placement without assuming it hits. Each is a separate full fixture, never row-union credit. These controlled demo/empty-world checks remain separate from stage collision, full-match scheduling, GPU appearance and user-run gameplay acceptance.

A final bounded static check of actual compiled modelFile0x1DAE finds all32 declared texture payload ranges byte-identical to their selected-source/native-model ranges. The processed File is198632B versus raw198352B; appended support is separate. Receipt `compiled-texture-bytes-v1.json` in the display-v4 folder is SHA256 `f5c2c3bd1d1c17d7dedab4fe0db43a41125820a0e38ba576c3151834b5fd4ebe`. This rules out texture payload loss in those ranges, not incorrect TMEM state/sampling or a GPU defect.

## Current correction versus historical guards

`spear_damage_contract.py` is the explicit current-v17 boundary. It validates the actual generated one-word correction/full179-file preservation and separately materializes the real old181 directory for historical layer proofs. Ordinary `sha`, `content_sha`, File readers and current product reads are never replaced. The cached predecessor remains a real directory; every reuse checks all current product hashes and detects a modified predecessor. Legacy API arity remains unchanged. Staged nonproduct `report.json` is accepted only with a complete exact current transaction inventory, then excluded from the181 installed products.

The nine legacy contract modules add only imports and explicit historical-scope decorators. Every original function body is AST-identical. The original verifier body is unchanged after its two-statement current-v17 dispatch. Proof: `artifacts/scorpion/spear-growth-contract-transition-20261206-v1/ast-preservation.json`. Four old-proof file comparisons in existing tests now read the real predecessor explicitly; all unrelated comparisons and mutation tests stay intact. The ordinary transaction tests use the same valid current181 candidate rather than modifying a protected historical documentary record.

The proposed public pipeline change is only four lines before the legacy entry branch; it remains artifact-only at `.../proposed-v2/scripts/scorpion_pipeline.py`, with `public-hook-v2.patch`. The original run function is AST-identical after removing the new import/dispatch. The no-manifest initial legacy export path is retained. After explicit adoption, `spear_damage_pipeline.py` regenerates from the byte-identical materialized copy of the actual current scene, requires all181 current outputs RAW exact, and uses the existing transactional installer. It reuses the unchanged tracked `scripts/mises/normal_owned_export_v1.py` only for retained-Popen mechanics:180second work/45second bounded cleanup within the unchanged900second outer budget. No Mises character data or acceptance is consumed.

Root-only current-contract control command (existing heavy helper,900seconds):

```powershell
.venv/Scripts/python.exe -B scripts/scorpion/check_spear_damage_guards.py --package C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/spear-growth-candidate-20261206-v1/package --output C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/spear-growth-contract-transition-20261206-v1/current-v17-guards.json
```

This executes seven meaningful controls against the actual generated package: valid current181/real predecessor, self-rehashed damage change, self-rehashed model change, historical manifest rebase, missing animation, unknown product, and modification of the materialized predecessor. No test/control has been executed by the worker. These same controls run inside the one added public data method once v17 is actually installed.

Read-only discovery of all30 matching test files finds178 discovery methods:85 data and93 native-skipped wrappers. All84 earlier actual data IDs remain; the only new ID is `test_scorpion_spear_data.ScorpionSpearDataTests.test_fixed_weight_spear_can_enter_native_damage_status`. Earlier qualification separately executed112 actual native methods; skipped wrappers do not replace them. The future analogous union is197 only after actual85+112 results. It is not a current qualification claim.
