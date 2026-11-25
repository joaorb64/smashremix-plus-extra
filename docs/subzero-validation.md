# Sub-Zero first-pass validation

November 25, 2026. This candidate uses the explicitly original temporary
blue/black ninja approximation; no downloaded Mortal Kombat mesh is claimed.

- Editable `extra_characters/SubZero/subzero.blend`, native 26-joint contract,
  860 rigid triangles, 67,136-byte model, and a breathing idle.
- Five targeted source/resource/install checks pass, including matched hashes,
  internal/external resource chains, complete install validation, and rollback.
- Scoped append and assembly pass using the existing locked environment and
  serialized heavy-job helper. The wrapper reuses its current PowerShell host.
- Captured candidate: `artifacts/subzero/builds/20261125-220624-425/ssb64asm_extra.z64`.
  Matching symbols, logs, and metadata are in the same directory.
- Fighter ID for this exact Sub-Zero-only build: `0x4D`.
- ROM SHA-256: `e8603cf56d0448b6cc74ac45b79e05714741c7b9f40e55b9404d91f254569a23`.
- Independent final-capture SHA and CIC6103 checksum verification pass; see
  local `checksum-verification.json`. Canonical InputDelay is preserved.

The user has not run selection, spawn, movement, combat, costume, or lifecycle
acceptance for this candidate. Native combat is inherited. The required ice
shot with real projectile and freeze behavior is unimplemented; a blue visual
or the unfinished native ice element is not a completed freeze mechanic.
Custom moves, animation, source-model replacement, and presentation refinement
remain later passes.
