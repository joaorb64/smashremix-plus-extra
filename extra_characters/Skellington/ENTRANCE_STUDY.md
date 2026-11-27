# Curled-hill entrance study

November 26–27, 2026. **Uninstalled, exploratory staging.** The current character,
scene, profile, mesh, pixels, moves, sounds and runtime are unchanged. Jack uses
the actual saved Kingdom Hearts II body and his current native rig. The new hill
is an original prop interpreting the user's curled-hill idea; it is not a movie
rip or a claim to reproduce a particular film shot.

**Latest direct feedback:** Jack is getting close, but the walk and curl read
backward. The next study must show **forward steps while the hill curls forward
under him, then disappears down and inward**. The step count remains tentative;
v5 uses two reversible forward steps in the existing 60-tick window. The previous
outward-unfurl/flatten direction in v2–v4 is preserved as technical evidence and
is **not the intended final direction**. The fresh ignored `v5-direction` copy
uses `scripts/skellington/forward_entrance.py`. The fuller v7 option now passes
the complete source and packed-geometry reviews below; runtime integration is
being qualified separately.
The working canonical fighter remains unchanged.

The first v5 copy is now authored, SHA-256
`f8eaeef2e253b8b611f555a4779605df7fd834e91dc70317fe39b332c498231b`.
All 65 old Actions and 97 canonical files remain exact. Its 10,304-byte body
probe and 71,512-byte original prop remain separate. The actual packed-foot/hill
audit passes the unchanged −2-native guard (minimum −1.380747); the independent
direction audit measures forward body travel 0.638948 m, right step 0.591493 m,
left step 0.648334 m, clockwise coil curvature, and downward/inward intake to
crest Z=−0.18 m and XY extent zero at tick 54. These are model-space measurements,
not gameplay movement. The complete three-view v5 source motion was reviewed:
the actor's two forward steps and downward/inward withdrawal are readable.
However, that translation/curve-winding check was insufficient to establish the
prop's rolling direction. The stronger actual-material-point audit finds v5's
ten persistent coil rows rotate **clockwise −0.837 to −3.001 rad** while traveling
forward −Y. This is a retained negative counterexample, not an accepted final curl.
The earlier receipt is preserved as `packed-direction-audit-translation-only.json`;
the failed radial receipt/logs remain beside it.

The **prop-only v6** correction uses increasing CCW material phase. Its source is
`v6-forward-roll/skellington-curled-hill-study.blend`, SHA-256
`a307d9a44f1f1525d06eb24ccb73d82fc8c974c0a94560d33c0f4d249c091adb`.
The actor is **byte-for-byte the same 10,304-byte v5 motion**, SHA-256
`71b69f295c5b4d9f8ec852b5757c30ddff72ad71143aed845b0fc9738b9b414a`.
All ten actual quantized radial material tracks now rotate **CCW +2.006 to
+2.357 rad**, with center-fit residual 0.659 native units; the actual boot/hill
minimum remains exactly −1.380747 native. Static spiral winding is deliberately
distinguished from animated material rotation. V6 contacts and full timed source
motion were reviewed; decoded body-plus-prop movie review remains pending. The compact initial
coil is smaller than the earlier iconic spiral. A separate `v7-fuller-option`
preparation explores a larger background coil without changing the accepted
walking shoulder or body. V7 now passes full source and decoded-native movie
review as described below. It is the reversible first integration candidate,
with art/gameplay acceptance still separate. No version is installed.

### Reviewed source checkpoint through v6

All **29 source contacts**, **65 full-motion PNGs** and the actual encoded frames
of all three v6 source GIFs were reviewed. The two forward steps, support,
forward material roll, and downward/inward withdrawal read coherently. The
compact prop still looks like a straight board with a small curl, so its
**iconic hill silhouette is not accepted as final**. The separate fuller option
is the next source visual review; no mound or body redesign is included here.

| Combined v6 source motion | Preview |
| --- | --- |
| Camera-facing reference | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v6-forward-roll/curled-hill-front.gif) |
| Profile reference | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v6-forward-roll/curled-hill-side.gif) |
| Angled reference | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v6-forward-roll/curled-hill-three-quarter.gif) |

These are fixed-camera, full-speed one-second source studies with a 600-ms
terminal hold. They show the actor and prop together, with explicitly labeled
preview guides. The 60-tick/native-entry endpoint remains unchanged. No native
prop draw, camera override, physical platform or gameplay binding is installed.

