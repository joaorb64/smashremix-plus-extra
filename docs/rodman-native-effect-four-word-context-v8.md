# Rodman four-word effect context

The actual V7 entry run failed21 seconds after12 body rows and four stale
controls, at its effect request guard. Original audio73 still passes. The
retained effect command is four words, not the three assumed by that guard:
primary FTMotionEventMakeEffect contains s1/s2/s3/s4, and the captured native
handler advances its stream by16 bytes before calling ftParamMakeEffect.
At effect offset240, the real next stream pointer is250; argument word24C is
zero and the following EOF at250 is also zero. Source bytes are unchanged.

The same audit distinguishes the existing cold resource-entry fixture from a
native status transition. Cold fixtures have no completed status-store trace
and retain status0; they prove resource/body decoding only. Constructed fixtures
must retain the real stored status3B and a matching completed native trace.
V8 checks both exact environments plus the actual landing resource-row index.
It never assigns an action/status or grants constructor/physical credit to a
cold fixture. Native effect13's empty-pool NULL path remains unchanged.

Five new private V8 helpers preserve all V7 helpers/receipts. They correct the
16-byte pointer guard, retain actual attempted-request diagnostics before any
register restore, and apply explicit cold/constructed status checks. A bounded
logical preflight verifies both positive contexts and rejects mismatched status,
history, row index and the old12-byte advance. These are validation controls,
not native execution evidence. All actual V8 entry243/full1690/compiled75
acceptance remains unset until fresh same-helper runs. Canonical63 is unchanged.

The exact captured words and root-only short command are frozen at
`artifacts/rodman/crouch-motion-20261128/effect-four-word-preparation-v8/readiness.json`.
The first job still requires all40 body samples, four real stale controls,
three audio and five effect corruption rejections. No effect/GPU/particle
residency, resource omission or relaxed physical bound is introduced.
