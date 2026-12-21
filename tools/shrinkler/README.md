Prebuilt Shrinkler encoder (Linux x86-64 `shrinkler`, Windows x86-64 `shrinkler.exe`), static.

Usage: `shrinkler <level> <in> <out>` writes the raw stream (parity context 1) and prints
`<size> <compressed size> <safety margin>`. The build uses level 3 (libdragon's level 3).

Built from libdragon's `tools/common/shrinkler*` (Shrinkler by Aske Simon Christensen,
see LICENSE-shrinkler.txt) with a 20 line `main` that calls `shrinkler_compress`:
`g++ -O2 -std=c++17 -static -I. main.cpp shrinkler_compress.cpp` (Windows: x86_64-w64-mingw32-g++).
