# GoldenEditor model workflow

GoldenEditor 4.3 exposes only original-roster slots. Prepare a disposable ROM
that mirrors the complete donor main/model pair into an original character
slot; never edit the production ROM directly.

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
