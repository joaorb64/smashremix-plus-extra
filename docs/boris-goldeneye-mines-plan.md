# Boris GoldenEye mines — feasibility and implementation plan

Prepared 2026-09-20. **Plan only: neither mine is implemented or authorized for implementation by this document.** The throwing knife is implemented and offline-validated in `artifacts/boris/builds/20260920-155319-105-Boris/Boris.z64`; live gameplay acceptance remains pending. Read the current root `AGENTS.md`, Boris README and latest `docs/boris-validation.md` before a future implementation. Line references below describe the sources inspected on this date; resolve the named routines again if files move.

## Recommendation

Both weapons are feasible, but they are a separate, medium-scope feature. A remote mine requires persistent ownership, a placed item, an explosion and reliable cleanup; it is substantially more work than another projectile skin. Once those parts work, proximity detection is a smaller addition. Implement **remote mines first, then proximity mines on the same item implementation**, with the gates below. There is no reason to skip them solely because of the input mechanic: Peppy already demonstrates second-activation detonation. Skip or defer them if safe item ownership, resource loading or cleanup requires invasive shared-engine changes.

Use a short toss that settles and attaches to the first floor or slope. Ground and air B share this behavior. Wall, ceiling and fighter attachment are outside the first version. This is a concrete, simpler interpretation of the requested “throws them or places them or whatever.” Moving-floor support and falling when a supporting platform disappears remain required, because ordinary stages exercise those cases.

Keep stable IDs 0–8, `throwing_knife` at 9, then append:

| ID | Registry key | B while none exists | B while one exists |
| --- | --- | --- | --- |
| 10 | `remote_mine` | Toss one mine. | Detonate that owner's remote mine, including during flight. |
| 11 | `proximity_mine` | Toss one mine. | Consume the activation quietly; do not create, replace or detonate another. |

Allow one remote and one proximity mine per fighter, at most eight mines in a four-player match. Switching weapons leaves deployed mines active. To detonate a remote after switching, select remote mines again and press B. B with another weapon keeps its normal behavior. Death, respawn, character replacement/Tag Team and scene reset disarm old mines without an explosion. No ammunition, pickup, reloading, remote watch model, damageable mines, reflection, absorption, chain reactions, special HUD, custom damage type or new actions are needed.

## What Peppy actually implements

Peppy is under `smashremix/src/Peppy`, not `extra_characters/Peppy`. His Down B is a bouncing, timed **Flashbang with remote second-activation detonation**. It is the correct precedent for the requested input behavior, though not a complete sticky-mine implementation.

| Evidence in this checkout | What it establishes |
| --- | --- |
| `smashremix/src/Peppy/PeppySpecial.asm:1416` (`PeppyDSP.initial_`), `:1460` (air initial) | Reads fighter `+0xADC` to choose a throw or detonate action. Uses move flag `+0x17C`, throw power `+0xB20` and frame count `+0xB28`. |
| Same file `:1504` (`main_`), `:1528`, `:1541` | Consumes the moveset flag, transforms the right-hand joint into world space with `0x800EDF24`, zeros depth, then spawns the Flashbang. Holding B increases throw strength. Boris can use fixed strength instead. |
| Same file `:1577`, `:1589`, `:1603` (`detonate_check`) | Ground and air detonation consume `+0x17C`, read an ITStruct pointer from fighter `+0xADC`, and shorten its `+0x2C0` fuse to three updates. A shorter existing fuse is left alone. |
| `smashremix/src/items/Flashbang.asm:43`, `:96`, `:103` | Item descriptor uses Peppy's slot-6 resource and native item constructor `0x8016E174`. This is an **ITStruct/item**, not Boris's WPStruct/projectile API. |
| Same file `:152`, `:158`, `:159` | Saves owner GObj in IT `+0x08`, ITStruct in fighter `+0xADC`, and **fighter struct** in IT `+0x1C4`. Team and port are copied at `:154`. |
| Same file `:422`, `:440`, `:474` | Flying collision bounces; a resting state uses native map checking. It does not attach a sticky mine to a wall. |
| Same file `:490`, `:507`, `:848` | Explosion completion and blast-zone cleanup clear the saved fighter's `+0xADC` using a raw back-pointer. These routines must not be copied into Boris. |
| Same file `:582`, `:592`, `:599`, `:619`, `:632`, `:649` | Explosion clears native ownership, has screen-flash/quake/sound behavior and uses a custom Flashbang stun damage element. These are not the requested mine effects. |

