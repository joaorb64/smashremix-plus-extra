"""Export the Blitz Blender source into a validated, staged game package.

For export and ROM compilation together, use scripts/build-blitz.ps1.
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
from scripts.blitz_humanoid.profile import derive_profile, load_profile, read_donor  # noqa: E402

PACKAGE = ROOT / "extra_characters" / "Blitz"
from scripts.blitz.bindings import load_bindings, output_files

NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


@contextmanager
def package_lock(already_held: bool = False):
    """Use the wrapper's lock also when exporting without a ROM build."""
    if already_held:
        yield
        return
    path = ROOT / "artifacts/blitz/builds/build.lock"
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


def install_outputs(staged: Path, package: Path, expected: tuple[str, ...]) -> dict:
    """Validate and prepare the whole set; restore originals if installation fails."""
    report_path = staged / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if not isinstance(report, dict) or set(report.get("files", {})) != set(expected):
        raise ValueError("Exporter report must identify exactly the complete Blitz package output set")
    hashes = {}
    for relative in expected:
        path = staged / relative
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Exporter did not produce a nonempty {relative}")
        hashes[relative] = file_hash(path)
        record = report["files"][relative]
        if record.get("sha256") != hashes[relative] or record.get("bytes") != path.stat().st_size:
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
    from scripts.blitz.public_owned93_compact_entry_v1 import export_if_compact_owned93
    compact93 = export_if_compact_owned93(args, PACKAGE, find_blender)
    if compact93 is not None:
        return compact93
    from scripts.blitz.public_owned_grounded_entry_v1 import export_if_owned93
    owned93 = export_if_owned93(args, PACKAGE, find_blender)
    if owned93 is not None:
        return owned93
    if os.path.lexists(PACKAGE / "movement_source.json"):
        from scripts.blitz.public_owned_movement_entry_v1 import export as owned_export
        return owned_export(args, PACKAGE, find_blender)
    blend = args.blend.expanduser().resolve()
    rom = args.rom.expanduser().resolve()
    profile_path = PACKAGE / "profile.json"
    bindings_path = PACKAGE / "animation_sources.json"
    exporter = ROOT / "scripts/blitz/export_package.py"
    for required in (blend, rom, profile_path, bindings_path, exporter):
        if not required.is_file():
            raise FileNotFoundError(f"Missing export prerequisite: {required}")
    executable, version = find_blender(args.blender)
    source_hashes = {"blend": file_hash(blend), "profile": file_hash(profile_path),
                     "donor_rom": file_hash(rom), "animation_sources": file_hash(bindings_path)}
    profile = load_profile(profile_path)
    resources, main, model = read_donor(rom)
    if profile != derive_profile(resources, main, model):
        raise ValueError("Profile differs from the verified native donor")

    exports = ROOT / "artifacts/blitz/exports"
    exports.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc)
    run = Path(tempfile.mkdtemp(prefix=started.strftime("%Y%m%d-%H%M%S-"), dir=exports))
    donor = run / "donor"
    staged = run / "package"
    donor.mkdir()
    staged.mkdir()
    (donor / "main.bin").write_bytes(main)
    (donor / "character.bin").write_bytes(model)
    bindings = load_bindings(bindings_path)
    from scripts.blitz.native_motion import MOTIONS
    if set(bindings) & set(MOTIONS):
        from scripts.blitz.native_motion import stage_native_support
        stage_native_support(rom, donor)
    command = [str(executable), "--threads", "2", "--background", "--disable-autoexec", str(blend), "--python-exit-code", "1",
               "--python", str(exporter), "--", "--profile", str(profile_path),
               "--donor-dir", str(donor), "--output-dir", str(staged)]
    if args.action is not None:
        command.extend(("--action", args.action))
    metadata = {"started_utc": started.isoformat(), "blend": str(blend),
                "action": args.action, "blender": str(executable), "blender_version": version,
                "source_sha256": source_hashes, "stage": str(run), "command": command}
    (run / "request.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    with (run / "blender.stdout.log").open("w", encoding="utf-8") as stdout, \
            (run / "blender.stderr.log").open("w", encoding="utf-8") as stderr:
        result = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                                timeout=args.timeout_seconds, creationflags=NO_WINDOW)
    if result.returncode:
        raise RuntimeError(f"Blender export failed with exit code {result.returncode}; logs: {run}")
    source_paths = {"blend": blend, "profile": profile_path, "donor_rom": rom,
                    "animation_sources": bindings_path}
    for label, path in source_paths.items():
        if file_hash(path) != source_hashes[label]:
            raise RuntimeError(f"{label} changed during export; package was not updated")
    # Shield angles have a separate resource table. Never install a custom body
    # pose while the configuration still points at the donor's shield file.
    report = json.loads((staged / "report.json").read_text(encoding="utf-8"))
    if "SHIELD" in bindings:
        import yaml
        config = yaml.safe_load((PACKAGE / "config.yaml").read_text(encoding="utf-8"))
        actual = config.get("shield_pose")
        shield = report["model"]["shield_pose"]
        required = [shield["table_head"], shield["resource_head"]]
        if (not isinstance(actual, list) or len(actual) != 2 or
                [int(str(v), 16) for v in actual] != required):
            raise ValueError(f"shield_pose config must match exported offsets {required!r}")
    # The directory is newly created for this invocation. A missing output can
    # never fall back to a binary from an earlier export or the installed package.
    metadata["output_sha256"] = install_outputs(staged, PACKAGE, output_files(bindings))
    metadata.update(finished_utc=datetime.now(timezone.utc).isoformat(),
                    exporter_report=str(staged / "report.json"),
                    export_manifest=str(run / "export.json"),
                    status="export_passed_runtime_not_tested")
    (run / "export.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, default=PACKAGE / "blitz.blend")
    parser.add_argument("--blender", help="Blender executable; otherwise use BLENDER_EXE or discover Blender 5.2")
    parser.add_argument("--action", help="Diagnostic override: export this Action as both loop and one-shot")
    parser.add_argument("--rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    parser.add_argument("--timeout-seconds", type=int, default=1200)
    parser.add_argument("--build-lock-held", action="store_true", help=argparse.SUPPRESS)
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
