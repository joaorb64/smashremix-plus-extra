# Skellington PC performance and voice pass, 2026-11-22

This pass takes over the animation and audio work previously assigned to the
user in the [Blender handoff](skellington-polish-2026-11-22.md). The PC handles
authoring, preview, export and ROM build. No Mac work or recording is required
to use this pass. Live emulator review remains the user's part.

## Performance

Eighteen source Actions are revised: ground/back jump, aerial/back aerial jump,
jump squat, normal/helpless fall, normal/special landing, all five aerial-attack
landings, entry, selection, victory and losing clap. The source still contains
63 supported Actions and two legacy Actions.

The aim is the film's theatrical silhouette: asymmetric extended arms, varied
knees, brief anticipation/pose holds, delayed skull and wrist motion, soft
compression on landing, an invitation gesture and a clear courtesy bow.
This is an authored approximation on the existing 26-bone game skeleton.
The [official film page](https://movies.disney.com/The-Nightmare-Before-Christmas)
provides the character reference; this pass does not extract film animation.

- Jumps move through coil, reach, tuck, float and settle instead of holding one
  pose. Backward and aerial variants have their own direction/pose staging.
- Landing variants compress, rebound and finish at the accepted idle pose.
- Helpless fall uses a restrained exhausted sway. Its arm bases stay consistent
  while the torso, knees, skull and ankles move. A larger preliminary arm cycle
  wound an elbow's Euler representation; that path was replaced, retaining the
  strict native loop check.
- Entry presents one long arm, gathers a hand to the chest, bows and recovers.
  Victory adds a broader flourish and deeper bow. Selection has a quieter loop.
  Clap uses a brief palm contact, recoil and polite pause. The head stays attached.

All source durations, loop contracts and pose markers are retained. Ordinary
fall remains a 16-tick transition into a held pose. Special landing retains
24 authoring frames / 12 native ticks played at 0.5 speed. World travel and
combat physics remain native; model, materials, textures and skeleton are
unchanged. The other 47 Actions keep their exact fingerprints, including the
accepted attacks, strut, idle, specials, taunt, throw and defensive drafts.

`scripts/skellington/author_performance.py` is a one-time authoring entry point;
it calls `polish_airborne.py` and `polish_personality.py`, validates preservation,
and writes a fresh candidate. Normal builds read the saved `.blend` and never
regenerate the choreography.

## Voice

Five short existing [Kingdom Hearts Skellington game recordings](https://sounds.spriters-resource.com/playstation_2/kingdomhearts/asset/422145/)
supply three attack grunts, hurt and KO. Death variants and star KO reuse the
KO clip; heavy lift reuses an attack clip. Original pitch/wording are retained.
Each A attack now requests one native random attack voice at its first hit
frame, alongside the existing impact sound. The added voice commands do not
change waits, hit data, jab continuation or aerial landing windows.

The name call says **"Jack Skellington!"**. It is offline Microsoft Mark speech
with an explicit pronunciation, not an actor imitation. A bounded search of
817 short/medium clips in the public Disney Infinity narrator pack found no
verified clean name call. The synthetic call replaces the generic Bonus
Character announcer; the Falcon crowd call stays muted.

Six clips use the existing WAV-to-N64 VADPCM path, totaling 45,204 compressed
bytes. No dependency changes are needed. `audio_sources.json` records source
links, archive/entry hashes, trim ranges, sample rates and prepared hashes.
`scripts/skellington/prepare_announcer.py` prepares a supplied WAV or recreates
the local speech candidate; routine builds convert the checked-in WAV sources.

## Qualification and delivery

The saved candidate passes both Blender source suites: all 63 bindings export,
all 63 exports are distinct, loops close, the accepted walk contacts remain
planted and the original multi-turn Up B / forward throw are preserved.
Source SHA-256:
`15B3494C987AE1FD32108D78380AFBF338C768C63971B793DB12253F9D24640F`.

Delivered files in `C:/Users/jack/Downloads/`:

- `Skellington-Movie-Polish-20261122.z64`, SHA-256
  `DD3D2866EFC17A542BDDE0D4454D49FE47128D357C7686DBA7984AFDB69C4F50`.
- `Skellington-Movie-Polish-20261122.blend`, matching the source hash above.
  Textures are packed; use Blender 5.2.x for optional further edits.

The immutable capture is
`artifacts/skellington/builds/20261123-033620-245-Skellington/` (UTC folder date;
November 22 locally). Matching symbols SHA-256:
`80BBA6DB76A95B07DDBC9A476F3FBE979DCD3FBC85BC85ECDA78786E76957FC2`.

Offline qualification passed:

- 51 Python checks; discovery skips the 32 compiled cases, which were run
  separately against the captured ROM/symbol pair: all 27 Skellington and five
  inherited fighter checks pass. The new case checks one native attack-voice
  request at the first hit frame of each of the 21 A attacks.
- A fresh Blender process reproduced all 68 generated outputs exactly. Eighteen
  animation exports changed; 49 other outputs are identical. Generated move
  data differs only by the 21 voice commands; removing those lines reproduces
  the accepted file exactly. Physics, hitboxes, waits, gameplay callbacks and
  native InputDelay remain preserved.
- All six voices resolve through the actual ROM's FGM/SFX/predictor/sample
  tables to the exact newly encoded audio. The announcer is FGM `0x0609`;
  attack/hurt/KO samples occupy `0x060A` through `0x060E`. Both KO variants,
  star KO and heavy-lift attribute assignments are checked.
- The compiled portrait/flash, six stock palettes and CSS/HUD/results emblems
  match their captured sources. The final model remains 248,088 bytes, with
  7,912 bytes available under the existing model cap.
- Reviewed 120 overview renders plus exact clap contact frames in front and
  three-quarter views. Direct mesh measurements confirmed the selected clap's
  fingertips are about 0.18 metres above the wrists at contact. The alternate
  downward-facing trial is preserved locally but was not installed.

Detailed local evidence and delivery hashes are under ignored
`artifacts/skellington/performance-20261122/` and
`artifacts/skellington/movie-polish/audio/`.

Heavy Blender/build/check jobs share the cross-task exclusive lease at
`C:/Users/jack/.codex/resource-locks/smashremix-heavy.lock`, with advisory owner
metadata, two CPUs/threads and BelowNormal priority. Jobs release between phases.
Other checkouts, processes and the existing emulator are left to their owners.

Live review should cover jumping/landing transitions, entrance, selection,
victory/clap, attack voices, hurt/KO and the name call, along with the accepted
bouncing skull and Fright behavior. Ledge/get-up/capture/item animations still
have inherited coverage; they are outside this airborne/presentation pass.
