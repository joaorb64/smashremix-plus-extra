# Bomberman native forward and backward throws

Both fresh-context native throw cases pass on unchanged scoped ROM751fe453:
forward130.37s and backward132.26s. Independent raw-receipt audits also pass.
This closes held-input selection, authored release events, native throw damage
and finite detachment for the tested cases. Stationary grab reach, stock
lifecycle, launch tuning and manual gameplay remain separate.

Each case earns the same real incoming-DK capture and three paired A8 held
updates described in [capture/hold](bomberman-native-capture-hold-20261207.md).
One owner controller pulse is then consumed by the native CatchWait interrupt.
The common selector receivesFalse and selects A9/AA from current stick×LR;
the fixture restores only the controller byte. It does not call a forced
throw status or fabricate capture links.

| Native evidence | Forward | Backward |
| --- | --- | --- |
| Own motion parameter / File |148 /5647 |149 /5645 |
| Status |A9 |AA |
| Source event clock |14 |17 |
| Event word |5C000001 |5C000002 |
| Flag2 field value at FP+184 |1 |2 |
| Release LR argument |−captorLR |captorLR |
| Native backward selector |0 |1 |
| Actual victim damage |7 once |8 once |

The actual event interpreter writes FP+184 at800E0128. With flag1 zero,
ThrowUpdate reads it in the8014A0D8 branch's delay slot at8014A0DC, then
again at8014A110. Native thrown physics runs before the same victim reaches
8014AFD0. The actual authored descriptor supplies damage7/8, angle45,
growth80/85 and base35; the release flag and both relationship fields clear
through native stores. No abort-release API substitutes for throw detachment.

The direct throw stale calculation returns7/8. Its native percent commit runs
through the captured ROM's patched writer80446354, with release→commit→store
ancestry preserved. Exactly one positive victim-percent write occurs. A second,
legitimate nested victim-animation stale calculation remains recorded and is
not misattributed to the captor's throw. Both cases return to Wait and retain
eight final updates without capture links, duplicate release or extra damage.

The complete throw sequence includes the real native battle camera and quake
updates. Native viewport and camera constructors use the stock VS arguments
before IT initialization. No camera pointer, CObj or quake callback is patched
or suppressed. This does not render a camera frame or establish GPU appearance.

Earlier failed fixtures remain preserved: the first forward case applied7
damage but omitted the battle camera required by quake; later predicates
incorrectly demanded only one global nested stale calculation and omitted the
valid branch-delay field-load path. The final fresh F/B matrix uses corrected,
causally scoped observations throughout; no ROM or package change was needed.

Evidence: `artifacts/bomberman/native-throw-forward-20261207-v4/actor.json`,
`native-throw-backward-20261207-v1/actor.json`, and
`native-throw-matrix-job-20261207-v1/independent-audit.json`.
The matrix job retains its exact helper snapshot, argv and logs. Reproduce
through the shared heavy helper using `probe_native_capture_hold_v1.py`,
matching capture, fresh output, `--stage 6 --target-x-offset 32
--incoming-target --throw-direction forward` or `backward`.

Applied damage and observed finite states are accepted here. Launch direction,
knockback magnitude, standing grab feel, physical controller behavior, final
pixels and hardware stability are not inferred from those results.
