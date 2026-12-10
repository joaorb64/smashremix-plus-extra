# Bomberman, Sub-Zero and Scorpion ROM

Offline qualification passed. The rest of the character queue remains stopped.

## Captured build

- ROM: `artifacts/three-fighter-stable-20261209-r1/EXTRA29-THREE-FIXES-SRAM96.z64`
- SHA256: `fddb18d7dfc2d6bd48c54416056a33dee9e86b315d81b9d10a157da9db2e431b`
- Size: 84,088,876 bytes; 29 extra packages, 126 fighter records.
- Explicit save profile: banked96. EverDrive-64 PRO: SRAM96, Start Game/STD.
- Fresh build IDs: Bomberman `0x4F`, Scorpion `0x64`, Sub-Zero `0x67`.
- Package checkpoint: `65e8eeb7`; exact-metadata attributes: `4f628b40`.

The clean append and assembly succeeded. All 79 regression tests passed,
including actual native File relocation, full Story motion publication,
particle allocation and all-fighter recycling, deferred selection names,
TagTeam pools and banked save controls. Package/source hashes are unchanged
through the captured build. The compiled Main/model resources and all 318
current animation packets for the three fighters match their packages exactly.
The canonical InputDelay source is preserved. No dependency was installed,
upgraded or relocked.

## Included repairs

Bomberman uses the matched feedback V2 scene with 68 Actions and 12 revised clips.
Five punches gain forward motion, higher aim and glove-centered radius 65. His jump poses are
distinct from the old stock motions. Neutral B lobs 26 forward / 44 upward, is
armed for contact detonation and uses the selected round Hero fireball. Bombs
pulse from 1.45 to 1.75 with a short, quiet, nonlooping sizzle; the blast scale is
1.25 and damage radius 275. Down B's birth height 70 clears the actual bottom
bound -53. It retains its 180-update fuse, kick behavior and three-bomb owner cap.
Pulse/blast scaling reuses existing model objects. The private held grab58/59
studies are excluded.

Both ninjas retain their authored meshes, texels, source scenes, rigs, Main and
animation work. The missing heads/shins/feet were reproduced with native GPU
pixels: culling changes did not fix them, while correct texture-edge coverage
did. The scoped correction changes 139 bytes in each 198352-byte model, with no
new allocation or relocation changes. All source exports repeat exactly before
and after the deterministic correction; independent triangle/material controls
pass. See `docs/three-fighter-fixes-20261209.md`.

## Exact-ROM character evidence

Bomberman's 21 compiled callback checks and complete native motion-heap scan
pass. The latter executes the actual sizing/allocation entry points, accounts
for all 126 fighters and every motion/menu route, and measures his complete
motion heap at 13,776 bytes. The heap scanner's File-size/malloc/device service
boundaries are recorded in its receipt; complete scene/Item tests are separate.

Both ninjas execute native CSS construction and four draw contexts each from
this exact ROM. An isolated 32-bit copy of the existing GLideN64 plugin renders
all eight captured native tasks. Root reviewed every readback: heads, lower
legs and feet are visible in selected/unselected poses across both contexts.
The GPU harness makes no diagnostic model/material override. Its explicit
scheduler boundary resolves the native segmentF framebuffer pointer to the
native configured framebuffer. The body-render diagnostic is scoped to body
visibility; full selector-name behavior is tested separately. Evidence and
hashes: `GPU/visual-review.json` beside the ROM.

All 12 native punch cases pass: Jab1/2/3, forward tilt and forward smash hit
the close opponent facing either direction, while distant jab/smash miss.
The test constructs real fighters and runs native status, motion, collision
and damage processing without seeding attack or hurtbox results.

All three actual release/contact/retirement cases pass on the same ROM:
Down B contact deals 12 damage; the distant miss deals zero; Neutral B's armed
lob detonates on native fighter contact and deals explosion damage. Each
completes the native blast/removal path, restores its free pool and survives
eight additional updates after retirement. Down B executes its full 180-update
fuse and 18 blast updates. Earlier failed fixtures remain preserved separately.

Nine native scene starts pass, cycling Story, Training and VS three times with
real particles, actors and UI objects. All 36 actual selection-name updates
match their committed fighter, including Dark Samus, Terry and Bomberman.
Heap endpoints repeat exactly per scene: Story has 435,104 bytes headroom,
Training 233,648, VS 207,248. These are measured fixture scenarios, not worst-case
headroom for every possible match.

`delivery-qualification.json` beside the ROM aggregates all matching receipts
and verifies final package/source hashes again. Its reviewed GPU receipt
resolves the native job's generic pending-review flag. All owned heavy jobs
finished with exit zero; the shared lease is released. No other character job
was started or resumed.

## Acceptance boundary

These are offline compiled/native/GPU checks, not an EverDrive gameplay pass.
User emulator sessions, saves and configurations have not been operated or
modified. Hardware control feel, audio, visual quality during normal play and
long family sessions remain manual acceptance.

Useful first trial: enter Training with Bomberman, try both-facing punches,
jumps, Neutral B lobs and Down B bombs; then select both ninjas in VS and cycle
the extras' names with Z. Use the exact new filename above.
