# Gengar native ground movement — December 11

Current owned185 source and the selected Stadium mesh/textures remain unchanged.
The actual R4 native movement cases now cover Dash startup, Run release and Run
reverse. R5 preserves all Gengar File payloads; these are R4 case receipts, not
a claim that the input cases were rerun inside R5.

Each case constructs the fighter through the current native scene/resource path,
runs entry to Wait, then uses native Man input and actual GC updates. Corrected
raw stick input is SYController X at byte +8. The earlier +2 writer targeted a
button field and produced no stick input; its negative remains separate.

- Dash: 120 entry updates and eight actual ground-Dash updates.
- Release: 120 entry updates and 52 movement updates, including Run → Brake →
  Wait. The actual release enters Brake from Run clock3, rather than a guessed
  source endpoint.
- Reverse: 120 entry updates and 47 movement updates, including Run → TurnRun →
  reversed Run. Exactly one native Update12 consumes the reverse flag/LR change;
  the recorded body pose does not rotate at that instant. TopN facing changes at
  the resumed Run setter.

The cases check the actual 32 body joints plus structural nodes, finite
transforms/physics, native descriptor/cursor boundaries, returned native calls
and complete object cleanup. Each returns 124 unique AObjs from168 to44 and
restores the fighter pool. Source, consumed code and native-ROM protections pass.
Device/ROM transport boundaries and the directly stepped task scope are recorded
in the receipts; this is not a full natural scheduler/gameplay acceptance.

Recorded native poses were also rendered on the existing source mesh, applying
actual TopN once and retaining the separate TransN relationship. There are59
release plates and60 reverse plates per view, including untimed callback
boundaries. Root viewed the complete paired reverse boards and full front release
board; independent review additionally covers every release RAW/GIF state.
The complete body and limbs remain coherent, with held ghost glide, restrained
braking and TurnRun tilt. No concrete source correction follows from these views.
The hard visible facing switch agrees with the recorded native setter.

These previews do not measure packed display-list/material selectors or native
GPU pixels. Full-speed game-camera cadence, glide preference and controller feel
remain manual acceptance items. Source, physics and move behavior were not edited.

[Release preview](../artifacts/gengar-native-movement-preview-20261211-v1/release-world-X-media-v1/release-world-X-recorded-native53-nominal60Hz.gif)
· [paired reverse boards/review](../artifacts/gengar-native-movement-preview-20261211-v1/reverse-Root-contact-boards-v1/Root-review.json)
· [release peer review](../artifacts/gengar-native-movement-preview-20261211-v1/release-world-X-peer-review-v1/critical-review.json).

Actual native cases and peer reviews are under
`artifacts/gengar-native-man-smoke-20261211-v1` and
`artifacts/gengar-native-run-transition-preparation-20261211-v3`.
