# Gengar runtime rig audit — superseded Captain-derived research

> **Superseded research (2026-08-18):** This audit documents the preserved
> Captain-derived runtime baseline and remains useful as historical crash and
> resource-contract evidence. It is not the authoritative production rig for
> the new structural-Mewtwo-clone direction.

Date: 2026-08-18
Scope: Step 1 only; inspection and documentation. No active binary, moveset,
callback, action table, or gameplay file was changed.

## Result

The active package is **not a Dedede skeleton**. It is a 26-part,
Captain-derived model contract with a GoldenEditor-added/shifted lower-body
layout. Gameplay inherits Captain's primary action ABI and Captain animation
records. Gengar's six-jump behavior uses Kirby/Dedede callbacks, but the active
jump parameter records still reference Captain animation data. The visible
Stadium 2 mesh is rigidly owned by part 0, so the currently verified model does
not demonstrate that any limb animation is visually correct.

This distinction is important:

- **Captain-compatible** in this package means the parent character/action
  ABI, shared action indices, Captain parameter records, Captain hurtboxes,
  Captain shield-pose file `0x014E`, and Captain-derived attachment semantics.
  It does not mean the imported hierarchy is byte-for-byte vanilla Captain.
- **Dedede-compatible** appears only in disabled historical integration code
  and old prose. That code selected Dedede animation files and Dedede/Kirby
  multi-jump states. It is inside `if 0` and is not the active runtime
  contract. The active mesh has neither Dedede animation records nor a proven
  Dedede topology.
- **Hybrid** is the most accurate short description: Captain action/model
  semantics, a modified 26-part Captain-like hierarchy, Kirby/Dedede jump
  callbacks, and a rigid Gengar mesh on part 0.

## Reproduction and evidence

Run this read-only check from the repository root:

```powershell
python .\scripts\audit_gengar_runtime_rig.py --check
python .\scripts\audit_gengar_display_lists.py .\extra_characters\Gengar\character.bin 0x5474
```

The first command derives the hierarchy from the deterministic GoldenEditor
OBJ, decodes joint references from the active main resource, follows all four
relocation chains, and verifies the promoted hashes. The OBJ is evidence of
the actual imported room topology; active-binary patches subsequently changed
textures, vertex payloads, selected display-list commands, the blink variants,
and HUD data but did not change that hierarchy.

Active matched-set evidence:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `main.bin` | 2,000 | `1e017db4fcfc5261cdcb3b2ab4fcdb04b301d10407412410f413f89f96577085` |
| `character.bin` | 71,304 | `2d5065e8367c3ea39530f20aeee6804cc0c00af5908ac3df70b16660605e1cc3` |
| `main_reqlist.txt` | 1,216 | `c540386636e786174ffb3d2af6e1aa836f417c6033328924abbae88ebd0bb786` |
| `character_reqlist.txt` | 133 | `92e22cd5846a79555d45caaa78461a1c3226c3cde6f5db7132ecf0234c143f24` |
| `config.yaml` | 1,541 | `72755e5daab2503d81fb3c266df7b457a3d43301fa7a339592a51184ad41c0dd` |
| `animations/CSS.bin` | 908 | `f55b5ba7c091d4bd13ec206dc32f63143201d029f8c0092ce34fbe7b6bc68e20` |

Offsets and relocation counts are `main 0164/0000 = 13/73` and
`character 5474/D874 = 614/4`. `src/InputDelay.asm` and the canonical
`smashremix/src/InputDelay.asm` had matching SHA-256 values at inspection.
The last focused build recorded in the verified baseline reported fighter ID
`0x4D`; fighter IDs must still be rediscovered after every future build.

## Complete hierarchy

```text
00 root
├── 01 hips
│   ├── 02 chest
│   │   ├── 03 left shoulder socket
│   │   │   └── 04 left upper arm
│   │   │       └── 05 left lower arm
│   │   │           └── 06 left hand (special/variant slot)
│   │   ├── 07 neck
│   │   │   └── 08 head
│   │   └── 09 right shoulder socket
│   │       └── 10 right upper arm
│   │           └── 11 right lower arm
│   │               └── 12 right hand (special slot; active eyelid overlay)
│   │                   └── 13 light-item attachment
│   ├── 14 legacy/orphan leaf (purpose unknown)
│   ├── 15 leg root A
│   │   └── 16 upper leg A
│   │       └── 17 lower leg A
│   │           └── 18 ankle A
│   │               └── 19 foot A
│   └── 20 leg root B
│       └── 21 upper leg B
│           └── 22 lower leg B
│               └── 23 ankle B
│                   └── 24 foot B
└── 25 heavy-item attachment
```

