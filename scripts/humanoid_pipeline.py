"""Export the Boris Blender source into a validated, staged game package.

For export and ROM compilation together, use scripts/build-boris.ps1.
This driver never saves the Blender source or installs Python dependencies.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.profile import derive_profile, load_profile, read_donor  # noqa: E402
from scripts.humanoid.bindings import OUTPUTS, load_bindings  # noqa: E402
from scripts.boris.ledge_motion import build_ledge_data  # noqa: E402
from scripts.boris.taunt import VOICE_FILE  # noqa: E402
from scripts.boris.up_special import load_up_special  # noqa: E402

PACKAGE = ROOT / "extra_characters" / "Boris"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


@contextmanager
def package_lock(already_held: bool = False):
    """Use the wrapper's lock also when exporting without a ROM build."""
    if already_held:
        yield
        return
    path = ROOT / "artifacts/boris/builds/build.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = None
    try:
        handle = path.open("a+b")
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        if handle is not None:
            handle.close()
        raise RuntimeError(f"Another build/export is using this checkout: {path}") from error
    try:
        yield
    finally:
        handle.close()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def blender_version(path: Path) -> str:
    result = subprocess.run([str(path), "--version"], capture_output=True, text=True,
                            check=True, timeout=20, creationflags=NO_WINDOW)
    match = re.search(r"^Blender (\d+\.\d+(?:\.\d+)?)", result.stdout, re.MULTILINE)
    if not match:
        raise ValueError(f"Executable did not identify itself as Blender: {path}")
    return match.group(1)


def find_blender(explicit: str | None) -> tuple[Path, str]:
    chosen = explicit or os.environ.get("BLENDER_EXE")
    if chosen:
        path = Path(shutil.which(chosen) or chosen).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Blender executable does not exist: {path}")
        version = blender_version(path)
        if tuple(int(part) for part in version.split(".")[:2]) != (5, 2):
            raise ValueError(f"Blender 5.2.x is supported; selected {version} at {path}")
        return path, version
    candidates = []
    on_path = shutil.which("blender")
    if on_path:
        candidates.append(Path(on_path))
    foundation = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    candidates.extend(foundation.glob("Blender */blender.exe"))
    verified = []
    seen = set()
    for candidate in candidates:
        path = candidate.resolve()
        if str(path).casefold() in seen:
            continue
        seen.add(str(path).casefold())
        try:
            version = blender_version(path)
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
        numbers = tuple(int(part) for part in version.split("."))
        if numbers[:2] == (5, 2):
            verified.append((numbers, path, version))
    if not verified:
        raise FileNotFoundError("Blender 5.2 was not found. Supply --blender or set BLENDER_EXE.")
    _, path, version = max(verified, key=lambda entry: entry[0])
    return path, version