`v5-prop-only-delta.json` compares v5/v6 actual bytes: the 10,304-byte actor is
exact; all 4,168 initial prop/header/display bytes and all **4,636** cached walking
shoulder/underside coordinate records across 61 poses are exact. Original 65
Action fingerprints, materials/assets and every source boot-support sample are
also exact. Only the tail's animated prop motion changed. The source IK residual
stays **3.201e-7 m**, minimum support clearance **+0.00029986 m** and maximum
bounded body coordination **0.091923 m** (unchanged 0.12-m guard).

V6 direct saved-source/native audit passes all **3,502** actual body triangles
at all **61** integer frames: maximum vertex difference **1.596634 native**,
rigid-skin error **0.000246514**, reconstructed bone error **1.014e-6**, actual
vertex reconstruction error **0.0003996 native**, repeated-order error zero.
The analytic-top packing result is −0.915067 native; the stronger actual packed
boot/actual packed hill result remains **−1.380747**, inside the unchanged −2
guard. The saved source and packed prop readback are matched. **Full decoded
body-plus-prop movie rendering remains pending** and can focus on the visually
selected larger option. V6 GIFs above are source views, not a claimed native
draw result. `source-native-audit.json`, `packed-boot-hill-audit.json`,
`packed-direction-audit.json` and `v5-actor-exact.json` retain the hashes and data.

The complete light source discovery ran **97 tests: 56 passed, 41 captured-ROM
tests skipped** without a fresh Skellington ROM; logs are `source-units.*.log`.
This includes five hill/resource/step-direction contracts. A separate light
check executes the exact already assembled prototype over **257 action values**,
including actual `Entry=5`, `Revive1=7`, `Revive2=8`, `ReviveWait=9`: only E0/E1
draw, and outside states hide before reading the prop resource. Its receipt is
under preserved `v4-diagonal/prop-visibility/visibility.json`.

The [common-entry facing probe](../../artifacts/skellington/curled-hill-study-20261126/research/actual-common-entry-facing.json)
also executes the actual native fragment and Remix Sonic-facing hook from an
immutable existing ROM: both initial facings are retained at B1C while live 44
becomes zero and B20 saves the floor. It is explicitly a common-ABI reference
with fixture kind 0x4D, **not a new Skellington build or fighter-ID discovery**.
The `entry_script` value `0x8013DD68` is an inner native continuation; any future
entry-reset hook must preserve that initializer's stack/register context rather
than call the continuation as an independent function. Actual resource loading,
TopN/GPU placement and render-state/graphics-task lifetime still require a
selected implementation and separate captured checks.

The fuller option's first light direction check incorrectly included walking
crest row 6 in the spiral-curvature test. Its new connector legitimately turns
the other way (**+0.00723334**), while all actual radial-coil triples, rows 7–16,
retain clockwise static winding (**maximum −0.00201044**). The corrected check
reports the connector separately and keeps the same zero-sign bound on the
radial coil, all ten positive material-phase tracks, fit/foot/travel/down/intake
guards. It changes **no shape, body, runtime or numeric threshold**. The failed
checker is retained in `v7-fuller-option/direction-audit-first-fixture.py`, SHA-256
`e9dd5422e234e54f83720c730a6c0c69a6b8712c43d3e40ffd66e4b9713e5cb0`,
with original logs and `direction-audit-static-cross-diagnostic.json`.
The corrected audit's helper SHA is
`c7e83667aec78f76988fef9209b47dd003545191cb9ac4ba74b7028e9f6d7814`.

### Fuller v7 source and native contacts

The larger original spiral is retained as a **tentative art option**, without
adding a mound or changing the walking shoulder/body. Its editable copy is
`v7-fuller-option/skellington-curled-hill-study.blend`, SHA-256
`b57a962d721739022ca94a2e3b924a94159597458b1fbb6285a003be5cf89260`.
All 29 source contacts, 65 complete source-movie frames and actual encoded frames
of all three source GIFs were reviewed. The larger loop reads more clearly in
the camera-facing and angled views; the two forward steps and downward/inward
withdrawal remain matched. The actor stays exactly **10,304 bytes / 71b69f29…**,
with all 65 old Actions and 97 protected canonical files unchanged.

| Fuller source motion | Preview |
| --- | --- |
| Camera-facing reference | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-front.gif) |
| Profile reference | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-side.gif) |
| Angled reference | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-three-quarter.gif) |

