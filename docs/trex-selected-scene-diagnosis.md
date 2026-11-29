# Preferred T.rex saved-scene and return failures

The actual preferred WORLD100/Size0.25 study failed; original25 helpers/39
inputs and every failed output remain intact. Body/source-selected31/Float32/
int16/codec errors are below world2, but saved Blender mesh transport reaches
952.982843 and the separate return matrix guard reaches0.000244140625 versus
2e−5. Neither failure is waived, and scale or owner merges do not change.

Read-only actual-packet diagnosis isolates the return witness to FIVE_GUN80.5,
`Bone_20` (joint7), world-matrix[1,3]:3836.0283203125→3836.028564453125, exactly
one Float32 ULP. The source Float64 matrix difference is4.214685e−8; source
Float32 FK difference1.287492e−6; decoded Float64 difference3.821393e−5. The local
source channels at that joint are unchanged, while decoded tx/ty differ by
−2.634709e−5/+8.571013e−6. Idle120 returns exactly. Codec/source/Float32 effects
are separate; no native CPU result is claimed.

Actual decoded Float32 words and captured primary LUT bins are retained for both
rotaries at start/return/end. The right rotary's equivalent −4-turn return rx
uses sin/cos bins2049/3073 rather than initial2048/3072. The left+6 turn endpoint
retains2048/3072. Mathematical periodicity therefore cannot establish actual
native33 closed-pose behavior. These are packet/primary-ROM lookup facts, not a
native constructor/player test.

`diagnose_selected_scene_v1.py` is a bounded read-only Blender witness: seven
poses over five freshly loaded trials. It records actual object parent types,
parent inverse/basis/world matrices, rig transforms, native bone order/rest
matrices, action slots, evaluated curves and expected-versus-actual pose/basis
and mesh clouds. Trials separately test explicit action slots, intended derived
mesh parent contract, both, and named-rest basis transport. All changes remain
in loaded memory and are discarded; nothing is saved. Every source/model/helper
hash stays protected. No trial itself qualifies a repair or alters source43,
the selected31 map, WORLD100, Size0.25, guard bounds, pixels or existing packets.

Root must inspect this exact witness before a separately named repair successor
and full866 rerun. Native LUT/constructor/player, physical ABI, cache/material/
File budgets and functional acceptance remain pending even after Blender repair.