The flashbang's ordinary fuse is 250 updates (`Flashbang.asm:23`), so its second B accelerates an existing timer rather than managing a permanently inert remote charge. Its shared damage hooks are in `smashremix/src/Damage.asm:115` (graphics selection), `:218` (Flashbang dispatch) and `:462` (stun tuning); none needs changing for a normal Boris mine explosion. The hand/item models also come from Peppy's resources. Reusing those resources would not satisfy the requested GoldenEye appearance.

There is additional lifecycle risk in treating this as a drop-in template. `smashremix/src/TagTeam.asm:1368` walks the item list, reassigns IT owner `+0x08`, and conditionally rewrites `+0x1C4` **as a GObj pointer** at `:1386`; Flashbang's constructor actually stores a fighter-struct pointer there. Native destruction is not guaranteed to run its blast-zone callback. These facts justify an owned lifecycle contract, not a claim that Peppy is generally broken.

Read-only compiled evidence is retained at `artifacts/boris/mines-plan/peppy-compiled-audit.json`, reproduced with `.venv/Scripts/python.exe artifacts/boris/mines-plan/audit_peppy.py`. Six bounded detonation cases confirm the actual timer/flag behavior, and a cleanup fixture demonstrates that Flashbang's callback would overwrite a Boris selection of 8 with 0. The matching nine-weapon baseline is `artifacts/boris/builds/20260920-145901-993-Boris/{Boris.z64,symbols.log}`, ROM SHA256 `ba363860f2c2f0d26b2af93c55590fc6291322ae0b21ba73543b69ae638b48f4`. This is offline precedent verification, not evidence that new mines work, and not the final knife build.

## Native code worth adapting

