# Dennis Rodman — NBA Hangtime first pass

This package combines **genuine photographed Hangtime head textures** with a
**newly authored basketball body** on the unchanged native26 Captain skeleton.
It is not an extracted Hangtime 3D model. Neutral B now throws an owned native
basketball from a chest pass; Up B performs an exaggerated rising dunk with a
real downward ball slam and helpless recovery. Other combat remains inherited.
Rebounds, fire effects, attacks, taunt and authentic audio still need passes.

## Source and editable assets

- `rodman.blend` is the canonical editable source, including packed head and
  uniform textures, original lean athlete geometry, shoes and native rigid skin.
  Export reads this scene without recreating it or saving changes.
- Original head records come from Midway's archived
  [NBA Hangtime source](https://github.com/historicalsource/nba-hangtime/tree/7748fbae7bd695bc2316f48f08a3e2b848842850),
  revision `7748fbae7bd695bc2316f48f08a3e2b848842850`, `IMG/HDS9.IMG`.
  The exact shipping arcade revision is not established. This is not claimed
  to be the Nintendo 64/SNES port. Midway is the source game developer;
  historicalsource preserves the archive, rather than being a claimed model
  artist/ripper. No source mesh or skeletal animation exists in this package.
- `textures/head_reference/` preserves all 25 named head/color records at their
  original decoded dimensions and RGBA pixels. `RODMAN0` is a blank sentinel.
  Blue, green, black, orange, pink, red, white and yellow options are preserved
  as references; selectable hair costumes are not implemented yet.
- Applied photographed views are `RODCLR2` (front/green), `RODMAN3` (side) and
  `RODMAN1` (back). Native 32x64 derivatives extend silhouette pixels into the
  unused sprite background and resize nearest. This prevents transparent holes
  through the original 3D head. `textures/head-source.json` records exact source
  dimensions, palettes, pixel hashes and transformations.
- Bulls lettering/91 jersey texture, body, hair cap, shorts, shoes and fit are
  new work. [PLYRAT.ASM](https://github.com/historicalsource/nba-hangtime/blob/7748fbae7bd695bc2316f48f08a3e2b848842850/SRC/PLYRAT.ASM#L728-L741)
  assigns Rodman to Chicago with Chicago uniform palettes. The Bulls' own
  [Rodman history article](https://www.nba.com/bulls/dennis-rodman-feels-love-return-uc.html)
  confirms his Chicago number 91. The original lettering is an approximation,
  not an extracted arcade uniform or final typography.
- `profile.json` fixes the native rig contract. `animation_sources.json`
  distinguishes inherited gameplay from the offline `RODMAN_ARTICULATION_CHECK`
  source Action. Diagnostic poses are not installed as gameplay animation.
  Owned idle/pass/dunk/helpless/landing Actions were added without changing the
  original body, head pixels, native rest rig or diagnostic Action.
- `main.bin`, `character.bin`, dependency lists and `source-manifest.json` are
  one matched export. The package-specific Falcon resource hooks keep inherited
  effects selecting loaded native resources. The basketball is separately
  authored editable geometry with an original packed32x32 orange/seam texture.

## Reproduce

Use the existing locked environment; do not install dependencies. Fetch raw
source only when needed with `.venv/Scripts/python.exe scripts/rodman/fetch_sources.py`.
The pin and hashes are `scripts/rodman/source-lock.json`. The bounded decoder in
`scripts/rodman/decode_heads.py` follows the published
[IMG header/palette layout](https://github.com/tinktinp/img-viewer/blob/623108ee0dda83b3a794b01f2d074ffb22702382/packages/image-viewer/src/parse-image-header.ts)
without executing downloaded software. Raw source containers stay ignored in
`artifacts/rodman/source/`.

For normal export/build run `scripts/build-rodman.ps1`, or `-SkipExport` to
compile this matched pair. For explicit first-time source creation only, use
the existing resource helper around `scripts/rodman_pipeline.py --create`;
existing authored scenes are refused. Never nest resource wrappers or run two
characters' builds together. Scope is `--single_character Rodman`.

## Acceptance and next pass

Neutral B's reversible default is a34tick chest pass, held ball from2until12,
9damage,35degree knockback, initial velocity55forward/10up. Up B launches once
at7with16forward/84up, releases a12damage/270degree ball at20with18forward/70down,
then enters native helpless at42. The owned landing clip has12source frames at
0.6speed, giving20ticks of special landing. Up B commits remaining jumps and
uses native floor/ledge handling; it does not capture an opponent or reset recovery.

Both physical ball variants shield/reflect, cannot be absorbed, use0.75gravity
with95terminal downward speed, and expire within75ticks. Stage contact ends the
ball; automatic bounces/rebounds are a subsequent pass. Actual saved sphere/UV/
RGBA16 texture bytes generate the resident projectile. The held hand variant
appears only before release and the original hand display restores in the same
draw call, including interrupted moves and character reuse.

Saved Actions use original curves and named markers. Archived Hangtime dunk
sequence code supplies staging reference; no archived source3D rig/motion is
claimed. Normal exports read the saved scene and preserve the entire matched
move/animation/model/projectile set. `scripts/rodman_pipeline.py --author-signatures`
is the explicit one-time fresh-candidate authoring option, not a routine refit.

The source preview and offline checks do not establish gameplay acceptance.
The user still needs to select/spawn Rodman and check movement, jump/fall/landing,
shield/hurt, basic attacks, inherited specials, grabs/throws, KO/respawn and
costume selection. Actor voice/crowd are muted placeholders; name/menu/stock
art, announcer, entrance/victory and actual hair costumes need presentation work.

The initial body is visibly angular at shoulders, limbs, hands and torso panel;
anatomy, joint seams, uniform lettering and the photographed-head side seams
need a later visual pass. Preserve a natural athlete silhouette while refining.
Continue with rebound/Down B, basketball-oriented A attacks/throws, movement
refinement, fire-style presentation and iconic taunt/audio. Source dunk
sequences are references, not imported native animations. Smash 64 has neutral/
up/down specials and no side-special.

See `docs/rodman-validation.md` for the exact current compiled candidate and
pending manual gates.
