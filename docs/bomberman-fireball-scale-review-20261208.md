# Bomberman fireball size and timing review

The Hero-style round fireball remains unchanged. A new lightweight scale plate
decodes the current packed25-joint Idle, default visible DLs, attached sprites
and actual bomb/phase0/phase2 display lists. It uses each corner's VTX-load owner
and applies the Idle hierarchy once. No stale generic decode is accepted.

At declared player/Item scale1, the mesh is264.70 units tall. Its three full
sprite quads extend the bound to299.82 units; that includes transparent margins,
not anatomical or opaque-pixel height. The bomb measures58x90 in XY, including
its fuse. Active blast bounds are440x440; harmless phase2 bounds are484x484.
Those diameters are1.66/1.83 times mesh height, or1.47/1.61 times quad-inclusive
height. The common0.7px/unit plate keeps separate foot/Item-origin datums and
retains geometry below the Item origin. It does not invent native ground
placement, actor Size, stage occlusion, lighting or GPU appearance.

The four existing normal-speed front/side and dark/light GIFs each decode to an
80ms abbreviated prop prelude,18 distinct blast ages totaling300ms, then140ms
of empty retirement illustration. They do not show the full180-update fuse.
Phase0 damages for three updates; the expanding fade is harmless. Existing
closed/outward geometry, four all18 boards and native Item lifecycle evidence
remain separate. Root reinspection found no scale defect requiring a source
change; audio mix, in-game drawing and gameplay size/feel remain manual gates.

Evidence: `artifacts/bomberman/packed-fireball-scale-20261208-v3/scale.json`,
`packed-fireball-common-scale.png` and `root-review.json`; existing
`fireball-tail-curve-review-20261207-v1` contains the four movies/boards. The
new helper is `scripts/bomberman/analyze_fireball_scale_v1.py`. Public hurt-source
adoption continues through its queued two actual exports and compiled parity.
Original image-path availability remains a declared support dependency; a
standalone-source claim is neither needed nor made for this hurt-only overlay.
