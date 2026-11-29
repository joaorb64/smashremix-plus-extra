# Actual Float32 packed breath movies

Four independent root renders cover GROUND/AIR, front/side, every integer0..72.
They consume the actual passing new25816-byte Float32 packets, audit60848436
and roota41a0e16. Motion comes only from the existing independent32-bit packet
reader. No source-target/forecast/Blender pose or native-output oracle replaces
an encoded pose. Main/model, source4, original156, profile, pixels and Size
are read-only; no packet, scene, material or native callback is changed.

The model reader follows the actual pre/post drawing pairs, using an explicitly
offline semantic mapping of four render aliases to their original drivers.
All600 triangles/1800 corners, original1094 source vertices, packed16 VTX, ST,
normal bytes, vertex alpha and both source-derived CI4/CI8 image/palette bytes
remain checked. The proxy uses white diffuse RGB because those vertex bytes
are normals, preserving vertex/texture alpha, nearest repeat, alpha128 and Z
behavior from the existing inherited packed-preview renderer. Native lighting,
three-point filter/coverage, alias refresh/native draw and GPU acceptance are
not asserted. This is a useful packed silhouette/material view, not a native
framebuffer substitute or an art change.

Framing matches the saved corresponding source movie:640x560, the exact source
motion bounds, front from negative sourceY, side from positive sourceX and the
same1.12 camera margin. The known source-to-native factor4 and external actor
Size2.5 convert only camera units, with Size applied once to actual packed
points. Every projected corner must fit; a cropped frame fails rather than
silently moving the camera or changing geometry. The source movies' Cycles
lighting/noise differ from this explicitly diffuse proxy.

Each render has73 full RAW PNGs and a hashed manifest. Each independent encoder
retains every0..72 display sample, the same finite60Hz1220ms presentation, no
extra terminal pause and an actual indexed-versus-decoded pixel/time proof.
It writes a GIF plus complete RAW/actual-decoded boards. Four renders therefore
produce292 RAWs, four GIFs and eight complete boards; actual GIF frame count
is measured, not guessed from the source movies. GIF repeat is presentation,
not native LOOP. Source and packed views are reviewed independently.

All eight exact render/encoder commands are in
`artifacts/godzilla/coherent-breath-Float32-packed-movies-ready-v1/root-argv.json`.
Each uses the existing shared heavy helper, at most two threads/below-normal
priority. No worker job is authorized. The active105/594 native-pair freeze is
preserved; these are additive helpers and a separate closure. All packed visual,
actual Size/alias/native draw/File/firing/GPU/install positives stay unset until
their actual evidence is produced and reviewed.
