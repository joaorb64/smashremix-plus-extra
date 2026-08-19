# Step 3 Captain-derived research handoff

Date: 2026-08-18
Status: **stopped and superseded; not production**

The project direction changed to a structural Mewtwo clone. No work described
here is an authoritative production rig.

## Failure record

The articulated body/one-arm model and diagnostic animation were **not active**
when the recorded exception occurred. The failure was observed on the verified
rigid package during CPU damage interaction on Peach's Castle:

- exception: `TLB EXCEPTION ON LOAD`
- PC: `0x800EDF40`
- virtual address: `0x00000004`
- state: normal VS gameplay/damage interaction, after baseline jab testing;
  Gengar 67%, Falco 43%
- fighter ID: `0x4D`
- ROM SHA-256: `99896860D3CD7B7F5C05A2B7BB75F815C249CDE947A0BD7F50F0594B69AF4BFF`
- `main.bin`: `1E017DB4FCFC5261CDCB3B2AB4FCDB04B301D10407412410F413F89F96577085`
- `character.bin`: `2D5065E8367C3EA39530F20AEEE6804CC0C00AF5908AC3DF70B16660605E1CC3`
- existing `animations/CSS.bin`:
  `F55B5BA7C091D4BD13EC206DC32F63143201D029F8C0092CE34FBE7B6BC68E20`
- model/resource offsets: main `0164/0000`; character `5474/D874`
- relocation counts: main `13/73`; character `614/4`
- display-list audit: 0 local calls, 38 segment-`0E` calls, 0 invalid
  targets, 0 cycles
- exception screenshot SHA-256:
  `9C0E2995C4689677540FA581CC9CD57F9EAB01D76290C278FC4CC4CDBC432497`
  (the ignored `build/emulator-control` copy was removed when the later
  focused build regenerated `build/`; it is not present in the final status)

A later clean build of the same verified bytes completed five repeated jabs,
damage interaction, four Gengar KOs, and a normal results screen. Therefore the
exception is not evidence that the unpromoted articulated model failed. The
supported classification is inconsistent baseline/harness/runtime behavior;
the precise data consumer at `0x800EDF40` remains unknown.

## Unpromoted vertical slice

The reproducible research inputs were:

- model OBJ SHA-256:
  `56DE16EF09C778A16F990B751651CAD09ADEDA8ACD6D1E818CBB0545E960E1FB`
- diagnostic OBJ SHA-256:
  `6A13871E82C0EEA656F9D0083254FC65D9C5A9DA5F5882CE813A8F4A622AF496`
- partition: 630 body triangles on Captain-derived part 1; 50 complete
  left-arm triangles on part 4; 26 ordered rooms; 30 animation frames

A disposable model-only GoldenEditor extraction produced:

- candidate `main.bin`:
  `FE61129B19A68EC86AF8741637AAE6288B7B16B2F8E13E5A6E46D761BDBC4995`
- candidate `character.bin`: unchanged verified hash above
- candidate offsets and relocation counts: unchanged from the verified pair
- candidate display-list audit: 0 invalid targets and 0 cycles

That model-only extraction was never validated in Project64. Its focused build
produced the same ROM hash as the verified baseline, so it did not establish a
distinct runtime candidate. Temporary tracked changes to `main.bin` and
`main_reqlist.txt` were restored exactly. No diagnostic animation was imported
or wired to jab.

## Reuse boundary

Potentially reusable: Stadium 2 mesh cleanup, materials, packed textures, UVs,
normals, source-group observations, rigid triangle boundaries, and visual pivot
studies.

Not reusable as a production contract: runtime indices 0-25, Captain parent
topology, keeper-part strategy, Captain hurtbox/attachment assumptions,
part-12 blink-chain placement, proposed tongue indices, Captain animation
order, and the body-part-1/arm-part-4 vertical slice.
