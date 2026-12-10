# Boris finishing inspection — December 10, 2026

This pass owns Boris only. The current package and humanoid tooling were clean
at takeover; unrelated dirty work is preserved. No scene, package, gameplay,
physics or kick replacement has changed.

The actual source is `boris.blend`, SHA
`b9962a7657db18da99c8ee1a82a1bfe88ea1a2aee4095432129e53bf32801286`.
It exactly matches the original source authenticated by the November26 kick
proposal manifest; the two kick Actions remain in a separate unbound study.
The current package contains129 physical files and82 active animation bindings.
Its unchanged26-joint profile is `1ab900b6…`. It retains the supplied GoldenEye
mesh/textures, all weapons, standing firing and original source Actions.

The new host-only inspection actually decoded all82 installed packet files in
1.75s. Every packet has complete initialized26-track native16 LIN/WAIT/END-or-LOOP
data, matching binding durations and serialized loop endpoints. All129 input
hashes stayed exact. Report:
`artifacts/boris/finishing-audit-20261210-v1/current82-pose-joins.json`,
SHA `4f983b68f9dd7a647f6336d6fb6969ab4d233085aee0b4443b3bb79ed9dcae74`.
This is ideal rigid-matrix packet inspection, not Blender/source resampling,
native execution or gameplay acceptance.

Declared Dash0/16/29 and Brake0/30 pose joins are exact. All four jump endpoints
join Fall0 exactly. These findings provide no basis for altering current run45,
dash48, jump height or gravity. JumpSquat-to-Jump has a13.76-model-unit maximum
joint-origin difference; that alone is not a visual/gameplay defect.

The stronger concrete hypothesis is the early chained-jab reset. At the first
scripted continuation window, JAB1 tick9 versus JAB2 initial0 differs by97.75
model units upward at the pelvis (0.29325 authoring meters) and206.47 at the
right-hand origin. JAB2 tick11 versus JAB3 initial0 raises the pelvis58 model
units. Rapid start/loop/end packet seams are exact. These comparisons do not
prove which native loaded/post clock is displayed or whether the engine blends
the transition.

The source-matched existing side contact comparison was personally inspected:
JAB1 tick5 crouches almost as deeply as DTILT tick8. The former upright-firing
and run preview paths cited by historical documents are absent locally, so
their images have not been re-reviewed. No kick or raised contact target is
approved by this finding; low short-target coverage remains protected.

The next prepared coordinator job renders30 static current-source images:
front/right startup, contact, chain-open and endpoint keys for the three jabs,
plus DTILT startup/contact/endpoint. It uses the existing normal1.25x Slapper
pair and native melee weapon visibility, without saving the scene. Readiness
and exact argv are under
`artifacts/boris/finishing-baseline-preparation-20261210-v1/`.
The coordinator executed this exact job: PASS in133.4s,30 images and all129
inputs unchanged. Both complete front/right boards, covering all30 poses, were
personally inspected. The deep crouched low slap at JAB1hit5, JAB2hit4 and
JAB3hit5 is visually clear and close to DTILT8. Starts and endpoints are upright;
the continuation-open keys remain low. Arms, hands and the selected body remain
present and coherent in these source views. The worker review is
`artifacts/boris/finishing-jab-baseline-20261210-v1/worker-critical-review-v1.json`,
SHA `01cf5dfcc9a8e6eadd6154efab600815b100523a41dbe3adac22d9fb9f2998f4`.
These are static source keys, not actual chained gameplay or a paced movie.

Before authoring, a narrowly matched actual controller-to-jab witness should
derive Boris's current ID from matching ROM/symbols and validate the own129
input role. It must observe real status callbacks, loaded/post clocks and body
poses without FP/clock/pose repairs. The plan beside the readiness distinguishes
packet differences from a proved runtime pop. Movement, contacts, durations,
hitboxes, supplied assets, other Actions and tentative punch/kick choices stay
unchanged while that causal check is pending.

The new Boris-owned native diagnostic is now prepared, not executed. It uses
the actual forthcoming full29 R2 source-snapshot-Boris129, processed-Boris and
compiled File/symbols/authority readset. It derives the fighter ID and82 packet
identities independently; no other character's package reader or qualification
is used. A fresh native Man constructor, native stage/camera/GC/physics and
genuine UnlockPlayerControl precede raw A/neutral device input. It writes no
FP/action/clock/pose fields. The first bounded smoke requests one jab and a
four-update Wait suffix; only an actual same-closure successful smoke permits
the two-facing single/chained-jab diagnostic. Loaded/native clocks, callback
returns, actual body TRS, move flags and hitboxes are retained. No new source,
physics, contact or kick is selected by preparing this witness. Native video,
GPU, full scene-frame timing and8MiB game-scene qualification remain separate.

