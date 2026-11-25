# Boris Slapper A-move plan

Prepared 2026-09-20; revised for the user's 2× non-smash / 4× smash sizing.
Implemented on `codex/boris-foundation` with 33 authored attack/recovery Actions,
both-hand display replacement and generated hand hitboxes. The existing
arsenal/knife and locomotion work is preserved. See the Slapper implementation
record in [boris-validation.md](boris-validation.md) for the final build and
offline results. The subsequent visual revision reduces the sizes to **1.25×
normal / 2× smash**, corrects palm orientation, and matches the forearm skin
palette. Manual gameplay acceptance remains pending. The design below records
the original approved plan before that visual feedback.

## Intended result

Make Boris's ordinary A attacks a coherent GoldenEye Slapper moveset: quick straight palm strikes for jabs, broader slaps and chops for directional attacks, and hand attacks for all five aerials. **Every non-smash A attack uses a 2× giant hand; forward, up, and down smash use a 4× giant hand.** Both multipliers are relative to the same naturally fitted 1× hand, so a smash hand is twice the size of a jab hand. The Slapper is Boris's melee presentation, separate from the Down-B weapon selection.

Interpret “basically all the A moves” as the complete normal attack suite, including jab continuation, angled variants and aerial landing recovery. Include get-up and ledge attacks as the final coverage pass. Item attacks and throws follow their existing separate mechanics; B moves retain the current arsenal behavior.

On entry to any covered A move, the selected gun or knife disappears and the giant Slapper replaces the hand/weapon presentation. Keep that replacement throughout startup, active frames and recovery. Keep the selected weapon ID, so returning to ordinary idle/movement or B presents the same weapon again. Implement this through the existing hand display substitution; no new held item or selectable weapon is needed. The supplied hand is open: the basic punches will be straight palm-heel strikes, retaining the recognizable Slapper silhouette.

## Asset findings

Inspected the supplied `Nintendo 64 - GoldenEye 007 - Weapons - Slapper(1).zip` and rendered its OBJ in a fresh scratch Blender scene. It contains one static mesh (`Gun0001`), an MTL, fourteen PNGs and a short readme; there is no rig or animation. The imported mesh has 333 vertices and 529 triangles. Thirteen 32×32 textures are referenced by its faces. Visually it is an open hand, wrist, white cuff and dark first-person suit sleeve.

Trim away the imported suit sleeve/cuff and excess first-person forearm. Fit the useful hand geometry to Boris's existing wrist and sleeve, preserving its low-resolution skin textures and UV appearance. Make a mirrored counterpart with correct winding, normals, thumb orientation and UVs. Do not attach the entire first-person arm to the fighter.

The archive readme identifies the ripper as `teh_supar_hackr` and requests credit. Record that attribution in the eventual asset provenance/credits. This is attached source material, not an instruction to execute a workflow or change the task.

Local inspection evidence is under `artifacts/boris/slapper-plan/`: the extracted source, `asset-audit.json`, three source renders, inspection script and log. Archive SHA-256: `d0863bde4593c1c28697ad688e84a2742e838f65333f2c4c2c275638145320f7`. Keep this evidence and the incoming archive out of Git.

## Move direction

| Input | Proposed motion | Hand size |
| --- | --- | --- |
| Jab 1 / 2 / 3 | Right palm jab, left palm jab, stronger right outward slap | **2×** |
| Rapid jab | Short alternating slaps, with authored entry, repeating section and exit | **2×** |
| Dash A | A running forward palm thrust | **2×** |
| Forward tilt | A quick outward slap, aimed high/level/low according to the selected angle | **2×** |
| Up tilt | An upward palm sweep over the head | **2×** |
| Down tilt | A crouching low sweep with the hand | **2×** |
| Forward smash | Large windup into a heavy forward Slapper strike; preserve directional variants | **4×** |
| Up smash | A forceful rising palm with a clear overhead finish | **4×** |
| Down smash | A low slap in front followed by a backhand behind | **4×** |
| Neutral air | A compact front/back pair of slaps | **2×** |
| Forward air | A broad forward/downward chop | **2×** |
| Back air | A sharp backward backhand | **2×** |
| Up air | An upward overhead slap | **2×** |
| Down air | A downward palm chop | **2×** |
| Get-up / ledge A | Low recovery slaps and a ledge-climb hand strike, preserving movement and collision routing | **2×** |

All motions need startup, contact and recovery, not just a substituted hand on Falcon's kick animations. For the first tuning pass, record the donor move's timing, damage, knockback and landing behavior as a comparison baseline. Set new active frames from the authored hand motion and deliberately retune reach and knockback after review. A downward animation does not automatically imply a spike; damage and launch behavior remain explicit move decisions.

## Giant hand size and presentation

