# Bomberman native ground and air release events

All three new source-event scenarios pass on the installed Hero-audio ROM
`751fe45358cc3cf85211aad912e4dbf93c5645beb49360649584482b2421726e`,
fighter0x4D. The previously qualified ground-throw event remains separate.
No package or ROM bytes change in this checkpoint.

| Scenario | Actual status | Source flag clock | Release mode | Native factory input velocity | Time |
| --- | --- | --- | --- | --- | --- |
| Ground place | E3 | 9 | 1 | 0,−8,0 | 43.53s |
| Air throw | E0 | 8 | 0 | 43,24,0 | 51.35s |
| Air place | E4 | 9 | 1 | 0,−8,0 | 54.58s |

Each fresh context constructs and registers a real Man0 Bomberman with the
native stage/GC/FT/File/Item infrastructure. Ground placement executes the real
DropGround read-only predicate and selects E3 with no eligible own bomb present.
The mode2 predicate is distinguished from the later registered mode1 release.

Both air scenarios use the actual KneeBend API8013F408 with verified button-source
enum2. Three native updates transition status20→22 and produce genuine ascending
air kinetics with vertical-velocity word429AFFFF. No fighter position, input,
kinetics, velocity, source clock or event flag is seeded. The air-special
initializer then runs, and actual release still occurs in air kinetics1.

The native animation setter raises flag1 at its authored logical8/9 clock. The
registered owner process clears that flag at the exact custom consumer before
one release and one successful factory birth. Factory position is checked
against the live actor at release: +85LR horizontally, +165 for throw or +40 for
placement. Facing is the native integer+1 in these cases. Each birth retains
native owner/creator identity and runs a suffix of at least16 updates without a
second release. Logical animation clocks are not scheduler iteration numbers.

The fixture ends with the bomb explicitly live. Complete projectile trajectories
and retirement are covered by separate lifetime/contact gates. These scenarios
prove invoked initializer→source event→registered consumer→factory integration;
physical controller selection, both facings, conditional kick selection,
airborne self-hit, stock replacement, all-stage behavior and GPU/gameplay
acceptance remain open. Declared ROM/DMA/decompression/audio service boundaries
remain unchanged.

Evidence: `artifacts/bomberman/source-release-matrix-20261207-v2` and its durable
job logs/source snapshot. The first attempt compared an integer status against
a shadowing Python helper function, then its fault logger sliced a deque. That
fixture-only failure is retained; named expected status and safe trace logging
correct it. No product edit was made to obtain the passing results.

The queue continues into native Jet physics, finite exit/state replacement,
then real capture/hold/throw integration. Bomberman remains Advanced features /
polish pending those boundaries and manual acceptance.
