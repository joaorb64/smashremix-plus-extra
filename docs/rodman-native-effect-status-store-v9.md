# Rodman observed native body status store

V8 failed23.2 seconds at the request guard and preserved the attempted request.
The four-word correction was right: source pointer240, next pointer250 and
header98003400 all matched. The actual status was59, with no completed status
lifecycle record. The resource body-loader executes the real store instruction
`800E6F9C: AE2B0024` before loading the body; V8 incorrectly assumed status0
when the separate full lifecycle trace was empty. That failure remains intact.

Five new V9 helpers leave the loader, status instruction and effect path
unchanged. The observer records the actual store only after that native
instruction executes, checks its FP/source register/result, and requires the
landing request to follow an observed store59. Both body-load-only and complete
native status-lifecycle contexts require59 and the real resource-row index.
The latter additionally requires its completed lifecycle record. Neither context
receives a status value, and the effect observer grants no full constructor
credit. The original audio73 and native effect13 noforce/empty-pool NULL path
remain unchanged. Actual native effect residency and GPU behavior are unverified.

Readiness and exact short40/stale4/audio3/effect5 command are at
`artifacts/rodman/crouch-motion-20261128/effect-status-store-preparation-v9/readiness.json`.
Logical guard controls are separate from native execution. Fresh entry,243,
1690 and compiled75 acceptance stay unset; canonical63 is unchanged.
