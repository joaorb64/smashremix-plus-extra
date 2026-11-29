# Unbound shield timing refinement

The actual quarter witness `471ffa79` and root review `da2f9cf7` reproduce
compact9.5's unchanged raw rotation failure `.0047777580253446535` at joint4,
upper_arm.L. Its nearest-SO3 diagnostic `.0047704166336534895` closely matches;
the source local Gram deviation is only1.27e-7. This is real interpolation
fidelity loss, rather than sufficient evidence of a trace-roundoff false alarm.

The source runtime local Euler at9.5 is approximately
`[-.0809247941,-.2313548923,-.2525570989]`; the packet has
`[-.08203125,-.2294921875,-.248046875]`. Its Z difference is−.00451022.
Actual packet9 and10 endpoints linearly interpolate exactly. The source basis
Euler also interpolates linearly, but conversion through the real source bind
frames produces a nonlinear runtime Euler path between integer samples. The
existing60Hz exporter samples integers. Its codec merges only identical packed
integer slopes, without approximate key decimation. Original packet/candidate
and both failed audits remain negative references.

This separate source31 candidate appends two reversible timing proposals:

| Reference retained intact | New unbound take | Source ticks at60Hz |
| --- | --- | --- |
| Compact36 | Compact timing2 | 72 |
| Wide44 | Wide timing2 | 88 |

Only key, handle and marker times double. The original normalized arc, keyed
values, interpolation and handle types remain exact. The slower proposal is
not a gameplay timing or slot choice. All29 existing Actions, original16 native
packets, both negative study packets, current42 package files, actual rig,
meshes, UVs, textures, materials and visibility remain protected. No writer,
codec, motion flags or numerical measurement is changed.

`author_shield_timing_v1.py` copies the two Actions into an ignored scene copy.
It requires exact normalized curve/marker records and all26 basis/global pose
matrices at642 quarters before save and after reload. All18 reference packets
reexport RAW-identically, and both new finite packets reproduce after reload.
The actual source31 author, packet sizes and geometry outcomes remain pending.

`audit_shield_timing_v1.py` retains the original source/skin/packed arithmetic,
independent25-body reader, all4174 faces and every existing bound: TOTAL2,
motion2, rigid.003, local rotation.00401, local translation.1252, fixed links.1251,
sole/floor/plant2, carrier.25 and quarter angle.5. Planned coverage is642 quarter
poses,7062 own-region rows and four complete actor/held-prop Idle joins. A
source timing change cannot substitute for these checks. No pass is predicted.

After actual author and strict audit success, the new source and packed
front/side adapters cover all162 integer poses per mode/view:648 RAW images,
eight GIFs and sixteen full RAW/actual-decoded contact boards. They use the
same material, projection and indexed-to-decoded timing code. The native clip
is finite; the preview GIF explicitly repeats with one ordinary sample at EOF
and no extra terminal hold. Root reviews every sequence before acceptance.

Exact frozen source helpers, actual inputs, causal row evidence and root-only
author/audit/preview/encoding commands are in
`artifacts/cu_chulainn/shield-study-20261129/timing2-preparation-v1/readiness.json`.
All actual source31/strict642/visual/native positives remain None. The worker
performed only code, AST and data-byte inspection; no Blender, export, render,
native, save, install or process job ran. Source29/36/44 remains intact.
