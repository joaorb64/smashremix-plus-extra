# Dragonite actual neutral bind discrepancy

The original V4 model and its failed first native draw stay unchanged. The
independent byte/cache audit passed, but native-controls V4 failed at 3.847493
world units with default Size2.5. The unchanged source bound is2.

The new read-only saved-state diagnosis covers785 vertices,1554 faces,24
weighted owners and every31 present native DObj. All12 useful local matrix
words per DObj match the primary native Float32 matrix formula and captured
4096-angle/1024-entry sine lookup **bit for bit**. This includes the initially
locked ankle matrices. The geometric reader uses continuous trigonometry;
Float32 conversion alone does not reproduce the failure.

At face718/corner0/owner30, encoded local `[53,-13,-16]` gives1.494041 world
error in the analytic bind. Actual saved native matrices give3.846955 with
sequential Float32 point operations. The prior draw's origin/unit-basis
reconstruction gives3.847493; that additional approximation is0.000363 native
units. The native lookup basis accounts for2.599665 world units of the
continuous-versus-native packed-point displacement. These vector errors are
reported separately rather than added as scalar maxima.

Across all4662 original corners, analytic grid error is1.959743; continuous
Float32 descriptor error1.959746; saved-native sequential error3.846955.
Recomputing local coordinates using the saved native bind and rounding them
still reaches2.012541. That simple regrid is a measured negative candidate,
not proof that every possible bind/grid is impossible.

`scripts/dragonite/diagnose_native_bind_v1.py --native` is prepared for the
coordinator's existing sole resource helper. It recreates one actual high-detail
constructor, asserts the complete original initial graph/TRS/modes/locks, primes
the same native collision caches, and compares all cached matrix words with the
preserved failure. It then executes real ordinary native point queries for the
worst original corner of each24 owners, against independent primary Float32
ancestor operations. Native collision, lookup, angle and point results are never
trapped. It does not repeat38 controls or claim full motion, display or GPU
acceptance. Its positive result remains pending actual execution.

The next separate correction may change emitted local grid coordinates using
the actual native bind reference. Current units/Size2.5 remain the first measured
case. An explicit power-of-two model-unit/Size alternative can preserve world
dimensions while reducing world quantization error; it requires its own native
matrix, int16, cache, material, full578-motion and visual checks. No original
scene, model, source pixels, UVs, owner assignment,32-cache or MIN9 guard changes
in this diagnostic. Saved-only receipt V1 records a Python NumPy scalar
`math.trunc` type error; corrected saved-only V2 passed without native execution.
