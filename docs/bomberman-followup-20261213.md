# Bomberman R8 follow-up — December 13, 2026

## Player reports and fixes

- **Run/stop crash, including without A.** R7 can reach
  `Command.translation_multiplier_.apply_ground_z_` with no translation carrier.
  The reported `PC 0x80486628`, `VA 0x24` is the resulting `lwc1 f4,0x24(v1)`
  with `v1=0`. R8 skips that load and supplies zero translation for a null carrier;
  ordinary carriers retain their original value. Dash Attack also has a
  source-replayed zero-motion `TransN` carrier and flags `0x40000001`.
- **Grounded Down B bombs hovering.** Grounded bombs hold scale1.75 so the
  doubled visible body reaches the existing `-106` floor bound. Airborne bombs
  retain the original1.45–1.75 fuse pulse. Bomb diameter remains twice R6's.
- **Short grab and weak throws.** The catch hitbox radius changes30→65.
  Forward throw force changes to base105/growth65; backward to110/70. Damage,
  45-degree release angle and release clocks14/17 are preserved.
- **Basic character select.** Select pose4 now uses the owned taunt rather than
  a repeated victory pose. A new16kHz “Bomberman!” call is bound as FGM`0x0609`.
  It is explicitly synthetic offline Microsoft David Desktop speech, not a
  recovered original-game recording or an actor imitation.

The R7 full-motion audit remains applicable:198 clips,7,248 poses and14,496
front/side view frames were reviewed. R8's Dash Attack packet adds the required
translation carrier but does not introduce a new acting take. R7 remains available;
its run/stop crash must not be treated as closed by that older build.

## Scoped compiled evidence

The scoped ROM is
`artifacts/bomberman/builds/20261212-183555-838090/ssb64asm_extra.z64`,
SHA256 `612f0140cba4cf7b360434a206a3df3157b73676aba07183e2151631b6064999`.

- The exact289-file source guard passes (288 required plus the named backup),
  with199 physical motion packets and19 source-replayed clips. Seven focused
  finishing tests pass.
- `artifacts/bomberman/r8-candidate-v1/translation-guard.json`: the null case
  produces zero without the invalid read; a real123.5 carrier is preserved and
  both stack restorations pass.
- `bomb-callbacks.json`: all23 compiled callback tests pass, including grounded
  scale1.75 and the preserved airborne pulse.
- `native-source-kick/actor.json`: actual placement, grounding, source-event
  kick selection and finite native movement pass.
- `native-ground-selfhit/actor.json`: no damage during the180-update fuse,
  then the expected12-percent owner blast and natural retirement pass.
- `native-throw-forward-v2/actor.json`: DK is caught at the160-unit constructor
  offset, takes7 damage, releases and detaches; measured suffix displacement is
  1374.47 world units. Backward in `native-throw-backward-v2/actor.json` takes8
  damage and travels1169.94 world units. Both originate from consumed held-stick
  input after native control unlock; these are not forced position writes.
- `css-presentation.json`: menu4 and TAUNT resolve to the same resource, with
  compiled announcer FGM`0x0609`. The audio encoder decodes successfully; actual
  RSP/mixed playback and the live CSS appearance are not established offline.

## Full-roster build and delivery

The full-roster build is isolated from the other active fighter workstream.
Cú Chulainn's unfinished working-tree package and other in-flight shared edits
are neither modified nor included; the isolated non-Bomberman package inputs
match the qualified R6 baseline exactly.

The delivered ROM is
`Playtest/EXTRA29-20261213R8-BOMBERMAN-SRAM96.z64`.
SHA256 `7d1633947d82f897fba51fefabd34bb8afe40af51fea4ebcceaa3afe94ba50c5`;
84,098,372 bytes; Bomberman fighter ID0x4F. Qualification SHA256:
`1d4f877b4fd3463f2512cfa35a51d790190772c4806eb3085812581f598751fb`.
R7 is preserved at its original path and hash.

On this exact full-roster ROM,79 stability checks,126-fighter sizing,23 bomb
callbacks, the null/non-null translation guard, the compiled announcer payload,
the owned dependency graph, and native impact/source-kick/timed-ground-self-hit
all pass. All8,351 native Files were compared against R6. Fourteen are
Bomberman's Main, bomb and12 motions. Fourteen other Main Files contain only
the new announcer's exact+1 global sound-ID halfwords; all non-audio bytes and
the other8,323 Files are byte-identical. The final receipt is
`artifacts/near-completion-full29-20261213-r8-v5/candidate/qualification.json`.

## Remaining live acceptance

Use a named R8 build to repeat running, stopping, turning and running-A, then
check Down B bomb contact with the floor, grab reach and both throws. Confirm
the select pose and audible announcer. Hyrule Castle's reported GPU corruption
also remains a visible hardware/emulator check: native item/stage lifecycle
passes do not render the N64 GPU or prove the intermittent crash is gone in play.