def install_outputs(staged: Path, package: Path) -> dict:
    """Validate and prepare the whole set; restore originals if installation fails."""
    report_path = staged / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if not isinstance(report, dict) or set(report.get("files", {})) != set(OUTPUTS):
        raise ValueError("Exporter report must identify exactly the complete Boris package output set")
    hashes = {}
    for relative in OUTPUTS:
        path = staged / relative
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Exporter did not produce a nonempty {relative}")
        hashes[relative] = file_hash(path)
        expected = report["files"][relative]
        if expected.get("sha256") != hashes[relative] or expected.get("bytes") != path.stat().st_size:
            raise ValueError(f"Exporter report does not match staged {relative}")
    package.parent.mkdir(parents=True, exist_ok=True)
    # Keep all temporary replacements on the destination filesystem so rename
    # cannot fail partway through a cross-device copy. No package file changes
    # until every replacement and every available original has been prepared.
    transaction = Path(tempfile.mkdtemp(prefix=f".{package.name}-install-", dir=package.parent))

    def clean_transaction():
        resolved = transaction.resolve()
        if (resolved.parent != package.parent.resolve() or
                not resolved.name.startswith(f".{package.name}-install-")):
            raise OSError(f"Refusing to remove an unexpected transaction directory: {resolved}")
        shutil.rmtree(resolved)

    replaced = []
    originals = set()
    try:
        for relative, expected in hashes.items():
            destination = package / relative
            incoming = transaction / "new" / relative
            incoming.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(staged / relative, incoming)
            if file_hash(incoming) != expected:
                raise OSError(f"Prepared output does not match staging: {relative}")
            if destination.exists():
                backup = transaction / "original" / relative
                backup.parent.mkdir(parents=True, exist_ok=True)
                original_hash = file_hash(destination)
                shutil.copy2(destination, backup)
                if file_hash(backup) != original_hash:
                    raise OSError(f"Original output backup does not match package: {relative}")
                originals.add(relative)
            destination.parent.mkdir(parents=True, exist_ok=True)
        for relative, expected in hashes.items():
            destination = package / relative
            os.replace(transaction / "new" / relative, destination)
            replaced.append(relative)
            if file_hash(destination) != expected:
                raise OSError(f"Installed output does not match staging: {relative}")
    except BaseException as error:
        recovery_errors = []
        for relative in reversed(replaced):
            try:
                destination = package / relative
                if relative in originals:
                    os.replace(transaction / "original" / relative, destination)
                else:
                    destination.unlink(missing_ok=True)
            except OSError as recovery_error:
                recovery_errors.append(f"{relative}: {recovery_error}")
        if recovery_errors:
            error.add_note("Package rollback was incomplete; recovery files remain at "
                           f"{transaction}: " + "; ".join(recovery_errors))
        else:
            try:
                clean_transaction()
            except OSError as cleanup_error:
                error.add_note(f"Package restored; temporary cleanup failed at {transaction}: {cleanup_error}")
        raise
    else:
        clean_transaction()
    return hashes


