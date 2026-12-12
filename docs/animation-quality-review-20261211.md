# Animation quality review — December 11, 2026

This is an assessment for comparing the agent's judgment with the user's
intuition. No fighter source, moves, timing, physics or exports were changed.
The two existing finishing workers retain ownership of their packages.

The reviewer inspected saved offline pose sequences, contact sheets and
installed animation packets. This was not continuous gameplay observation or
an evaluation of control feel. Required repository notes exposed earlier user
feedback and previous reviews, so this is not a blind experiment. Confidence
below concerns the visual judgment, not agreement with the user's taste.

## Findings, in order of confidence

| Fighter and move | Judgment | Specific evidence | Confidence |
| --- | --- | --- | --- |
| Mises: ground Neutral B book strike; ground Up B book hop | Underdeveloped body acting. The book arm announces the move, while the body gives relatively little preparation or response. Neutral B reads more like presenting a book than putting force through it. Up B's body pose does little to sell takeoff. | Current-source-matched three-quarter packed poses show a mostly upright trunk and small changes around the book gesture. In current Neutral B, local spine pitch spans 4.59 degrees; head local rotation is constant. Up B local spine pitch spans 4.03 degrees. These are local channel measurements, not world-motion measurements. Physics travel is absent from these previews, so the Up B concern is about the pose, not the actual trajectory. | High for sparse acting in Neutral B; medium for Up B in gameplay. This is the strongest additional finding beyond the particular stiffness reports read in the notes. |
| Boris: Jab 1, Jab 2 and Jab 3 slaps | Repetitive attack identity and a conspicuous crouch/reach pattern. The hands alternate, but the deep low-contact body silhouette repeats; the sequence lacks a clear visual progression toward a finisher. Jab 1/2 recovery also parks very early. | Existing front/right contact boards show all three low slaps close to the down-tilt posture. The current owned130 source/decoded sequences preserve that attack acting while improving recovery. Current packets hold their exact final pose from tick13 through22 in Jab1 and tick11 through20 in Jab2: nine tick intervals each. At nominal60Hz that is150ms, but actual animation rate, chaining and status changes determine what gameplay displays. | High for repetition and the held pose; medium for their contribution to actual combo feel. The earlier jab/recovery concern was already recorded, so this is confirmation plus a concrete visual diagnosis. |
| NFL Blitz: ground Down B tackle, especially startup0..7 | The launch reads as tipping a fairly straight body into the dive. The transition is legible, but the preparation and trailing-leg action give too little sense of an athlete pushing off. This is a weight/force concern, not a claim that interpolation is broken. | The complete paired source/decoded side board shows the upright body progressively rotating toward horizontal with limited preparatory compression. Front poses corroborate the change. The later ground recovery has substantially clearer contact and body sequencing; it is a positive comparison within the same move. | Medium. Actor motion and game effects could strengthen the impression. Existing tackle work and notes were visible to the reviewer; the startup critique is the particular observation made here. |
| Bomberman: Run | Still visually dominated by the leg cycle. Hands hang close to the body and the head/trunk remain quite upright; the newer follow-through is subtle. This may read as a toy being carried forward rather than a character driving the run. | All33 side poses from the previous and newer pass, plus12 sampled front poses from the newer decoded pass, were inspected. The newer pass does add motion; calling it unchanged or wholly stiff would be inaccurate. It preserves the clean silhouette and restrained style. | Medium to low as a request for further change. Minimal Hero-style acting is intentional, and world movement/contact were not reviewed. The user had already identified movement stiffness. This is a lower-confidence remaining concern, not a rejected run. |

## Version and evidence boundaries

The critique concerns these saved/current-workspace identities. They should not
all be assumed to describe the exact unidentified ROM from the user's playtest.
In particular, Bomberman Run69 is newer than the previously delivered R5
baseline. Other chats may advance the workspace after this snapshot.

- Mises's signature preview scene SHA256 `b82287921de1b40d6bd72a817dee3ddfebc13dfda9f624fe1f87c58041207cce`
  matches the current scene. Its profile and native model also match the preview
  manifest. The special GIFs contain sparse poses with presentation holds;
  they do not establish continuous pacing. Separate book-normal studies were
  inspected initially, then excluded from the installed-move findings because
  their new bindings are uninstalled.
