# Bomberman playtest feedback, 2026-12-09

The user's feedback concerns short punches, small/non-exploding Neutral B bombs,
the absence of a lob, fuse pulse/sizzle, and a stock-looking jump. Hero-style
round fireballs remain the selected explosion. Down B remains timed and kickable.

## Matched private source and export

The preserved owned56 source has 12 additional named FEEDBACK Actions, for 68
saved Actions. Five punches use glove-centered extension and forward body acting;
jump squat, jump, aerial jump, fall, landing and two throws have new acting.
Main/body/native rig, all 56 historical Actions and 187 other packets remain exact.
All 12 packets replay byte-exactly twice from the reopened scene. The package
guard pins its producer scripts and checks every payload and permitted change.

Selected source study: `artifacts/bomberman/playtest-feedback-source-20261209-v7`.
Selected packed previews: `artifacts/bomberman/playtest-feedback-review-20261209-v3`.
All 24 front/side contact sheets were inspected, including all five attacks and
the revised tucked boots/spread arms. These are CPU pose previews, not gameplay.

Punch radius changes from 35 to 50 on the actual glove joints; active windows and
damage stay unchanged. Neutral B releases at 26 horizontal/44 upward, with native
gravity and first surface/fighter/shield impact detonation. The existing native
total-vector speed cap initially flattened this lob; it is now 56 for Neutral B,
while timed Down B retains 36. Bomb instances pulse from 1.45 to 1.75, with five
short nonlooping sizzles over a full fuse. Round blast scale is 1.25, radius 275,
12 damage and three damaging/18 visible updates. Visual changes use the existing
DObj rather than allocating an effect every frame. Bounds enclose the larger prop.

Private V2 ROM SHA256:
`e6903b0ed92cac061a3acf4fe70c0fc7e1f1a52e657a9f9236d2ff1af97669f6`.
It passes 21 compiled callback controls. Factory node allocation and map results
are explicit boundaries there; the separate native scene tests check actual
fighters, geometry, registered Item processes and retirement. Earlier fixture
failures and the flattened-lob counterexample remain preserved in artifacts.

## Held at the user's wrap-up request

The feedback package is **not installed or delivered**. Native Duel Zone tests
with real Man fighters, camera/quake, GC and particles confirm all five punches
hit DK facing right for 3/4/5/7/14 damage. Facing left, Jab1 misses after native
push collision puts the actors about 240 units apart. The diagnostic observes
the actual native glove world positions; opposite-facing reach needs more work.
The failed evidence remains in `playtest-native-stage-20261209-v7` and
`playtest-native-left-20261209-v1` under `artifacts/bomberman/`.

The initial native bomb scenario places its factory origin directly on a flat
floor. The revised -53 bottom bound starts below that surface; this case retires
at update128 with fuse51, before exploding. That is an invalid clearance scenario
for the new bounds. Separately, the actual authored Down B release is only40
above the fighter's origin, also less than the53 clearance required: this is an
unresolved integration risk, not a passing native drop test. A future revision
must raise the actual release, then test its real placement/contact/lifecycle.
The amended airborne impact diagnostic has not completed and has no pass claim.

Fixture corrections preserve the original failed logs: use a flat native stage
instead of Castle's moving platform, run the actual camera constructor before
quake effects, and use real particle services. No game fault was attributed to
these missing fixture subsystems. No native contact/lifecycle gate was waived
to install the package. The integration gate failed before any canonical write.

At the user's request to wrap up and supply a stable build, the owned diagnostic
process tree and queued follow-up were stopped; evidence and authored work remain
saved. Canonical owned56 still passes its guard and every original tracked package
hash matches the qualified names/Training-memory ROM. The separate release is
documented in `stable-build-20261209.md`. The CSS name fix is committed/qualified;
see `css-name-feedback-20261209.md`. Emulator sessions and saves were untouched.
