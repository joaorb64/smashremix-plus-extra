# Bomberman Hero round fireball retirement polish

Installed R7 cosmetic tail retains18 visual updates, three damaging updates,
R220 hit radius, damage/knockback, fuse, cap, sound count and object identity.
Ages0..15 keep the qualified R6 images exactly. Age16 uses primitive alpha15/8
(core/outer);17 uses4/2 before retirement request. The prior five-update .12
plateau ended visibly; two smaller immutable phases now finish it. No per-frame
vertex writes, texture data or new effect objects are introduced.

Actual serialized resource24976B adds2128B of commands and zero vertex bytes.
Its15472B growth over the9504B primitive remains within the unchanged16384B
allowance (912B margin). Both1064B clones retain R6 phase3 commands, VTX references,
geometry and state except four new alpha bytes. A separate serialized audit
checks the full relocation chain, exact VTX-site bijection/spans, normalized
command equality and R6 prefix preservation except its final next-link bytes.
The first audit omitted the existing E3001001/0 TLUT reset from its whitelist;
that fixture omission was corrected explicitly, without changing the asset.

Two actual source53/Jet exports pass89.2s:224 payloads and manifest RAW-exact;
221 unaffected outputs, including Main/model/sprites/profile/all196 motion
packets, match the installed predecessor. The scoped build passes91.1s, ROM
67d31f2a2e79e49c3f71d09ff429ec9c1ecf95b484ed0f0dcba46f84d347c115,
symbols477cfe6e, fighter0x4D. Seven matched qualification groups pass, including
all31 retained compiled callback cases and24 complete synthetic-entry Gfx cases.
Native callback phase coverage is3/5/5/3/1/1, with unchanged three-update attack
and18-update retirement request. These still do not run the genuine Item
collision/attack/destructor dispatcher.

The134.4s combined qualification includes matching suit/Face readback, fresh
native guarded Main/model loading/material recreation, one fresh Demo actor
construction/destruction and full curve review. Main dependency sizing remains
77504B: the bomb is a separate auxiliary resource, so that unchanged closure is
not evidence for its increased size. An additional24.8s real native actor run
keeps the actor live while native File size/malloc/loading relocates24976B of
bomb data. Every internal pointer/non-pointer byte, both16-byte guards and the
live FP remain correct. Native destruction returns the FP to its real pool.
This is one actor/resource context, not four-player or full-stage RAM acceptance.

Root inspected all18 ages in front/side on dark/light backgrounds and a final
retirement strip. Repeat pixels are deterministic; ages0..15 are pixel-exact
against R6. The final scalar two-layer alpha model falls from18.01% to2.34%.
Actual CPU display-RGB residual falls from19.58%/15.02% to2.04%/2.17% of peak
contrast on dark/light backgrounds. These are separate ideal-alpha and CPU
metrics, not measured GPU opacity. The new tail has no visible flash, changed
silhouette or detached rim. Normal-speed and half-speed GIFs are retained;
the empty age18 image illustrates retirement request, not actual destruction.

The R6 C0/C4 native Jet event pass remains historical execution evidence.
An explicit bridge verifies unchanged221 inputs,40-byte compiled Jet script,
9580B native status/hidden code,40B event player,604B modelpart prefix and2048B
Demo wrappers in the new ROM. It does not relabel that old103.9s run as new
execution. Jet drawing, custom UpB gameplay/physics, Item dispatch/capture,
authentic audio and hardware/user acceptance remain open.

Installation45.5s preserves a complete267 backup and changes only bomb.bin,
bomb_fx_layout.asm, BombermanSpecial.asm and source-manifest.json. The manifest
is written last. Public export validates complete Jet provenance and routes
explicit v6/v7 schemas; its execution receipt records actual selected module,
source/provenance hashes and generated resource hashes. A fresh canonical-only
v7 export reproduces all224/manifest bytes. Manualv6 preserves v1..v5 and all28.
This scoped legacy32 ROM does not replace the separate all28/banked96 candidate.

Next offline gate: real Character File6 publication, genuine ItemManager and
ownerless factory registration; then a real matching stage collision context
for normal fuse/detonation/retirement dispatch. No bounds-only stage or fabricated
FP/Item pool may supply acceptance. Manual trials prioritize placed/airborne/
throw/kicked/three-bomb detonations and Jet fit/reset in C0/C4. The user operates
the emulator. See local artifacts/bomberman/fireball-tail-* receipts/previews.