All ten actual packed material rows rotate CCW **+1.9936 to +2.3588 rad**;
template-fit error is **0.683621 native**, and the real packed boot/hill guard
still passes at **−1.380747** with no unsupported vertices. Forward body travel
and both forward steps remain the v5 values above. The source-backed standalone
prop remains **68 vertices / 132 triangles / 71,512 bytes**, with the same
4,104-byte Vtx/display payload. Its SHA-256 is
`61438abe298ed2ea9e8a3d2a9eb0e832b4704ed7de6795af153f97e9dff9efe0`.

V7 direct native/source audit passes all 3,502 body triangles/all 61 integer
frames and saved-prop coordinate readback, with the same body errors as v6.
All **27 decoded-native contact PNGs** were also reviewed: the actual native
body and **132 real native prop triangles** drive the preview; source shape keys
are removed in preview memory. Body matrix error is **1.014e-6**, actual body
vertex error **0.0003996 native**, actual prop vertex error **0.00005286 native**,
and repeated-order error is zero. This establishes matched native geometry
contacts, not GPU/gameplay rendering. All **63 complete decoded-native PNGs**
and the actual encoded frames of all three native GIFs have now been reviewed;
the combined forward steps, forward curl, downward/inward withdrawal and endpoint
are clean. The contact manifest is preserved separately in `packed-contacts`;
the complete movies use only `packed-review/preview.json` and its image hashes.

| Actual packed body + prop study | Preview |
| --- | --- |
| Camera-facing reference | [Native GIF](../../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-front-native.gif) |
| Profile reference | [Native GIF](../../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-side-native.gif) |
| Angled reference | [Native GIF](../../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-three-quarter-native.gif) |

An independent package-owned runtime/resource implementation is being prepared
using this qualified source option. It must keep the prop in its own explicitly
loaded resource, preserve the existing body resource/profile/old animation and
menu bindings, and use actual native transforms and cleanup. Nothing has been
installed; user camera/gameplay acceptance is separate from this offline work.

### Incremental native pointer and graphics-heap proof

The first integration preparation retains every actual v7 prop position, UV,
color and source triangle in an immutable per-pose resource. This trades the
older 71,512-byte coordinate resource plus mutable Vtx storage for **251,216
resident bytes** and **64 graphics-arena bytes per visible draw**. It stays
10,924 bytes below the strict `0x3FFFC` resource limit. The original 247,808-byte
fighter resource is unchanged. This larger separate resource has **not** yet
passed production File6 loading or real fighter-heap capacity checks.

`entry_resource.py` verifies all **11,224** cached positions and exact UV/RGBA
against the qualified source-backed export. The HIL2 resource SHA-256 is
`93916903e5d97b2402e1a866d6118d55482a253fd1f5120e41b74626ae0f2698`.
It contains 61 immutable vertex/display snapshots and an inverse matrix for
the actual packed ROOT4 translation **Y=444.75**, rather than the unquantized
descriptor's 444.7287. No new fighter joint or root/profile edit is needed.

Fractional-clock policy measurements decode the **actual interpolated actor**
without snapping it. Across **864 clocks**, including 1/16-tick subdivisions
and ±0.0001 neighborhoods of every half-tick switch, nearest-pose prop selection
has minimum clearance **−1.790010 native** at 28.4999 and maximum planted-sole
gap **+1.383717 native**. Both remain within the unchanged two-native-unit
model-space guard. Flooring the clock fails at **−2.968047** and is retained as
a negative control. Both saved facings and Size 0.5, actual default
**1.0499999523**, and Size 2 are measured with a common TopN prefix; world-space
packing error scales with the actual actor Size. These are contact-policy
measurements, not execution of a native draw callback.

The BASS-assembled draft `entry_display_study.asm` passes the incremental
`probe_entry_display.py` check. Its **1,092-byte** payload SHA-256 is
`b1db25800dda770f01cc560582a873f6c5d57be278aea191d0129acf7b1d48b8`.
It executes 48 active clock/facing/E0–E1 cases against the actual relocated
resource and packed ROOT4 fields, temporarily sets ROOT4's display pointer,
allocates from the native graphics-arena layout at **0x800465D8**, then restores
the owned pointer synchronously. Initial zero, terminal zero after a positive
frame, hide54, invalid clocks, foreign/replaced actors, interrupted own draws,
recursive busy draws, later pointer takeover, resource/root/heap failures,
distinct port caches and a new graphics task's arena all pass. The actor's FP
data and clock remain exact; callee-saved GPR/FPU state is checked.

