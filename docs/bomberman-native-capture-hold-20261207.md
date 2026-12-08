# Bomberman native capture, hold and abort-release

The unchanged scoped `751fe45358cc` ROM passes the native incoming-opponent
capture/hold/release diagnostic in62.70s. An independent readback of its raw
receipt also passes. This is an integration gate; stationary grab reach,
forward/back throws, stock lifecycle and manual appearance/gameplay remain open.

## Executed path

The fixture initializes the real File/GC/FT/MP/IT/GR/WP/EF subsystems and two
registered Man actors: Bomberman0x4D on port0 and native DK on port1. Dream Land
stage6 is selected before native scene publication. Both actors use actual
controllers and six native battle processes. The scenario uses MapSpawn0 and
a declared +32X target-constructor offset; it is not a full match-start test.

Native `ftParamUnlockPlayerControl` clears only its control-disable bit.
Bomberman enters Catch through the native API. At actual Catch clock6, the
target receives one declared four-update controller pulse X−80, consumed as
native Dash. The controller is restored at tick8. No geometry result chooses
the pulse timing, and no post-construction actor position, physics, status,
catch link, source clock or hitbox is written by the fixture.

At tick6 the second native hurt-part fine test accepts. The real CatchStat,
CatchPull and Capture constructors establish the intended reciprocal links.
Pull reaches A8 at tick18. Three paired A8/CaptureWait updates retain the same
live heavy28 attachment and actual owner/victim generations.

The compiled A8 descriptor decodes signed10-bit motion `−2`. Execution observes
the exact equality branch at800E7544 (`10410129`, v0=at=FFFFFFFE) to800E79EC,
skipping the new-animation load path. Immediate local joint poses remain exact
and no File loader runs under that status change. No invented hold packet is
substituted for the native descriptorless state.

Calling native80149AC8 from that earned hold changes the captor to Fall26 and
the grounded victim to Wait10. Native stores clear both relationship fields.
Eight following GC updates preserve actor registration, keep links clear and
execute no old CapturePhysics callback. The independent receipt audit checks
all12 relationship writes against actual compiled SW instructions, including
the original search/capture stores and final clears.

## Retained failures and limits

Castle stationary +120 and +32 constructor scenarios, a one-update Dash
approach, flat Dream Land stationary, and a source-threshold WalkSlow startup
all miss their15 eligible fine checks. Those are retained negative opportunities,
not passing capture tests. The Dash experiment also demonstrates that X80 must
not be described as walking. Stationary reach still needs a source/acting review.

The source glove radius30 has not been enlarged to make a fixture pass.
The native billboard path normalizes attachment scale and resets its own
drawing scale, so a blanket `30×1.12` conversion is unsupported. Visible reach,
native push separation and depth must be assessed separately from glove coverage.

The first incoming-target run reached capture and three held updates but failed
the return ledger: Mips.run stops before fetching its8FFFFFFC sentinel. The
corrected fixture closes only a matching actual sentinel-PC/SP return after
normal completion. It does not synthesize an instruction or close faulted calls.
The failed run remains preserved.

ROM DMA, VPK decode and documented device/service boundaries remain explicit.
This does not execute an RSP/RDP frame, prove final pixels, start grabbing from
controller input, qualify throw damage, or establish hardware stability.

## Reproduction and evidence

Run `scripts/bomberman/probe_native_capture_hold_v1.py` through the existing
heavy-resource helper with the matching capture, a fresh output, and
`--stage 6 --target-x-offset 32 --incoming-target --release-held`.

Evidence is retained under
`artifacts/bomberman/native-capture-hold-20261207-v9`: `actor.json` and
`independent-audit.json`. The matching job directory contains its exact helper
snapshot, argv, PID and logs. Raw receipt SHA256 is
`2db88af2a4c49d8065acd37ac9e48eb0617b798a2ff16e59848fd88ce4e4d26f`.
All228 managed package hashes and both canonical InputDelay hashes remain exact.
No package, shared engine, emulator, save or all28 output changes in this pass.