- Boris's canonical scene matches its owned130 contract, whose source-author
  hash `a6c8ca0a…` matches the inspected recovery media. The old contact board
  is historical; it illustrates the retained attack poses, not current recovery.
  The repaired current recovery is not being described as the old reset defect.
- Blitz's inspected Ground93 scene SHA256 `7b92d510f7cfc19eecc296fcb0350e637e099e65f7810e3a7cfa56d4be07af8d`
  matches the current scene. Its47-frame GIF deliberately plays at30fps against
  native60Hz clocks. Use ticks, not that review movie's elapsed time, for gameplay
  timing conclusions. No private airborne study is included in this finding.
- Bomberman's current RUN packet SHA256
  `cc15fba803145e4d622432f88d7949bf86a23d5f46aa5f6b576622857eb861b4`
  matches the newer decoded preview. Its33-frame GIF also plays at half speed.

Local evidence is under
`artifacts/animation-quality-review-20261211-v1/`: `evidence.json` records
six inspected sequences, exact input hashes, sampled frames and GIF durations;
`metrics-and-provenance.json` records the current-packet holds and seven passing
source/media provenance checks. The light read-only sampling job ran once
through the existing heavy-resource helper; all six packets were unchanged
during sampling. This is no new build, native execution, GPU or manual gameplay
acceptance.

Useful preview entry points:

- [Mises Neutral B](../artifacts/mises/signatures-20261126/v3/nsp_ground-three-quarter-packed.gif)
- [Mises Up B](../artifacts/mises/signatures-20261126/v3/usp_ground-three-quarter-packed.gif)
- [Boris current Jab1 source/decoded](../artifacts/boris/direct-ready-recovery-source82-review-20261210-v5/complete-and-changed-quarters/media/JAB1-right-nominal60Hz.gif)
- [Boris retained attack contacts](../artifacts/boris/finishing-jab-baseline-20261210-v1/current-jabs-right-board.png)
- [Blitz ground tackle source/decoded](../artifacts/blitz/grounded-tackle-source-decoded-preview-20261210-v7/DSP_GROUND-side.gif)
- [Bomberman newer Run decoded](../artifacts/bomberman-run69-current-mesh-source-decoded-preview-20261211-v2/NEW_DECODED-side-30fps.gif)

## What the agent can contribute to the feedback loop

The agent can independently flag weak silhouettes, repeated poses, motion
confined to one limb, abrupt joins, unsupported body actions, and poorly staged
anticipation/contact/recovery. Channel motion, timing holds, spatial joins and
contact motion provide evidence for some of those judgments. No single number
measures blandness, naturalness or character appeal; mathematical smoothness
does not imply convincing movement, and extra motion can make a good restrained
animation worse.

For subsequent finishing passes, the reviewer should record an artistic verdict
separately from technical validation: name the weakest phase, explain its visible
cause, compare it at nominal speed and in game context when evidence is available,
and say whether it remains a placeholder or is a convincing finished choice.
Any proposed correction should preserve gameplay timing and accepted transition
behavior unless a separate gameplay change is requested. The user's contribution
remains crucial for control feel, character personality, preferred exaggeration,
and failures visible only in real matches.

The immediate next step is to compare these four judgments with the user's
hits/misses before turning them into another set of animation edits. Do not
silently add all four to the implementation queue as confirmed defects.

## Blind comparison of Bomberman's run

One independent reviewer received only unlabeled front and side views of the two
packed runs, with the same mesh, camera, scale and all 32 steps of one loop.
The reviewer called it a **tie at play scale**. Both read as brisk, jaunty marching.
The upturned leading boot and lifted heel made the stride clear from the side.
The upright head and low gloves still looked slightly stiff in both versions.
The reviewer inspected the pose sequences, including silhouettes at roughly
40 pixels tall. The viewer exposed stills, so the verdict covers poses and
readability. Playback timing and controller feel remain open.

A was Run69 with added upper-body follow-through. B was the earlier run.
The difference was too small for this reviewer to prefer A. A side-by-side
look at Bomberman travelling across a stage would answer a different question.
[Clip A](../artifacts/intent-review-20261211/A.gif) · [Clip B](../artifacts/intent-review-20261211/B.gif)