Left/right labels come from the Captain donor convention for the upper body.
For the shifted lower-body chains, the binary proves only “A” and “B”; visual
left/right is deliberately not guessed. Part 14 is not a parent of either leg
chain. The slope references identify parts 15 and 20 as the actual leg roots.

## Runtime part table

“Keeper” means the imported room contains only a microscopic nondegenerate
triangle retained so GoldenEditor would not drop the room. A keeper is not
visible Gengar anatomy. “Safe” below means safe to repurpose without first
changing an identified engine dependency; it does not mean an animation for
that part has already been authored or validated.

| Part | Parent | Current geometry | Special behavior | Known engine consumers | Safe to repurpose? |
| ---: | ---: | --- | --- | --- | --- |
| 00 | root | Complete visible body, mouth/teeth, and always-open eyes | CSS animation keys this part; rigid owner of the Stadium mesh | Root transform; all current visible presentation | No; body control only |
| 01 | 00 | Keeper | Hips/root of torso and both legs | Hurtbox 0 | No |
| 02 | 01 | Keeper | Chest | Hurtbox 1; parent of arms/head | No |
| 03 | 02 | Keeper | Left shoulder socket | Slope/shoulder reference at attributes `+0x314` | No |
| 04 | 03 | Keeper | Captain left upper-arm semantics | Hurtbox 4 | Only as left upper arm |
| 05 | 04 | Keeper | Captain left lower-arm semantics | Hurtbox 6; damage/effect cycle reference | Only as left lower arm |
| 06 | 05 | Keeper in base form | Special/variant slot exists; exact unused variants are unknown | Expected left-hand chain endpoint; special-part table | Conditional; hand only, preserve variants |
| 07 | 02 | Keeper | Neck; parent of head | Moving it also moves part 8 and its hurtbox | No independent jaw/tongue use |
| 08 | 07 | Keeper | Head | Hurtbox 2; damage/effect cycle reference | Head only |
| 09 | 02 | Keeper | Right shoulder socket | Slope/shoulder reference at attributes `+0x30C` | No |
| 10 | 09 | Keeper | Captain right upper-arm semantics | Hurtbox 3 | Only as right upper arm |
| 11 | 10 | Keeper | Captain right lower-arm semantics | Hurtbox 5; damage/effect cycle reference | Only as right lower arm |
| 12 | 11 | Base keeper; variant 0 empty; variant 1 closed lids | Active CSS blink uses `A0600000/1` | Special-part table; blink; expected right-hand endpoint | No while blink lives here |
| 13 | 12 | Keeper | Light-item attachment | Attributes `+0x33C` stores `0x11`, i.e. part 13 after the engine `+4` bias | No |
| 14 | 01 | Imported tongue-source triangles are disabled in the active display list; otherwise keeper-like | Orphan leaf in the active hierarchy; old Captain meaning is ambiguous after import | No decoded hurtbox, slope, item, or special-part reference | Best conditional jaw candidate; validate every animation track first |
| 15 | 01 | Imported tongue-source triangles are disabled; otherwise keeper-like | Actual leg-root A | Slope leg reference at `+0x304` | No |
| 16 | 15 | Keeper | Upper leg A | Hurtbox 8 | Only as upper leg A |
| 17 | 16 | Keeper | Lower leg A | Hurtbox 10; damage/effect cycle reference | Only as lower leg A |
| 18 | 17 | Keeper | Ankle A | Animation-chain dependency | Only as ankle A |
| 19 | 18 | Keeper | Foot A | Animation-chain endpoint | Only as foot A |
| 20 | 01 | Keeper | Actual leg-root B | Slope leg reference at `+0x2FC` | No |
| 21 | 20 | Keeper | Upper leg B | Hurtbox 7 | Only as upper leg B |
| 22 | 21 | Keeper | Lower leg B | Hurtbox 9; damage/effect cycle reference | Only as lower leg B |
| 23 | 22 | Keeper | Ankle B | Animation-chain dependency | Only as ankle B |
| 24 | 23 | Keeper | Foot B | Animation-chain endpoint | Only as foot B |
| 25 | 00 | Keeper | Heavy-item attachment | Attributes `+0x334` stores `0x1D`, i.e. part 25 after the `+4` bias | No |

The deterministic source OBJ has 630 triangles in room 0, one keeper triangle
in rooms 1-13 and 16-25, and 12 triangles each in rooms 14 and 15. The active
binary no-ops the tongue triangle commands, so those latter triangles do not
currently render. The closed-lid overlay was installed directly into part
12's variant table after import.

## Hidden, skipped, variant, and face ownership

- The active special-model-part pointer array is `main.bin:0x14C`; only parts
  **6** and **12** have non-null entries. Part 12 is proven active through the
  CSS command stream. Part 6's exact runtime variants are **unknown** because
  no active Gengar command selects them in the inspected scope.
