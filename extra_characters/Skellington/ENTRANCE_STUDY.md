# Curled-hill entrance study

November 26–27, 2026. **Uninstalled, exploratory staging.** The current character,
scene, profile, mesh, pixels, moves, sounds and runtime are unchanged. Jack uses
the actual saved Kingdom Hearts II body and his current native rig. The new hill
is an original prop interpreting the user's curled-hill idea; it is not a movie
rip or a claim to reproduce a particular film shot.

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
