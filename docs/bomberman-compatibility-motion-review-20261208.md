# Bomberman compatibility motion review

Eight source-bound compatibility packets were reviewed on the current packed
Hero model:033 Pass/ShieldDrop,052 DamageFlyTop/ShieldBreak,057 DownBounceD and
aliases,061 TechF,071 ShieldOn,079 CapturePulled and alias,084 Thrown1,086 CliffCatch.
This covers8 of80 resolved unique compatibility packets, not all143 physical
files or every native lifecycle.

Exact packet flags, byte hashes and all integer poses are preserved. Frame
counts are26/61/27/41/5/4/41/9, including endpoints. The complete pass produced
856 view frames: front/side common-world overviews and fixed-per-clip inspection
views. All32 GIFs and complete boards are saved. Another32 companions use nominal
60-sample timing; displaying a terminal pose for one review sample and repeating
a finite GIF are presentation choices. They do not establish native duration.

The old owned-motion preview helper omits common TransN/XRotN tracks. The new
named compatibility renderer composes those ancestors once, including cumulative
X scale for attached sprites. It keeps absolute decoded root tracks; native
world-motion extraction/cancellation is not modeled. YRotN is a shield sibling,
not a body ancestor. The current Main/model pair is decoded afresh and matched
byte for byte before rendering. All275 canonical source files remain unchanged.

All16 complete front/side inspection boards were examined. No missing or
detached parts, broken body hierarchy or severe limb deformation was identified
in these decoded views. The compact bounce/roll silhouettes and return poses
remain usable compatibility motions. TechF's long absolute root track makes its
side overview too small for anatomy review:41 additional fixed-world1024-pixel
frames and explicitly labeled, unresampled recentered anatomy crops resolve
that visibility limit. The original world frames and crop coordinates remain
available; the crops supply no root-motion or floor-response acceptance.

These are geometry reviews at neutral face0/default parts and costume0. There
is no shield object, captor, throw physics, ledge anchor or stage support in
these previews. Occlusion by the large helmet during a tumble is not evidence
of missing limbs. Apparent height, sliding or floor intersection cannot be
classified as gameplay defects from these solo views. GPU and manual appearance
acceptance remain open. No source motion was replaced by this pass.

Evidence: artifacts/bomberman/compatibility8-preview-20261208-v1 and
compatibility8-media-20261208-v1. Next actionable Bomberman work is the bounded
stationary-grab gameplay-envelope trial, followed by matching native/public
qualification before any adoption.
