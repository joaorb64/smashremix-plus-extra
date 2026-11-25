# Skellington PC polish and animation handoff, 2026-11-22

Historical handoff: the [later PC performance and voice pass](skellington-performance-2026-11-22.md)
takes over the animation and audio assignments below. No Mac work is currently
required. Preserve this kit as the earlier editable checkpoint.

The accepted bouncing-head gameplay remains the baseline. This pass supplies a
portable Blender polish kit and replaces presentation assets and common support
poses on the PC. It does not require a Mac build, rig setup or new dependencies.

## Source and presentation

- The canonical source now has 63 supported Actions and two legacy Actions.
  Fifteen starter Actions were added. All 48 accepted game Actions and the two
  legacy Actions retain their fingerprints; rig/rest transforms, meshes,
  materials and eight packed textures are unchanged. Source SHA-256:
  `7D156804B6983159C6B921F8D479737D1C60B869386CF2EBA5D3899F33CE3C81`.
- The six new presentation/airborne starters are `FALL_SPECIAL`,
  `LANDING_SPECIAL`, `ENTRY`, `CSS`, `VICTORY` and `CLAP`.
- Nine PC defensive drafts cover crouch in/hold/out, shield in/hold/out/stun,
  and forward/back rolls. Native movement and defensive timing remain owned
  by the game. The separate native shield format and hidden movement tracks
  are handled during export rather than requiring extra animator bones.
  `SHIELD` frame 0 supplies the native guard body pose; its loop is not played
  during guard. `SHIELD_STUN` is a source reference draft, since native guard
  stun has no separate animation record. The original shield-orb angle scripts
  and controller are retained with the custom body pose. Roll TransN and
  guard XRotN/YRotN tracks are carried byte-for-byte from verified native inputs.
- A tight 32x32 skull portrait and selection flash replace the small bust.
  A custom 8x10 skull replaces the Falcon stock icon. One bat-bow-tie OBJ
  supplies the matching CSS/HUD/results emblems through the existing appender.
  The separate results logo is 3,304 bytes; it does not duplicate the fighter.
- Menu pose 4 is the select gesture. Victories reuse one new Action across
  the three victory slots, clap has its own Action, and other menu previews
  use appropriate Skellington poses. Menu framing is adjusted locally.
- The new entrance pairs the editable arrival/bow with a common smoke puff and
  the native generic appear lifecycle. The Falcon car dispatch is removed.
- Donor vocal attributes, including both death variants, and the Falcon crowd
  call are muted pending chosen voice audio. Ordinary hit/movement effects
  remain. The announcer still uses the generic Bonus Character call until a
  name-call recording is supplied; no new performance is claimed.

## User's animation work

Open `skellington-polish.blend` from the supplied ZIP in Blender 5.2.x. It opens
in the Animation workspace with `HumanoidRig` selected in Pose Mode and the
ground-jump Action active. Save a working copy. All textures are packed.

| Batch | Actions to polish | Brief |
| --- | --- | --- |
| Airborne masters | `JUMP`, `JUMP_AERIAL`, `FALL`, `LANDING`, `FALL_SPECIAL`, `LANDING_SPECIAL` | Expressive launch/double jump, loose limb follow-through, a readable fall pose and soft recovery. |
| Optional anticipation | `JUMP_SQUAT` | Keep its native four-tick duration. |
| Personality | `ENTRY`, `CSS`, `VICTORY`, `CLAP` | Arrival/bow, select gesture, one victory, restrained losing clap. Keep the head attached. |

Names in Blender start with `SKELLINGTON_`. The kit's `ACTION_GUIDE.txt` records
every range, loop and marker. Normal `FALL` is currently a 16-tick one-shot
settling into a held pose; `FALL_SPECIAL` is a loop. `LANDING_SPECIAL` has a
24-frame authoring range, exported to 12 native animation ticks played at 0.5
speed to retain 24 game frames of landing recovery. Keep these contracts for
this pass; note proposed timing/loop changes in `RETURN_NOTES.txt`.

Codex derives backward jump/double-jump and the five aerial-landing variants.
The user does not need to polish all 63 Actions or redo the accepted attacks,
walk/idle/run, specials or forward throw. The nine defensive drafts are PC
work, with optional later user refinement. Any subset of the two animation
batches can be returned independently.

Animate pose-bone rotation and allowed pelvis motion. Keep the rig/rest pose,
meshes, weights, materials and compatibility bones unchanged. The game handles
world travel, head displays, skull bounces, fire and hitboxes. Save the full
scene as `skellington-polish-return.blend`, list changed Actions in
`RETURN_NOTES.txt`, and return those files. No FBX or game export is needed.

For the announcer, supply or choose a clean recording saying "Jack Skellington!"
(WAV preferred). Codex handles editing, volume, encoding and integration.
Additional character voice clips are optional and need not block animation
returns.

## Qualification and delivery

Delivered files in `C:/Users/jack/Downloads/`:

- `Skellington-Polish-Animation-Kit-20261122.zip` (3,074,191 bytes), SHA-256
  `F4C2072F1B46CA9416836B2BCC3D39058A7CCFFD786F54924FF69487742F6B81`.
- `Skellington-PC-Polish-20261122.z64`, SHA-256
  `202E7A840C8A45D6627E0CEA2219C2CC1042290CE0AE87AC892747F3CF9AACDB`.

The immutable ROM/symbol pair is captured under
`artifacts/skellington/builds/20261122-182658-371-Skellington/`.
Matching symbols SHA-256:
`071D39CD76CB3FF0C6431F45CD8B831431B6B48812EE42C3BA54A7760F655064`.

Offline qualification passed:

- 51 Python checks; 31 compiled tests skipped by discovery and run separately
  against the captured ROM: all 26 Skellington and five inherited checks pass.
- Blender source/export checks cover all 63 bindings, returned spin preservation
  and all 48 accepted animations. A fresh process reproduced all 68 generated
  outputs exactly. Accepted movement attributes and seven gameplay callbacks
  remain unchanged; native InputDelay is preserved.
- The extracted kit opens in Blender with 65 Action fingerprints, eight packed
  images and 26 bones intact. All 63 raw exports match the source; its optional
  preview script works without the repository or extra packages.
- Independent native track/shield preflight passes, including all 368 shield
  sector samples. Compiled tests resolve the generated shield resource and
  execute entry/roll lifecycles. The compiled portrait, selection flash, all six
  stock palettes and CSS/HUD/results emblems match their sources. The patched
  model is 248,088 bytes, leaving 7,912 bytes of capacity.

Detailed evidence and delivery hashes remain in ignored
`artifacts/skellington/polish/`. No Mac tooling blocker remains; the Mac work is
the user's creative animation pass, not export or build repair.

The user runs the emulator. Review menu framing, portrait/flash, stock counts,
emblems, entrance, victory/clap, defensive transitions and the established
bouncing skull/Down B/jump behavior. Live presentation and controller feel are
separate from offline verification. No emulator is operated by Codex.

Ledge/reaction/get-up/grab/item animation coverage, authored costume variants,
extra voices, fanfare and extended single-player art remain later work.
