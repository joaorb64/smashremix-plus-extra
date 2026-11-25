# Dennis Rodman — NBA Hangtime first pass

This package combines **genuine photographed Hangtime head textures** with a
**newly authored basketball body** on the unchanged native26 Captain skeleton.
It is not an extracted Hangtime 3D model. Combat and gameplay animation are the
inherited native baseline. Basketball handling, dunks, rebounds, fire effects,
taunt and authentic audio are still pending.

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
- `main.bin`, `character.bin`, dependency lists and `source-manifest.json` are
  one matched export. The package-specific Falcon resource hooks keep inherited
  effects selecting loaded native resources; they add no basketball mechanics.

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

The source preview and offline checks do not establish gameplay acceptance.
The user still needs to select/spawn Rodman and check movement, jump/fall/landing,
shield/hurt, basic attacks, inherited specials, grabs/throws, KO/respawn and
costume selection. Actor voice/crowd are muted placeholders; name/menu/stock
art, announcer, entrance/victory and actual hair costumes need presentation work.

The initial body is visibly angular at shoulders, limbs, hands and torso panel;
anatomy, joint seams, uniform lettering and the photographed-head side seams
need a later visual pass. Preserve a natural athlete silhouette while refining.
Then add basketball handling and readable exaggerated dunk/rebound animations,
with actual ball release/contact timing, followed by fire-style presentation
and iconic taunt/audio. Source dunk sequences are references, not imported
native animations. Smash 64 has neutral/up/down specials and no side-special.

See `docs/rodman-validation.md` for the exact current compiled candidate and
pending manual gates.
