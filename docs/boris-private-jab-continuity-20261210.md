# Boris: private native jab continuity checkpoint

Canonical Boris129 and the delivered full29 R3 ROM are unchanged. The private
131-file trial adds two owned ASM files and overlays two existing includes;
all127 other inputs, the selected GoldenEye assets, authored scene and82 motion
packets remain exact. No shared hook/process or physics change is installed.

The trial captures the actual25-body DObj pose during the native pre-reset
status callback, consumes it within the synchronous wrapper/status/late-hook
transaction, and scrubs cached pointers before returning. Native release-first
tweening and same-clock parser priming preserve the original contact4/5 and
ordinary motion packets. Four transient records occupy4,288 static bytes;
this is not a full-scene8Mi peak-memory qualification.

Source review caught two unreachable interrupt stores after unconditional
branches in stage5. Stage6 moves only those two stores before the branches.
All52 compiled synthetic pointer/cookie/callback controls pass, including the
four new callback-installation cases. Stage5's earlier48 controls did not cover
that installation defect and remain explicitly historical.

The isolated compiler's first append failed because its private workspace
omitted the appender-owned `version.txt`. CompilerV3 includes and protects that
input. Append, assembly and complete typed static readback pass with all six
source/shared-output protections. Main/model and all82 motions match the
authenticated baseline; the new compiled source role is131, not a projected129.

- Private ROM: `e250e46f50f015e62322a733551bddfcff0e7566e64e4652c84c3b6fe4f83910`
- Symbols: `49658d89d3400e26f41845e720eadf5043eb067b10415a21b4ed43a8f701a655`
- Build receipt: `2650363184b0db000ccac00d3d9f2233c3d0db4ebef970ed52e6299942aef146`
- Static readback: `b3d7ec2643695ad07997dd7bfdbbcb510cae8076ece24da81d8d661eff0ad200`
- Actual scoped fighter ID: `0x4D`.

The first real-chain observer falsely classified normal handoffs as missed
clocks: `_missed_fallback` and `_handoff` share the compiled address8059F5C4.
That failed receipt remains `cae74c38...`. ObserverV3 authenticates the four
actual BNE words and NOP delay slots and records their register operands and
taken decisions, including all25 cursor/wait/frame/rate signatures. A taken
fallback still refuses the normal-rate test; no runtime, clock or tolerance
changed to correct the observer.

The fresh one-facing early-chain smoke passes221.3s with58 actual native GC
updates,293 returned events,20 observed fallback decisions and zero taken.
Raw A pulses3/12/23 produce Wait/Jab1/Jab2/Jab3/Wait. Incoming clocks10/12 are
captured bit-exactly, priming3/4 preserves the visible pose and protected FP,
and the next ordinary players reach exact contact4/5. All remaining ordinary
packet observations have local residual0. Four Wait suffix updates, native
AObj/FP destruction, post-GC/post-destroy pointer scrubbing and readsets pass.
The receipt is `a5d9a85c69fc426916952a5747f4a3cac2f480ddf8bd10d8657c3cf29d3e0a9d`
under `artifacts/boris/jab-blend-private131-build-20261210-v3`.

This qualifies one private native chain, not the aesthetic change or a public
package. Paired recorded-native-pose review is next. Both facings, fresh late
baseline chains, the full legal input window, interruption/reuse and animation
rate/skipped-clock controls remain gates before adoption. GPU/full-scene/manual
acceptance is separate. The worker pool continues; tentative kick ideas remain
tentative and no emulator or save was touched.

## Critical visual hold and bounded rate diagnostic

The fresh76-view recorded-native-pose reconstruction passes9462fffc with
unchanged inputs. Its direct rigid source renderer uses authenticated local
source vertices and actual25-body native TRS; this is not RSP/GPU drawing.
The earlier Blender bone roundtrip failed an underestimated numerical budget
before pixels and is preserved separately. The successor checks binary64
forward propagation and F32 source-point quantization without fitted tolerances.

Root and independent worker reviewba25c82a both HOLD promotion. Body resets are
smoother, but Jab2 startup1..3 and Jab3 startup1..4 lose raised-palm anticipation
and read as low-hand repositioning. Original contact poses stay unchanged.
Smaller numerical pose jumps do not establish better attack acting.

A two-context baseline/private speed2-at-Jab2-clock2 diagnostic is separate
from the successful normal-rate smoke. The first167.2s runadcbba10 stopped on
an invalid deque slice in the host write observer, so it reached no feature
verdict. Successor driver028ee4af captures the complete native API write
interval in an unbounded temporary deque and restores the original bounded
history. Five host retention/refusal controls passf37b66ac; actual speed API,
26-field plus40-byte stack checks and all runtime thresholds remain unchanged.
The new actual diagnostic is queued through the same lease. Its outcome may
block this private approach; no runtime clock repair or public install is
implied. Source-only recovery/startup feasibility is next if it remains held.

The actual two native contexts completed in212.1s and were preserved as
d2f1028c. Its aggregate comparator then mistook attack joint_id for DObj*, so
that aggregate remains failed. Read-only analysise1718b42 checks the exact
retained data and confirms the counterexample: baseline Jab2 clocks4/6/8/10
versus private Wait0/1/2/3, with an actual taken rate-fallback BNE and all25
NULL/finished/frame0/rate2 tracks. Native API writes, both225-AObj returns and
FP pools pass. The unrecorded attack DObj* field is explicitly unproved.
Reject private e250/runtime131 for adoption; no remaining long cohort or clock
repair is warranted. Continue a recovery-only source alternative preserving
the original raised-palm startups, contacts and native clocks.
