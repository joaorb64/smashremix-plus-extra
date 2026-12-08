# Bomberman Hero source sound qualification

Bomberman remains in the polish pass. The canonical272-file package,229 managed
inputs and scoped91862468 ROM remain unchanged by this source research. Only
normal explosion29 is installed. Character voice attributes remain FGM.NONE;
no numbered source clip has been assigned a voice/event meaning by guesswork.

The owned USA revision0 Hero ROM hashes
`e021ec484a88c528256dbff80617e599768b074b0918dcec081ecbf365386542`.
Primary engine code is pinned to bomberhackers/bmhero commit
`a07c57e1ee9bd20d054a7180017d30f5aa86d70f`; cached files are checked against
Git blob identities. No dependencies were installed or changed.

Complete source graph inventory traverses all129 T1 mapping rows through
banks, instruments, sounds, envelopes, keymaps, waves, predictor books and
loops. All129 graphs are valid, with six loop records and no overlapping
distinct sample spans. The previously traced normal29 graph reproduces exactly.
Sixty-eight samples contain complete9-byte ADPCM frames;61 source lengths have
one extra00 byte. The original inventory attempt and its unqualified-tail hold
are preserved independently.

The actual owned-ROM `alLoadParam` at8003FC00 is now executed for all129 typed
wave/book/loop graphs. Native code normalizes each length to9*(length/9), sets
the real loader handler800402AC, table, sample-memory cursor and book size,
and copies all six loop records/states using the actual native copy routine.
Every other wave byte and all write boundaries pass. There are no service
traps. Five boundary witnesses qualify the private fixture's exact nonnegative
DIV-by9 instruction; shared CPU/test code remains untouched. The first native
attempt, which stopped on unsupported DIV, is retained. The successful run
takes0.7s. This qualifies frame counts, not the whole audio engine, RSP decode,
DMA, mixing, playback rate, voice meaning or in-game sound.

Evidence is under `artifacts/bomberman/Hero-voice-inventory-20261207-v2` and
`artifacts/bomberman/Hero-native-wave-length-20261207-v2`. Native observations
bind to inventory SHA3a58613acf6d01c95c8df7295043171e7eac6014fd15c456c773dbf0f2670a4f.
Original encoded bytes, including native-ignored tails, remain preserved.

The next gate traces actual calls in the normal-player overlay ROM128D20..133DA0
loaded at80280000, with source function bounds, raw words and delay slots.
The complete direct scan finds33 calls to verified sound frontends. Static
scan output is discovery evidence; it does not assign semantic labels or
prove indirect-call completeness. Ground/input/state/velocity paths and actual
pitch handling must establish event association before a matched source export
and package transition. Manual audio and gameplay acceptance remain separate.

The native jump-start trace now passes eight real input/contact/control cases
in0.4s. Actual UpdateControllers and UpdateActiveController produce the edge
bit; native ground contact permits state5/clip6 or state8/clip9 and cue4.
Held/no input, airborne routing, prior-state suppression and a declared gate
negative are distinct cases. The actual frame4 callback writes upward velocity
33.333332 from native rodata. Frame-query, stage and presentation services are
typed boundaries; this does not run original gameplay. Independent readback
verifies the clip IDs and full sound ABI including the delay-slot stack argument.

Two native T1 resolver/pitch anchors pass0.6s: actual069D0/06EE8 lookup and07890
with real zero-cents conversion request0.5 for cue4 and0.25 for normal29.
Channel zero-cents/scale1 and output32000 are declared inputs, not a fullAC1C
allocation claim. Output/channel/player canaries and source graph bytes hold.
The successor adds hurt0 as a third actual lookup/pitch case and passes0.8s.

Cue4's dry audition preserves2628 encoded bytes, its128 coefficient bytes,
and all4672 decoded samples at16000Hz, duration0.292s. Independent chunk/payload,
COMM/rate/book, WAV extent and deterministic decode checks pass0.4s. It is
uninstalled and not yet audibly classified as a voice. Its artifact-only FORM
uses compressed file size; existing canonical game containers deliberately
retain the legacy decoded-size FORM consumed byFGM.asm. Neither shared code
nor canonical sounds were changed. Evidence: Hero-jump-cue4-audition-20261207-v1.

A further native HP/hurt probe passes five cases in0.4s. Typed interaction2
executes239E4: HP4 becomes3 and damageState61, then normalized-angle0/180
routes through states27/28, clips43/44 and separate sound requests114 and0.
Invincible/no-interaction producer negatives preserve HP. HP1 discovery reaches
HP0/damageState0 and the same hurt0 path; this does not establish a dedicated
KO voice. The first assertion read the32-bit damage latch as a byte; that failed
fixture/log is preserved. V2 pins the actual SW/LW instructions and reads the
word correctly. No original collision, allocated actor, audio output or voice
installation is claimed. Evidence: Hero-native-HP-hurt-request-20261207-v2.

Hurt0 now also has a dry uninstalled audition:2070 original encoded bytes and128
coefficient bytes decode to3680 samples at16k, duration0.230s. Its source frames
are unchanged; standalone FORM2318 and legacy game FORM7406 have distinct roles.
Two fresh matched full-package hurt-only candidates and a scoped compiled trial
are prepared. Source key7FF1 resolves to global0x609, with only the actual Main
damaged field changed. Native Smash selection and audible mix remain pending;
see [the hurt-only trial](bomberman-Hero-hurt-trial-20261208.md).
