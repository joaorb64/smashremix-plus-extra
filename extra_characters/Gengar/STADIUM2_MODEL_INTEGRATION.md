# Stadium 2 model integration note

This note records how the supplied Pokémon Stadium 2 Gengar asset was turned
into the matched Smash 64 resources used by the Gengar package. It is a record
of this specific integration, not a general model-container framework.

## Source assessment

The supplied `gengar.dae` is useful for visual inspection and Blender, while
`gengar.smd` is the authoritative conversion source because it preserves the
bind-pose coordinates, normals, UVs, material boundaries, and rigid bone index
on every triangle corner.

Before conversion, `scripts/prepare_gengar_stadium2_model.py` verifies:

- 37 source bones;
- 680 triangles;
- six material groups with counts `598, 16, 9, 29, 12, 16`;
- six valid 32x32 PNG textures.

The clean inspection scene is `Gengar_Stadium2_Assets/gengar_stadium2_clean.blend`.
The original DAE, SMD, and textures remain beside it.

## Coordinate and joint conversion

The exporter converts Stadium coordinates into GoldenEditor's Y-up character
space with `(-x, z, y) * 5`. It preserves source normals, flips the V texture
coordinate for OBJ convention, and retains all original triangles and material
assignments.

Smash 64 character models use rigid model parts rather than blended skinning.
The existing Gengar animation package expects the verified 26-part
Dedede-compatible hierarchy. Stadium's 37-bone hierarchy and local transforms
do not have a safe one-to-one animation mapping: assigning them directly to
Smash joints separates the mesh when the CSS animation runs.

For this CSS-only milestone, the complete visible mesh is rigidly assigned to
the verified unanimated root joint. The other 25 required Smash rooms receive
microscopic nondegenerate keeper triangles. GoldenEditor would otherwise drop
empty rooms even though the donor hierarchy and hidden-part metadata still
reference them. This makes the model rotate and animate as one stable unit on
CSS without claiming gameplay-quality limb deformation.

Running the preparation script creates the disposable `goldeneditor_ready`
directory containing the OBJ, MTL, texture lists, and copied PNGs. That folder
is ignored because it is fully reproducible.

## GoldenEditor import

GoldenEditor 4.3 was used only with a disposable copy of the locally owned
Remix base ROM. Captain Falcon's original slot supplies the same primary action
ABI used by this Gengar package.

The working sequence was:

1. Open the disposable ROM and Captain Falcon Character in Model Editor.
2. Use **Import Rig Only** with the generated GoldenEditor OBJ. Keeping the OBJ
   and textures under GoldenEditor's own directory avoids its legacy
   `ObjToAn8` path-handling failures.
3. Write a rig-stage ROM, close it, and reopen that saved ROM.
4. Use **Import and add textures** and answer the prompts in this order:
   `textures.txt`, `gengar_stadium2.obj`, `special_textures.txt`.
5. Answer **No** when asked to recalculate the supplied normals.
6. Write a final candidate ROM.

The first attempted donor-slot ROM copied Dedede resources into Captain's file
table entry, but GoldenEditor could not parse that host. The editor-compatible
base-ROM copy plus the explicit 26-room OBJ produced the successful candidate.
No production ROM or shared runtime validation was modified.

## Extraction and validation

`scripts/stage_gengar_stadium2_candidate.py <candidate-rom>` extracts Captain's
updated main resource (`0x00EC`) and character resource (`0x014C`) directly
from the final ROM. It deliberately does not stage GoldenEditor's transient
`Temp` buffers.

Before replacing package files, the script follows every relocation chain,
rejects loops or out-of-bounds pointers, and verifies that each dependency-list
length matches its resource chain. The accepted pair is:

| Resource | Size | Table/resource offsets | Relocation counts |
| --- | ---: | --- | --- |
| `main.bin` | 2,000 bytes | `0164 / 0000` | `13 / 73` |
| `character.bin` | 70,832 bytes | `5474 / D874` | `612 / 4` |

The two binaries, dependency lists, and `config.yaml` offsets are one matched
unit. Git history retains the old blockout as the rollback baseline; duplicate
binary archives are intentionally not kept in the package.

## CSS presentation correction

The initial GoldenEditor pass preserved the mesh but presented it too small,
above the spotlight, and facing away from the camera. The guarded
`scripts/adjust_gengar_css_geometry.py` post-process transforms the complete
contiguous stream of 1,262 N64 vertex records. It scales the mesh by 1.65,
applies a Y offset of -400, and rotates it 180 degrees around Y while leaving
normals, display lists, textures, pointers, dependency lists, and relocation
chains unchanged. The complete stream is essential: an earlier exact-coordinate
filter omitted 52 seam vertices and visibly stretched the eyes and mouth.

The corrected `character.bin` SHA-256 is
`4e8dd1eb350a4172d87c83bc699146feb297e9ded8ccc58005de352dc32a29fa`.

## Runtime proof

The focused Gengar build completed with current fighter ID `0x4D`. A clean
`scripts/launch_gengar_css.ps1` run reached Gengar, detected the smaller
Stadium mesh, and captured the CSS panel. Timed captures showed the supplied
purple body shading, eyes, mouth, and teeth while the model rotated, and
Project64 remained responsive. Entering a match was outside this milestone.

Build logs, ROMs, GoldenEditor scratch data, and screenshots remain ignored and
must not be committed.
