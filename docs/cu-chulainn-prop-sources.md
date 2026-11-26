# Cú Chulainn acquired prop sources

The actor remains the repository's original Irish-warrior interpretation. No
human game mesh was acquired. The official [SMITE character page](https://www.smitegame.com/gods/cu-chulainn/)
provided a reference but no downloadable mesh archive. A paid Ancient Warrior
listing was not purchased; the Fate spear result is a different adaptation and
was not used. This pass preserves the authored actor, original spear/shield,
native26 rest rig/profile, and original idle.

The props use actual acquired source geometry:

| Source | Acquired file | License and retained identity |
| --- | --- | --- |
| [Quaternius Farm Animals](https://opengameart.org/content/lowpoly-animated-farm-animal-pack), [official pack](https://quaternius.com/packs/farmanimal.html) | `Farm Animals by @Quaternius.zip`, actual `Blends/Horse.blend` | Included CC0 1.0 license; actual690-triangle brown horse,28-bone source rig and six source Actions |
| [Lotnik Horse-drawn carriage](https://opengameart.org/content/horse-drawn-carriage) | Actual `WOZ_0.blend` | Author page CC0; selected actual wheel/axle/platform/board surfaces |

The archive hashes and individual source files are pinned in
[prop-source-lock.json](../scripts/cu_chulainn/prop-source-lock.json). Downloads,
source archives, source PNGs and candidates remain ignored under
`artifacts/cu_chulainn/source_props/` and `artifacts/cu_chulainn/authoring/`.

The carriage contains two four-wheel utility wagons, not a two-wheel war
chariot. The source review excludes a clearly identified giant environment
plane from preview framing only. The fitted prop adapts selected actual wagon
wheel, axle and board surfaces into a two-wheel open platform with shafts and a
yoke. It is an authored adaptation, not an exact historical reconstruction.

Some legacy carriage image names/paths contain an invalid encoding byte and
the original wood images are unavailable. Image users and unresolved legacy
bindings are recorded in the source audit; zero node references are not
treated as proof that an image was unused. Original source files are never
resaved. The fitted cart has explicitly authored flat wood/bronze materials;
no recovered source wood pixels are claimed. Selected source mesh records are
extracted read-only, retaining exact vertices/faces, UV loops, material indices
and world matrices, then adapted from that pinned derivative. This avoids a
Blender library-catalog failure that decodes all legacy image IDs even when
only selected objects are requested.

The horses retain the actual same-archive material colors from `Horse.mtl`.
The source `Run` clip0–20 is retained, retimed to12native ticks on visible
copies, with a half-cycle stagger between horses. The original six source
Actions and original28-bone rig are retained as editable references. Visible
horse copies use a bounded actual-mesh reduction. Native export samples three
real evaluated phases at0/4/8; it adds no horse joints to the fighter profile.
Wheels have an original editable roll clip. No warrior game animation or
source chariot gallop motion is claimed.

The original spear remains exact. A charge-only longer lance uses its same
authored source faces, weights and materials with axial factor1.25, so the
strong leading blade clears the actual horse surfaces. The Crúadín sword is
an original double-edged interpretation, not an acquired game prop.

The coordinator inspected source front/side images, both original wagon
variants, and fitted `vehicle-v3` front/side/three-quarter images and mounted
motion. The actual37-frame fitted-source audit found both weighted boot soles
about3–4mm above the platform and the lance tip at least0.277m ahead of the
leading deformed horse surfaces. Original warrior/spear/shield geometry, rest
rig and idle checks passed. This is source/fit review; packed native coverage,
runtime callbacks and manual gameplay are separate gates.

Read-only entry points are [inspect_prop_sources.py](../scripts/cu_chulainn/inspect_prop_sources.py),
[extract_carriage_parts.py](../scripts/cu_chulainn/extract_carriage_parts.py),
[author_vehicle.py](../scripts/cu_chulainn/author_vehicle.py), and
[render_vehicle_fit.py](../scripts/cu_chulainn/render_vehicle_fit.py). All Blender
commands use `--disable-autoexec` and the existing shared heavy-resource lease.