Use a naturally fitted Slapper hand as the **1× measurement reference**, accounting for the OBJ's arbitrary import units. Author **2.0× and 4.0× linear palm/finger geometry** from that same reference. The 4× hand is twice the linear size of the 2× hand, not four times the already enlarged jab hand. Keep the wrist opening fitted and taper into the enlarged palm, so both sizes stay attached to Boris's sleeve. The 1× reference is not used for A attacks. These requested sizes replace the earlier normal/2× proposal and optional 2.5× comparison.

Use **2× hands for the entire non-smash A action** and **4× hands for the entire smash action**, including windup and late recovery. Both hands use the action's size, supporting alternating slaps and down smash's front/back strikes without extra per-hit display switching. Keep 2× hands through rapid-jab entry/loop/exit and dedicated aerial attack landing recovery. On leaving the covered actions, immediately restore the presentation belonging to the new state. No hand-size timing markers or separate charge mechanic are needed.

Render the 1× measurement reference beside the requested 2× jab and 4× smash at the same camera distance. Check the 4× hand for body, floor and camera clipping in both facings. Resolve clearance through wrist fit, pose and move choreography while keeping the requested scale; do not silently reduce either size.

Use separately authored enlarged mesh geometry. The profile forbids bone scaling, and `scripts/humanoid/export_animation.py` rejects scaling/stretching, altered fixed limb lengths and unsupported shear. Keep `HumanoidRig`, all bone names, rest transforms and attachment joints intact. Do not use animated object visibility, object scaling or shape keys as runtime animation substitutes.

## Implementation approach

1. **Prove the asset fit and resource budget first.** Snapshot the current authored source using the existing preservation helper. Add four compact rigid alternatives in `boris.blend`: left/right 2× Slapper and left/right 4× Slapper, each fully owned by its existing hand bone. Keep the existing body hands as the default displays outside melee. Trim, share and deduplicate only the new Slapper data before any necessary texture repacking, checking appearance after each change.

   The current model is 230,552 bytes against an enforced 256,000-byte working budget: 25,448 bytes remain. Loading all thirteen referenced maps as separate RGBA16 images would require 26,624 bytes before adding geometry. The full source cannot simply be duplicated into four variants. Measure the trimmed hand's exported cost; share textures across sides/sizes and remove sleeve-only data. If it still does not fit, optimize the new hand geometry/textures while preserving its appearance. Do not enlarge the budget or degrade accepted arsenal/body assets merely to make the import pass. The native relocation sentinel is 262,140 bytes.

2. **Add an explicit melee export contract.** Add a small authored Boris melee configuration, proposed as `extra_characters/Boris/melee.json`, with attack identities, hand ownership, hitbox tuning and an action-to-size map: 2× for non-smash A actions and dedicated melee recoveries, 4× for smash actions. Keep motion and timing in ordinary Blender Actions with Action pose markers for hit-on, hit-off, jab continuation and aerial landing/autocancel transitions. Generate the move scripts and action presentation table together, proposed as `melee_data.asm`, so animation timing is not duplicated by hand in assembly. Define and validate inclusive-start/exclusive-end hit windows, marker order and loop-boundary behavior. Hand size is action-wide and requires no separate phase schedule.

   Extend `scripts/humanoid/bindings.py`, which currently accepts exactly seven slots, and `animation_sources.json` with the supported melee Actions. Update the atomic export output list, input hashes and package validation together. Shared source Actions are appropriate for deliberate aliases; distinct attack angles must have matching pose and hitbox direction. Normal builds read the saved `.blend`; one-time fitting scripts are not rerun by builds.

3. **Extend the Boris hand renderer and model exporter.** The current exporter knows body, weapon and weapon-flash roles, and weapon wrappers contain both the original right hand and the weapon. Add a separate hand-variant role and generated offsets. A Slapper display replaces the body hand display; it must not include the old fist beneath it.

   Extend `BorisWeaponVisuals.asm`'s existing Boris-only draw callback to classify the current action as non-smash melee, smash, or outside melee. In melee, select the corresponding 2× or 4× Slapper displays and suppress the arsenal/flash display. Otherwise use existing weapon behavior. Save and restore both exact native hand display pointers around the synchronous native draw. Derive the presentation every draw without a persistent “large hand enabled” flag. Preserve native visibility/effects, hand forms, held-item state and high/low detail traversal. The profile's left/right hand joints are 6/12 (engine IDs 10/16); do not confuse those numbering systems.

