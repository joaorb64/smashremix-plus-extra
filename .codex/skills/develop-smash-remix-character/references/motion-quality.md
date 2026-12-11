# Motion quality pass

The target is fluid, convincing, appealing movement that looks polished and
intentional in the character's style. Technical validity and artistic quality
need separate judgments. Perform this pass on changed groups during development,
then cover the whole fighter before calling its motion polished. First-pass
builds may still be supplied with clearly identified visual work remaining.

## Establish coverage

Inventory the current reachable actions from bindings and move/status data,
including inherited clips and compatibility fallbacks. Review these families
as applicable to the fighter:

| Family | Coverage |
| --- | --- |
| Ground attacks | Every jab/chain/rapid loop and exit, tilts and directional variants, dash attack, all smash attacks. |
| Air attacks | Every aerial, recovery and landing. |
| Specials | Every ground/air form; startup, charge/hold/loop, contact or release, travel, recovery, landing and return. Include prop, projectile and effect timing. |
| Grabs and throws | Reach, miss, capture, hold/pummel where present, each throw, victim alignment and release. |
| Everyday movement | Idle, walk speeds, dash/run, starts/stops/braking, turning and direction reversal, crouch entry/hold/exit, jump preparation, forward/back and air jumps, fall and landing. |
| Reactions and recovery | Shield/evade, hurt, knockdown/get-up, ledge actions, helpless states, KO/rebirth and other reachable compatibility motions. |
| Character acting | Taunt, entrance, selection, victory and losing motions. |

Review connections as well as isolated clips: repeated movement cycles,
idle-to-movement and back, acceleration/braking/reversal, jump-to-fall-to-landing,
attack chains/cancels, and relevant interruption or ground/air switches.
For paired actions, inspect both actors together before judging alignment or
contact. A solo throw preview cannot establish that the victim interaction looks
right. Group actual aliases when appropriate, while checking their distinct
entry/exit contexts; shared bytes alone do not establish the same visual result.

## Inspect the motion

Use evidence matched to the current source/export/candidate. Identify which
version is being reviewed and distinguish installed motion from private studies.
Start with complete motion at nominal playback speed and a gameplay-facing view
at a useful display scale. Inspect front/side views, slower playback and key
poses to diagnose concerns. Watch multiple cycles for loops and include entry
and exit. Sparse contact sheets or data-only sampling can support a provisional
finding, but cannot establish complete fluidity or pacing acceptance. Label
review-speed changes; a half-speed GIF is not nominal gameplay timing.

Compare saved source and exported/decoded motion when available to separate
acting weaknesses from export artifacts. Use captured native/gameplay context
when available for world movement, floor contact, camera, effects, paired actors
and transitions. Record missing context as an open gate. The user operates the
emulator; continue useful offline work while gameplay evidence is pending.

Ask whether each motion communicates its purpose and character convincingly:

- Preparation, action/contact and recovery have readable poses and timing.
  The action has appropriate energy and weight, with a believable source of
  force and a purposeful finish. Powerful and light actions should read so.
- Torso, hips, limbs, head and props contribute where the action needs them.
  Flag parked bodies, isolated limb swings, repeated generic poses, weak
  silhouettes, mechanical timing and unintentional freezes.
- Arcs, balance, support and follow-through fit the action. Flag visible pops,
  jerks, unintended slides, penetration, unsupported get-ups, awkward joints,
  unexplained rotation and abrupt resets at transitions or loop seams.
- The result has the intended personality and visual appeal. Smooth curves
  alone do not establish good acting. Preserve deliberate snappiness, holds,
  exaggeration and restrained or nonhuman styles; adding motion everywhere can
  make them worse. Use suitable source-game/reference motion when helpful.

Measurements such as pose/velocity discontinuities, held-pose duration, contact
drift or joint contribution can explain a visible problem. They are diagnostic
evidence, not a universal naturalness score or arbitrary minimum-motion target.
State uncertain aesthetic judgments as judgments with reasons and confidence.

## Record, refine and repeat

Keep a compact coverage table in the character's existing progress notes:
action or justified group, reviewed version/evidence and playback context,
verdict, specific weakness/next correction, and missing gameplay evidence.
Use **Unreviewed**, **Needs work**, or **Acceptable offline**. Mark an absent
family not applicable only when genuinely absent. Give acceptable actions an
explicit verdict too. State reviewed/total action counts and transition coverage
in handoffs. Label partial passes as samples; omitted actions have no implied
pass. Reuse prior coverage only while the relevant motion, bindings and context
remain valid.

Identify and correct clear visual defects within the requested work without
waiting for the user to discover each one. Work in coherent owned groups,
preserve intended mechanics and character style, export a matched set, and
re-review changed actions plus their affected transitions. Route ambiguity that
changes gameplay or character identity to the user while continuing independent
work. Existing ownership, resource lease and build rules still apply.

End a pass with the artistic verdict, remaining weak motion, unreviewed coverage
and specific unavailable evidence. Do not label the fighter's motion polished
while material visual problems or required review coverage remain open. Offline
acceptance does not close live gameplay/feel acceptance. When the evidence is
adequate and the motion looks convincing, record that and move on; do not invent
extra animation merely to keep a polish pass running.
