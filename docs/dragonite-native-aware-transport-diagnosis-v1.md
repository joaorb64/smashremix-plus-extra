# Dragonite: bounded native-aware bind transport diagnosis

The actual descriptor witness completed in 9.9 seconds with receipt
`c1b6f6517dab4cf378137382678e27ed723698c74b085f04f6c68e080b3ae07d`.
Descriptor 8 reproduces the completed nine-row negative. Descriptor 9 executes
one real `ClearAnimLocks` through the existing loader branch and removes the
large stale leg-cache error. It still fails the unchanged world bound of 2:
the selected tail point has motion error 4.5964198 and one leg point 2.1319353.
Descriptor 9 is an unadopted motion-row input; neither packet was changed.

The saved four-point analysis `40ba7235cb430e803e40a93c438df321468e15b41826de8b08c75877d84d519d`
reproduces every cached ancestor matrix from the primary Float32 lookup rules.
Sequential point reconstruction differs from the saved direct native points by
at most 0.000153 world units. The residual therefore has concrete causes:

* The existing offline export uses local coordinates from the inverse analytic
  profile bind. The actual regridded model and native test use the inverse
  measured native LUT bind. For the selected tail point, continuous motion error
  is 0.05477 with the former reference and 1.52708 with the latter.
* Native lookup transforms add a further vector difference of 5.29511 world
  units at that tail point. Raw Float32 scalar parity is exactly zero and does
  not remove the primary trigonometric lookup quantization.

The new diagnostic examines only actual Idle tick 0, all 785 original vertices,
all 24 owners, and the real packed positions decoded from the unchanged model.
It compares three explicit representations, with no native execution:

1. The preserved encoded scalar rows, evaluated under the original analytic
   reference, the actual model LUT-bind reference, and primary Float32/LUT math.
2. Consistent transport through `actual_source_world @ inverse(actual_source_bind)
   @ actual_model_LUT_bind`. The existing local TRS reconstruction limit of
   `2e-5` remains exact. Any affine target that fails it is recorded as
   unrepresentable by that route, even if a projected surface looks close.
3. A separate translation-only encoding hypothesis. Original rotation and scale
   words remain exact. Active, already scripted DObjs receive one closed-form
   centroid translation; trueNULL DObjs, native helper carriers and the root
   retain every scalar. This is a proposed codec compensation, not a source pose
   change. It has no search loop, angular optimizer, native-state patch, or new
   engine service.

Each prediction compares both actual packed and float-local clouds to the
authored Float64 source, with the unchanged world limits: TOTAL 2, motion 2,
grounded sole 2 and floor at least -2, Size 1.25 once. The scalar limit remains
`1e-4` against the independently read actual encoded stream. Numerical prediction
is separate from native point evidence. If the translation hypothesis passes
these first-row predictions, the diagnostic may save an explicitly unadopted
scalar proposal. It writes no packet, source scene, model, Main, profile, package
or binding. Failed or unrepresentable variants remain visible.

The next root command is the exact existing `heavy_resource.py` command in
`artifacts/dragonite/native-aware-transport-diagnosis-ready-v1/readiness.json`,
with a 180-second cap and a fresh output directory. Exit 0 means diagnosis
completed, including possible negative measurements. Root must review the
result before any distinct encoding candidate is prepared or executed.

The original scene/actions, both packets, Main mask 1188, profile, 32-frame rig,
geometry, UVs, pixels, source loops/feet and source578 proof remain exact. Old
120/121 closures, both descriptor negatives, and every earlier proof are
preserved. Future native9 still requires 7065 packed and 7065 float-local
queries plus 216 weighted basis observations per detail; full578 counts and
all loop/foot/geometry gates are unchanged. Low/full native execution and a
measured full budget remain held. No model, File, gameplay or GPU acceptance
is supplied by this diagnostic.
