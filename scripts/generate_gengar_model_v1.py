#!/usr/bin/env python3
"""Regenerate and validate the paired Gengar Model ABI v1 artifacts.

The default mode is non-mutating: it generates a fresh character resource and
Blender scene in a temporary directory, proves both against the contract, and
requires the runtime binary to be byte-identical to the checked-in artifact.
Use ``--refresh-canonical`` only while intentionally preparing a candidate;
frozen artifacts require an explicit ABI revision instead.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gengar_model_contract import (  # noqa: E402
    CONTRACT, canonical_sha256, contract_definition_sha256,
)


DEFAULT_BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command: list[str]) -> None:
    print("+", subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def blender_executable(argument: Path | None) -> Path:
    candidate = argument or (Path(os.environ["BLENDER_EXE"]) if os.environ.get("BLENDER_EXE") else DEFAULT_BLENDER)
    candidate = candidate.resolve()
    if not candidate.is_file():
        raise RuntimeError(f"Blender 5.2 executable not found: {candidate}")
    return candidate


def generate_pair(character: Path, blend: Path, blender: Path) -> None:
    run([
        sys.executable,
        str(ROOT / "scripts/build_gengar_articulated_model.py"),
        "--output",
        str(character),
    ])
    run([
        str(blender),
        "--background",
        "--python",
        str(ROOT / "scripts/create_gengar_runtime_blend.py"),
        "--",
        "--output",
        str(blend),
    ])
    if not character.is_file() or not blend.is_file():
        raise RuntimeError("paired generation did not produce both staged artifacts")


def audit_staged_pair(character: Path, blend: Path, blender: Path) -> dict:
    """Prove a staged pair completely before either canonical file is touched."""
    verification_character = character.with_name("character.verify.bin")
    run([
        sys.executable,
        str(ROOT / "scripts/build_gengar_articulated_model.py"),
        "--output",
        str(verification_character),
    ])
    if character.read_bytes() != verification_character.read_bytes():
        raise RuntimeError("two independent staged character builds differ")
    run([
        str(blender),
        "--background",
        "--python",
        str(ROOT / "scripts/validate_gengar_model_v1_blend.py"),
        "--",
        "--blend",
        str(blend),
    ])
    # This independently rebuilds and decodes the candidate. When output pins
    # are intentionally null during a candidate refresh it does not mistake
    # the previous canonical files for proof of the staged pair.
    run([
        sys.executable,
        str(ROOT / "scripts/validate_gengar_model_v1.py"),
        "--single-build",
        "--character",
        str(character),
    ])
    return {
        "generated_character_bytes": character.stat().st_size,
        "generated_character_sha256": sha256(character),
        "generated_blend_bytes": blend.stat().st_size,
        "generated_blend_container_sha256": sha256(blend),
        "deterministic_character_rebuilds": 2,
        "semantic_regeneration": "passed",
    }


def audit_pair(character: Path, blend: Path, blender: Path) -> dict:
    canonical_character = ROOT / CONTRACT["outputs"]["character"]["path"]
    canonical_blend = ROOT / CONTRACT["outputs"]["blender"]["path"]
    result = audit_staged_pair(character, blend, blender)
    if character.read_bytes() != canonical_character.read_bytes():
        raise RuntimeError("fresh runtime resource is not byte-identical to character.bin")
    result.update({
        "schema": "gengar-model-gate-evidence-v1",
        "evidence_kinds": ["paired_generator_audit"],
        "covered_gates": [
            "shared_contract_consumption",
            "paired_candidate_generated",
            "deterministic_regeneration",
        ],
        "passed": True,
        "abi": CONTRACT["abi"],
        "status": CONTRACT["status"],
        "contract_sha256": canonical_sha256(CONTRACT),
        "contract_definition_sha256": contract_definition_sha256(CONTRACT),
        "canonical_character_sha256": sha256(canonical_character),
        "canonical_blend_bytes": canonical_blend.stat().st_size,
        "canonical_blend_container_sha256": sha256(canonical_blend),
        "blend_container_note": (
            "Blender may rewrite non-semantic session bytes between processes; "
            "the canonical hash identifies the checked-in container, while the "
            "headless audit and contract semantic hashes prove parity."
        ),
    })
    return result


def _pins_allow_staged_pair(character: Path, blend: Path) -> None:
    for label, path in (("character", character), ("blender", blend)):
        output = CONTRACT["outputs"][label]
        actual_size = path.stat().st_size
        actual_hash = sha256(path)
        if output["bytes"] is not None and output["bytes"] != actual_size:
            raise RuntimeError(
                f"staged {label} size differs from its manifest pin; clear the "
                "candidate output pins before an intentional structural refresh")
        if output["sha256"] is not None and output["sha256"] != actual_hash:
            raise RuntimeError(
                f"staged {label} hash differs from its manifest pin; clear the "
                "candidate output pins before an intentional structural refresh")


def publish_pair(character: Path, blend: Path, blender: Path) -> dict:
    """Publish a fully audited pair, restoring both old files on any failure."""
    canonical_character = (ROOT / CONTRACT["outputs"]["character"]["path"]).resolve()
    canonical_blend = (ROOT / CONTRACT["outputs"]["blender"]["path"]).resolve()
    if not canonical_character.is_file() or not canonical_blend.is_file():
        raise RuntimeError("canonical pair must exist before a transactional refresh")
    _pins_allow_staged_pair(character, blend)
    backup_character = character.with_name("canonical-character.backup.bin")
    backup_blend = blend.with_name("canonical-blend.backup.blend")
    shutil.copy2(canonical_character, backup_character)
    shutil.copy2(canonical_blend, backup_blend)
    staged = {
        "generated_character_bytes": character.stat().st_size,
        "generated_character_sha256": sha256(character),
        "generated_blend_bytes": blend.stat().st_size,
        "generated_blend_container_sha256": sha256(blend),
    }
    try:
        os.replace(character, canonical_character)
        os.replace(blend, canonical_blend)
        run([
            str(blender),
            "--background",
            "--python",
            str(ROOT / "scripts/validate_gengar_model_v1_blend.py"),
            "--",
            "--blend",
            str(canonical_blend),
        ])
        run([sys.executable, str(ROOT / "scripts/validate_gengar_model_v1.py")])
    except BaseException:
        os.replace(backup_character, canonical_character)
        os.replace(backup_blend, canonical_blend)
        raise
    return {
        "schema": "gengar-model-gate-evidence-v1",
        "evidence_kinds": ["paired_generator_audit"],
        "covered_gates": [
            "shared_contract_consumption",
            "paired_candidate_generated",
            "deterministic_regeneration",
        ],
        "passed": True,
        "abi": CONTRACT["abi"],
        "status": CONTRACT["status"],
        "contract_sha256": canonical_sha256(CONTRACT),
        "contract_definition_sha256": contract_definition_sha256(CONTRACT),
        **staged,
        "canonical_character_sha256": sha256(canonical_character),
        "canonical_blend_bytes": canonical_blend.stat().st_size,
        "canonical_blend_container_sha256": sha256(canonical_blend),
        "deterministic_character_rebuilds": 2,
        "semantic_regeneration": "passed",
        "publication": "staged-audit-then-replace-with-paired-rollback",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path)
    parser.add_argument("--refresh-canonical", action="store_true")
    parser.add_argument("--report", type=Path,
                        help="write a compact machine-readable regeneration result")
    args = parser.parse_args()
    blender = blender_executable(args.blender)
    run([sys.executable, str(ROOT / "scripts/update_gengar_model_contract_bind.py"), "--check"])

    if args.refresh_canonical and CONTRACT["status"] == "frozen":
        raise RuntimeError(
            "Model ABI v1 is frozen; create an intentional ABI revision instead of refreshing it"
        )
    staging_parent = ROOT / "extra_characters/Gengar"
    with tempfile.TemporaryDirectory(
        prefix=".gengar-model-v1-stage-", dir=staging_parent
    ) as directory:
        temporary = Path(directory)
        character = temporary / "character.bin"
        blend = temporary / "gengar_model_v1.blend"
        generate_pair(character, blend, blender)
        if args.refresh_canonical:
            audit_staged_pair(character, blend, blender)
            result = publish_pair(character, blend, blender)
        else:
            result = audit_pair(character, blend, blender)

    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.report:
        report = args.report.resolve()
        try:
            relative = report.relative_to(ROOT.resolve())
        except ValueError as exc:
            raise RuntimeError("regeneration report must stay inside the repository") from exc
        if CONTRACT["status"] == "frozen" and relative.parts[:1] != ("artifacts",):
            raise RuntimeError("a frozen ABI cannot rewrite its tracked regeneration evidence")
        # Blender container session bytes may differ across clean processes;
        # the durable result records canonical raw identity plus semantic pass,
        # not the intentionally non-contractual temporary container hash/size.
        durable_result = {
            key: value for key, value in result.items()
            if key not in {
                "generated_blend_bytes", "generated_blend_container_sha256",
            }
        }
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(
            json.dumps(durable_result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    print(rendered, end="")
    print("GENGAR MODEL ABI V1 PAIRED REGENERATION PASSED")


if __name__ == "__main__":
    main()