Evidence lives in ignored `native-entry-v1/fractional-dense-boundaries.json`
and `native-entry-v1/root-pointer-probe-v1/probe.json`, with assembly and durable
exception logs retained. This small probe **does not** execute native matrix
preparation, full renderer/delegation, GPU submission or production residency.
Its balanced matrix push/pop and geometry-restore request are decoded, but
actual inherited render-state parity is still a separate gate. Full display
caller-state preservation, delegation through existing head/hand substitutions,
entry-begin cache reset, production resource binding and allocation capacity
remain pending. No canonical source/runtime is installed by these helpers.

### Derived cull-preserving resource and native render-context check

The next reversible resource retains **132 unique source faces** and submits
**264 oriented triangles**: every actual forward face is paired with its exact
reverse in one F3DEX2 TRI2 command. All **8,052** forward/reverse pairs across
61 poses are verified. Positions, UV, colors, relocation layout and the
**251,216-byte** size remain exact. The original 93916903 resource above is
preserved. The derived SHA-256 is
`64d5054ee973afbadbac0c9362f96a12534af81cc6de127361b4049e4c2a4398`.
This display **preserves both native cull bits** instead of clearing them. It
clears only Lighting and restores the Lighting bit actually established by the
captured native Master setup. No body, terrain shape or acting changes result.

The updated pointer kernel also rechecks reciprocal **FP+4 → GObj** ownership
before restoring a temporary root field. Its new negative control passes,
along with the previous pointer/arena cases. The 1,104-byte assembled payload
SHA-256 is
`e2914f5f74d336734489c0afdc7cf9f2fbf81e7dc8cd1620c05bcd06a1a8b222`.
Both older probe/kernel receipts remain intact.

`probe_entry_render_context.py` executes the actual native Master setup
fragment **0x800F2CB8..0x800F2D20**, the unchanged current
`SkellingtonVisuals.asm`, native recursive DObj traversal, cached matrix
submission, and native no-MObj/fog paths from the immutable ABI-reference ROM.
Its emitted Master geometry word is **D9FFFFFF / 00220405**, establishing
Lighting **0x00020000**. Across the complete **3,502-triangle** body draw,
every triangle's material/geometry context is exactly equal with and without
the hill, as is the final state inherited by the next actor. The combined draw
submits 3,766 triangles, retains balanced matrix depth zero, consumes exactly
64 additional graphics-arena bytes, and restores head/hand/root pointers.

The first fixture incorrectly converted genuine unlinked NULL descriptor
fields into resource-byte-zero pointers. Its failure and original helper are
retained under `native-entry-v2/render-context-probe-v1`; the correction
relocates **only actual linked fields**, with an explicit NULL assertion.
No display parser or equality check was weakened. The passing receipt is
`native-entry-v2/render-context-probe-v2/render-context.json`; helper SHA-256
`b050d301e9a3e48ed2100f7a59b891d200963543b6460d4ccff6a4b54f45734c`.

This remains an **uninstalled CPU/state probe**, not a GPU result. Native
top-level camera/visibility is an explicit service boundary; the supplied
cached matrices do not establish uncached native matrix construction or full
TopN/Size placement. Those checks, production File6 residency/capacity, an
entry-begin reset and a complete caller-preserving wrapper remain the next
integration gates. The 97-file working fighter snapshot remains unchanged.

### Uncached matrix and complete-wrapper preparation

The next native placement probe executes **gcPrepDObjMatrix 0x80010D70** and
its resident math calls with uncached translation-kind18 and TRS-kind28
fixtures, without native service traps. Actual native ROOT4 and inverse matrix
bytes match the resource exactly, and their shared-prefix cancellation error
is **zero**. Across both facings, Size 0.5/default/2 and **67,344 transformed
prop-vertex samples**, the native-Q8 reference difference is at most
**5.685e-14 native**. Positive vertical scaling and the shared planar affine
map preserve the previously measured signed body/hill support distances;
the two-model-native-unit guard is unchanged.

Two failed ideal-float fixtures are preserved. The primary native
`syMatrixTraRotRpyRSca` quantizes scale as `s32(scale * 256)`: requested
1.0499999523 becomes **1.046875** on that specific native kind28 path. This
explains the **1.581226-native** ideal-float diagnostic, rather than a prop/body
placement mismatch. Independent native bucket controls 1.05, 1.0501,
1.05078125 and 1.0546875 yield Q8 integers **268, 268, 269, 270**. The original
0.1 reference-error and 1e-9 shared-prefix guards remain intact. This fixture
does **not** claim the live actor's loaded hidden-prefix kinds are established;
those constructor/binding checks belong to the fresh captured candidate.
Evidence: `native-entry-v2/uncached-placement-probe-v3/placement.json`.

