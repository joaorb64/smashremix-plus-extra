# Lessons from Gengar model development

The exploration history is preserved, not erased. Commit
`98616d7a697463fe22cfb69f2f11c77a3e0b64a7` checkpoints the complete prior
working state, and tag `gengar-rigid-pre-cleanup` preserves the runtime-tested
rigid control. The 922- and 1,106-triangle pairs are explicitly legacy
candidates. Their exact paths, hashes and byte sizes live in
`model-abi-v1.json` so an old experiment cannot silently become the current
asset.

## Put the engine ABI before the mesh

The fixed contract is Mewtwo's 32-joint engine-facing hierarchy: same indices,
order, parents, kind/depth descriptors and gameplay-facing meanings. Model
geometry can use selected joints, but the other joints still service hurtboxes,
effects, hitboxes, hidden/model parts, slope-foot logic and item attachment.
Correct relocations alone cannot make a 26-joint replacement compatible with
32-joint animations and consumers.

Joint 31 is the fixed light-item attachment. The heavy-item attachment is a
dynamic engine joint 36 / descriptor 32 outside the fixed array; forcing it
into index 31 would change two separate gameplay contracts.

One machine-readable contract prevents Blender, the binary generator and
documentation from maintaining subtly different skeletons. Compatibility
modules should derive from `model-abi-v1.json`; they must not become a second
source of truth.

## Runtime ownership is per triangle

Smash 64 transforms an entire display-object triangle with one joint. A
smooth-skinned authoring preview can conceal a tear that the runtime must show.
The validation scene therefore duplicates corners and assigns every triangle
fully to exactly one runtime joint, matching the emitted `Vtx` records.

Do not infer anatomical sections directly from Stadium skin weights. Several
source-bone families influence triangles across most of a limb. First classify
the limb side while preserving source-triangle lineage. Model ABI v1 creates
three rigid sections per arm with exact symmetric absolute-source-X clipping:
upper arm to forearm at `25.443329`, then forearm to hand at `27.6`. It needs
no source-triangle owner exceptions. The legs are clipped at the two source-Z
planes. The result has three rigid sections per arm and leg, one consolidated
body/head/face region and one tongue region.

Triangle clipping also needs a deterministic diagonal rule. For each clipped
quad, select the diagonal that maximizes the minimum nearest-local integer
cross squared across its two triangles, then maximize their total cross
squared, and use the original fan diagonal as the stable tie-break. This makes
the choice serve the packed runtime mesh, not merely the floating-point source
preview.

Do not weld the source mesh as a cleanup step. A prior weld changed topology
and obscured provenance. The current candidate performs no global weld, clips
only the declared arm and leg boundaries, and accounts for every one of the
680 source triangles. Exact clipping planes and diagonal selection are
auditable contract decisions, not hidden topology edits.

## A cut is not closed until both owners are capped

Caps can hide a hole, but only a verified boundary graph proves the interface
is well formed. For each of the 12 Model ABI v1 interfaces:

- source-space incidence must form one connected degree-2 loop;
- the loop edge count and centroid must equal the manifest;
- both owners receive one fan triangle per rim edge;
- cap winding reverses the adjacent surface edge;
- the cap inherits its adjacent material and uses the specified UV rule; and
- the same closure must survive each owner's independent local-s16 transform.

Pivots come from the exact attachment-loop centroids. Nearby donor or SMD bone
pivots can look plausible at bind while making a limb orbit, hang or expose a
socket once rotated.

## Quantization is part of topology

Source-space nonzero area does not guarantee a nonzero N64 triangle. Plain
nearest-integer local quantization collapses 32 triangles in this candidate:
16 surface triangles and 16 caps. Model ABI v1 records 17 shared-position
overrides. Fourteen are the exact minimum set that removes those degeneracies;
three further individually necessary minimum-error overrides prevent distinct
elbow/wrist rim vertices from merging on the integer lattice. Every override
moves one coordinate by exactly one unit. The validator proves:

- every repeated owner/source position receives one identical lattice point;
- the declared overrides are the only differences from nearest rounding;
- reverting any of the first 14 recreates a degenerate triangle, while
  reverting any of the other 3 breaks quantized rim topology;
- the selected output has zero degenerate triangles; and
- the selected output has minimum integer cross squared one and every
  quantized owner rim remains a closed degree-2 cycle.

An unexplained vertex nudge is not an acceptable fix. A quantization exception
belongs in the model contract with its source key, nearest value, selected value
and a test proving necessity and minimality.

## Bind parity comes before animation

Animation must never compensate for a bad model bind. Both high- and low-detail
descriptor tables, the Blender armature and all representative vertices must
derive from the same bind-local matrices. Hidden structural joints must be
checked even when they own no geometry because a visible descendant can still
inherit their transform.

The first Model ABI v1 Blender milestone deliberately contains zero actions,
zero control bones and no IK. That makes bind and geometry parity observable
without an animation layer masking errors. Add Blender-only controls later,
but never serialize them as runtime joints.

## Raw Blender determinism differs from semantic determinism