The actual R2 static capture was independently checked in2.0s. Derived Boris
kind is0x50; all82 compiled/source/processed clips match. Compiled Main is2004B
SHA `506d5cef0ef91f0acac16b7a9b211934aefc49ba5b29c8fffbfa322d83edd876`;
model is255688B and exactly the current source208041c9. The current129 files
equal both actual build-before/build-after ledgers and the captured129.
ROM `ce774e103e897382e729c2474619205338ffeeb0c2bbe68c2b6ca823a78dad42`
and symbols `4fbee5f7ed8977339e406b4a6d85165a984a296136d86ee48cc8be82472c8ea7`
are the matching subject. Report
`artifacts/boris/finishing-baseline-preparation-20261210-v1/native-chain-static-subject-v2.json`,
SHA `72034f8b3afeb17678b9803aae56c4dd825119e181e9b8ac5b3d461ad2b718d2`.
An earlier static reader refused its incorrectly assumed LUI/ORI metadata
grammar before CPU execution. Its V2 successor uses the actual signed
LUI/ADDIU code/data cross-check. Both records remain preserved. No native
startup, chain, visual transition, gameplay change or new source is credited
by this static result.

The first native smoke stopped safely after79.9s before observation rows:
receipt `383eb963adee46bda628f188d3a28cbf09c5c4b9c63eb4ea13a3584838b97c33`.
The observer had required26 nonNULL common DObjs; actual native pointers0..24
were distinct/nonNULL, while source25/item_heavy (engine29) wasNULL. Native
MP/stage/actor construction and the real control-unlock API had been reached,
but no successful startup/jab diagnostic is claimed by this refusal.
All captured/canonical/helper inputs remained exact.

The source profile and compiled model explain this precisely: setup mask
0xFFFFFF80/0 enables only0..24; source25.setup isfalse. Both detail levels retain
the full26 source descriptors plus18 terminator, with no item_heavy display.
Primary lbCommonSetupFighterPartsDObjs800C8DB4 allocates only enabled mask bits;
the compiled StaticPart.always_create_static_parts_ OR hook adds0/0 for Boris.
Thus the extra26th packet track is a compatibility/hidden-heavy attachment,
not missing anatomy. The named successor requires exactly the setup-derived
domain, all25 live parents/children/siblings and exhaustive DFS, plus exactNULL
hidden1/2/3/29 under ordinaryflags1. It keeps the complete26-entry pointer record
and preserves every source packet. Its host attribution is
`native-body-domain-attribution-v1.json` beside the preparation readiness,
SHA `02c9ff29ca599b95587a3b4e8d0d95b8b67de63e7365ce6fff04548921b49603`.
This corrects an expected-topology observer assumption; it changes no native
code, pose, source, tolerance, heap or gameplay and has not yet run a new smoke.

That topology successor then executed: V3 smoke reached28 native scheduler
updates in115.55s and observed Wait0A→Jab1BE→Wait0A, followed by Wait clocks0/1/2/3.
The exact25-node tree/26-descriptor proof passed and every protected input stayed
exact. The receipt is
`b2638b1afb9d988bd3e3e4e4f8d287482bb61056758328bec7beea22ae142b00`.
Its final observer predicate still refused: all31 PlayAnim,31 motion-event,28
velocity-transfer,2 SetStatus and2 on_action_changed events returned, but one
incorrectly labelled Jab1 callable-entry event remained pending.

Actual instruction8014EA84 is JAL800E6F24, with the1.0 speed delay slot atEA88
and real SetStatus returnEA8C. It is a caller site, not the Jab1 function entry;
its saved r31 still points to the prior item-check returnEA64. V4 therefore
records that site instantaneously and retains the actual SetStatus entry/return
proof. This changes only observer classification and report/schema labels;
native execution, raw input, source, resource and heap behavior remain exact.
The V3 refusal is retained, and no chain/acting acceptance is borrowed from it.

