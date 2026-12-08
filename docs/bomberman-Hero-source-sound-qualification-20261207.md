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
