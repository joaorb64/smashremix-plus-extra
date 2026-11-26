# Animation previews

The user rejected the Scorpion and Sub-Zero procedural bodies. Their cast GIFs
below document motion only; they do not meet the requested visual quality.
Replace the bodies with the exact selected source meshes in NEW_CHARACTERS.md
before presenting another visual character pass.

These GIFs show saved character animation, not emulator footage. Collision,
projectile behavior, movement physics and live gameplay acceptance are separate
checks. Renders and GIFs stay in ignored `artifacts/animation-previews`.

## Existing animation first look

`artifacts/animation-previews/20261125-first-look/` contains:

- `gengar-color.gif`: Gengar's existing 120-tick taunt, sampled every four ticks
  from the exported binary with `preview_gengar_ghost_animations.py`. The render
  uses the existing decoded costume-zero portrait textures. Its original scene
  hash still matches the pose book. The earlier white-texture render is unused.
- `blitz.gif`: Blitz's existing 34-tick Neutral B throw, sampled every two ticks
  from `BLITZ_NSP_GROUND` in the saved scene using `blitz/render_preview.py`.
  The held football follows the saved show/release markers. The flying projectile
  is not rendered by that character-animation preview.

Both GIFs were checked for multiple distinct frames and their contact sheets
were visually inspected. They run at the recorded 60-Hz source timing, with a
brief final-pose pause. The GIF JSON sidecars identify exact source render
manifests, source frames, hashes and timing; full PNGs/logs remain alongside them.

## Saved Action previews

The first custom Sub-Zero ice casts are in
`artifacts/subzero/previews/20261125-232211/`:
`subzero-ice-shot-ground.gif` and `subzero-ice-shot-air.gif`. These show the
saved two-handed gather/thrust/recovery Actions at their exported timing,
including the release marker at tick16. They show character motion; the native
projectile and freeze are verified separately in the scoped build audit.
Both clips return to their starting stance. The earlier231823 renders exposed
a pose-baking accumulation bug and are superseded. Source, rig, mesh and idle
integrity checks and the corrected GIF contact sheets were inspected.

Scorpion's first spear cast/retract loop is
`artifacts/scorpion/spear-pass/scorpion-spear-cast.gif`, with the reviewed
`cast-contact-sheet.png`. It shows the saved 56-tick cast Action, release at12,
retract at28 and recovery at56. Exported start/end poses are identical. The
separate native spear/rope and pull behavior are not composited into this
character-animation render; their compiled callbacks are tested separately.

`artifacts/scorpion/spear-pass/callout-native.wav` previews the recorded callout
after decoding the build's VADPCM asset with the existing codec: 16kHz,
22,496 samples / 1.406seconds. Its JSON pins encoded bytes, timing and a
non-silent peak. It is an asset audition, not captured in-game audio. Recording
provenance is in `extra_characters/Scorpion/audio_sources.json`.

`scripts/render_action_preview.py` reads an existing native humanoid scene and
Action without saving it. It frames the entire sequence with one fixed camera,
uses CPU Cycles with two threads, and checks that the source scene hash stayed
unchanged. Run Blender through the existing `scripts/heavy_resource.py` lease;
do not nest wrappers or overlap another heavy job.

Then assemble the render manifest with the existing locked Python:

```powershell
& .\.venv\Scripts\python.exe scripts/make_preview_gif.py `
  --manifest artifacts/example/preview-manifest.json `
  --clip SAVED_ACTION_NAME --title 'Character - move' `
  --output artifacts/example/move.gif
```

The assembler adds labels and a shared GIF palette. It does not invent poses,
effects or physics. Its contact sheet and provenance JSON are saved beside
the GIF. Character-specific rendering helpers should continue to handle native
binary playback and display-part visibility where those differ from a saved
humanoid Action.