V4 smoke then actually passed in116.98s on the unchanged R2 subject:
`65aebfedc73011ee26a676c41e48298dad65aec7fd4eed2fb3cd3e77470873c4`.
The28 native GC updates complete Wait→Jab1→Wait with a four-update Wait suffix.
All31 PlayAnim,31 motion-event,28 velocity-transfer,2 SetStatus and2 owned
action-hook observations returned. Every comparable recorded pose matches its
packet at the actual DObj clock with localTRS error0. The native heap is17104B;
714 native allocations are recorded. Actual destruction returns each of225
body AObjs once and roundtrips the native FP pool;44 stage AObjs remain, so no
global-zero/whole-scene teardown claim is made. All18 helper/capture/source
readsets remain exact. The four-context two-facing single/chained-jab job is
prepared using this same driver/readiness and the actual smoke; no chained
transition, aesthetic diagnosis, source change or gameplay change is yet earned.

The same-closure four-context job subsequently passed in472.51s:
`2ad2f991d4353381eb292c575a0c7d2ed35b5906556631eea970b99908681f31`.
Both facings complete the single28-update and chained58-update sequences.
Raw A pulses occur at iterations3/12/23 for each chain. All returns, input
protections and225-body-AObj destruction checks pass; no global stage teardown,
GPU or live gameplay is claimed. The actual setter handoffs are JAB1clock10
to JAB2loaded0 (pelvis+91.75 model units) and JAB2clock12 to JAB3loaded0 (+39).
The completed-GC output states are previousclock9→post1 (+79.5 pelvis,
274.51 right-hand origin displacement), and previousclock11→post1 (+48.75
pelvis,112.21 left hand). These are actor-local ideal hierarchy reconstructions
from actual native TRS, not F32 world queries or drawn pixels. Both facings agree.
Actual reports are `native-jab-joins-v1.json` SHA0f2a1cb7 and
`native-jab-post-GC-frame-joins-v1.json` SHA0737831e in the native output folder.

The raw trace's3.140625 local comparison maximum is a separate reference issue:
at finite JAB3 EOF the engine retains the final32 pose but resets anim_frame to0
and marks anim_wait FF7FFFFF. Comparing it to initial0 is inappropriate; the
actual retained pose matches packetfinal32 exactly. The original trace and
observer are unchanged. This does not justify authoring around EOF behavior.

The whole legal-window inspection rejects an unconditional early-carry start.
Native timers are22/24 frames and script-ready flags open at9/11; buffered input
can therefore precede the executed10/12 cases. The predecessor pose envelope
includes JAB1clocks9..21 plus a short native Wait followup, and JAB2clocks11..19.
Exact early carry worsens JAB2's worst origin delta220.16→268.41 and right-hand
delta206.47→260.09. One half-carry counterfactual reduces the worst envelope but
still regresses legitimate late taps. The coordinator rejected that tradeoff.
No new Actions, scenes, packets or source correction were created.
Report `native-start-envelope-v1.json`, SHA0120e511.

The next read-only pass identifies a real native tween primitive:
gcGetDObjTempAnimTimeMax at8000E8A8, with descriptor-only targets supported
without changing the ordinary16-bit fighter packet format. Its ABI and actual
compiled caller/cleanup words are recorded in `native-tween-ABI-v1.json`,
SHA453f54aa. It is not a SetStatus blending flag: it replaces AObjs, clears the
script cursor and has no automatic original-clip resumption. GObj-wideEC64 also
includes gameplay TopN and resets the GObj clock. The existing Boris changed
hook is already after source0 loading, so any supported integration needs an
earlier native capture point and exact native16 resumption at contact4/5.
Simply omitting initial STEP uses previous target/zero, not the current pose.
No tween primitive has executed, and no speculative flag or actor-pose write is
authorized by this static API finding.

The descriptor-only V1 primitive subsequently completed both contexts in174.53s
and correctly refused, receipt
`d55ca1ce0ff20e897a3d1039ccd7025c2c206f935a4476ac197eebcbebeea98a`.
Native execution, ownership, per-update linear formulas, FP/TopN guards and all
readsets passed. Immediate API construction preserved the current transforms.
The first player application nevertheless changed7/8 leg rotation axes away
from the actual post-Map pose (maximum0.067165/0.095399rad). E8A8 samples active
old AObjs before falling back to DObj fields; native contouring has already
modified leg DObjs after those curves were applied. In context1, joint21 Ry's
old curve value already equals the target, so no tween track is created and the
contour-adjusted axis remains0.068690rad from the target. Context2 reaches its
target. These are substantive current-pose differences, not numerical tolerance
failures. The original two-context negative remains unchanged.

V1 returns all225 original body AObjs once and creates37/40 live tween tracks.
Native destruction returns those tracks once, leaving44 stage AObjs and an
exact FP-pool roundtrip. GObj clocks during the two primitives are0/1/2/3/0/0
and0/1/2/3/4/0/0; NULL cursors do not resume the original motion automatically.
No attack timing, source change, floor/support quality or integration acceptance
follows from these API observations.

