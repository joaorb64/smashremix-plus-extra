# Punch motion studies

November 26, 2026. These are **uninstalled motion proposals**. No A slot,
hitbox, damage, element, sound, physics or canonical Action has changed. The
remembered blue/ice anime punch remains inspiration supplied by the user;
no matching anime asset or ice/freeze behavior is claimed.

The studies use Gengar's exact installed Stadium 2 body, costume-0 pixels,
32-joint ABI and 161-clip editable library. The existing hands are three-pronged
paws; these studies do not replace them with a new closed-fist mesh. The source
has qualified shoulder/elbow/wrist Z hinges, so extending a punch also needs
a restrained body swivel. Source geometry, limb lengths and ghost float remain.

| Motion | Duration, 60 fps | Proposed contact | Slot/timing tradeoff |
| --- | --- | --- | --- |
| Installed jab 1 | 19 ticks | 4 | Quick existing timing; current ghost visual uses inherited Mewtwo move events. |
| Installed forward tilt | 32 ticks | 6 | Uses the same generic strike pose as the jab. |
| Single right-hand proposal | 24 ticks | 8 | Could replace forward tilt with a clearer windup and shorter recovery; using it as jab would require choosing slower startup or retiming the study. |
| Alternating right/left proposal | 36 ticks | 10, 22 | A two-beat forward tilt or jab follow-up; installing it would require selecting two actual hit windows. |

The existing 51-tick rapid jab has six pulses. It is not silently treated as a
two-hit move. The two new Actions retain separate windup, contact, follow-through
and return poses, and both endpoints join installed hover frame 0 exactly.

## Review and source evidence

The first saved studies (`v2`) were rejected during visual review: forward hand
centroid movement did not mean that the hand cleared Gengar's head/body outline.
A read-only Blender inspection found one renderable body, an enabled armature
modifier in POSE mode, and evaluated hand vertices matching the real packed
native hand cloud within 0.000103 native units. There was no static duplicate or
failed skinning. The right hand remained 12.8 units behind the body front at
single contact; the second left contact cleared it by only 2.0 units.

The revised ignored candidate is
`artifacts/gengar-punch-proposals-20261126/v3-outline/`. It extends the existing
elbow hinges within their qualified asymmetric ranges and uses body yaw ±40°.
The packed right-hand contact tip clears the entire body front by 71.12 native
units; the left clears by 62.81. Their hand centroids also clear it by 10.19 and
7.96. Side contact review found the extended native pointed hand readable. The
near-front flat palette still hides arm depth against the body, so the final
motion studies use a true approximately 40° view with white ambient illumination
and a separate dark camera backdrop, alongside the side palette reference. The
right contact is more foreshortened from that angle; the source's asymmetry and
short pointed paw remain explicit limits rather than being replaced for the
preview. Coordinator full-motion acceptance is pending.

| Preview | Side / source-palette study | Approximately 40° / lit approximation |
| --- | --- | --- |
| Single right hand | [GIF](../../artifacts/gengar-punch-proposals-20261126/v3-outline/single_right-side.gif) | [GIF](../../artifacts/gengar-punch-proposals-20261126/v3-outline/single_right-three-quarter-lit.gif) |
| Alternating hands | [GIF](../../artifacts/gengar-punch-proposals-20261126/v3-outline/alternating_rl-side.gif) | [GIF](../../artifacts/gengar-punch-proposals-20261126/v3-outline/alternating_rl-three-quarter-lit.gif) |
| Installed jab comparison | [GIF](../../artifacts/gengar-punch-proposals-20261126/v3-outline/jab_1-side.gif) | [GIF](../../artifacts/gengar-punch-proposals-20261126/v3-outline/jab_1-three-quarter-lit.gif) |
| Exact contact comparison | [PNG](../../artifacts/gengar-punch-proposals-20261126/v3-outline/contact-comparison-side.png) | [PNG](../../artifacts/gengar-punch-proposals-20261126/v3-outline/contact-comparison-three-quarter-lit.png) |

Each view uses one fixed camera across both proposals and the exact installed
jab/tilt. The 60 rendered source frames per view sample native 60-fps poses every
two ticks, including exact contacts/endpoints. GIF time is rounded to 10 ms with
a 450-ms rest pause; the punch durations themselves are 400 and 600 ms.
These are offline motion studies, **not game footage**. All eight GIF hashes,
durations and the final unchanged 262-file source snapshot pass
`final-offline-audit.json`.

`proposals.json` pins all 262 protected installed source/export files. The
matched library SHA-256 is
`6f78bf9047001251570772eb5a2196a62e9eaec3f3df05849b3d365ef796c95c`.
Authoring saves a fresh ignored `gengar-punch-proposals.blend`, preserving every
existing Action's curves/handles, mesh/UV/weights and rest rig. The new native
pose bins remain ignored and have no resource or move bindings. `authoring.json`
records the saved candidate hash and all original Action fingerprints.
The saved candidate SHA-256 is
`f387f4012be49f4099f250027ed4ad18da32d262e00ee215200cecaa6f35ba91`;
all **184** existing Actions, including the 161-clip library, are retained.

The light decoded audit checks every frame, constant limb translations and arm
scales, qualified rotations and exact hover joins. Actual installed cap centers
remain within 0.538 native units, matching the baseline; this measures pivot
contact rather than proving welded skin rims. Render/inspection additionally
compare the saved Action and evaluated hand mesh against packed native poses.

Flat source-palette reference images are separate from lit-material and colored
owner diagnostics. The source native display retains lighting, so the flat
palette images are not claimed to reproduce the game's complete lighting.
Diagnostic cyan/magenta marks only identify existing arm ownership; they are
not proposed elemental effects. No emulator result is claimed.

Reproduce with `scripts/gengar_punch_proposals.py`: `prepare` creates a fresh
ignored directory, `audit` checks packed motion, `author` saves the editable
copy, `inspect` measures evaluated vertices/visibility, `render` generates fixed
side/three-quarter frames, and `assemble` creates labeled GIFs/contact sheets.
Author/inspect/render must run through the existing heavy-resource lease with
the locked Blender and two threads. No dependency installation is required.

Keep slot, timing and elemental decisions open until the motion alternatives
are reviewed. A restrained next installation choice would be the single punch
as forward tilt, retaining the quick jab; the two-fist study is a separate
two-window alternative. That is a recommendation, not an accepted moveset.
The installed gameplay remains the current accepted checkpoint.
