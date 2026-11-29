# Rodman original landing audio route

The actual V5 entry probe failed after reaching the retained landing command
`38000049` at motion offset `23C`. The requested resource was the original
FGM73. Its caller was `8056D5DC`, the captured Remix Sonic hook's non-Sonic end,
rather than the sibling native handler `800DF814` assumed by V5.

The preserved byte witness `15968b53` follows the actual 0x38 handler through
SFXReplace, Japan and Sonic and back to the native command loop at `800DF87C`.
The V6 service checks those captured symbol-derived words, the non-Sonic branch,
the entire original motion bank, resource73, script advance and reciprocal actor
ownership. Those native hooks and the native loop execute normally. The only
supplied device result is audio handle0; audio playback is not emulated.

New V6 source and captured players use the same private boundary. Failed fixture
diagnostics retain the actual submission before registers are restored. The
native entry helper now checks its own V6 receipt and helper identity.

`artifacts/rodman/crouch-motion-20261128/av-remix-dispatch-v6/readiness.json`
freezes the old91 helpers and314 inputs plus these five successors and the
actual failed probe/route witness. Its first job repeats all40 entry samples,
four real stale controls and three rejected unsupported submissions. This is
preparation only: actual entry, fresh243, full1690, compiled75, canonical repeat,
public43 cases, heap, boot and gameplay remain pending. Old91 and proposed138
production helpers remain unchanged. Shared builds are reserved by the CSS chat.