The prepared V2 uses native gcRemoveAObjFromDObj80008EE4 before E8A8. Primary
objman.c and the exact96B compiled function show that this releases the old
curves and sets the native NULL wait without modifying transforms. V2 observes
every entry/return, original225-object ownership, unchanged post-Map DObj/FP/
TopN/GObj clock and actual NULL state before constructing the same descriptor
tweens. The full removal text SHA is02fd7f9a842acf9069528658590e4a254337a40fdc1bc231842ea6156d39b3aa.
The same F32 guards, fixed lengths4/5 and native player path remain unchanged.
Its host-only readiness check passes, but V2 has not yet executed and native16
reattachment remains a separate unproved integration step.

V2 subsequently passed both actual contexts in175.77s, receipt
`79a2b7d8f235b9c82eda6d1081b9e7d38cacb6ce8e993be90cf9687bd94f55c6`.
Every one of25 native removal calls returns exactly its9 original AObjs;
all225 original lifetimes are accounted for. Visible post-Map TRS, FP, TopN and
the pre-tween GObj clock remain unchanged. The first applied pose differs only
by an angular2pi rounding residual of1.74846e-7rad within the unchanged8ULP
comparison; both contact targets are exact0 residual. The native per-update
linear formula passes. Native destruction returns38/40 new tween AObjs once,
leaves44 stage AObjs, and roundtrips the FP pool. All source/capture/code/primary
protections pass. No source, packet or gameplay change is installed.

Successful current-pose tweening does not preserve an attack clock by itself.
The actual length4 GObj sequence is0,1,2,3,0,0; length5 is0,1,2,3,4,0,0.
The target pose is retained when the NULL animation cursor reaches its native
terminal path, while the global/DObj clock resets. A separately queued native16
continuation primitive uses the real File loader and native attachment frame4/5
arguments. Its FP status, motion and moveset scripts deliberately remain the
old ones: it can prove animation continuation, not attack integration. The
per-DObj attachment entry is8000BD1C;8000BD50 is its return delay-slot boundary,
not a callable entry. No continuation execution is yet claimed here.

That continuation subsequently passed in213.68s, receipt
`86ecffe37dc02141997055aae07d47887348e7df71655ddf96a1bde6c7181633`.
Both contexts release their38/40 tween AObjs exactly once, load the entire
authenticated target packets through native File-force into the actual17104B
figatree allocation, and complete one root attach plus25 genuine BD1C calls and
returns. Native C87F4 explicitly assigns GObj clock0→4 or0→5. The19/30 subsequent
player observations match target packet TRS exactly0 through finite EOF and two
suffix observations. JAB2 reaches EOF at update16 of the continuation and JAB3
at27; terminal clocks are0 and retained poses match the respective20/32 ends.
Every observation owns the exact225 ordinary body AObjs; native destruction
returns them once, leaves44 stage AObjs, and roundtrips the FP pool. All input
protections pass. FP status, motion, hitbox and moveset-script bytes remain the
old ones throughout: this is an explicit animation-API continuation proof, not
native attack timing, integration or live gameplay acceptance.

The same-clock parse-only timing primitive then passed both contexts in210.81s,
receipt `d914df0a9680cf01168209925016be5add82168d244933bd50ea16a1cf5dbcba`.
Fresh tweens stop at3/4. Native attachment stays at the same3/4 clock; all25
native parser calls return with exact SP, prepare225 ordinary body AObjs and
leave every visible body TRS word, TopN, GObj clock and protected FP/script word
unchanged. The next ordinary player applies the exact compiled contact4/5 pose.
All19/30 observations through EOF and two suffix states have TRS error0,
authenticated cursors,225-body ownership and unchanged scripts. Native teardown
returns all225 current AObjs once, leaves44 stage AObjs, and roundtrips the FP
pool; all input protections pass. The old status/motion/moveset boundary remains:
this does not yet prove a real chained attack's capture, restoration or clocks.

The ignored `native-snapshot-lifetime-contract-v1.json` proposal, SHAa24c3ba0,
limits a future snapshot to one synchronous wrapper→SetStatus→late-hook call.
It leaves an unknown nonzero proc_status callback untouched and skips the
extension. Successful consumption scrubs cached pointers/pose before returning;
only native DObj/AObj/cursor state persists. No shared hook or additional process
is proposed. Actual runtime implementation, callback lifetime/interrupt/reuse
controls, all legal handoff clocks and paired motion review remain pending.
Canonical129, all original Actions,82 packets, guns and physics are unchanged.
