# Bomberman Hero motion reference

Research date: December 6, 2026. Target is **Bomberman Hero, Nintendo 64**.
Use the user-supplied Hero mesh and original expression textures. This is an
animator reference with read-only original-ROM research described below. The
current fighter motions are authored; decoded original curves have not been
adopted. No live Smash acceptance is implied. No game ROM or video stream was
downloaded for this research.

## Verified source identity and controls

The original [instruction booklet](https://impzone.club/pdf/bombermanhero.pdf#page=5)
(printed pages 6-7) confirms separate throw, place, and kick actions: B throws;
R/C-down places a bomb and a second press kicks it along the walking direction.
Held B keeps the bomb while moving or jumping; a longer hold starts an arm swing
for a multi-bomb throw. These support the requested input split directly.

Nintendo's [official Hero controls guide](https://www.guiasnintendo.com/4_Nintendo_64/bhero64/bhero64_sp/controles.html)
independently identifies ground placement, repeat-button kicking, jump throws,
and **two rockets attached to Bomberman's back** for Bomber Jet. Jet accelerates
and brakes while advancing; Copter is the separate head-mounted propeller.
For Up B, twin back pods and a finite rising burn are a recognizable adaptation;
Smash recovery timing, steering and helplessness are authored gameplay choices.

The booklet's [Power Gear spread](https://impzone.club/pdf/bombermanhero.pdf#page=6)
(printed page 8) visually shows two green-topped pods with downward orange
exhaust, upright body, arms spread slightly and hanging pink boots. Favor that
silhouette for the recovery rather than borrowing the Copter attachment.

## Footage and observed poses

| Reference | Useful interval | Observed evidence / limit |
| --- | --- | --- |
| [Battle Room walkthrough, Part 1](https://www.youtube.com/watch?v=jnFeDauarlY&t=0s) | 0:00-0:34 | Front-facing still pose at the opening; short grounded steps and opposing arm/leg poses; multiple jump and ledge poses. Large helmet stays readable. Reviewed public preview frames every 2 seconds, so exact cadence, takeoff and contact timing are **not measured**. |
| [Big Cannon walkthrough, Part 9](https://www.youtube.com/watch?v=l1UF4x0JjIs&t=6s) | 0:06-0:16 | Rear gameplay view of the Jet: back-mounted pods flank the body; arms remain out and low, boots below the torso. Useful equipment/flight silhouette, not a vertical recovery timing reference. Preview sampling is every 2 seconds. |
| [Longplay of Bomberman Hero HD](https://www.youtube.com/watch?v=_KPysCGvooQ&t=161s) | Tutorial at 2:41; Battle Room at 3:30 | Chapter times verified. Retained 10-second previews provide scene locations and broad poses only; inspect the actual video before claiming measured run-cycle or throw-release timing. |
| [Game Over: Bomberman Hero](https://www.youtube.com/watch?v=4FQ20f5hGdc&t=0s) | 0:00-0:08; 0:09-0:19 | First interval shows hit/death tumble; the second shows the seated, dazed spotlight presentation with orbiting stars. Preview sampling is every second. Face is too small to establish spiral order or distress timing from this footage. |

The [death/game-over compilation](https://www.youtube.com/watch?v=y_pGJOMW2IA&t=573s)
lists Hero at 9:33. Its sampled 9:40 Hero frame corroborates the dazed spotlight
scene; the later Party Edition scene must not be misattributed to Hero.

## Expressions are present in the supplied asset

The coordinator's archive inventory and the reviewed local contact sheet
`artifacts/bomberman/source-faces.png` establish these original face assets:

- `Face.png`: normal vertical eye.
- `Faces/Scared.png`: raised arch/brow and small lowered pupil, suited to the
  user's distress request.
- `Faces/knocked1.png`, `Knocked2.png`, `Knocked3.png`, `Knocked4.png`: four
  visibly distinct spiral/dizzy phases. Preserve exact case-sensitive names.
- `Faces/Death.png`: X eye. This is distinct from the spiral sequence.
- Closed, damaged, happy, serious, upset and pain variants are also supplied.

The original images are 16x32 half-face textures mirrored by the model. Preserve
their pixels and UV contract; do not stretch a whole-face drawing into this slot.
Presence and visual meaning are verified. The footage alone did not establish
phase order or playback rate; the later original-ROM section now establishes
the exact source spiral program and the engine's default update cadence.
The fighter resets to neutral on exit, with its event timing recorded as an
authored Smash adaptation.

## Minimalist authoring direction

Keep idle nearly still, with a settled pelvis and helmet and small arm motion.
Build locomotion around readable boot placement and restrained opposing arm
swings; avoid adding constant torso twisting. Give jump, fall and landing a few
clear silhouettes. A attacks should be compact punches and kicks with an
intentional anticipation, contact and return. Throw needs one clear hand release;
drop needs a low placement; kick needs one leg contact and balanced recovery.
These are implementation recommendations under the user's direction, not
frame-exact reproductions of the source game.

Base pass: model/face contract and locomotion. Specials pass: throw, timed drop,
ground slide after kick, twin-pod recovery. Polish pass: restrained transitions,
distress/dizzy expression switches and reset/interrupt handling. Do not add
charged multi-bomb behavior solely because Hero has it; the user asked for a
minimalist bomb throw.

## Local evidence and extraction lead

Ignored evidence is retained under `artifacts/bomberman/research`: original
manual, rendered relevant spreads, Nintendo equipment images, YouTube player
metadata and public storyboard sheets. Manual SHA-256:
`7874c592b2b06cb1f1aad554957c53ead2429c31f593b6a0c01374900a61df3e`.
Preview frames establish poses at coarse sample times, never continuous motion.

For source-ROM research, [Bomberhackers/bmhero](https://github.com/Bomberhackers/bmhero)
is the public US decompilation. It explicitly requires an existing game ROM;
US MD5 is `ef2453bff7ad0c4bfa9ab0bd6324ebf3`.
[BMHeroRecomp](https://github.com/RevoSucks/BMHeroRecomp) also requires original
game data and does not distribute game assets. Neither project was installed
or built. The later read-only extraction uses selected primary decompilation
source files and the user's existing local Hero ROM.

## Source-material and billboard inspection

The original T-pose and posed MTLs both bind the Shoes material to
`Shocked/Shoes.png`. Actual pixel inspection finds this variant blue, while the
root `Shoes.png` is pink and agrees with the original manual and gameplay.
Use root `Shoes.png` in the fitted normal material, retaining the source MTLs
unchanged. Other normal materials already select root Balls, Buckle and Face.
The reviewed original front/side/three-quarter renders under
`artifacts/bomberman/source-review` visibly demonstrate the blue shoes.

Only three T-pose objects are planes: `Shape_IndexedFaceSet.006` (negative-X
hand), `.009` (positive-X hand), `.016` (helmet ball). Each has two triangles,
six split vertex records and four unique positions. They use `Balls.png`, a
34x34 original image with344 fully transparent and812 opaque pixels. Source
front/three-quarter renders show black square corners because the preview's
texture alpha is not connected; its side render loses the fixed planes edge-on.
These are import/render contract issues, not evidence to replace the body.

The camera-facing native draft in `scripts/bomberman/sprites` preserves all six
source triangles and UVs, recenters each plane and attaches it separately to the
native hand/head transforms. Its9-field relocated resource decodes all1156
original source texels at native5-bit color precision with exact alpha. The
three focused tests in `tests/test_bomberman_sprites.py` pass: actual packed
pixels/coverage, original triangle/UV/attachment-transform reproduction, and
malformed relocation rejection. No ROM/native callback execution follows from
these resource tests. Runtime adoption/compiled controls belong to the
coordinator; source filenames and hashes are drafted in the ignored
`artifacts/bomberman/research/source-provenance-draft.json`.

All31 supplied archive files match their installed original source copies.
Archive SHA-256:
`9f18b609d8f21ecb574983c76b9a89d2fd44b9f54a26142388403ddaf21ce308`.

An export-path check later found generic packed-image saving had rewritten
metadata in11 original PNG containers while preserving every RGBA pixel. The
coordinator restored the original31 files from the supplied ZIP and now isolates
FILE images in the export work copy, with source hashes checked before/after.
The restored originals are the current source set. This changes no adopted
source pixels or v3 packed body/animation bytes; a fresh isolated export/build
is being qualified separately.

The exact [Bomberman asset page](https://models.spriters-resource.com/nintendo_64/bombhero/asset/290392/)
lists the same31 filenames and33.09KiB archive size. It credits uploader
**senjen** and contributor **RedBomber546**, submitted April16,2014. These are
the primary site's credits; the supplied archive itself contains no README or
author statement. A fresh website ZIP was not acquired for independent archive
hash comparison.

The game's [asset index](https://models.spriters-resource.com/nintendo_64/bombhero/)
also lists an original **Jet** vehicle at
[asset469044](https://models.spriters-resource.com/nintendo_64/bombhero/asset/469044/).
Bounded page and standard download attempts returned HTTP403 on December6;
the original vehicle mesh/textures were not acquired. Local request evidence is
in `artifacts/bomberman/incoming-jet/acquisition-attempts.json`. The current
authored twin-pod approximation must remain labeled as such until actual source
acquisition and inspection succeed.

A later bounded, filename-only local search found
`C:\Users\jack\Desktop\everdrive_backup_08_14_2026\games\Bomberman Hero (USA).z64`
and a separately named `Bomberman 64 (USA).z64` beside it. A Hero ZIP filename
also exists in that backup's trash directory. The search covered this checkout
and six selected game folders under Downloads, Documents and Desktop; it opened
no ROM, archive or unrelated personal file contents. It found no separately
named animation asset kit. The ignored receipt is
`artifacts/bomberman/research/local-source-search.json`.

The initial check was filename-only. A subsequent authorized read confirms
the Hero file is the exact US revision0 image:12582912 bytes, header title
`BOMBERMAN HERO`, country45, MD5
`ef2453bff7ad0c4bfa9ab0bd6324ebf3`, SHA1
`a36364b7e59351f7551ab351cb3b41ebc4be285b`. Both hashes match the primary
[decompilation README](https://github.com/Bomberhackers/bmhero/blob/a07c57e1ee9bd20d054a7180017d30f5aa86d70f/README.md)
and [splat configuration](https://github.com/Bomberhackers/bmhero/blob/a07c57e1ee9bd20d054a7180017d30f5aa86d70f/splat.yaml).
All downloaded primary C/H/YAML/table sources are pinned to that commit;
their URLs and SHA256s are retained locally.

Original motion extraction is now feasible without installing or building
anything. Normal Bomberman loads compressed runtime slot `gFileArray[1]` from
ROM603530..610A40; this is distinct from global `gFileTable` entry1.
The primary LZSS routine expands its54527-byte payload to217240 bytes. The
actual animation offset table at ROM107D28 / VRAM80115808 contains53 entries.
The resource contains38 hierarchy nodes,16 geometry owners and53 pose/curve
containers. A small read-only parser has decoded all containers and2760
integer-time local TRS poses into ignored `.npy` arrays plus exact key/curve
JSON under `artifacts/bomberman/hero-motion-research/motion-arrays`.
`motion-inventory.json` records every offset, duration, hierarchy path and
array hash; default+2 stepping selects1381 samples from those2760 reference
poses. The adjacent `README.md` provides the full animator-facing53-row
inventory and the source-to-target part mapping study.

These arrays are CPU reconstructions following primary C, **not native engine
replay or an adopted source animation set**. Rotations remain degree components.
Actual type7 words at2A00 select translate/rotate/scale with Z/X/Y rotations;
the primary matrix helpers derive column local `T @ Rz @ Rx @ Ry @ S`, unlike
the target helper's Rz/Ry/Rx. Native matrix/FPU execution, vertex correspondence,
neutral anchors and target fitting still need review. Sampling uses native half-open spans `[0,end_tick)`, preserving
source keys and avoiding an invented terminal sample. No original game,
emulator or dependency installation was run. The48 fighter Actions remain
authored; this read-only extraction did not replace them with original curves.

Original instructions in `func_8028236C` establish the useful first gait set:

| Original ID | Selection | Source ticks | Default logic updates |
| --- | --- | ---: | ---: |
| 0 | Idle, speed<=0 | 60 | 30 |
| 1 | Walk, speed0..6 | 64 | 32 |
| 2 | Run, speed6..12 | 48 | 24 |
| 3 | Fast run, speed>12 | 32 | 16 |
| 14/15/16/17 | Holding-bomb equivalents | 60/64/48/32 | 30/32/24/16 |
| 29/30 | Drop states14..16 | 20 each | 10 each |

Clock units matter: [boot/main.c](https://github.com/Bomberhackers/bmhero/blob/a07c57e1ee9bd20d054a7180017d30f5aa86d70f/src/boot/main.c#L115)
registers one event per VI retrace and initializes the gameplay divider to2.
[`func_8001E80C`](https://github.com/Bomberhackers/bmhero/blob/a07c57e1ee9bd20d054a7180017d30f5aa86d70f/src/boot/17930.c#L1789)
dispatches gameplay only at divider0. The normal-player overlay advances skeletal
animation by2 source ticks and its separate texture program by one update per
logic step. Therefore default active gameplay takes two VI periods per logic
update; source ticks are not automatically60 rendered frames/second. The above
durations correspond to60/64/48/32 VI periods for idle/walk/run/fast run. Pause,
debug and held statuses can stop advancement; no live timing was measured.

Direct CI4+palette decoding also establishes exact RGBA5551 correspondence for
all16 supplied neutral/expression textures. Native face index25 is the supplied
`Scared.png`. Original texture program3 cycles image8/9/10/11, matching
Knocked4/knocked1/Knocked2/Knocked3, with stored duration2 per phase and loop0.
Its steady phase is2 logic updates, hence4 VI periods (about66.7ms at nominal
60VI/s), rather than two Smash animation frames. Original program7 is
Pain4, Scared4, Pain2, Scared15, closed2, X255 in texture updates;255 is the stored
byte, not an assumed authoring duration. Original instructions pair spiral
program3 with held body motion46 (320 source ticks), and distress program7 with
held body49 (120 ticks). Exact program records and source matches are retained
in `original-face-programs.json` and `original-face-matches.json`.

The next source-gait study should cover only0/1/2/3 first. Original16 DLs decode
to292 triangles, agreeing with the supplied16 OBJ objects; native geometry
IDs3/6/9 are the three camera-facing quads. The38 source nodes can be composed
into the existing25-bone target rather than changing its ABI: torso geometry0
maps to target2; head/stem1/2 and ball3 to target8; arm chains4..9 to target
4/5/6 and10/11/12; leg chains10..15 to15/16/18 and20/21/23. This is a topology,
size and side mapping candidate; exact neutral vertex transforms remain pending.
Build per-part neutral anchors and world deltas, account for the selected
T-pose's72-degree arm fit, remove the source pelvis's absolute ~38-unit height,
and check shared head/stem/ball relative motion before collapsing nodes. Then
review complete source/target front/side movies, loop seams, soles, native packed
samples and all three billboard anchors before adopting any replacement.

## Authored polish decisions and review boundary

The installed authored polish export (`20261206-175823-064934`) keeps all48
Actions and the selected25-descriptor ABI. It uses the measured source cadence
as guidance: WALK64 ticks and RUN32
ticks (the Hero fast-run target). DASH16 is an authored transition; it is not
identified as a ripped Hero dash clip. Source38-node curves remain reference
data and are not directly retargeted or adopted in this pass.

The installed spiral event cycle is fighter image7/4/5/6, corresponding to original
Knocked4/knocked1/Knocked2/Knocked3, four Smash60Hz ticks per image. This adapts
the source program's two logic updates/four VI periods per phase into Smash's
nominal60Hz clock. It does not equate a Hero logic update with a Smash frame.
DIZZY now has a64-tick authored body loop, containing four16-tick face cycles.

The earlier complete packed movies are retained as negative review evidence.
Native contact-point inspection found authored punches/forward kicks moving
backwards. For a neutral downward limb in the authored world frame, positive
world-X bend moves its end toward negativeZ; forward is positiveZ. The installed
correction reverses limb bend direction while retaining torso/head lean choices.
This rule concerns authored world-space limb deltas, not every native joint's
local Euler-X channel. Crouch/landing knee hinges and flat boot planting, and a
dair tuck-to-stamp, are also installed. The matched source/packed audit passes
all1715 poses with maximum model-space error0.5117484; the separate packed
contact-point gate passes with forward defined as positiveZ. These are offline
numeric results. Independent review of `artifacts/bomberman/packed-preview-v3`
covered all48 clips,96 complete front/side boards and3430 view frames, with no
visible blockers within the CPU preview's scope. The receipt
`independent-review.json` records each board/GIF hash and the exact render inputs.
GRAB, THROW_F and THROW_B are unbound authored studies; installed native grabs
and throws retain fitted Mario compatibility. In particular, the unbound
THROW_B study reaches forward and is not evidence of an installed rearward throw.

That render predates restoration of ten fitted hurtboxes after the importer
cleared the earlier hurtbox table. The movies establish no combat collision
evidence. Transfer of the visual result to refreshed export
`20261206-182419-871943` is now qualified by
`artifacts/bomberman/packed-preview-v3/refresh-equivalence.json`: only282
bytes of `main.bin` changed, all within the hurtbox range`[0x52C,0x6B8)`;
geometry, materials, animations, sprites and event inputs are byte-identical.
The fresh v4 model decode and audit-only pass cover all48 clips and1715 poses,
with matching bounds and clip metadata. The proof records the audit report's
verified SHA-256 and confirms all31 original source files. These results allow
the complete v3 CPU visual review to apply to the refreshed package. Native GPU
rendering and live gameplay remain outside this review.

## Shield root inspection

A read-only comparison with original Mario shield file12A found XRotN identity
in its neutral lookup and every sample of all eight45-degree sectors. Keeping
that root identity preserves the donor's behavior. YRotN is different: its
original neutral translation is `(0,195,30)`, with zero rotation and unit scale;
the full turn varies Y from75 to315 and Z from-60 to120. Sector starts0/2/4/6
are `(0,195,120)`, `(0,315,30)`, `(0,195,-60)` and `(0,75,30)`.

The pre-fix Bomberman shield export replaced YRotN with identity in the neutral
lookup and all361 turn samples, losing that center and directional shift.
[`ftCommonGuardUpdateJoints`](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftcommon/ftcommonguard1.c#L197)
plays the selected YRotN sector and blends it against the lookup; the same code
updates YRotN's shield scale and fighter-part transform. An identity center is
therefore a functional attachment/collision risk, not an intentional still pose.
The corrected matched export (`20261206-180651`) installs a measured
donor-to-Bomberman body-bounds fit: neutral center
`(0.44676,127.83462,6.76098)`, shield-size/radius parameter`163.75977`, and361
directional samples, retaining XRotN identity. This is an installed authored
fit, not native GPU or live gameplay evidence. Shield coverage and stick
direction behavior still require live acceptance.
