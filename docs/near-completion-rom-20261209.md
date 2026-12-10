# Near-completion full29 ROM checkpoint

The new full-roster checkpoint is offline qualified. Character work continues
with Jack Skellington and NFL Blitz; this delivery does not stop the queue.

- ROM: `artifacts/near-completion-full29-20261209-r1/EXTRA29-FINISHING-SRAM96.z64`
- SHA256: `863807107e01a78edb18fad7f0bf4d6dc194e462cbe219ca2f6ac0a64aecfbbe`
- Source checkpoint: `0bd69f94`;84,088,876 bytes,29 extras,126 fighter records.
- EverDrive-64 PRO: SRAM96, Start Game/STD. Separate save identity; old saves untouched.

Blitz's six committed dash/brake/fall/landing takes are included. The prior
Bomberman feedback68 V2, both ninjas' texture-edge repairs, deferred CSS names
and Training particle-allocation corrections remain included. Jack's private
movement107 and Blitz's next tackle94 study are excluded.

All79 compiled stability regressions pass. Fresh exact-ROM controls execute
nine real scene starts across VS,1P and Training selectors with native particle
registration and36 actual name updates. Each scene's heap cursor repeats across
three starts. Training selector headroom is233,648 bytes; VS is207,248 and1P is
435,104. Bomberman's native all126-fighter sizing audit accounts for28,136 size
requests and all motion/menu bindings; his complete motion heap is13,776 bytes.
These diagnostics retain their explicit service boundaries and are not a
claim about arbitrary full-match peak memory.

Twelve fresh Blitz native status cases pass on this ROM: all initial and first
update rotations match, with13,500 observed native writes. Genuine CU input
also enters JumpF, runs the native airborne tackle through123 GC updates and
returns to Wait with cleanup. Direct status cases, scheduled motion and live
feel remain separate scopes.

The comparison with previous delivery `fddb18d7dfc2...` finds only the six Blitz
animation File resources changed; all8,345 other resources remain exact. All45
changed resident words and1,358 extra-image words are classified as5,108-byte
ROM address rebases, with instruction opcodes/registers preserved. Unrelated
Bomberman punch/bomb sweeps and ninja GPU renders were not rerun; their earlier
baseline evidence remains separately recorded rather than relabeled as fresh.

Matching symbols, processed/source snapshots, complete byte-delta reports,
boot/CRC, package/source hashes, resource audits and `qualification.json` are
preserved beside the ROM. Canonical InputDelay is unchanged and no dependency
was installed or relocked. No emulator or user save was accessed. Hardware
and normal-play acceptance remain pending.
