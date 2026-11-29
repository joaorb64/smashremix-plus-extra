# Gyarados fixed-target pair bounds

All eight measured fourth-owner retarget candidates exceeded the world-space
limit of 2. Their reports retain the original 683 poses, 723 source positions,
mesh, UVs, normals, clips and provisional scale. Each candidate also has a
necessary pair-distance bound excluding its selected fixed target. These are
conditional exclusions, not proof that every 33-joint representation fails.

`scripts/gyarados/screen_fourth_owner_bounds_v1.py` screens the existing 1088
ranked choices after the same three guide merges. For a source vertex, let
`q_i` be its required local point in a candidate target frame at pose `i`.
Let `sigma_i` be the smallest singular value of that frame's linear transform.
Any single fixed local point with maximum world error `e` must satisfy:

`e >= norm(q_i - q_j) * world_ratio / (1/sigma_i + 1/sigma_j)`.

This follows from the triangle inequality and
`norm(A_i * (p - q_i)) >= sigma_i * norm(p - q_i)`.
The implementation selects six axis-extreme witness rows and compares each
with every valid pose. Every tested pair is a necessary bound; failure to find
an excluding pair does not prove feasibility. Singular target rows supply no
bound. Inverse residuals are checked and exclusions require a 0.000001 world
margin above 2. No fitted center, normal tolerance or native codec is inferred.

The family retains the nine exact draw-matrix collapses, the three prior guide
merges and one additional fixed-target merge. It excludes the already measured
12-to-13 failure. Results cannot establish impossibility for different guide
merges, new virtual control frames or arbitrary native rigs. They do not qualify
normal quality, native joint capacity, animation parsing, alias drawing or GPU
behavior. Source references and authored assets are unchanged.

The screen is prepared and queued under
`artifacts/giants/gyarados-fourth-owner-bounds-screen-v1`; its actual result must
be reviewed before choosing the next retarget experiment.
