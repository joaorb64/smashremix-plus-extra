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

## Integration status

Canonical package integration and full29 qualification are pending the native
scene controls. No private scoped ROM is a delivered full-roster build. The CSS
name fix is separately committed and qualified; see `css-name-feedback-20261209.md`.
Manual gameplay/hardware acceptance is pending. Emulator sessions and saves are
left to the user. Heavy jobs share the existing single lease and two-thread cap.