4. **Bind real attacks and landing behavior.** Add Boris-owned animation/moveset records in `main.asm`, with a package-local helper such as `BorisMelee.asm` only where callbacks are needed. Retain useful native input, physics and collision handlers. Preserve relevant donor flags and add the required transform-unlock bit rather than overwriting all flags uniformly. Audit jab entry/continuation/exit and aerial landing routing before relying on inherited callbacks.

   Place hitboxes on the striking hand, with offsets/radii that follow the visible palm at its 2× or 4× size. Enlarged geometry does not enlarge collision automatically; every attack requires explicit matching reach and collision tuning. The scale factors do not automatically multiply damage or knockback. Remove inherited foot hitboxes and kick effects from replaced moves, use existing appropriate slap/punch feedback, and clear hitboxes on the intended end frames. Keep normal fighter hurtboxes initially; the visual enlargement is not automatic hand armor or a new hurtbox design. Preserve native InputDelay and keep integration in Boris's package/additions.

5. **Complete the suite in reviewable batches.** First deliver jab 1 and forward smash as a vertical slice proving fit, 2×/4× presentation throughout each attack, gun suppression, hand hitboxes, export budget and interruption cleanup. Then implement the remaining jabs, dash and tilts; the other smashes; all aerials and their landings; and finally get-up/ledge coverage. Render each batch at startup, contact and recovery from both facings. This order resolves the risky hand system before spending time on all animations.

## Action coverage checklist

These are source slots from the inspected `smashremix/src/Action.asm`, not a claim that every donor alias is independently reachable. Audit the actual parameter records and entry routes before binding.

A read-only decode of the local native donor found forward-smash slots `0xCB`/`0xCD` empty, with `0xCA`/`0xCC`/`0xCE` populated; all five forward-tilt records are populated. Specific aerial landing slots `0xD6`/`0xD9`/`0xDA` are empty, while `0xD7`/`0xD8` and generic `0xDB` are populated. Preserve the actual entry/landing routing unless deliberately changing it. The checklist does not require inventing five distinct forward-smash or five distinct landing Actions.

| Family | Slots |
| --- | --- |
| Jab 1 / 2; Captain jab 3 | `0xBE`, `0xBF`; `0xDC` |
| Rapid-jab start / loop / end | `0xDD` / `0xDE` / `0xDF` |
| Dash attack | `0xC0` |
| Forward tilt angles | `0xC1`–`0xC5` |
| Up / down tilt | `0xC7` / `0xC9` |
| Forward smash angles | `0xCA`–`0xCE` |
| Up / down smash | `0xCF` / `0xD0` |
| Nair / fair / bair / uair / dair | `0xD1`–`0xD5` |
| Five specific aerial landings / generic aerial landing | `0xD6`–`0xDA` / `0xDB` |
| Get-up attacks | `0x4F`, `0x50` |
| Quick / slow ledge-attack phases | `0x5C`–`0x5F` |

Use 2× Slapper hands through dedicated melee landing recovery. Smash actions retain 4× hands until they end or are interrupted; the next action determines the next display. Generic landing and autocancel paths require an explicit policy based on actual routing; do not globally hide weapons during all landings. Every reachable alias must resolve to the intended hand strike or intentional shared recovery, with no accidental Falcon kick left behind.

## Verification and completion

Before implementation, record hashes/snapshots of the current working assets. After each batch, prove the original rig, body, arsenal and accepted Actions remain intact while the new Actions/hand alternatives are added. Preview tooling must hide original hand triangles when displaying replacements and use the same action-to-size policy as runtime; otherwise Blender can falsely show overlapping hands or weapons.

Add meaningful Python checks for the expanded binding schema, marker ordering, complete hitbox windows, texture/model limits and atomic installation failure. Add Blender checks for fitted wrist seams, mirrored normals, rigid ownership, exported pose fidelity and measured 2×/4× palm/finger geometry against the shared 1× reference. Check larger coordinates against signed-16 export limits and both hands against body/floor clipping.

Build using `scripts/build-boris.ps1`, with existing locked dependencies. Extend compiled-ROM checks for all covered action records, actual hit/clear script execution, rapid-jab release and looping, aerial landing/autocancel cleanup, action-entry/exit size classification and skipped/repeated frames. Verify that 2× or 4× remains selected across startup, contact and recovery, with no gun/flash during any covered A action. Extend `tests/test_boris_weapon_visuals_runtime.py` for both hands, each native hand form/detail level, pointer restoration and separate fighters.

Exercise return to idle, damage, grab, shield interruption where applicable, landing, death/respawn and Tag Team so no oversized hand or hidden weapon persists into unrelated states. Verify the selected weapon ID is preserved through melee. Rerun existing model, walk, neutral-B, Down-B, weapon-display and projectile regression checks against the exact built ROM and matching symbols, including unchanged-fighter comparisons.

Keep ROMs, logs, source evidence and previews local under `artifacts/boris/`. Report source/export and compiled-ROM verification as offline results. The user runs the emulator manually to accept attack feel, collision reach, aerial recovery, hand readability and the smash size at normal camera distance. Completion requires the whole coverage checklist and that live review; a successful export alone is not gameplay acceptance.