The generated full wrapper remains separate under ignored
`native-entry-v3/runtime-v2/SkellingtonEntry.asm`, SHA-256
`db8075ef7650ae26e37657dc4de6065142ab87f14fd8a8215f336d03c8b15aad`.
Its **3,020-byte** combined assembly with the unchanged owned display and
initial-script fragment passes the wrapper/begin probe, assembled SHA-256
`0498adefce95be3f42526974ef1c40aa4c67f7a20c652941556380e7cb9d63eb`.
Ten entry/head-toss/scare/taunt/menu cases retain exact caller GPR, all 32 FPU
registers, HI/LO and FCSR before native delegation and after cleanup, compared
with the original display callback. The only incoming stack difference is the
declared private 0x130-byte wrapper frame. Recursive drawing, absent resource,
busy root, exhausted scratch heap and foreign ownership pass. Four-port entry
begin resets private clock state while preserving the native inner initializer
context; initial installation preserves foreign callbacks and the original
head reset. Native display and inner continuations are explicit service/stop
boundaries in this wrapper fixture, qualified independently where described
above. The first missing-`ACTIVE_HEAD` fixture declaration failure is retained.

The separate editable `entry_hill.blend` passed saved-source readback: all 65
original Actions/assets/materials are exact, all **4,148 actual
saved prop vertex poses** (68 vertices × 61 frames) are read from evaluated
shape keys, and the actual saved face/material palette is exported. The resulting
body was computed as 71b69f29 and immutable prop as 64d5054e. The coordinator
caught a **Windows filename collision** in the first output: actor `ENTRY_HILL.bin`
and prop `entry_hill.bin` shared a case-insensitive path. The prop overwrote the
actor after its first check, invalidating that export's claimed complete output.
The failed folder/first exporter remain intact. The correction uses
`animations/ENTRY_HILL.bin` for the actor, retains root `entry_hill.bin` for the
prop, and checks both final byte counts/hashes after all writes. The fresh
`saved-source-export-v2` passes: the actual distinct actor file is **10,304
bytes / 71b69f29**, the root prop file is **251,216 bytes / 64d5054e**, and the
typed receipt records both paths, sizes, hashes and final separate verification.
No curve, pose or terrain recipe is used by this exporter. The original
`skellington.blend` and menu ENTRY remain intact. Production File6 loading/capacity,
the fresh complete native initializer, matched installation/build and manual
GPU/camera review remain pending. No candidate has been installed yet.

## Refined v3 technical study

The fresh editable copy is
`artifacts/skellington/curled-hill-study-20261126/v3/skellington-curled-hill-study.blend`,
SHA-256 `e94c193cfece083419733d2b7bef2ce86f225ba350fa1f701e1b39900f0073ff`.
It preserves the **97-file canonical snapshot**, the original source
`9da84acff6294be68c82cd4309fc992a25a5d9002d6c19b397c1dc682822c659`,
all **65 original Actions**, geometry, packed pixels, materials, rig/profile,
native moves and audio. This revision is a reviewed technical study, **not an
installed entrance or a selected final staging**. The historical v2 below and
its evidence remain intact.

Jack starts on the wider shoulder before the near-vertical crest. The same
original hill gains a deeper tapered underside instead of a wafer-like section;
it remains a compact stylized prop. Fixed-length IK now uses the true leg
lengths, and every actual boot vertex is supported against the real piecewise
top faces rather than one tangent plane. The shared pelvis reach correction is
bounded to 12 cm but is **zero in every v3 frame**. There is no bone stretching,
body replacement, TopN/TransN travel, stage collision or physics change.

Across the 96 guarded source boot samples (ticks 0–47, two feet), maximum
ankle-target residual is **0.000000262 m**, compared with v2's **0.08435 m**;
minimum actual top-face clearance is **+0.00029987 m**. Ticks 48–60 retain the
original-entry join/retraction, including its small existing sole offset
(at most 1.36 mm). Timing stays **60 ticks**, spawn arrival 46, cleanup 54, and
the exact saved ENTRY final source pose. The 26-track body probe is **10,332
bytes**, SHA-256 `1ee5240a01fe192d2d83ccf1ca961a9e6e09c0ef037e88392655e56bdfff4a11`.