Repeated Blender processes can produce different raw `.blend` bytes because
the container includes non-semantic session bookkeeping. During candidacy,
regenerate in a temporary directory and compare bones, parents, bind matrices,
mesh triangles, ownership, materials, UVs, quantized positions and stored
normals. Keep a raw hash as an observation of the checked-in file. Pin that raw
hash for candidate drift detection alongside the semantic geometry, ownership
and bind hashes, then reconfirm every pin at freeze. A candidate pin does not
make an ABI frozen and does not supply runtime evidence.

`character.bin` has a stricter contract: repeated generation must be
byte-identical. Its relocation chain, descriptor tables, display wrappers and
decoded `Vtx` payloads are all independently audited.

## Articulation must be qualified in stages

Caps and correct bind matrices do not prove that a motion range is
anatomically useful. The enforced order for this candidate was right arm,
left-arm mirror, right leg, left-leg mirror, then full-model extremes. A stage
could not be collected until every earlier stage passed.

Attachment continuity is also not collision evidence. Evaluate the exact
packed pose, use a BVH as the broad phase, and check strict interior
segment-triangle crossings, positive-area coplanar overlap and supported
closed-part containment for all visible-owner pairs except declared adjacent
articulation interfaces and deliberate body/tongue contact. Open-owner pairs
also require every intermediate packed one-unit step to pass. A pose has not
passed merely because its seam is closed and a rendered endpoint looks
plausible.

That distinction exposed the superseded inward shoulder endpoints: right
`-25°` and mirrored left `+25°` drove the forearm/hand into the body. Reject
failed endpoints instead of treating them as approximate limits. The final
offline envelope is shoulder Z `[-8°, 60°]`, elbow Z `[-45°, 20°]`, and wrist
Z `[-20°, 30°]` on the right, with sign-mirrored left ranges; hip X
`[-70°, 70°]`, knee X `[-15°, 120°]`, and ankle X `[-60°, 45°]` on the right,
again with the declared left mirror.

The five reports evaluated 18,415 packed one-unit sweep samples with zero
failures, including isolated endpoints, chain poses and seven full-model
diagnostics. This supports the exact status
`offline-static-and-blender-qualified-runtime-unverified`. It deliberately
does not set `runtime_qualified`: editor, spawn, runtime mechanics and fighter
lifecycle remain separate gates.

Earlier articulated experiments folded feet and forearms during inherited
Mewtwo actions. The lesson is not to keep every limb permanently rigid; it is
to separate model qualification from animation compatibility. Use small,
owned mechanical tracks, neutralize non-target geometry channels, return to
bind between poses, and inspect the runtime before allowing a wider animation
surface.

The runtime animation-lock mask affects geometry roots including joints 3, 11,
19 and 25 unless the action's enabling flag is set. A diagnostic file can be
structurally valid yet show no intended motion if its action metadata keeps a
target locked. Change only the phase-local diagnostic action while qualifying
ranges; do not reinterpret normal action behavior as model evidence.

FigaTree pointer-chain validity establishes structure, not visual playback.
Opcode 13 branches relative to its argument field; every looping track must
resolve back to its own pointer-table start. Rotation uses runtime units `/512`,
translation `/4`, and scale `/4096`. These conversion facts remain relevant to
later animation work, but they are outside the animation-free model-pair gate.

## GoldenEditor requires a matched disposable mirror

GoldenEditor exposes original-roster slots and caches model state. Mirror the
fresh Gengar main/model pair into a disposable original slot while preserving
the target storage contract and offsets. Use the actual file picker; changing
the visible ROM textbox is not proof that the editor reloaded data. Never edit
the production ROM, and never treat a successful import or render as gameplay
evidence.

## Runtime evidence is progressive and build-specific

Start from a fresh focused build, record the fighter ID and ROM hash from that
build, restart Project64, and capture one transition at a time. CSS, spawn,
idle, movement, jump/fall, shield, damage, death and respawn are distinct gates.
An exit code, responsive emulator, airborne screenshot or prior candidate's
result cannot substitute for the requested state.

Static model work should exhaust contract audits, decoded display checks,
packed-pose collision reports and headless Blender parity before reaching for
Project64. Under the current workflow preference, emulator-based visual
confirmation is a last resort for genuinely runtime-only evidence. Leaving a
live gate pending is more accurate than inferring it from unreliable visual
automation.

Keep evidence under ignored `artifacts/`. Do not commit ROMs, logs,
screenshots, generated build trees, GoldenEditor mirrors or backups. If a
temporary input harness is used, restore `src/InputDelay.asm` from
`smashremix/src/InputDelay.asm`, verify equality, rebuild and retest the clean
ROM.

## Stop conditions

- Do not change the 32-joint topology in place after Model ABI v1 freezes;
  create an explicit ABI v2.
- Do not split a visible surface without a contract-pinned, two-owner closed
  boundary.
- Do not allow fractional or mixed ownership in the runtime-parity Blender
  mesh.
- Do not accept untracked topology changes, unexplained quantization nudges or
  output-count drift.
- Do not alter animation to hide a bind, pivot, ownership or cap defect.
- Keep the enforced qualification order: right arm, left arm, right leg, left
  leg, then full model.
- Do not describe offline-qualified ranges as runtime-supported until their
  live runtime gates pass.
- Do not treat assembly, GoldenEditor, static rendering or an older ROM as
  current runtime proof.
- Do not weaken shared runtime validation to accept malformed character data.
- Never reuse a fighter ID, ROM hash or screenshot from an older build.
