# Scorpion spear first-pass validation

November 25, 2026. Ground/air Neutral B now has custom saved cast/retract Actions,
a real native spear/rope projectile, hurt-contact pull and a recorded callout.
This is an offline-qualified first mechanic pass; no live gameplay is claimed.
The original ninja proxy/unchanged native26 rig remains; other moves are inherited.

## Current candidate

- ROM: `artifacts/scorpion/builds/20261125-233632-422238/Scorpion-spear-first-pass.z64`.
- Fighter ID: `0x4D` for this scoped build only.
- ROM SHA-256: `54a77331c5919298f1a95c6a1d8e0e4860ea9459898973bf40167e04eb819b41`.
- Matching `symbols.log` SHA-256: `0a11418806a73fdaab2e3d4d8fb8f9b21e29bea7cb0988d7d996905494f83ed1`.
- Independently recomputed CIC6103 CRC: `00040FB8 / 4C210A72`.
- Beside the ROM: `build.json`, unit/append/assembly/runtime logs and `native-audit.json`.
  Two earlier path-only assembly failures produced no qualified ROM. Their logs
  remain preserved; the successful exact-depth bass probe is in `spear-pass`.

## Matched source and move

`scorpion.blend` is editable and self-contained: 157,150B, source SHA-256
`8d65ab5b316ea2dc09b9c0c661653f47eff875311e25c818981340418a15ebf7`.
The body remains 1,112 triangles/75,624B, with its previous model hash unchanged.
The separate `ScorpionProjectileSource` scene contains editable spear/rope meshes.
Model/main/lists, two animations and generated event/weapon data were installed
together; the v2 manifest pins source/profile/bindings/runtime/config/audio hashes.

Saved `SCORPION_SPEAR_CAST` and `SCORPION_SPEAR_AIR` span 0–56 ticks at 60Hz with
release 12 / retract 28 / recovery 56 markers and equal packed start/end poses. Native
E4/E5 bind these resources, replacing Falcon Punch's animation/event stream.
A real swept projectile and rope child lead into bounded native hitstun drag;
no victim teleport, command-grab lock or victim callback is installed.

Current tuning: 5 damage, 16 outbound / 18 moving pull / 12 return tick limits, X speed
`min(95,abs(dx))`, vertical correction capped 40, stopping separation 200 units.
Native hitlag pauses pull ticks. Fresh damage attribution/live membership guards
protect every victim velocity write. New hit/capture, expired hitstun, removed
or replaced targets and owner interruption/KO/swap cancel control. Native map
collision remains. Shield/clang/stage contact retracts; reflect/absorb removes
the spear. Reflected-owner pulling is not implemented. Per-port ownership and
native Captain initialization preserve cleanup and inherited up/down moves.

## Passed checks and preview

**20 focused checks pass: 7 source/resource checks and 13 compiled MIPS checks.**
Coverage includes actual native layout anchors, matched animation/resource hashes,
marker/duration/endpoint parity, all four ports, both directions, new/stale damage
attribution, capture/KO/Tag Team cleanup, hitlag, vertical/close-X cases, one-shot
allocation/retract behavior and real compiled projectile descriptor geometry.
Compiled tests use explicit native-service boundaries; they do not run the game.

Final audit confirms actual E4/E5 resource bindings, all 80 Scorpion resident
labels below heap 0x805A6014, source body geometry except expected external-ID
relocations, USA bootcode/entry/DMA/CRC, canonical InputDelay and exact encoded
voice payload in the ROM. `scripts/scorpion/audit_candidate.py` reproduces it
under the existing lease against the captured `build.json` and matching assets.

Actual saved-action GIF: `artifacts/scorpion/spear-pass/scorpion-spear-cast.gif`
(29 frames, 913,037B), with render manifest and `cast-contact-sheet.png` beside it.
Parent reviewed coherent windup/extension/bracing/retract and matching endpoints.
It shows skeletal motion only, without staged projectiles/collisions. Rendering
did not change the source.

## Recorded voice and manual gates

Source: [MKWarehouse Scorpion sounds](https://www.mortalkombatwarehouse.com/mk1/sounds/),
[get over here.wav](https://www.mortalkombatwarehouse.com/mk1/sounds/scorpion/get%20over%20here.wav).
No synthesis was substituted; exact recording release/platform/actor remains
unverified. `audio_sources.json` preserves source hashes and mono conversion.
Encoded AIFF-C SHA-256: `2fec33f78cc4783b426d21adfeaf375890031432f4acbb3a5953faae45f4ae3f`.
Decoded native playback: 16kHz / 22,496 samples / 1.406s, non-silent peak 6531; exact
sample bytes verified in ROM at 0x03E2EA50. Parent displayed `spear-pass/callout-native.wav`.

The user operates the emulator. Check real hand/kunai/rope anchoring in both
facings and ground/air transitions; actual pull/stop feel and vertical contacts;
shield/clash/reflect/absorb, walls/platforms/ledges; newer hits/grabs, interruption,
KO/respawn/Tag Team; all ports/multiple Scorpions; inherited combat and up/down B;
voice timing/volume. Proxy anatomy, hand alignment and animation remain rough.
Teleport, other custom attacks/throws, costumes and presentation need later
passes. No installs/emulator/existing-fighter edits were used. Heavy slot released.