| Refined evidence | Preview |
| --- | --- |
| Full profile | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v3/curled-hill-side.gif) / [sheet](../../artifacts/skellington/curled-hill-study-20261126/v3/curled-hill-side.sheet.png) |
| Full angled view | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v3/curled-hill-three-quarter.gif) / [sheet](../../artifacts/skellington/curled-hill-study-20261126/v3/curled-hill-three-quarter.sheet.png) |
| Source baseline and eight phase contacts | [manifest](../../artifacts/skellington/curled-hill-study-20261126/v3/source-contacts/preview.json) |
| Direct saved-source/native body proof | [audit](../../artifacts/skellington/curled-hill-study-20261126/v3/source-native-audit.json) |
| Actual packed boots against actual packed hill triangles | [audit](../../artifacts/skellington/curled-hill-study-20261126/v3/packed-boot-hill-audit.json) |
| Assembled buffer/lifecycle prototype | [receipt](../../artifacts/skellington/curled-hill-study-20261126/v3/prop-prototype-v1/prototype.json) |

All **52** full-study PNGs, eight phase contacts in all three views, original
front/side, both timed GIFs and encoded GIF frame boards were reviewed. These are
fixed-camera source-palette previews with temporary floor/spawn guides, not game
or film footage. The direct audit independently evaluates all **3,502 canonical
body triangles** at all **61 integer frames**: maximum saved-source/native vertex
error **1.596634 native units**, within accumulated unchanged codec bounds;
rigid-skin error **0.00019437**. The deterministic packed reconstruction has bone
matrix error **8.35e-7**, vertex error **0.0003337 native**, and zero repeated-frame
order error. It does not repair or change the binary to match the preview.

The separate light contact audit reads the actual 45 unique packed vertices of
each boot and the actual quantized hill's 12 walking-top triangles. Minimum
boot/top clearance is **−0.858218 native units**, within the unchanged **−2**
packing guard; no unsupported boot vertices remain. The source-resolved
FTAttributes size is **1.04999995** (FTData+0x60 points to attributes; size is
attributes+0), giving **−0.901129** after the same proposed body/prop TopN scale.
An initial report that mistakenly read attributes+0x60 is retained as
`packed-boot-hill-audit-wrong-attribute-offset.json`; it is superseded and is not
the scale evidence. The actual coordinate comparison itself did not change.

The source-backed prop stays **71,512 bytes / 132 triangles**, with 184 cache
vertices and **4,104 bytes** of mutable Vtx/display payload. Maximum saved/packed
component error is **0.499413 native units**. Its display now explicitly clears
lighting and **both** F3DEX2 cull modes; the original body display is unchanged.
The uninstalled, separately assembled **620-byte** prototype checks both E0/E1,
both saved facings with live facing zero, all 54 visible poses (**39,744** cache
coordinate samples), terminal zero after a positive frame, repeated-entry reset,
KO/respawn/interruption/foreign-owner/resource guards and two independent actors.
It copies the actual source-backed Vtx/DL, rewrites each private Vtx pointer,
updates actual packed positions, preserves UV/RGBA and callee-saved GPR/FPU state,
and never writes fighter fields or body pointers. Its private actor storage is
**4,136 bytes**, including 32 bytes of metadata (16,544 bytes for four actors,
before allocator bookkeeping). It has no installed hook or GPU submission.

**Remaining native/staging work is explicit.** The normal entry camera tracks
saved `entry_pos`, not the scenic pelvis, and uses saved entry facing `+0xB1C`
while live `+0x44` is zero. The front contact shows the original depth-oriented
curl foreshortened into a slab. A separate reversible diagonal option is being
studied by rotating **both** scenic body pose/carry and prop, returning to the
old ENTRY join; v3 is preserved and this is not a final staging selection.
The pinned [entry source](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/ft/ftcommon/ftcommonentry.c)
and [camera source](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/gm/gmcamera.c)
are retained with hashes under ignored `research/`; local `src/Camera.asm` also
supports alternate camera modes, so these preview angles do not establish live
visibility for all stages/settings.

The prototype deliberately takes a verified resident resource base/size and
private actor buffer as **boundaries**. It does not prove allocation, File-slot
loading, actual TopN matrix submission, GPU state restoration or live rendering.
A selected integration can use an explicitly registered separate resource through
the existing custom-file/preload mechanism; config's currently zero file 6 is
only a potential route, not proof of spare residency. Preserve native effect
slots 7/8 and existing Tag Team preloads, and verify the compiled file tables,
load/unload/heap sizes and swaps. Reset the private entry generation on **every**
native entry initialization, including when no outside-state draw occurs;
otherwise terminal frame zero must remain hidden. Ordinary stock respawn must
never draw a hill. The current prototype tests the existing full-speed integer
entry clock; fractional-speed coordinate interpolation is not implemented.