def export(args: argparse.Namespace) -> dict:
    from scripts.boris.export_owned130 import export_if_owned
    owned130 = export_if_owned(args, PACKAGE)
    if owned130 is not None:
        return owned130
    blend = args.blend.expanduser().resolve()
    rom = args.rom.expanduser().resolve()
    profile_path = PACKAGE / "profile.json"
    bindings_path = PACKAGE / "animation_sources.json"
    weapons_path = PACKAGE / "weapons.json"
    melee_path = PACKAGE / "melee.json"
    up_special_path = PACKAGE / "up_special.json"
    voice_path = PACKAGE / VOICE_FILE
    stock_path = PACKAGE / 'stock_icon.png'
    exporter = ROOT / "scripts/humanoid/export_package.py"
    # Hash every executable export input, including the procedural projectile.
    # Re-check before installing to reject assets generated across source edits.
    exporter_sources = sorted((ROOT / "scripts/humanoid").glob("*.py"))
    exporter_sources.append(ROOT / "scripts/boris/projectile.py")
    exporter_sources.append(ROOT / "scripts/boris/weapons.py")
    exporter_sources.append(ROOT / "scripts/boris/firing.py")
    exporter_sources.append(ROOT / "scripts/boris/melee.py")
    exporter_sources.append(ROOT / "scripts/boris/ledge_motion.py")
    exporter_sources.append(ROOT / "scripts/boris/taunt.py")
    exporter_sources.append(ROOT / "scripts/boris/up_special.py")
    exporter_sources.append(ROOT / "scripts/boris/lifecycle.py")
    exporter_sources.append(ROOT / "scripts/boris/create_melee_actions.py")
    exporter_sources.append(ROOT / "smashremix_extra/audio/vadpcm.py")
    exporter_sources.append(Path(__file__).resolve())
    for required in (blend, rom, profile_path, bindings_path, weapons_path, melee_path, up_special_path, voice_path, stock_path, exporter, *exporter_sources):
        if not required.is_file():
            raise FileNotFoundError(f"Missing export prerequisite: {required}")
    executable, version = find_blender(args.blender)
    source_hashes = {"blend": file_hash(blend), "profile": file_hash(profile_path),
                     "donor_rom": file_hash(rom), "animation_sources": file_hash(bindings_path),
                     "weapons": file_hash(weapons_path), "melee": file_hash(melee_path),
                     "taunt_voice": file_hash(voice_path), "up_special": file_hash(up_special_path),
                     "stock_icon": file_hash(stock_path)}
    script_hashes = {str(path.relative_to(ROOT)).replace("\\", "/"): file_hash(path)
                     for path in exporter_sources}
    profile = load_profile(profile_path)
    load_bindings(bindings_path)
    load_up_special(up_special_path)
    resources, main, model = read_donor(rom)
    if profile != derive_profile(resources, main, model):
        raise ValueError("Profile differs from the verified native donor")

    exports = ROOT / "artifacts/boris/exports"
    exports.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc)
    run = Path(tempfile.mkdtemp(prefix=started.strftime("%Y%m%d-%H%M%S-"), dir=exports))
    donor = run / "donor"
    staged = run / "package"
    donor.mkdir()
    staged.mkdir()
    (donor / "main.bin").write_bytes(main)
    (donor / "character.bin").write_bytes(model)
    ledge_data, ledge_report = build_ledge_data(rom)
    (donor / "BorisLedgeData.asm").write_bytes(ledge_data)
    (donor / "ledge-report.json").write_text(json.dumps(ledge_report, indent=2)+"\n", encoding="utf-8")
    command = [str(executable), "--background", "--disable-autoexec", str(blend), "--python-exit-code", "1",
               "--python", str(exporter), "--", "--profile", str(profile_path),
               "--donor-dir", str(donor), "--output-dir", str(staged)]
    if args.action is not None:
        command.extend(("--action", args.action))
    metadata = {"started_utc": started.isoformat(), "blend": str(blend),
                "action": args.action, "blender": str(executable), "blender_version": version,
                "source_sha256": source_hashes, "exporter_source_sha256": script_hashes,
                "stage": str(run), "command": command}
    (run / "request.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    with (run / "blender.stdout.log").open("w", encoding="utf-8") as stdout, \
            (run / "blender.stderr.log").open("w", encoding="utf-8") as stderr:
        result = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                                timeout=args.timeout_seconds, creationflags=NO_WINDOW)
    if result.returncode:
        raise RuntimeError(f"Blender export failed with exit code {result.returncode}; logs: {run}")
    source_paths = {"blend": blend, "profile": profile_path, "donor_rom": rom,
                    "animation_sources": bindings_path, "weapons": weapons_path, "melee": melee_path,
                    "taunt_voice": voice_path, "up_special": up_special_path, "stock_icon": stock_path}
    for label, path in source_paths.items():
        if file_hash(path) != source_hashes[label]:
            raise RuntimeError(f"{label} changed during export; package was not updated")
    for relative, expected in script_hashes.items():
        if file_hash(ROOT / relative) != expected:
            raise RuntimeError(f"{relative} changed during export; package was not updated")
    # The directory is newly created for this invocation. A missing output can
    # never fall back to a binary from an earlier export or the installed package.
    metadata["output_sha256"] = install_outputs(staged, PACKAGE)
    metadata.update(finished_utc=datetime.now(timezone.utc).isoformat(),
                    exporter_report=str(staged / "report.json"),
                    export_manifest=str(run / "export.json"),
                    status="export_passed_runtime_not_tested")
    (run / "export.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, default=PACKAGE / "boris.blend")
    parser.add_argument("--blender", help="Blender executable; otherwise use BLENDER_EXE or discover Blender 5.2")
    parser.add_argument("--action", help="Diagnostic override: use this Action for all slots; neutral-special markers remain required")
    parser.add_argument("--rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    parser.add_argument("--timeout-seconds", type=int, default=1200)
    parser.add_argument("--build-lock-held", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--owned-donor", type=Path, help="Owned130 only: explicit freshly prepared exact donor directory")
    parser.add_argument("--owned-output", type=Path, help="Owned130 only: fresh current export output below artifacts/boris")
    args = parser.parse_args()
    if args.action == "" or args.timeout_seconds <= 0:
        parser.error("An explicit --action must be nonempty and --timeout-seconds must be positive")
    try:
        with package_lock(args.build_lock_held):
            print(json.dumps(export(args), indent=2))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Export failed: {error}\n")


if __name__ == "__main__":
    main()
