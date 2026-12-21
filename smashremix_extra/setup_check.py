"""First-run setup: fetch the Smash Remix source if it's missing and check for the user's ROM.

Standard library only, and it must run before the rest of the package is imported: some
modules read Smash Remix's source at import time.
"""
import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

from smashremix_extra.constants import APPENDER_PATH, SMASHREMIX_PATH

SMASHREMIX_ZIP = "https://github.com/JSsixtyfour/smashremix/archive/refs/heads/master.zip"

# Vanilla SSB64 USA, big-endian (.z64)
VANILLA_ROM_MD5 = "f7c52568a31aadf26e14dc2b6416b2ed"
ROM_PATH = os.path.join(SMASHREMIX_PATH, "roms", "ssb.rom")
ORIGINAL_PATH = os.path.join(SMASHREMIX_PATH, "roms", "original.z64")

REQUIRED_SOURCE_FILES = (
    "main.asm",
    "original.xdelta",
    "src/File.asm",
    "assembler/bass.exe",
)


def _fail(title, *lines):
    bar = "=" * 70
    print("\n".join(["", bar, f"ERROR: {title}", bar, *lines, ""]), flush=True)
    sys.exit(1)


def _has_source():
    return all(os.path.isfile(os.path.join(SMASHREMIX_PATH, f)) for f in REQUIRED_SOURCE_FILES)


def _git_submodule():
    """In a git clone, fetch through git so the submodule stays one. False if that's not possible."""
    if not os.path.exists(os.path.join(APPENDER_PATH, ".git")) or not shutil.which("git"):
        return False
    result = subprocess.run(
        ["git", "-C", APPENDER_PATH, "submodule", "update", "--init", "--remote", "smashremix"])
    return result.returncode == 0 and _has_source()


def _download_zip():
    """Download and unpack Smash Remix into SMASHREMIX_PATH, keeping any file already there
    (e.g. a ROM the user has already copied in)."""
    with tempfile.TemporaryDirectory(dir=APPENDER_PATH, prefix=".smashremix-download-") as tmp:
        archive = os.path.join(tmp, "smashremix.zip")
        print(f"Downloading {SMASHREMIX_ZIP} ...", flush=True)
        with urllib.request.urlopen(SMASHREMIX_ZIP, timeout=60) as response, open(archive, "wb") as f:
            shutil.copyfileobj(response, f, 1024 * 1024)

        print("Extracting...", flush=True)
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
        # GitHub puts everything in a "<repo>-<branch>" folder
        root = next(e.path for e in os.scandir(tmp) if e.is_dir())

        for folder, _, files in os.walk(root):
            target = os.path.normpath(os.path.join(SMASHREMIX_PATH, os.path.relpath(folder, root)))
            os.makedirs(target, exist_ok=True)
            for name in files:
                destination = os.path.join(target, name)
                if not os.path.exists(destination):
                    os.replace(os.path.join(folder, name), destination)


def ensure_smashremix_source():
    if _has_source():
        return

    print(f"Smash Remix source not found in '{SMASHREMIX_PATH}', downloading it...", flush=True)
    if not _git_submodule():
        try:
            _download_zip()
        except (OSError, zipfile.BadZipFile) as e:
            _fail("Could not download the Smash Remix source",
                  f"Reason: {e}",
                  "",
                  "Check your internet connection and run the build again, or do it by hand:",
                  f"  1. Download {SMASHREMIX_ZIP}",
                  f"  2. Extract the contents of 'smashremix-master' into: {SMASHREMIX_PATH}")

    if not _has_source():
        missing = [f for f in REQUIRED_SOURCE_FILES
                   if not os.path.isfile(os.path.join(SMASHREMIX_PATH, f))]
        _fail("The Smash Remix source is incomplete",
              f"Folder: {SMASHREMIX_PATH}",
              f"Missing: {', '.join(missing)}",
              "",
              "An antivirus may have removed files. Otherwise, move that folder away "
              "(keep your ROM) and run the build again.")
    print("Smash Remix source ready.", flush=True)


def ensure_rom():
    if os.path.isfile(ROM_PATH):
        return
    _fail("Your original Smash 64 ROM is missing",
          "The build needs your own legally obtained Super Smash Bros. (USA) N64 ROM.",
          "It is not included and is not downloaded for you.",
          "",
          "Copy it here, with exactly this name:",
          f"  {ROM_PATH}",
          "",
          "Use the big-endian (.z64) version: just rename it to ssb.rom.",
          "If Windows hides file extensions, make sure it isn't named 'ssb.rom.z64'.")


def _md5(path):
    digest = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_original_z64():
    """Create Smash Remix's original.z64 by patching the vanilla ROM."""
    if os.path.isfile(ORIGINAL_PATH):
        return

    print("original.z64 not found. Applying the Smash Remix patch...", flush=True)
    native_xdelta = shutil.which("xdelta3") if platform.system() != "Windows" else None
    if native_xdelta:
        command = [native_xdelta]
    else:
        command = [os.path.join(SMASHREMIX_PATH, "xdelta.exe")]
        if platform.system() != "Windows":
            command.insert(0, "wine")
    # Patch into a temporary name, so a failure can't leave a broken original.z64 behind
    partial = ORIGINAL_PATH + ".part"
    command += ["-d", "-f", "-s", ROM_PATH,
                os.path.join(SMASHREMIX_PATH, "original.xdelta"), partial]

    try:
        result = subprocess.run(command, capture_output=True, text=True, errors="replace")
    except OSError as e:
        _fail("Could not run xdelta to patch your ROM",
              f"Reason: {e}",
              "On Linux/macOS, install xdelta3.")

    if result.returncode != 0:
        if os.path.exists(partial):
            os.remove(partial)
        output = (result.stdout + result.stderr).strip()
        if _md5(ROM_PATH) != VANILLA_ROM_MD5:
            _fail("ssb.rom is not the expected ROM",
                  f"File: {ROM_PATH}",
                  "",
                  "It must be the unmodified Super Smash Bros. (USA) ROM in big-endian (.z64) format.",
                  "A .n64 or .v64 file renamed to ssb.rom will not work: convert it to .z64 first.",
                  f"Expected MD5: {VANILLA_ROM_MD5}")
        _fail("Patching your ROM failed", output)

    os.replace(partial, ORIGINAL_PATH)
    print("OK", flush=True)


def check_setup():
    ensure_smashremix_source()
    ensure_rom()
    ensure_original_z64()
