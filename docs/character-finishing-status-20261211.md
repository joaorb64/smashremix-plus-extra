# Character development assessment â€” December 11

These are content/integration stages. Offline checks and previews do not establish
hardware stability or user gameplay acceptance. No fighter in this development
pass is newly marked Ready. [Full29 R5](near-completion-rom-r5-20261211.md) is
the last test checkpoint; a later native capture test reproduces its Zangief
grab crash. R6 is being assembled and must pass compiled capture/cleanup before
replacing it.

| Character | Rough stage | Remaining work |
| --- | --- | --- |
| Jack Skellington | Almost ready | Current107 movement and four native entry/Wait GPU boundaries reviewed; natural full round, camera and manual feel remain. |
| Boris | Polish pass | Owned130 jab recoveries are in R5 with normal public export/build parity and complete native combo checks. Small acting debt and manual attack/movement feel remain. |
| Gengar | Polish pass | Owned185 startup is in R5. Native Dash/Run/release/reverse and paired source-mesh movement views reviewed. Game-camera cadence and controller feel remain; tentative punch ideas stay tentative. |
| NFL Blitz | Polish pass | Ground93 is installed. Private air recovery97 passes source/media/two normal exports, isolated compile and an actual native air_fall case. A late ground/air switch has a measured discontinuity; it remains uninstalled pending a continuous transition and full selection/ground checks. Manual feel remains. |
| Bomberman | Polish pass; final ROM integration | Owned69 and the shared Entry/Wait IDLE binding repair are installed. Matched199 export, public default CLI, native entry/two RUN loops, genuine ground/aerial jump/fall/landing and native armed-bomb impact checks pass. Final29 R6 integration is running; game-camera animation quality and manual feel remain. |
| Sub-Zero | Advanced features toward polish | Current105 retains source65 movement and texture-edge repairs. Diagnostic native Wait8/Run5 images show both legs and feet; the originating full matrix run was negative, so these frames do not qualify full movement, costumes or hardware appearance. |
| Scorpion | Advanced features toward polish; Idle correction resumed | Long Idle280 reproduces an elbow-route pop. Endpoint-only correction regresses recovery joins. Worker2 resumes the prepared neutral-preserving source successor with six inherited fractional hand-path/codec failures kept explicit. Canonical182/source61 remains unchanged pending acceptance. |
| Dennis Rodman | Advanced features toward polish | Source33-V7 full1690 and normal public75 export pass. Its isolated compiled23 build/readback/request sizing and smoke255 pass. Complete compiled1735, public adoption and likeness/gameplay acceptance remain. |
| Dr. Mundo | Advanced features toward polish | Classic selected model and throw acting retained. Cleaver hiding/spin are confirmed gaps; private blade-only/two-node presentation preparation continues. Up B is wired, with actual input/recovery proof pending. |
| Zangief | Advanced features; compiled crash-fix qualification | Native capture reproduces the missing heavy attachment. A one-flag experiment passes capture/land/release but reaches a legitimate NoAnim state unsupported by its old reader. Closed source44 preserves the attachment and all17 packets; actual compiled capture, release and complete native destruction remain the R6 delivery gate. |
| CÃº Chulainn | Advanced features; priority acting/detail repairs | Latest user feedback: unnatural upright idle, timid hurley bash, insufficient face/muscle/clothing/shield detail, and a stiff spear throw. Worker1 now owns these passes, beginning with actual binding/source review. Existing throw behavior should be retained; the Gaelic shield motif is still a design direction. |
| Achilles | Advanced features | Stronger heroic Down B acting, remaining movement/kit integration and presentation. |
| Ludwig von Mises | Basic pass toward advanced features | Existing combat/presentation studies need current integration and qualification; no new acceptance inferred in this queue. |
| Dragonite | Native prototype | Model fitting/material/motion work exists; complete functional fighter integration remains. |
| Godzilla | Native prototype | Native deformation/visibility bounds and functional integration remain. |
| T. rex | Rig/animation prototype | Native model emission, gun integration and actor qualification remain. |
| Gyarados | Source/rig feasibility | Native mapping must be resolved before a functional first pass. |

The following sixteen packages retain imported baselines and have not received a
fresh full content/appearance assessment in this finishing run: Cloud, Snake,
Ryu, Ken, Terry, Kazuya, Rebecca, MetaKnight, DKUlt, CBKnuckles, CBMKnuckles,
Knuckles, MKnuckles, MRGAW, MRGAWPLUS and MRGAWTHREED. Their stage is **Imported
baseline; not recently reassessed**, rather than an invented Ready rating.

The rolling pool remains two existing workers. Root owns commits, shared review
and one heavy lease. Current short finishing jobs take priority before Rodman's
complete compiled run. Ninja native appearance and Bomberman public integration
preparation continue independently. See [the current queue](near-completion-queue-20261209.md)
and [the continuation log](character-queue-progress-20261211.md).

This report leaves the pre-existing modified
`docs/character-development-status.md` untouched. Earlier dated assessments and
their narrower evidence remain history.
