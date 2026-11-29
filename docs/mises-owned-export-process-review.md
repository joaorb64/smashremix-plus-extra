# Mises owned export process checkpoint

Actual builder process6 passed with receipt `2a5d154b`; actual export process6
passed with receipt `3c3c68db` in `owned-export-process6-v3`. Both retain the
candidate Popen object, exercise a real child tree on timeout, preserve a separate
sentinel, and preserve the primary exception when reporting fails. Normal and
nonzero CompletedProcess/check behavior is covered at both export boundaries.

The first export harness failed because its isolated AST namespace omitted
`Path`. The new harness adds only that namespace entry. The candidate export
function remains `4d847ab5`; the held builder remains `bbdd6065`. The failed
receipt is preserved. Root review is
`artifacts/mises/root-owned-process-review-v1/review.json` (`ab717132`).

Three named modules are checked in as inert support: `normal_owned_export_v1`,
`normal41_pipeline_v2`, and `normal_pipeline_v2`. Existing public entry points
are unchanged. The prospective production builder, authority and wrappers remain
held. Its next authority transition must explicitly pin the actual builder
receipt and the new export-v3 receipt path; it must preserve the older freeze.

This checkpoint does not qualify source export, native contacts, package
installation, canonical repeat, timing budget, public parent completion, or
gameplay. The fresh full constructed/contact run is still required. Current27,
source25 and native17 remain unchanged. No dependencies were installed.

The named artifact authority successor is now prepared at
`owned-export-authority-preparation-v3/readiness.json` (`704ccf8a`), independently
reviewed by root `3d3fec6d`. Exactly three assignments change: the actual builder
receipt pin, actual export-v3 receipt pin and its new path. Every authority
function AST stays exact. The current closure explicitly grows151 to154 for
the three inert tracked modules; old151/221/133 archives remain unchanged.
Timing and all five production pins remain unset. This held authority is not
installed into the public builder.
