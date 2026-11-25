# Boris “I am invincible!” taunt plan

Prepared 2026-09-20; retimed to the 1.50-second edit and implemented
2026-09-21, then revised the same day after review: `VOICE_START` moved to
28 and the taunt gained a 75-degree pelvis turn toward the camera with a
return before the idle join. A re-cut 1.66-second voice ending was tried
and rejected on review; the installed voice is the original 1.50-second cut
with `VOICE_END` at 119 (same end-of-line slack as the original window).
Results and evidence
are recorded in `docs/boris-validation.md` under the
“‘I am invincible!’ taunt” sections. Work belongs on
`codex/boris-foundation` and must preserve the
current uncommitted movement, weapon and Slapper work.

Keep the supplied audio at its natural speed and extend the speaking portion
of `BORIS_TAUNT` to fit it. The existing animation is compatible with Boris;
the main work is timing, a dedicated taunt sound script and weapon visibility.

## Measured timing and recommendation

The supplied Action is frames **0–150 at 60 FPS**, or **2.50 seconds**.
Its Action pose markers exactly match the handoff: `FISTS_UP`/`VOICE_START` 32,
`VOICE_PEAK` 70, `VOICE_END` 116 and `FISTS_DOWN` 124.

The reviewed shorter edit of `E:/boris_i_am_invincible.m4a` is **1.50 seconds** —
much closer to the original 1.40-second voice window. There is no substantial
silence available to solve the remaining mismatch; extend the speaking section
instead. Listening for word emphasis and sound quality remains part of
implementation review.

The marked voice window is `(116 − 32) / 60 = 1.400` seconds. Playing the
1.50-second clip from frame 32 ends at approximately **frame 122**. Extending
the speaking section by just **7 frames** fits it: `VOICE_END` moves to frame
**123** and the whole taunt becomes **157 frames (2.62 seconds)**. No playback
speed-up and no new recording are needed.

Recommended first-pass timing:

| Event | Supplied frame | Proposed frame | Proposed time from taunt start |
| --- | ---: | ---: | ---: |
| Start | 0 | 0 | 0.000 s |
| Fists up / voice starts | 32 | **32** | 0.533 s |
| Voice emphasis | 70 | **about 73** | about 1.217 s |
| Voice ends | 116 | **123** | 2.050 s |
| Fists lowering marker | 124 | **131** | 2.183 s |
| Recovery complete | 150 | **157** | 2.617 s |

Keep frames 0–116 at their original speed. Extend the speaking section by 7
frames so `VOICE_END` lands at 123, then shift the original recovery
(frames 116–150) by 7 frames so the taunt finishes at 157. This preserves the
startup and recovery pace while giving the line just enough time. Frame 73 is
only the proportional position of the supplied emphasis marker; align it by ear
to the intended emphasis in “invincible” before finalizing. Waveform amplitude
alone does not locate that word. `VOICE_PEAK` is an alignment reference, not
a second sound trigger; `VOICE_END` should not cut off the sample.

The near-fit is what makes this work: the 1.50-second recording is only 0.1
seconds longer than the original window, so a 7-frame extension adapts the
animation to this supplied recording without changing its character.

## Source and integration findings

- The incoming and current rigs have the same 26 bones, parents and exactly
  matching rest matrices. An unsaved append of the unmodified `BORIS_TAUNT`
  passed the current exporter: **150 ticks, 151 poses, 16,104 bytes**. All
  pre-existing authored data fingerprints were preserved. Retargeting and
  skeleton/profile changes are unnecessary.
- The Action begins and ends in the same pose. Its thighs have a small
  two-degree difference from `USER_IDLE` frame 0; inspect that seam in motion
  and ease only the imported taunt's endpoints if visible. The current idle
  and rig must remain intact.
- Six unsaved previews use the current Boris mesh, ordinary fists and hidden
  weapons, including front and both gameplay sides. The flex reads clearly
  from the front; the near arm overlaps the far arm from the side, so motion
  and both facings need review in the final gameplay view.
- `animation_sources.json` currently maps `TAUNT` to `ARTICULATION`.
  `main.asm` substitutes the taunt animation but retains Falcon's moveset.
  That inherited script starts Falcon's voice immediately, contains native
  model-form events at ticks 20/50, and opens shield/grab cancellation at 60.
  Changing the animation binding alone is insufficient.
- The archive's return document and two-slot binding file describe the older
  Humanoid project. They are reference material, not authorization to replace
  the current source/bindings or use that checkout. Import only the requested
  taunt; do not execute the archive's creation scripts.

## Implementation sequence

1. **Preserve and append the source.** Capture ignored backups, file hashes and
   `scripts/boris/source_snapshot.py` fingerprints. Append only `BORIS_TAUNT`
   into a candidate based on the current `extra_characters/Boris/boris.blend`.
   Preserve an untouched imported Action as `BORIS_TAUNT_ORIGINAL`; use
   `BORIS_TAUNT` for the proposed timing. Record the import and piecewise
   retiming in a one-time `scripts/boris/import_taunt.py`. Keep the 60 FPS
   scene, fake users, rig names/rest transforms, body, weapons, textures and
   all pre-existing Actions. Routine builds export the saved source.

2. **Bind and export marker timing.** Change only the existing `TAUNT` binding
   to the final `BORIS_TAUNT`, nonlooping. No new animation slot or global
   playback-rate change is required. Add a Boris-owned marker validator and
   generator, e.g. `scripts/boris/taunt.py`, called by
   `scripts/humanoid/export_package.py`. Generate `taunt_data.asm` with voice,
   pose and duration constants in the same staging/install transaction as
   the model and all animations. Convert markers through the actual export
   range/duration, reject missing/duplicate/out-of-order/out-of-range markers
   and enforce integer event ticks. Include the generated file and timing
   report in pipeline validation and expected-output tests.