- Open-eye ownership is part **0**. This is intentional so CSS CPU panels that
  do not execute P1's blink command cannot expose a face hole.
- Closed-eyelid ownership is special part **12**, variant **1**. Variant 0 is
  an empty overlay. The command words are `A0600000` (open/empty overlay) and
  `A0600001` (closed lids).
- Tongue render commands in the active character resource are replaced by
  no-ops. Their former texture storage is reused by the eyelid implementation.
- The skeleton descriptor is reached through the active attributes at
  `main.bin:0x7CC`, resolving internally to `main.bin:0x47C`; its hierarchy
  table pointer field is `main.bin:0x480`.
- The exact names and meanings of all skeleton descriptor flag bits and the
  `ftPartsUnkIndexTable` word at attributes `+0x2A0` are **unknown** in the
  available format documentation. This audit does not relabel those fields as
  withheld/skipped by guesswork. Existing action parameter flags and both
  special-part slots must therefore be preserved until a later controlled
  experiment proves their meaning.
- `0x7FFFF` is not a valid universal hidden-part sentinel for this package.

## Hurtboxes and pose dependencies

Joint IDs stored in these structures use an engine bias of `+4`. The active 11
hurtboxes resolve as follows:

| Hurtbox | Runtime part | Conventional region | Damage class | Grabbable |
| ---: | ---: | --- | ---: | ---: |
| 0 | 01 | lower body/hips | 1 | yes |
| 1 | 02 | upper body/chest | 1 | yes |
| 2 | 08 | head | 2 | yes |
| 3 | 10 | right upper arm | 1 | no |
| 4 | 04 | left upper arm | 1 | no |
| 5 | 11 | right lower arm | 1 | no |
| 6 | 05 | left lower arm | 1 | no |
| 7 | 21 | upper leg B | 0 | yes |
| 8 | 16 | upper leg A | 0 | yes |
| 9 | 22 | lower leg B | 0 | no |
| 10 | 17 | lower leg A | 0 | no |

Additional damage/effect-cycle references resolve to parts `8, 11, 17, 22,
5`. Slope/pose references resolve to leg roots `20, 15` and shoulder roots
`9, 3`. Those parts are not free controls even though they currently contain
only keeper geometry.

Gengar's character definition uses shield-pose file **`0x014E`**, inherited
from Captain. The nine shield-pose pointer words at attributes `+0x2D8` through
`+0x2F8` are external resource references and were not replaced by a
Gengar-authored pose. Consequently, a new rig must retain Captain track
semantics or provide a matched new shield pose; a successful ordinary
animation import alone would not satisfy shielding.

## Attachments and auxiliary consumers

- Light items attach to part **13**.
- Heavy items attach to part **25**.
- The fixed-strength Shadow Ball code intentionally spawns from a
  root-joint-compatible offset; it does not establish a safe hand attachment.
- The Captain parent still owns normal item, grab, throw, death, respawn, and
  effect behavior. No Gengar-specific grab/throw action layer is active.
- Grab and throw scripts copied into `moveset/` are inactive; their presence
  is not evidence of a Gengar attachment contract.
- No active sword-trail-style attachment exists.
- Precise joint consumers inside every inherited Captain move script, item
  script, and effect routine are **unknown** without a complete command-stream
  semantic decode. This is why “no explicit reference in the table” is only a
  conditional safety result.

## Active animation records

The numeric records below come from Captain's parameter array in
`smashremix/roms/original_extra.z64`. Active `main.asm` leaves their animation
fields unchanged except for the CSS menu record and the six new Shadow Ball
records. Normal-move edits replace command scripts, not animation IDs.