No ROM was rebuilt or canonical binding installed for this study. A selected
production display wrapper still needs caller-saved register/FPU/display-state
restoration, matching actual body/prop constructor transforms (without applying
the actor descriptor root twice), cleanup, menu isolation, shadow/smoke timing,
native camera and user-run gameplay review. These limits do not negate the
completed source foot-contact and bounded buffer feasibility work.

Reproduce v3 with `scripts/skellington/refine_entrance.py`; `prepare` is light,
`author`, `audit` and `render`/`render-packed` use locked Blender through the shared
lease, and `assemble` is light. `audit_entry_contacts.py` is a light independent
packed geometry check. `probe_entrance_prop.py` uses the shared lease for its
bounded BASS/MIPS prototype. All outputs must use fresh ignored study folders.

## Preserved v2 study

The earlier ignored editable copy is
`artifacts/skellington/curled-hill-study-20261126/v2/skellington-curled-hill-study.blend`.
Its candidate SHA-256 is
`572bc96e495342da13224516ac83890eb37861a886c07b3009ceb125b85a3072`;
the unchanged canonical scene is
`9da84acff6294be68c82cd4309fc992a25a5d9002d6c19b397c1dc682822c659`.
The author preserves all **65 original Actions**, the 26-joint profile/hierarchy/
rest transforms, old mesh/weights/UVs, packed images, materials and collections.
It adds separate body/prop study Actions, without installing any native binding.

## Compact staging

The primary study keeps the current **60-tick / one-second** entrance window:

| Tick | Study beat |
| --- | --- |
| 0 | Jack stands on the curved rise; the spiral is visible behind him. |
| 0–30 | The original ribbon-like hill unfurls while Jack uses the existing strut, adapted to the path with source-boot support and fixed-length legs. |
| 46 | Scenic body travel reaches the exact native saved-spawn anchor. |
| 48–54 | The now-flat prop retracts into the anchor and stops drawing. |
| 60 | Jack joins the current ENTRY final pose; native completion remains responsible for entering Wait. |

Only the allowed pelvis translation carries scenic movement. Gameplay TopN,
TransN, stage collision, floor ID and ECB are not moved. The hill is visual, not
a walkable engine platform. The source-derived support measurements expose a
steep-crest limitation: the first left-foot pose reaches an 8.43-cm IK target
residual and a 1.63-cm tangent-plane penetration. These are recorded measurements,
not a claim of perfect terrain contact. Whole front/side/angled contacts were
reviewed as a finite feasibility study. Timed studies and matching phase sheets
are linked below. The thin ribbon is a compact prop sketch, not final landscape
terrain.

| Evidence | Preview |
| --- | --- |
| Timed profile study | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v2/curled-hill-side.gif) / [phase sheet](../../artifacts/skellington/curled-hill-study-20261126/v2/curled-hill-side.sheet.png) |
| Timed angled study | [GIF](../../artifacts/skellington/curled-hill-study-20261126/v2/curled-hill-three-quarter.gif) / [phase sheet](../../artifacts/skellington/curled-hill-study-20261126/v2/curled-hill-three-quarter.sheet.png) |
| Exact original body, no hill | [Front](../../artifacts/skellington/curled-hill-study-20261126/v2/review/source-front-000.png) / [side](../../artifacts/skellington/curled-hill-study-20261126/v2/review/source-side-000.png) |

The full render contains 47 PNGs. Each GIF uses 21 source frames sampled every
three native ticks: one second of motion followed by a 600-ms rest pause.
`final-offline-audit.json` verifies both GIF hashes, all timed source-image
hashes/durations, the source candidate, both native probes and the exact 97-file
canonical snapshot. The floor and gold spawn cross are temporary preview guides;
the captions explicitly distinguish the study from game footage.

The compact window favors a quick unfurl and short descent over a long film-like
walk. A slower 90–96-tick alternative could allow a clearer crest pause and more
walking beats, but would change entrance pacing and needs native camera/start
timing review. Choosing a fuller landscape mound instead of the compact ribbon,
the timing, travel extent and disappearance treatment remains open.

## Native route and measured cost

The current package already uses generic appear actions **E0/E1**, with owned
`entry_main_`/`entry_physics_`, not Falcon's car. Physics copies the saved spawn
at player `+0x854..0x85C` onto TopN. Main emits one common-bank smoke puff using
motion flag 0, then calls native `0x8013DA94`, which finishes the animation and
restores saved facing/floor before Wait. Existing compiled entry tests cover
both facings, the spawn/floor restoration and one-puff behavior. This study does
not replace those callbacks. The corresponding [native entry implementation](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/ft/ftcommon/ftcommonentry.c)
also saves facing and temporarily sets live fighter facing to zero.