The original motion-sensor bomb and Snake C4 supply useful item collision examples. Native references below are pinned to the [Smash 64 decompilation at commit 7a85d55](https://github.com/VetriTheRetri/ssb-decomp-re/tree/7a85d55c7d5bfb17b48447de948dc7406f7eedb9). Downloaded source identities/hashes are in `artifacts/boris/mines-plan/native-sources.json`.

| Reference | Reusable fact / restriction |
| --- | --- |
| `extra_characters/Snake/C4.asm:582`, `:596` | `0x80173E58` checks map collision with an owned attach callback. This is a candidate collision path, not permission to reuse the whole C4 implementation. |
| Same file `:692` (`attach_floor`), `:698`, `:723` | Calls `0x80176708` for surface orientation; uses owned state initialization and `0x80173F54` for ground kinetic state. Snake's fighter attachment and special `+0x350/+0x354` state are unnecessary. |
| [itmsbomb.c:274](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/itcommon/itmsbomb.c#L274) | `itMSBombAttachedUpdateSurface` derives an angle and attached line ID from collision normals. Reuse only after proving the floor-only callback supplies the expected mask. |
| [itprocess.c:155](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/itprocess.c#L155) | The item process applies a valid attached line's movement. Native attachment fields can support moving platforms without a custom stage hook. |
| [itmsbomb.c:405](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/itcommon/itmsbomb.c#L405) | The stock sensor computes fighter-center distance after an arming delay. It does not filter owner/team here and does not break after a trigger. Use the geometry idea with explicit eligibility and a single transition. |
| [itmsbomb.c:315](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/itcommon/itmsbomb.c#L315), `:496` | Native attached/detached initialization clears ownership and assumes a particular DObj hierarchy. Do not call these whole initializers with a new single-mesh resource. |
| [itmain.c:240](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/itmain.c#L240) | `0x8017279C` clears owner/team and enables damage-all. Do not call it for Boris mines. |
| [itmain.c:293](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/itmain.c#L293), [itprocess.c:175](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/itprocess.c#L175) | General item destruction frees the struct/object; `proc_dead` is called by the blast-zone path, not a universal destructor. A saved pointer alone is insufficient. |
| [itmsbomb.c:468](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/itcommon/itmsbomb.c#L468) | Stock explosion attack events read common-item resource data. Flashbang redirects that lookup to Link's bomb (`Flashbang.asm:519`). Avoid either resource-dependent attack-event routine; use an owned fixed blast. |

The [ITStruct definition](https://github.com/VetriTheRetri/ssb-decomp-re/blob/7a85d55c7d5bfb17b48447de948dc7406f7eedb9/src/it/ittypes.h#L194) distinguishes collision, attachment, ownership, native callback and status-union fields. Its offsets must be confirmed against the compiled ROM before writing new assembly. Similar-looking WP fields are not interchangeable. In particular, **do not call Boris's rocket/native WP explosion helper on an item**.

## Proposed behavior and tuning

These values are initial Smash tuning, not claims about GoldenEye's damage or scale. Keep them immutable and exported from the registry or a validated mine configuration.

| Setting | Remote | Proximity |
| --- | --- | --- |
| Use event | Existing first neutral-B shot marker only | Same |
| Toss velocity | Horizontal 30 × facing, vertical 12; depth 0 | Same |
| Gravity / terminal speed | 1.5 / 45 | Same |
| Flight timeout | 120 item updates; quietly remove if never attached | Same |
| Activation | Subsequent B requests explosion in 3 updates, in flight or attached | Arm after 30 consecutive attached updates; never sense in flight |
| Placed lifetime | 900 item updates, then quiet removal | Same |
| Trigger distance | B request | Squared planar distance < 160² to eligible fighter center |
| Blast | Radius 180, 12 damage, angle 60°, growth 60, base 30 | Radius 180, 10 damage; other values same |
| Blast duration | 4 item updates; each victim at most once | Same |
| Unexploded collision | No attack or hurtbox; no pickup, reflect, absorb or projectile interaction | Same |

The proximity sensor excludes its owner, teammates, dead/entry/respawning fighters and intangible targets. Shielding enemies remain eligible. An invincible but tangible enemy may trigger it; native hit resolution decides whether damage applies. Check the current native hurt-status and action contract rather than inventing flag offsets. Use the same fighter-center convention as the stock sensor (position plus half the collision-top height), and stop scanning immediately on the first eligible trigger. The small radius is intentionally less than the blast radius. Do not add wall occlusion in the first version; document that close enemies can trigger across thin scenery.

Explosion damage retains native owner/team credit and standard shield interaction. The owner is always excluded. Teammates never trigger the proximity sensor; damage to teammates follows the match's team-attack setting. Do not set damage-all. The native item/fighter collision contract must be tested, including thrown/captured targets, rather than approximated with a new broad damage loop.

Use the existing common explosion particle and sound already established by Boris's rocket, with an **item-specific** blast implementation. Emit them once at the mine position. Particle allocation failure must not prevent damage or cleanup. Do not inherit Peppy's screen flash, Flashbang stun, fan sound or repeated attack-data lookup. Detonation request is idempotent: repeated B, repeated frames and multiple nearby opponents cannot restart or duplicate the blast.

## Integration contract

### Keep existing Boris behavior intact

`extra_characters/Boris/BorisNSP.asm:16` owns fighter `+0xADC` as the selected weapon. Its `+0x17C/+0x180/+0x184/+0x188` words are occupied by action/event/display state. `initial_script_` at `:23` handles spawn initialization. Do not borrow these words for persistent mines, and do not choose another supposedly unused fighter word without a verified contract. Preserve the rig, bone/rest names, existing Actions and markers, hand ownership, every earlier weapon and its visibility, Down B cycle behavior, passive selection, native InputDelay and retained Up B.

The first implementation can keep Boris's current neutral-B animation and action IDs. Show the mine in his right hand while selected using the existing display path; at the first use marker create a matching tossed object. A mine remaining visible in the hand after release can initially represent the selected weapon, consistent with current knife/gun presentation. Animation polish must not delay the lifecycle proof. No muzzle flash: reuse the knife's real `flash_mesh: null`/zero-duration support, not a hidden dummy triangle.

### Dispatch before projectile construction

The fixed weapon record is currently `0x50` bytes. `+0x44` is a post-construction `LAUNCH_CALLBACK` for rocket/knife and cannot decide whether a B activation should detonate an existing item. Proposed use of currently zero `+0x48`: an immutable `USE_CALLBACK`, default zero for IDs 0–9. Reconfirm that it remains unused after the final knife integration; retain `+0x4C` zero.

At `BorisNSP.fire_`, check shot count first, then dispatch a nonzero use callback **before** world-muzzle calculation, native weapon creation, generic shot sound or muzzle flash. Callback input contract: `a0 = owner fighter GObj`, `a1 = immutable selected weapon record`; it owns the entire use and returns normally. The caller preserves the existing callee-saved/caller ABI. Mine records have one event. The already-consumed event cursor prevents duplicate use on frame replay or ground/air transfer. Remote lookup must occur before any allocation, so detonation still works with an exhausted item pool.

For a placement, transform the authored hand release point using the same verified joint routine, then call an owned native-item constructor. Publish the record only after construction succeeds. On failure, clear any reservation and leave the owner able to retry; no new reference, placement sound, explosion or selection change. Do not invoke native `wpManagerMakeWeapon` for a mine. Existing weapon descriptors, callbacks and constructor behavior remain unchanged for IDs 0–9.

### Persistent state and ownership

Use bounded **Boris-owned assembly data**, not spare fighter/item memory: four owner slots and eight mine slots. This is a proposed new allocation with explicit fields, not a claim that native memory is free. An owner slot stores fighter GObj identity, fighter struct identity and an epoch; a mine slot stores family, those owner identities/epoch, item GObj and ITStruct identities, phase, counters and pending detonation. Eight records keep scans cheap and cap resources. Scope all routines to a new `BorisMines.asm` included through Boris's package.

Required invariants:

1. Validate owner identity against the current live fighter list before dereferencing the saved fighter struct. Read authoritative current fighter state after validation. Bump the owned epoch on Boris spawn initialization; do not tie it to `+0xADC` changes.
2. Validate an item's membership in the **live item list** before dereferencing a stored item pointer. The inspected native list is `0x80046700`, GObj next `+0x04`, ITStruct `+0x84` (`TagTeam.asm:1370–1393`). Match the complete object/struct identity and owned family/callback identity. Clear stale table entries when objects disappear.
3. Handle allocator address reuse explicitly. Sweep stale records before allocating; before publishing a successfully constructed owned item, retire any old table entry for the same newly allocated GObj/ITStruct identity. A recycled pointer alone must never confer ownership. Constructor, use and item-update fixtures must test this sequence.
4. Each owned item callback validates its table record and owner epoch. Expired/dead/replaced owners disarm before sensing or exploding. Tag Team may rewrite native IT owner `+0x08`; compare against immutable original owner identity and disarm on replacement instead of transferring control. Two Boris fighters must never resolve the other's record by port or weapon ID alone.
5. Quiet removal is idempotent. Clear the owned record before returning the native destroy signal. Also reconcile missing entries on subsequent use/update, since native destruction can bypass `proc_dead`. No callback writes to a stored fighter pointer during teardown.
6. Maintain native IT owner/team/port fields for combat credit. Do not call native owner-clearing attachment/explosion routines. No raw fighter pointer stored in `+0x1C4`, and no repurposing Flashbang/C4's custom offsets.

Proposed phases: `FLYING → ATTACHED_ARMING → ARMED → DETONATING → EXPLODING → removed`. Remote B can enter `DETONATING` from any pre-explosion phase. Remote attachment does not need a sensor delay. Proximity has no detonation input. Loss of a supporting floor returns to `FLYING`, clears proximity arming, and uses the remaining lifetime; it must not repeatedly renew the 900-update deadline. Any phase can quietly disarm on invalid owner, expiry or blast-zone exit. No persistent callbacks are added to the fighter's per-action scratch.

### Resource and collision work

Generate native **ITAttributes, item descriptor, model hierarchy and relocations** through the Python exporter. Prefer adding the two item resources to Boris's existing slot-6 package file, keeping all existing WP offsets/relocations valid; the historical filename `bullet.bin` does not make its new entries WP resources. Verify native item descriptor loading and Remix item-kind registration before committing to this layout. Do not import Peppy's whole file, require his character to be loaded, or hand-patch generated binaries.

Do not simply point a native sensor descriptor at a new mesh: native callbacks touch specific child DObjs and common attack resources. Own the small update/map/status callbacks and use only audited generic helpers. Floor/slope contact must zero velocity, set the verified ground/attachment fields and orient the mesh; walls/ceilings merely deflect or stop the toss. On missing floor, clear attachment and resume gravity. Native platform motion can then operate through its documented fields.

The first source/ROM audit must resolve exact offsets/masks for attachment, attack flags, hit records, owner validity and item status callbacks. Known item examples include attack state `+0x10C`, damage `+0x110`, radius `+0x138` and hurt status `+0x248`; they are leads for verification, not a complete serializer contract. WP `+0x148` flag recipes are especially inappropriate: the IT layout differs. Refresh blast attack records once on transition, retain victim history through all four updates, and never damage while flying or arming.

## Original GoldenEye visual plan

Use the **1997 N64 game's** mine object, both held and deployed. Original watch-menu views establish the complete silhouette; first-person and placed views establish hand scale and surface presentation. References selected from the [GoldenEye Depot weapon archive](https://goldeneyedepot.com/weapons):

| Mine | Original reference views |
| --- | --- |
| Remote | [Watch-menu model](https://goldeneyedepot.com/images/weapons/weapon_watch_rm.jpg), [first-person throw/placement](https://goldeneyedepot.com/images/weapons/weapon_fp_rm.jpg) |
| Proximity | [Watch-menu model](https://goldeneyedepot.com/images/weapons/weapon_watch_proxy.jpg), [first-person view](https://goldeneyedepot.com/images/weapons/weapon_fp_proxy.jpg), [placed close-up](https://goldeneyedepot.com/images/weapons/proxy_mine.jpg) |

The source page identifies these game views; this planning pass did not complete a rendered image comparison, so precise palette/silhouette approval remains an asset checkpoint. Do not substitute movie props, GoldenEye: Source, the 2010 remake or a remaster. The original remote uses a detonator/watch control and original proximity behavior is less selective; Boris's one-place/one-boom input and enemy-only trigger are deliberate gameplay adaptations. [Original weapon behavior descriptions](https://goldeneyedepot.com/weapons#remotemine).

Author `BorisRemoteMine` and `BorisProximityMine` in `extra_characters/Boris/boris.blend`, rigidly bound to `hand.R`, respecting the existing profile/attachment contract. Preserve each mine's recognizable original body shape, top features and distinct palette. Match the exported thrown/placed mesh to its held version; do not turn it into a generic grenade or a flat projectile quad. Reuse compact opaque color swatches and a modest low-poly mesh. The original-reference fit and readability from both camera facings matter more than tiny inaccessible details.

Save an ignored pre-mine source/package baseline. Target no more than 8 KiB combined new held-model data and keep `character.bin` under the existing 256,000-byte target / 262,140-byte hard ceiling. The final ten-weapon model including knife is 230,552 bytes, leaving 25,448 bytes under the working target and 31,588 under the hard ceiling; remeasure the starting checkpoint if it changes. Preserve the decoded streams of every preexisting model/display, including knife, costumes, LODs and electrical forms. Export model, animation and item resources together, and validate relocation/cache ownership. Create orthographic hand-fit, both-facing posed, thrown and floor/slope previews before a gameplay review.

## Execution checkpoints and acceptance

Expected future change owners: `extra_characters/Boris/BorisMines.asm` (new owned runtime), `BorisNSP.asm` (use dispatch and spawn epoch initialization), `main.asm` (package include), `weapons.json` (two entries), `scripts/boris/weapons.py` (validated item-family/use-hook contract), an owned item serializer such as `scripts/boris/mines.py` wired through the existing export entry point, and `boris.blend` (two hand attachments). Regenerate the existing package binaries and `weapons_data.asm`; do not edit their bytes manually. Extend exporter and compiled tests, then README/validation documentation. Peppy, Snake, shared Damage and InputDelay are references, not implementation targets.

1. **Read-only contract checkpoint.** Snapshot the final knife package and matching ROM/symbols. Audit compiled item construction/status/destruction, the floor helper, resource slot loading and the owner-list/epoch approach. Establish the exact native offsets in tests and a named constants block. Do not broaden native memory access to make a failing fixture pass. Stop if a safe package-local implementation is not available.
2. **Remote vertical slice.** Add the owned item/resource exporter, one hand mesh, pre-construction use callback, fixed toss/floor attachment, one remote per owner, second-B blast and complete cleanup. Prove all owner/resource failure cases before adding proximity. A disposable isolated export/ROM is useful evidence; do not label an incomplete slice done.
3. **Proximity and final art.** Reuse the item machinery with its own immutable family/counters, add eligibility/arming/distance checks and the distinct GoldenEye mesh. Finish cycle order, previews, complete regression checks and a matching final build pair.

Required Python/export checks: IDs 0–11 and stable previous tuning; true flash-free meshes; correct `0x50` record stride and zero use hook on earlier weapons; native IT descriptor layout distinct from WP; resources/relocations/DObj hierarchy; bounded geometry; source/action/texture preservation; generated-package reproducibility.

Required compiled-ROM cases (extend the existing NSP/DSP/visual suites plus new `tests/test_boris_mines_runtime.py`):

- First B creates one item; next remote B detonates exactly that item; next B after removal creates again. Exercise ground/air, both facings, skipped/repeated frames, hitlag and transitions. Later shot ordinals do nothing; no bullet, muzzle flash or duplicate sound is emitted.
- Switching away and back preserves remote control; a different weapon still fires normally. Two Boris fighters have separate remote/proximity ownership; all four ports and simultaneous mine families work.
- Pool failure at every allocation stage publishes nothing and can retry. Full item pool does not block detonation. Effect failure does not block blast damage or cleanup.
- Proximity boundary just inside/on/outside the radius, arming delay, owner/teammate/hostile/shield/intangible/dead cases, team attack on/off, and several eligible opponents in one update. Exactly one explosion transition occurs.
- Floor/slope orientation, movement with a platform, platform disappearance, blast-zone exit, flight/placed timeout and no lifetime renewal exploit. Wall/ceiling contact cannot freeze an unattached item forever.
- Death, respawn, Tag Team replacement, scene re-entry, item externally removed, reused GObj/ITStruct addresses and stale owner addresses. Unmap dead objects in fixtures so a dangling dereference fails. No stored selection/scratch/passive corruption.
- Blast owner/team credit, shields, one hit per target across its four updates, immutable damage/radius, no travel damage, no reflection/absorption/pickup/chain reaction and correct native removal return. Preserve all ten previous weapons, retained Up B and InputDelay.

Run the appropriate Python checks, export, then build with `scripts/build-boris.ps1` using the existing lock and dependencies. Run compiled checks against **matching ROM/symbols**, retain hashes/logs under `artifacts/boris/mines/`, and add an evidence entry to `docs/boris-validation.md`. Tests should execute the emitted item/ownership callbacks and constructor contracts, not merely reproduce their logic in Python. Report boundaries where rendering, collision or engine services are simulated.

The user performs live emulator validation: original-style mine visible in hand; recognizable flight/floor model; readable attach/arming/explosion; first-B/second-B feel; enemy proximity trigger; floor/platform behavior; four-player/Tag Team ownership; death/reset; no regressions in gun/knife selection or Up B. Offline success does not establish these visual/gameplay results, and the agent must not operate the emulator.

## Stop / skip criteria

Defer both mines while leaving the completed knife and arsenal intact if the first checkpoint cannot establish safe native item resource loading, pointer lifetime and floor collision without shared null checks or broad engine patches. Do not ship a raw `+0xADC`/`+0x1C4` Peppy transplant, silently ownerless blasts, dangling pointers, or a feature that depends on Peppy being loaded.

If remote mines pass but enemy eligibility or stage interaction makes proximity materially larger, propose shipping only remote in a separately approved implementation scope. If wall/ceiling/person sticking, damageable mines or a separate detonator animation becomes necessary for the user's desired feel, pause that expansion rather than smuggling it into the bounded plan. The useful result of this planning pass is a feasible staged design and explicit limits; it does not promise those additional mechanics.
