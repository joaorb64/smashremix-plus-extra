# Bomberman - Hero advanced pass

This package uses the user's original Bomberman Hero N64 meshes and textures.
The31 files in `source/` remain byte-identical to the supplied archive; see
`model_sources.json`. The editable `bomberman.blend` has53 authored Actions.
Export model, animation, moves and auxiliary resources as one matched set.

Owned bomb and hand-sprite files load through two explicit Main dependencies.
The source Main stays1904 bytes with pending stock extension2; do not replace
it with the processed1912-byte Main. The public exporter selects this declared
contract and regenerates the same matched resources. See
`docs/bomberman-owned-aux-roots-20261207.md` for native evidence and open gates.

The native Item factory requires a disposable parent and visible child.
The bomb resource now supplies that hierarchy; the factory promotes the child
and returns the temporary parent to its real pool. Native first map dispatch
and explicit cleanup pass; scheduler lifetime and user gameplay remain open.
See `docs/bomberman-native-item-tree-20261207.md`.

Implemented passes include owned normals, movement/damage/menu animations,
four bound grab/pull/forward/back-throw resources, and Hero-inspired bombs.
The new held-grab loop remains an unbound source reference; native A8 uses its
existing descriptorless sentinel. There are49 reachable owned motion identities
and143 explicit compatibility motions with proportion-fitted donor rotations.

Neutral B throws a black bomb; Down B places one or kicks an owned grounded bomb.
The kick preserves its fuse. Each fighter may own three live bombs. Defaults
remain180-update fuse,12-damage explosion and44-unit kick speed. The round Hero
fireball expands/fades over18 updates with a three-update attack window. Its
last two updates use smaller immutable alpha phases to soften retirement. Its
owned display geometry shares the bomb object; detonation adds no effect object.
Up B provides finite steerable Bomber Jet recovery, paired recovered original Hero
pods with authored mounting/exhaust, interruption cleanup and special landing/fall.

The selected Hero fireball is the public export default. From the repository
root run `./scripts/build-bomberman.ps1`; use `-SkipExport` only for an already
matched package. It uses the locked environment and sole heavy-resource lease;
do not nest wrappers. Versioned source extraction validates Action properties,
all integer source/packed poses, strike direction and flat-floor contact.
`source-manifest.json` identifies the matched outputs.

The current scoped manual candidate is
`artifacts/bomberman/SmashRemix-EXTRA-Bomberman-v6.z64` (fighter0x4D, ROM67d31f2a).
Seven offline qualification groups and complete source/packed grab movies pass.
These establish their stated resource/callback/local-playback scopes; real
capture/release, rendering, bomb collisions, recovery feel and balance require
manual gameplay acceptance. A NULL-DObj callback guard does not establish safe
native destruction; the shared dust/destructor path remains a hardening concern.

Five proposed Smash suit colors now use native RGBA16 costume images: original
white, black, blue, red and green. The original white helmet/stem,11 Face
expressions and pink accessories are preserved. See `suit-source.json` for the
reproducible derived images. Complete source53 and all196 motion files remain
unchanged by this material pass.

The Jet variants explicitly restore the static torso/Buckle texture shader after
flat-color pod draws. The previous export loaded the correct image while its
combiner drew the torso white. The correction preserves all196 motion packets,
body geometry, five suit images and11 expressions; old variants fail the new
emitted-state regression. Complete53-pose C0/C4 recovery previews and fresh local
native material checks pass. Actual submitted graphics remain unverified.

Presentation remains in progress: authentic voice is not installed (source ZIP
download returned HTTP403), and native fighter/Item integration remains open. The recovered original Jet
prop uses an authored mounting/exhaust and source-informed lighting adaptation.
Complete packed53-pose C0/C4 three-view CPU review passes; this is not original
Hero GPU shading or genuine native part-selection evidence. Hero source curves have
not been retargeted wholesale. See `docs/bomberman-animation-research.md`,
`docs/bomberman-validation.md` and
`docs/bomberman-source53-and-hero-fireball-20261207.md` for provenance/evidence.
