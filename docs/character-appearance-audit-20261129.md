# Critical appearance audit — November 29, 2026

**Scorpion and Sub-Zero are not visually accepted.** The user's missing-lower-leg and damaged-head reports in character select and gameplay are serious unresolved defects. The inspected offline images show those parts, so earlier source, packing and build checks do not answer the reported failure.

This is a read-only review of 43 existing images, including contact boards. No new render, export, native run, build, emulator operation or fix was performed. The rolling development queue and lifecycle audit were stopped. The image index and longer observations are in `artifacts/character-appearance-audit-20261129/appearance-review.json` and `appearance-review.md`.

## Prioritized findings

| Priority | Finding | Evidence and limits |
| --- | --- | --- |
| **High** | **Both ninjas: lower legs disappear in CSS/gameplay, per user feedback.** This is a structural presentation failure, not polish. | `CHARACTER_PRIORITIES.md:183–206` records the report. Both shins/boots appear in the inspected offline views. No matching current CSS/gameplay screenshot was found in this bounded review; the runtime cause is unobserved. Do not mark fixed from these boards. |
| **High** | **Both ninjas: damaged runtime heads remain unresolved.** | The inspected source head closeups have coherent hood, eye and mask surfaces. Low-resolution source pixels are not evidence of corruption. These closeups omit the actual CSS/gameplay draw path. |
| **Medium** | **Both ninjas have a weak neutral/combat silhouette.** Legs are nearly straight and narrowly set; hands are small relative to the forearms; shoulder joins look angular and recessed. | Scorpion packed DASH14 and taunt34; Sub-Zero fitted front and front movement contacts. The source is recognizably the selected MK4 actor, but fitting/posing reads rigid. Do not replace the selected mesh to address this. |
| **Medium** | **Sub-Zero's sampled run is dominated by knee cycling while torso, head and hands barely respond.** | All20 source and packed RUN side samples were inspected. Legs remain visible in this proxy. Native world travel is explicitly omitted, so this is a posing/readability finding, not a measured sliding or movement-speed failure. |
| **Medium** | **Ninja head/UI previews need to be interpreted correctly.** The body-front camera retains a turned source head; tiny portrait/stock reductions lose eye/mask detail. | Head closeups and decoded UI comparison boards. Pixelation is expected at32×32 and8×10; it does not explain the user's malformed runtime head. The sharp dark hood/collar seam is an observation requiring a matched source/fit comparison, not a proved mesh hole here. |
| **Medium** | **Other sampled humans still show rigid or simplified posing/anatomy.** | Rodman's photographic uniform/green hair are clear, but shoulder blocks, wrist/hand shapes and neutral stance remain crude. Achilles' sampled revised run remains restrained through the torso. Cú Chulainn's face and arms read as a simplified mannequin in the sampled hurley pose. These are limited offline samples, not full motion or runtime verdicts. |
| **Unproved** | **Research previews must not be mistaken for finished fighters.** | Dragonite's neutral CPU comparison is recognizable but shows texture banding; T. rex's noisy source-fit views have conspicuous bright gun blocks and do not demonstrate an emitted fighter model; Godzilla's source breath board has no beam/effect proof. Their runtime appearance is not accepted. |

## Most useful ninja exhibits

All paths below are absolute local preview paths. They are existing evidence, not new output.

- [Scorpion packed DASH14](C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/motions-20261127/v4/packed-front-contacts/dash-014.png): complete lower legs offline; narrow stance, small fists and shoulder transitions.
- [Scorpion fitted front](C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/mk4-fit/fitted-v2/front.png) and [side](C:/Users/jack/smashremix-plus-extra/artifacts/scorpion/mk4-fit/fitted-v2/side.png): historical fit, not the current scene's full appearance proof.
- [Sub-Zero source head closeup](C:/Users/jack/smashremix-plus-extra/artifacts/subzero/presentation-next-20261127/head-ui-source-v1/three-quarter.png): coherent selected-source face/mask, not a game screenshot.
- [Sub-Zero source versus fitted body](C:/Users/jack/smashremix-plus-extra/artifacts/subzero/mk4-reviews/20261126-025935/source-vs-fitted.png): historical candidate; original MK4 mesh and authorized blue adaptation.
- [Sub-Zero packed RUN side sequence](C:/Users/jack/smashremix-plus-extra/artifacts/subzero/motions-20261127/v10/native-run-side-raw-all-frames.png): complete20-frame proxy sequence and its explicit limitations.
- [Sub-Zero packed menu front contacts](C:/Users/jack/smashremix-plus-extra/artifacts/subzero/presentation-next-20261127/menu-source-v1/packed-front-review-v1/packed-front-1.png): full lower legs in offline menu-body contacts; native screen/GPU omitted.

The eight current scene/profile/Main/model hashes for these two packages agree with the immutable `f85d6b1c…` all28 capture's `package-before.json`. This is a narrow provenance check, not a new full-package verification. Processed build-package Main/model bytes are relocated and must not be compared to raw source inputs as if they were identical formats. Older fitted scenes differ from today's scenes, whose later edits preserve the art; neither fact proves a current GPU result.

## Coverage of the current28-package roster

“Sampled” is not an appearance pass. “Not audited” means no visual verdict in this review.

| Package | Coverage |
| --- | --- |
| Achilles | Sampled newer unbound Run board; current86 gameplay appearance not reviewed. |
| Blitz | Historical gallery still only; current costumes/gameplay not reviewed. |
| Boris | Historical gallery still only; current motion appearance not reviewed. |
| CBKnuckles | Not audited. |
| CBMKnuckles | Not audited. |
| Cloud | Not audited. |
| CuChulainn | Sampled source hurley front/side poses; no gameplay or new shield visual verdict. |
| DKUlt | Not audited. |
| DrMundo | Sampled installed-source classic front/side fit; no gameplay verdict. |
| Gengar | Older saved gameplay screenshot only; capture/ROM match unestablished, not current acceptance. |
| Kazuya | Not audited. |
| Ken | Not audited. |
| Knuckles | Not audited. |
| MetaKnight | Not audited. |
| Mises | Sampled unbound taunt packed pose; current27/staged41 appearance not qualified. |
| MKnuckles | Not audited. |
| MRGAW | Not audited. |
| MRGAWPLUS | Not audited. |
| MRGAWTHREED | Not audited. |
| Rebecca | Not audited. |
| Rodman | Sampled revised installed-body Idle and board; no current CSS/gameplay verdict. |
| Ryu | Not audited. |
| Scorpion | Priority source/fitted/head/UI/animation sample review; runtime user defects unresolved. |
| Skellington | Historical gallery entrance still only; staging/runtime not reviewed. |
| Snake | Not audited. |
| SubZero | Priority source/fitted/head/UI/menu/run sample review; runtime user defects unresolved. |
| Terry | Not audited. |
| Zangief | Sampled unbound punch contact board; no current43 gameplay verdict. |

Additional source studies sampled: Dragonite neutral front/side comparisons, Godzilla coherent source breath side board, T. rex selected native-rig fit front/side. None is counted as an installed roster appearance pass.

The next appearance correction should first resolve the reported ninja missing parts and malformed heads using the same selected source art, with matched CSS and gameplay evidence. Preserve source fidelity and distinguish actual draw defects from intentionally low-poly textures. No implementation is authorized by this audit report itself.
