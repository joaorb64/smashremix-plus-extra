# GoldEditor / GoldenEditor model workflow

## Find and launch it on this machine

The names are misleading. Documentation and conversations call the program
**GoldenEditor**, but the installed directory is `GoldEditor43`, Windows calls
the product **GoldenEye Setup Editor**, and the executable is
`runwaysetupeditor.exe`. Searching for `GoldenEditor.exe` will therefore fail.

The complete working installation on this machine is:

- directory: `C:\Users\jack\Tools\GoldEditor43\full`
- executable: `C:\Users\jack\Tools\GoldEditor43\full\runwaysetupeditor.exe`
- OBJ converter: `C:\Users\jack\Tools\GoldEditor43\full\ObjToAn8.exe`
- executable file version observed 2026-08-17: `4.4.0.0`
- executable SHA-256: `AFD076C77C5C4285182C72BD4AB4E99D77C3B3BEBD4F8F18EADFED2C0AF8D1C5`

Launch it from the repository root with:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\launch_goldeditor.ps1
```

For discovery and dependency validation without opening the GUI:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\launch_goldeditor.ps1 -CheckOnly
```

The launcher deliberately sets the working directory to the installation's
`full` directory. This matters: the legacy program resolves `ObjToAn8.exe`,
styles, resources, and configuration relative to its working directory. Do not
launch the duplicate executable one directory above `full`; that directory is
not the complete runtime. If the tool is moved, pass `-EditorRoot <directory>`
or set `GOLD_EDITOR_HOME` to the directory containing the executable.

Do not reinstall merely because the folder says 4.3 while the executable says
4.4. The local archive and directory retain the older package name, while the
actual executable metadata reports 4.4.0.0.

## Prepare files for import

GoldenEditor 4.3 exposes only original-roster slots. Prepare a disposable ROM
that mirrors the complete donor main/model pair into an original character
slot; never edit the production ROM directly.

For the Gengar Stadium 2 assets, run the preparation script first:

```powershell
python .\scripts\prepare_gengar_stadium2_model.py
```

It generates the ignored `goldeneditor_ready` directory documented in
`extra_characters/Gengar/STADIUM2_MODEL_INTEGRATION.md`. When the legacy
`ObjToAn8` converter rejects a path, copy that complete generated directory
under `C:\Users\jack\Tools\GoldEditor43\full` and select the copies there.
Keep the OBJ, MTL, texture lists, and PNGs together. ROMs used in the editor
must be disposable build artifacts and must not be committed.

## Import in the GUI

In GoldenEditor:

1. Select Super Smash Bros.
2. Open Model Editor.
3. Select the donor slot and click the top-level **Edit** button.
4. Import the rig first, save, close, and reopen the ROM.
5. Import model and textures.
6. Supply prompts in this order: `textures.txt`, OBJ,
   `special_textures.txt`.
7. Answer **No** to both normal-recalculation prompts unless a controlled test
   specifically requires otherwise.

Extract the edited main and character resources together, including their
table/resource offsets and dependency chains. Byte equality with an earlier
failing import is evidence that repeating the GUI sequence will not fix the
runtime mismatch.

## Fast troubleshooting

- No executable found: search for `runwaysetupeditor.exe` or `GoldEditor43`,
  not `GoldenEditor.exe`.
- Missing DLL, style, converter, or resource errors: use the `full` directory
  and the repository launcher; do not run an isolated copied EXE.
- `ObjToAn8` path failure: keep every import input together beneath the
  editor's `full` directory and avoid long or unusual paths.
- Model Editor shows only the original roster: expected. Mirror the matched
  donor pair into an original slot in a disposable ROM.
- Import completed but runtime fails: extract and stage `main` and `character`
  resources as one matched pair, including offsets and dependency chains.
- Before trusting a prior session, inspect `full\geeditor.ini`; its
  `lastLoadedSSBFile` and `ObjectCombo` values reveal the last ROM and slot but
  are historical state, not proof of a valid current import.
