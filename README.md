<p align="center">
 <img width="320" alt="Smash Remix +EXTRA" src=".github/sr-extra.png">
</p>

# Smash Remix +EXTRA

## Local playtest

Start with the [full29 R6 test build](docs/near-completion-rom-r6-20261211.md). It includes the qualified Bomberman update and Zangief grab repair; the note identifies the local file, EverDrive settings, validation and remaining gameplay checks. ROM downloads in local playtest notes work in this development checkout.

[Fighter progress](docs/character-finishing-status-20261211.md) · [Playtest fixes](CHARACTER_PRIORITIES.md) · [New character briefs](NEW_CHARACTERS.md)

## Develop a fighter

For a character build in this checkout, use its named entry point and the existing locked environment. The scoped build notes cover the shared resource lease, locating the output and reading the fighter ID. [Package locations](docs/character-consolidation.md) · [Scoped build instructions](.codex/skills/develop-smash-remix-character/references/build.md) · [Character guide](extra_characters_guide.md)

To set up a fresh clone on a local drive:

1. Clone recursively, or run `git submodule update --init --recursive` in an existing clone. This selects the project's pinned Smash Remix revision.
2. Place your own Super Smash Bros. 64 USA ROM at `smashremix/roms/ssb.rom`.
3. Use Python 3.12+ and Pipenv. Set `PIPENV_VENV_IN_PROJECT=1` and run `python -m pipenv sync` once to create `.venv` from the lockfile. Linux builds also use Wine.

The appender prepares `src/`, `build/` and the extended base ROM. The assembler writes `ssb64asm_extra.z64`. The upstream Windows `build.bat` also updates Pipenv and runs dependency installation on each invocation. On Linux the two stages can be run with `pipenv run bash build.sh`.

[Stage guide](extra_stages_guide.md) · [Modding wiki](https://joaorb64.github.io/smash64-modding-wiki/) · [Moveset editor](https://github.com/joaorb64/ssb64-moveset-file-editor) · [Scripts](scripts/) · [Asset templates](templates/)

## Play the upstream community release

+EXTRA is a fan project that adds community characters, stages and music to Smash Remix. Apply its release patch to your own ROM. [Community patches](https://github.com/joaorb64/smashremix-plus-extra/releases) · [Browser patcher](https://kotcrab.github.io/xdelta-wasm/)

Choose a flash cartridge or emulator that supports ROMs larger than 64 MB. Upstream lists RMG-K for Windows/Linux and Mupen64Plus-AE for Android. [RMG-K](https://github.com/Jay-Day/RMG-K/releases/latest) · [Mupen64Plus-AE](https://github.com/mupen64plus-ae/mupen64plus-ae)

For upstream bugs or modding help, include the build and the actions that led to the problem. [Issue tracker](https://github.com/joaorb64/smashremix-plus-extra/issues) · [Smash Remix Discord](https://discord.gg/ChpN332)
