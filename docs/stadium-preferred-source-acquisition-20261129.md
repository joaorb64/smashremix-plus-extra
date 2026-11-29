# Preferred Stadium source candidates acquired — November29

Four ordinary downloadable source candidates are staged separately under
`artifacts/incoming/stadium-preferred-20261129/`. The current supplied X/Y
Gyarados male/female and WiiU Dragonite, recovered rigs, all animation/fit/native
candidates and their positive/negative evidence remain unchanged. Nothing has
been selected, fitted, bound, exported or installed from these new files.

## Provenance and actual inventory

The provider's actual pages were consulted before download:
[Stadium Gyarados](https://www.nostalgia64.com/assets/pokemon-stadium/models/130-gyarados/),
[Stadium Dragonite](https://www.nostalgia64.com/assets/pokemon-stadium/models/149-dragonite/),
[Stadium2 Gyarados](https://www.nostalgia64.com/assets/pokemon-stadium-2/models/130-gyarados/),
[Stadium2 Dragonite](https://www.nostalgia64.com/assets/pokemon-stadium-2/models/149-dragonite/).
Their public CDN links returned actual GLB2 data. No TMR403 request was repeated,
no authentication/challenge bypass, dependency install, ROM download/extraction,
Blender or native job was performed. Source pages/terms/HTTP receipts are saved.

| Declared game | Model | Actual bytes | Triangles | Position records* | Skin / weighted joints | Clips |
|---|---|---:|---:|---:|---:|---:|
| Pokémon Stadium | Gyarados |1726544|701|723|50 /46|7|
| Pokémon Stadium | Dragonite |1714132|679|909|41 /30|8|
| Pokémon Stadium2 | Gyarados |1558784|701|888|50 /46|6|
| Pokémon Stadium2 | Dragonite |1635940|679|1000|41 /30|7|

*Position records are summed primitive accessors, not a claim of unique welded
vertices. Actual GLB headers, JSON, indexed triangle counts, joint/weight
accessors and encoded-image dimensions/hashes were inspected. No model was
edited. Smaller polygon counts do not establish compatibility with own33/32
native rigs. Gyarados still has46 weighted source joints.

Raw GLB SHA256 values:

- Stadium Gyarados: `5b1067839ca9b2467e721d2cfc821932afe77f646aa05cd09d3c36c8b1c21a02`
- Stadium Dragonite: `78eb3accf4365043c8c7ca196eaa7cea56e8e04f3cd451436ffebda182a03d0e`
- Stadium2 Gyarados: `94742998cacc8d3ad89f508289ba92eac4a3387a368465b9f4bb746bd72148cc`
- Stadium2 Dragonite: `08efcbe36a8e33dc0dd70a170ba94b191b0c1a22a5075cc356afa9f8f19bb000`

The acquisition receipt isbd527f9b; additional nonmutating metadata inventory
is5dc8affd. Both Stadium2 CDN filenames include hashes matching their actual
bytes. Full direct URLs, response headers, provider metadata and all clip names
are retained in those local records.

## Important source uncertainty

These are fan-prepared conversions, not untouched native-ROM containers. The
[provider terms](https://www.nostalgia64.com/terms/) describe educational
availability; an original ripper or general redistribution license is not
identified on the inspected asset pages. Pokémon/game rights remain with their
respective Nintendo/Creatures/Game Freak owners. No additional license is
inferred from public downloadability.

Stadium1 GLBs identify a Nostalgia64 DSM3 converter, declare US Rev2, record
30Hz source timing and original bone-parent tables. Their bones are baked in
world space; texture-frame switching and additive semantics are unsupported.
The metadata's archive indices129/148 are provider claims, not independently
verified mappings for the earlier US1.0 decompilation bank.

Stadium2 GLBs identify a separate ROM converter. Their notes say callback
deformation and texture/material/visibility animation remain static, while
skeletal motion uses30Hz samples. Several embedded images have cropped/atlas
dimensions unlike simple N64 tile sizes. Original native palette/UV/callback
fidelity is therefore unproven. Clip labels such as “entrance / attack” are not
authoritative gameplay assignments. No gender/shiny variant equivalence is
presumed for the current supplied male/female X/Y work.

## Independent bundled-model lead

The public [Smidja2/STADIUM](https://github.com/Smidja2/STADIUM) repository
contains all151 model packs. Pinned commit
`dc4994cd76b18e4cb570e58b96d7780e66565908` supplies
`assets/stadium/130.dsm` (304476 bytes) and149.dsm (187664 bytes), both DSM3.
Only those two packs, README and unexecuted StadiumPack/StadiumRig Lua readers
were downloaded to a separate subfolder. No mod/tool was installed or run.

The author's reader says this personal pack was generated from their own
Stadium US1.0 ROM. Keep this distinct from Nostalgia64's Rev2 claim. Its
material/animation reader may preserve details omitted by GLB conversions;
that is a useful future inspection route, not a verified exporter or source
fidelity result. The inspected repository tree lists no license/ripper credit.

Earlier local inventories found only Smash/Remix ROMs. A fresh narrow inventory
of the named source/incoming roots again finds no Stadium input. The existing
pret Stadium/GS and Deftones Stadium2 extractor leads remain available for a
supplied matching source ROM; they were not installed or executed. Those
historical blockers remain truthful for raw-ROM extraction, while the newly
acquired converted candidates now permit original-view inspection.

## Next root-only original-view job

One scoped helper imports all four GLBs separately, preserving each original
file and every embedded image/clip/skin hierarchy. It uses the existing
four-view source-scout renderer, with evaluated Idle0 bounds and no shader or
texture rebinding. Explicit choice: the installed importer restores its first
`idle` clip; inspect frame0 at the provider30Hz clock. All other Actions and
NLA tracks remain present, with no source key edits or game60Hz retiming.

Each model receives front, side and two quarter views, a separate ignored
inspection blend, complete imported mesh/weights/UV/normal/rig/Action/material
and actual pixel inventory, encoded copies of every original embedded image,
and strict saved/read-back checks. Extra source-image reference datablocks
preserve unused texture frames without rebinding displayed materials. Source
and imported scene hashes are checked before/after rendering/readback.

Expected result is16 PNGs plus four source inventories/readbacks, not fit,
native, model/File, visual acceptance or source-switch authority. Root must
inspect original front/side appearances and conversion limitations before
choosing any further preferred-source study. The current XY/WiiU source sets
remain intact throughout. The exact root command, four-file hashes, installed
importer provenance and all unset review/native pins are in readiness.json.
