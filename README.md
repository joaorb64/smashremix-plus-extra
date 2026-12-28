<p align="center">
 <img width="320" alt="Smash Remix +EXTRA" src=".github/sr-extra.png">
</p>

# Extra content build system

- **NOTE: This is not an official update to "Smash Remix" This is only a tool to add fan content to the game. The patches we provide are a community effort of new content all in one patch.**
- If you would like to download our newest patch, please go here: [Latest Release](https://github.com/joaorb64/smashremix-plus-extra/releases)
  - After you have downloaded our patch, you can use [this patcher](https://kotcrab.github.io/xdelta-wasm/) to create the rom.

# How To Play

- If you are on MOBILE, you need an emulator that will properly run ROMs over 64MB.  
  For Android, best emulator would be [Joey64](https://github.com/JoeysRetroHandhelds/Joey64/releases/latest)
- For PC (Windows, Linux) it's recommended to use [RMG-K](https://github.com/Jay-Day/RMG-K/releases/latest) as this emulator supports online play AND rollback.

## ROM Size

+EXTRA comes in two builds:

- **Emulator (default):** over 64MB, for emulators that support large ROMs. It also runs on some flashcarts, such as the EverDrive-64 Pro and SummerCart64.
- **Console:** under 64MB, for flashcarts limited to that size, such as the EverDrive-64 X7.

To fit in 64MB, the console build compresses many files, which makes loading a bit slower. To hide some of that, character and stage select previews load in the background. Menus stay responsive, but a character or stage may take a second to appear.

To make the console version, [build it yourself](#building) with `build_console.bat` (Windows) or `./build_console.sh` (Linux).

## Prerequisites For Building Your Own Build

- Windows: run `build.bat`. It downloads [uv](https://docs.astral.sh/uv/) on first run, and uv fetches Python and the packages the build needs (an internet connection is required and the first run takes a few minutes). To start over, delete `.tools/` and `.venv/`
- Linux: [uv](https://docs.astral.sh/uv/getting-started/installation/) (it fetches Python itself), xdelta3 (wine is only needed on non-x86-64 hosts without a native `bass`)

## Setting Up Your Own Build

- Get the code: `git clone`, or Code -> Download ZIP
  - Clone into a local drive location and not somewhere like OneDrive to avoid potential issues
- The first build downloads the [Smash Remix source](https://github.com/JSsixtyfour/smashremix) into `smashremix` if it isn't there
- Copy your legal vanilla SSB64 (USA) ROM into `smashremix/roms/` as `ssb.rom`. If you have a `.z64`, just rename the extension. If the folder doesn't exist yet, run the build once: it downloads Smash Remix and then tells you where the ROM goes
- The Python environment is set up automatically by the build scripts (manually: `uv sync`)

## Building

**To build, run:**

- **Windows: `build.bat`**
  - Manual build: `uv run python character_appender.py && patch_extra.bat`
- **Linux:**
  - `./build.sh` (uses uv; native `bass` from `tools/linux-x86_64/`, CRC via `scripts/n64crc.py`)

The build consists of two parts:

- Running `character_appender.py` which does all the magic and generates a `smashremix/roms/original_extra.z64`. This is an extension of the `/roms/original.z64` file with extra content. It also prepares the `src/` and `build/` directories
- Running `patch_extra.bat` which builds the final ROM just like Remix.

### Faster rebuilds

The appender caches its expensive, deterministic steps (VPK0, LZ4 and aPLib compression, VADPCM sound encoding and stage preview renders) in a per-user cache, keyed by the input content. Rebuilds that only touch part of the content reuse those results and are much faster. Run with `SMASHREMIX_NO_CACHE=1` to disable it, or set `SMASHREMIX_CACHE_DIR` to move the cache (default: `~/.cache/smashremix-extra` on Linux, `%LOCALAPPDATA%\smashremix-extra` on Windows). On a cold cache, VPK0 compression runs in parallel; set `SMASHREMIX_JOBS` to limit the worker count.

### Build profiles

A profile is a set of build options, one file per profile in `build_profiles/`. Pick one with `--profile`:

| Profile | ROM | For |
|---|---|---|
| `console` | Under 64 MiB, everything compressed | Real N64 (flash carts). Character and stage select previews load in the background (deferred loading) |
| `emulator` (default) | Over 64 MiB. Only animations and files VS never loads (1P clear images, data screen, credits, ...) are compressed | Emulators. Previews load right away, with no deferred loading |

- For emulators: `build.bat` (Windows) or `./build.sh` (Linux)
- For a real N64: `build_console.bat` (Windows) or `./build_console.sh` (Linux), the same as `--profile console`

Both write `ssb64asm_extra.z64`, so rename the ROM before building the other one. Command line flags add to the profile's options (`--deferred_loading`, `--character_files lz4`, ...).

### Stage display list optimizations

Removes render state that changes nothing and vertices that no triangle uses from stage display lists. Triangles, textures and draw order stay the same. Set it per group in the profile's `stage_display_lists:` section, or with the matching flag (`--no-optimize_remix_stage_dls`, `--no-optimize_vanilla_stage_dls`, ...).

| Option | Default | Stages |
|---|---|---|
| `optimize_extra_stage_dls` | on | Extra stages (a stage can opt out with `optimize_display_lists: false` in its `config.yaml`) |
| `optimize_remix_stage_dls` | on | Smash Remix stages |
| `optimize_vanilla_stage_dls` | on | Original stages, including 1P and bonus ones |

### Smaller ROM (64 MiB)
These are the options in the `console` profile that keep the ROM small.

| Option | Effect |
|---|---|
| `animations`, `other_files` (`none`/`lz4`/`aplib`) | Compression per group, ~77 MB to ~61 MB. Animations load mid-match, so lz4 (fast decode) is the default for them; aplib is ~25% smaller but ~2.7x slower to decode. aPLib uses prebuilt apultra binaries (Linux and Windows x86-64; other systems compile tools/apultra once, falling back to LZ4 without a C compiler) |
| 1P clear images | RGBA16 by default, see below |
| `no_dk_rap` | Remove the DK Rap voice instrument, 1.2 MB |
| `no_opening_movie` | Empty the unused intro movie files, 0.7 MB |

1P clear images, Vanilla + Remix only (82 images, the extra characters' images shrink the same way):

| Format | Per image | 82 images | Option |
|---|---|---|---|
| RGBA32 | 67 KB | 5.3 MB | `rgba16_clear_images: false` |
| RGBA16 (default) | 26 KB | 2.1 MB | `rgba16_clear_images` |
| RGBA16, half resolution | 9 KB | 0.8 MB | `half_clear_images` (softer) |
| Blank | ~1 KB | ~0.1 MB | `no_clear_images` |

The title screen logo is replaced with `.github/sr-extra.png` at build time (`smashremix_extra/title_logo.py`).

## Modding Resources

- **Balance reference spreadsheet** (`scripts/balance_sheet.py`): reads a built ROM and writes `balance.xlsx`, with the attributes, normals and throws of your extra characters listed under the 12 original fighters. Values outside the original game's range are coloured, and Smash Remix's fighters are included for comparison. Build first, then run `python3 scripts/balance_sheet.py` (it uses the latest build's ROM and logs).
  - `--chars NAME ...` lists only those characters, `--no-remix` hides Remix's fighters, `--out` renames the file, and `--rom`, `--log`, `--sym` point to another build (see `--help`).
  - Behaviour a character does in custom ASM isn't included.
- [Modding Wiki](https://joaorb64.github.io/smash64-modding-wiki/)
- [Moveset Editor](https://github.com/joaorb64/ssb64-moveset-file-editor)
- [Scripts](https://github.com/joaorb64/smashremix-plus-extra/tree/main/scripts) for extracting characters/stages from ROM, fixing normals from Blender, projectile creation, etc. are included with +EXTRA's source.
- [Templates](https://github.com/joaorb64/smashremix-plus-extra/tree/main/templates) for various assets are included with +EXTRA's source.

## FAQ

- **"Where do I download this MOD?"**  
  Head over to the 'Releases' section and download the latest version.
- **"Is this a new Smash Remix update?"**  
  This mod is NOT an official Smash Remix update, it builds off Remix, and adds cool stuff from the community!
- **"What is the purpose of Smash Remix +EXTRA?"**  
  We wanted to design a project that will allow users to add their own custom content on top of Smash Remix. We added content across the community into +EXTRA as an example, and even added new additions. Smash Remix +EXTRA is packaged with tools to assist and ease that process of importing your own work into the game.
- **"Will this work on the original N64?"**  
  Yes, with a flashcart. The default ROM is over 64MB, so it only runs on flashcarts that support larger ROMs. For the others, use the console build (see [ROM Size](#rom-size)).
- **"I found a crash?"**  
  Please create an issue on GitHub and we will try to fix it!
- **"Can you add >Insert Character Here<"**  
  No, but now YOU can! This mod is designed to help anybody bring in whatever character, stage, song & additional content they want into the game. We even have 3D Game & Watch!
- **"How do I add something to this mod?"**  
  You can download the source code of this mod and use the additional characters and stages as references!
- **"Will there be future updates?"**  
  We will focus on some bug fixes, polish, and pesky crashes, but the project is designed to encourage people to add their own content within the game.
- **"Where can I go to ask more questions / for extra help?"**  
  You can head over to the [Smash Remix Discord Server](https://discord.gg/ChpN332), we can help there.
