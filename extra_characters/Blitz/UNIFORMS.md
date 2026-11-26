# Four NFL Blitz team uniforms

The four requested teams are saved material sets in `blitz.blend`, using the
same authored body, native26 rig, 86 Actions and fitted UVs. These are actual
archived **NFL Blitz 2000 arcade** home HLOD atlas pixels, adapted to the
existing Smash package. They are not extracted N64 uniforms or 2026 replicas.
The source keeps its own light pants and simplified details; the 49ers' gold
helmet/red jersey are retained without painting modern pants.

| Costume | Team | Source atlas | Readable identity |
| --- | --- | --- | --- |
| 0 / C-up | Chicago Bears | `BEAHLOD.wms` | Navy/orange, dark helmet |
| 1 / C-right | Miami Dolphins | `DOLHLOD.wms` | Aqua/orange, white helmet |
| 2 / C-down | San Francisco 49ers | `FORHLOD.wms` | Red, gold helmet |
| 3 / C-left | Dallas Cowboys | `COWHLOD.wms` | White/blue, silver helmet |

The source is [historicalsource/nflblitz2000 at pinned revision
89f840d58d152a2a9f230cb8d0cdffbd554c8ded](https://github.com/historicalsource/nflblitz2000/tree/89f840d58d152a2a9f230cb8d0cdffbd554c8ded/img3d).
[Its TeamData source](https://github.com/historicalsource/nflblitz2000/blob/89f840d58d152a2a9f230cb8d0cdffbd554c8ded/teamdata.c)
identifies DOL as Miami, FOR as San Francisco and COW as Dallas.
`uniform_sources.json` records exact URLs, byte counts and SHA-256 values;
`scripts/blitz/source-lock.json` adds the three new atlases to the explicit
fetcher. Raw WMS files and prepared PNGs stay in ignored artifacts.

Official visual references checked for recognizable team colors:
[Bears navy/orange](https://www.chicagobears.com/news/bears-unveil-rivalries-uniform),
[Dolphins aqua/orange](https://www.miamidolphins.com/news/uniforms-historically-modern),
[49ers classic red](https://www.49ers.com/news/49ers-reveal-uniform-schedule-for-the-2026-season-throwback-rivalry-black-jersey)
and [Cowboys silver helmet history](https://www.dallascowboys.com/news/cowboys-unveil-alternate-helmet-for-2022-season).
These establish team identity; the archived game atlases supply the actual
costume pixels. No source author or modern-uniform provenance is invented.

## Source and native resources

The scene stores four mappings in `blitz_uniform_sets`. Twelve original
uniform surfaces map to packed team materials. Default Bears `character.bin`
remains byte-identical. Skin, shoes, football, mesh positions, UVs, rigid
weights, rest transforms, Actions and markers are preserved. The authoring
command checks those fingerprints before saving.

`uniforms.bin` is a 203,776-byte immutable file6 resource with 147 internal
and 291 model-dependency relocations. Its variants share every canonical
native vertex/UV/draw command. Each 64x32 RGBA16 tile fits 4KiB TMEM. Main adds
one resident dependency at attributes+0x348. Resource, reqlists, metadata and
marker constants export/install with the matched model/move/animation set.

The package renderer selects only the current actor's DObj display pointers;
shared textures/resources stay immutable. The held-football display calls
that costume's own hand, then unchanged ball geometry, during the saved
Neutral-B show/release window. Interruption restores the ordinary hand.
CSS and battle use the same selector. Missing/invalid resources make no
pointer writes; invalid costumes fall back to Bears.

C-button defaults select 0/1/2/3. Red/blue/green teams use 49ers/Bears/Dolphins;
yellow uses the gold-helmet 49ers. All routes stay inside the four-entry stock
palette array. Four 8x10 helmet stock icons share the same CI4 texel shape and
matching palettes. Routine identity generation retains all four team choices.

## Verification and review

Independent tests decode each team's native draws, relocation chains, held
hand links and stock shape. Assembled-selector tests cover all costumes, two
actors, invalid costumes, ground/air prop timing, interruption, missing
resources/joints and integer/FPU preservation. The actual-addition fixture
checks Blitz alone and both orders of optional Gengar dispatch with real
branch delay slots. The ROM auditor checks file6 residency, textures, costume
routes, all four compiled stock palettes and renderer dispatch.

All four source atlases and fitted front/side variants were inspected.
Lineup: `artifacts/blitz/uniforms-20261126/lineup/team-uniform-lineup.png`.
That folder retains source geometry/Action fingerprints and the 78-file exact
native-output comparison. Renders and offline instruction tests do not
establish gameplay acceptance.

Manual checks remain: all four C-button/cycled costumes and stock icons; two
differently dressed fighters; throw/catch/tackle and interruption; damage,
KO/respawn, CSS costume changes, team mode and Tag Team residency. The user
operates the emulator.

The final scoped candidate passes all ten verification groups, including 77
injected resources, 73 animations, all four stock palettes/costume routes,
18 captured compiled gameplay checks and the actor-uniform selector checks.
Source scene and InputDelay are unchanged. The audit follows the stock palette
array's character-resource dependency and reads body scale through the compiled
FTData attributes pointer; the initial verifier's assumptions were corrected
without changing the ROM or relaxing trajectory bounds.

Candidate: `artifacts/blitz/builds/20261126-144757-675-Blitz/Blitz.z64`.
Current scoped fighter ID: `0x4D`.
SHA-256: `54535be84b14e935d10a7fd385665db543ae0b443cd566f8f4301ac398c88919`.
Final CIC6103: `FFCC818B 8285117C`.
Complete proof/logs: `artifacts/blitz/uniforms-20261126/validation-final/`.
Earlier failed audit logs remain in `validation/`; no live acceptance is claimed.
