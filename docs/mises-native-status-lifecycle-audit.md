# Mises pending status callback audit

The next full contact run is held for a corrected status service. A read-only
audit of the actual Mises ROM (`b9a5a400…`) confirms the same native callback
field and invoker found during Rodman's new crouch-player preparation:

| Address | Actual word | Meaning |
| --- | --- | --- |
| 8014FD40 | AF0F0A0C | AttackLw3 constructor stores pending callback at FP+A0C |
| 800E74B4 | 8E220A0C | SetStatus reads that pending callback |
| 800E74B8 | 50400005 | Native NULL branch |
| 800E74C0 | 0040F809 | Native indirect callback call |
| 800E74C4 | 8FA40090 | Loads the actual fighter GObj argument |
| 800E74C8 | AE200A0C | Clears pending callback after return |

The primary `ftmain.c` calls and clears `proc_status` before selecting/loading
the motion. FP+9D0 is animation heap storage, not that callback. Frozen
`normals_native_context.py` and `normal41_player.py` currently read/call/clear
9D0 in their supplied status/resource service. They are preserved unchanged.
The actual audit is
`artifacts/mises/attacks-20261128/pending-status-field-audit-v1/field-audit.json`
(`e27b24ba…`). No native CPU or package mutation ran during this audit.

Source41 export `a5f27c08…`, all source geometry/animations, qualified canonical27,
and the historical V3 input/contact records remain intact. Input `5c8dc51e…`
and smoke `4691ef57…` establish their recorded fixture scope; they do not verify
the corrected A0C lifecycle. Do not launch the old112-helper full contact job
or activate the three proposed production copies using those old receipts.

After Rodman's new service is reviewed, prepare separate Mises source/captured
successors that execute the exact pending-callback fragment with the real
caller frame and preserve animation heap. Require fresh native input/body/
combo/end-clock evidence, fresh cold-versus-independent contact smoke, then
the full42 startups/480 samples/168 surfaces/126 own11 victim controls before
installation and production adoption. Preserve every source/physical bound and
old110/112 maps; all future acceptance pins remain unset. Cu's current120-helper
job imports neither affected Mises helper and is unchanged.