| Use | Actions | Animation record(s) | Joint semantics |
| --- | --- | --- | --- |
| CSS idle/blink | menu action 0 | Gengar `animations/CSS.bin`; keys only part 0 | Exact active 26-part hierarchy, but only root track is exercised |
| Gameplay idle | `0x0A` | `0x05E8` | Captain |
| Walk | `0x0B-0x0D` | `0x05E9`, `0x05EA`, `0x05EB` | Captain |
| Ground jump | `0x16`, `0x17` | `0x05F2`, `0x05F3` | Captain |
| Aerial jump | `0x18`, `0x19` | `0x05F4`, `0x05F5` | Captain |
| Extra jumps 2-6 | slots `0xDF-0xE3` with private parameter copies | copied from `0x05F4`; Kirby/Dedede callbacks | Captain animation tracks plus Kirby/Dedede state callbacks; hybrid, not Dedede animation data |
| Jab 1 | `0xBE` | `0x0653` | Captain; Gengar command script only |
| Damage high | `0x25-0x27` | `0x0600-0x0602` | Captain |
| Damage middle | `0x28-0x2A` | `0x0603-0x0605` | Captain |
| Damage low | `0x2B-0x2D` | `0x0606-0x0608` | Captain |
| Damage air | `0x2E-0x30` | `0x0609-0x060B` | Captain |
| Electric damage | `0x31-0x32` | `0x067E` | Captain |
| Damage fly | `0x33-0x37` | `0x060C-0x0610` | Captain |
| Standard blast deaths | `0x00`, `0x01` | no parameter record (`0x3FF` sentinel) | Shared engine behavior; animation ownership unknown |
| Star/up death | `0x02` | `0x0611` | Captain |
| Respawn | `0x07`, `0x08`, `0x09` | `0x0614`, `0x0616`, then idle `0x05E8` | Captain |
| Entry | `0x05` | `0x05E8` | Captain idle record |
| Fixed Shadow Ball begin/shoot, ground and air | new `0xEF-0xF4`; charge slots inert | all six parameter records clone Captain Jab3 animation `0x0655` | Captain; root-offset projectile spawn; not a hand-authored Gengar animation |

The active binary therefore provides no evidence that Dedede-authored limb
tracks can safely drive this hierarchy. It also provides no evidence that all
Captain tracks align visually: the entire visible mesh is on part 0.

## Proposed authoring mapping for human review

This is a conservative mapping proposal, not an implemented partition:

| Gengar control | Proposed runtime part(s) | Constraint |
| --- | --- | --- |
| Body/hips/chest | 00 / 01 / 02 | Part 00 currently owns all visible geometry; 01 and 02 own body hurtboxes and must retain their semantics |
| Left arm | 03 / 04 / 05 | Preserve shoulder and hurtbox references |
| Left hand | 06 | Preserve and first decode the existing special/variant slot |
| Right arm | 09 / 10 / 11 | Preserve shoulder and hurtbox references |
| Right hand | 12 | **Blocked while blink remains here**; eyelids must be deliberately relocated or the hand cannot use independent variants |
| Leg/foot A | 15 / 16 / 17 / 18 / 19 | Preserve slope root and hurtboxes; visual left/right must be established in Blender |
| Leg/foot B | 20 / 21 / 22 / 23 / 24 | Preserve slope root and hurtboxes; visual left/right must be established in Blender |
| Jaw | 14, conditionally | Best unreferenced leaf, but inherited animation-track behavior is not yet proven |
| Tongue | **none safely available yet** | Part 12 conflicts with blink, 13 is light-item attachment, 25 is heavy-item attachment, and 7 would move the head/hurtbox. Adding/reassigning a tongue control requires a separately reviewed compatibility change |

Part 8 should remain the head because it owns the head hurtbox. Part 7 may be
used as a neck/head parent but is not an independent mouth control. Part 13 and
part 25 must remain attachment joints. The proposal intentionally does not
claim that every desired Gengar control fits the current contract.

## Validation and acceptance

Static validation performed:

- verified all six promoted input hashes;
- followed and counted all active relocation chains;
- derived all 26 indices and parents from the deterministic import data;
- decoded every hurtbox joint and the documented damage/effect, slope,
  shoulder, light-item, and heavy-item joint fields from active `main.bin`;
- identified both non-null special-part slots;
- ran the display-list audit: 0 local calls, 38 segment-`0E` calls, 0 invalid
  targets, and 0 cycles;
- ran `audit_gengar_runtime_rig.py --check` successfully.

Runtime validation performed: none for this read-only step. Existing promoted
evidence is `artifacts/gengar-final-blink-contact.png`,
`artifacts/gengar-clean-commit-css.png`, and
`artifacts/gengar-pokeball-confirm.png`; these paths are ignored validation
artifacts and may not exist in every clone. The verified baseline records CSS
blink, VS spawn/gameplay, stock/HUD assets, and fixed-strength Shadow Ball.

Known limitations:

- exact names for several undocumented main/skeleton fields remain unknown;
- part 6's unused variant contents are not semantically decoded;
- inherited move/effect command streams may contain joint consumers beyond
  the statically decoded tables;
- no visual left/right assignment is claimed for shifted leg chains A/B;
- no safe independent tongue control exists in the current 26-part allocation.

**Acceptance status: passed for Step 1.** No active Gengar binary or gameplay
behavior changed; every proposed index is derived from inspected data and all
unresolved semantics are labeled unknown. It is safe to proceed only to the
human checkpoint. Step 2 should not begin until the owner reviews the mapping,
especially the part-12 blink/hand conflict, conditional part-14 jaw proposal,
and absence of a safe tongue part.