3. **Prepare the voice asset.** Preserve the original M4A under ignored local
   evidence. Decode a reviewed edit to mono 16-bit PCM WAV, initially at
   16 kHz, named `extra_characters/Boris/sounds/i_am_invincible.wav`.
   Resample properly before encoding; the existing encoder's fallback rate
   conversion is nearest-neighbor. Listen for intelligibility, edge clicks,
   clipping and volume against other voices; use tiny edge fades or 32 kHz
   if needed without truncating words. Keep the natural delivery. The
   existing character appender and `smashremix_extra/audio/vadpcm.py` already
   compile WAV to Nintendo VADPCM AIFC using the installed environment.
   Register a unique sound placeholder in `config.yaml`, below `0x8000`
   and unused (for example `7FF0`), with `fgm_type: VOICE`, the matching sample
   rate and automatic length. Do not remap Falcon's native voice ID.

4. **Give Boris a dedicated taunt script.** Add package-owned `BorisTaunt.asm`
   and bind its moveset in `main.asm`, keeping the complete-track animation
   flags. Trigger one `Moveset.VOICE_2` at generated `VOICE_START`, so normal
   action changes stop the line. Remove the inherited Falcon voice and
   model-form events. Use the generated sound symbol, never an allocated
   numeric FGM ID. The appender emits those symbols only after the first
   literal `scope` line in `main.asm`; Boris currently has none. Add an
   explicit multiline `scope Boris { ... }` there for the generated
   `Boris.FGM.I_AM_INVINCIBLE` symbol without wrapping or renaming existing
   runtime scopes. A scope inside an included file is insufficient.

5. **Set recovery and presentation deliberately.** Recommended behavior:
   keep native taunt entry, physics, collision, damage interruption and
   shield/grab cancel inputs; open that cancel window at `VOICE_END` (123),
   replacing the inherited tick-60 flag. Without a cancel, finish at 157
   and return to idle. This is a cosmetic taunt with no new hitboxes or
   invincibility. In `BorisWeaponVisuals.asm`, hide the selected custom
   gun/knife and its flash for the whole taunt; keep Boris's normal-sized
   fists rather than melee hand variants. Determine this from the current
   action so the correct weapon presentation returns on completion or any
   interruption. Preserve weapon selection and native held-item behavior.

6. **Build and document the result.** Extend build evidence to fingerprint
   the WAV and audio conversion inputs; `scripts/build-boris.ps1` currently
   omits sound files from its package hash list. Account separately for
   generated AIFC files created during appending. Update the taunt preview
   path, README and validation record. Build using `scripts/build-boris.ps1`
   with the existing locked environment and normal full export. Keep generated
   model/animation resources together; never hand-patch binaries or generated
   shared assembly. Preserve native InputDelay and the separate Humanoid
   checkpoint checkout.

## Verification and acceptance

- **Source and export:** compare authored fingerprints, confirm only the new
  Actions and TAUNT binding changed, verify marker mapping and endpoint joins,
  and check full-package reproducibility. Test malformed markers and partial
  installation rejection. Add focused Blender/taunt-export checks using the
  existing conventions. Render the retimed sequence with sound for review.
- **Audio and compiled ROM:** inspect the final encoded sample's rate,
  duration, nonlooping playback and resolved voice-bank entry. With matching
  ROM/symbols, execute the native moveset interpreter to verify one voice at
  the start marker, no early Falcon speech/form events, no duplicate playback
  when animation frames repeat/skip, the chosen cancel boundary and return to
  idle. Check interruptions before/during/after speech, two simultaneous
  Borises, every weapon selection, both draw passes and pointer restoration.
  Update the existing walk-runtime assertion that currently requires the
  taunt to retain its donor moveset. Run the established Python, Blender and
  compiled-ROM regression checks appropriate to the final package.
- **Manual gameplay, performed by the user:** press L with a gun and knife
  selected; inspect the fist pose, word/gesture timing, volume and recovery
  in both directions. Try a hit before and during the line, leaving a ledge,
  shield/grab after the phrase, repeated taunts and two Boris players. Confirm
  the selected weapon returns correctly. The full version is about 2.62
  seconds; the recommended shield/grab cancel opens at about 2.05 seconds.
  Judge whether that duration feels right during actual play.

Implementation delivery should include the authored source, reproducible
package, synchronized preview, immutable ROM with matching symbols/hashes,
offline results and the manual checklist. Offline verification and live
gameplay acceptance must be reported separately.

## Planning evidence

Evidence is ignored under `artifacts/boris/taunt-planning/`: the extracted
handoff source, read-only inspection script/report, audio analysis scripts,
decoded reference WAV and six source renders. Neither `.blend` was saved.

- Incoming archive SHA-256:
  `6c5b439fb72d33f010ec7bb9641da4ef9c9865c91b22e53b9c0cca18ca65a0c2`.
- Current Boris `.blend` before/after inspection:
  `267cb3637fd6526248ae509697a4608f75a792ef92a770fbbb3a1d9e99c45e59`.
- Current `profile.json` before/after inspection:
  `1ab900b6d35774f0093397f865258220f903fddede22909da2ad7e89d2a690af`.

The animation audit validates the supplied 150-tick Action only. The proposed
157-tick retiming, audio integration and cancellation behavior were implemented
on 2026-09-21 and verified offline against the built ROM; see the validation
record. Manual gameplay acceptance remains with the user.