Consequently a selected implementation must use saved entry facing (`+0xB1C`),
not live facing at `+0x44`, for mirrored staging. The study travels along source
Y / native Z. A neutral native entry camera can foreshorten that direction;
these profile/angled renders do not prove native camera visibility. A chosen
horizontal/diagonal staging would rotate the new pelvis path/pose and prop as
a matched presentation, without moving the gameplay spawn or changing the rig.

The character-specific `skellington_humanoid.export_animation` exports the new
body Action as a valid **10,292-byte / 26-track / 60-tick** FigaTree. Local errors
remain within its unchanged packing contract: 0.001692 rad and 0.125 native
translation units. Its size is below the current largest 20,060-byte motion;
the current ENTRY is 8,976 bytes. The original body BIN stays unchanged.

The standalone prop probe contains a real F3DEX2 display and quantized per-tick
coordinate table, without any fighter/resource binding:

| Item | Measured cost |
| --- | --- |
| Original editable hill | 68 vertices, 132 triangles |
| Native cache vertices | 184, including material/cache duplicates |
| Standalone resource | 71,512 bytes; valid internal relocation chain, no external references |
| Coordinate table | 67,344 bytes / 61 poses; maximum component rounding 0.5 native units |
| Private Vtx + display storage | 4,104 bytes per actor, before allocator bookkeeping |
| Per visible pose update | 552 position halfword writes; timing has not been benchmarked |

The current character resource is **247,808 bytes**, leaving only 14,332 below
`0x3FFFC`. Appending the prop would exceed that strict limit. A separate owned
resource with verified residency is required; the limit must not be relaxed.
No file slot is assumed free merely because the config contains zero entries.

A concrete implementation would extend the existing owned display wrapper to
draw the hill only for this character in E0/E1 and before tick 54. It would
clone a bounded Vtx/display buffer per actor, read immutable prop coordinates,
and draw relative to the saved spawn/facing using the actual loaded TopN model
transform, including constructor scale. Prop coordinates already use the
profile's authoring-to-native conversion. They must not also inherit descriptor
root 4's 444.729-unit Y translation: that bind offset is already accounted for
in the actor's skin coordinates, while the prop's floor is zero. Captured native
matrix/vertex checks are required before claiming synchronized placement.
Drawing it before the native body
allows the body to retain its current material setup. All native display state,
registers and any patched pointers must be restored; actor uniforms/head
substitution must remain independent. No new fighter joints are needed.

The action/time predicate must be checked on every draw. Interruptions, death,
stock respawn, character changes and repeated entry must hide/reset the prop;
one actor's mutable buffer must never be shared with another. Ordinary respawn
states must not gain a hill. Native entry ghost/camera behavior stays intact.
The [native Figatree parser](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/ft/ftanim.c)
advances the GObj frame while active, then replaces it with the end/wait value
at End. A draw helper must also test active animation/end state, so a zero end
frame cannot accidentally redraw the first hill pose before status cleanup.
Current shadow flag 2 and smoke are anchored at spawn, so a selected installation
would need to review shadow reveal timing and the visual cleanup puff.

Menu index `0xA` currently also uses ENTRY. A new dedicated battle-entry resource
should leave that original menu binding intact; otherwise menus would show the
scenic body walk without an entry prop. Installation also requires a scoped
resource/heap/residency audit, exact assembled callback tests, both facings,
two actors, interruption/cleanup and a user-run camera/game-start review.
None of those runtime changes or live checks is claimed by this source study.

`scripts/skellington/entrance_study.py` reproduces fresh ignored preparations,
source-copy authoring, source/native parity checks and previews. Author/render
use the existing heavy lease and locked Blender with two threads. The ordinary
body exporter intentionally cannot accept the extra animated hill as fighter
geometry: a future selected implementation needs its separate prop path.

`saved-source-audit.json` independently reopens the candidate: all 65 original
Actions/assets/materials remain exact, re-exporting the saved new body Action
reproduces its BIN byte-for-byte, and all **11,224** packed prop-vertex samples
match evaluated saved shape keys within **0.500002 native units**. The 97-file
canonical package snapshot also remains exact. Failed pre-save v1 logs and all
11 accepted initial contact images are preserved locally; corrected source and
timed render evidence live beside them under `v2/review`. No new ROM was built
for this uninstalled study, and no live gameplay result is claimed.
