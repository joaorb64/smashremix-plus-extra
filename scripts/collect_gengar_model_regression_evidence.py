#!/usr/bin/env python3
"""Run the fixed Model ABI regression suite and emit durable freeze evidence.

The JSON intentionally omits timestamps and elapsed time.  Its model-definition
hash excludes only the mutable candidate/freeze ledger, so the report can be
recorded while the ABI is still a candidate, committed, and then survive the
final status/tag transition without a self-reference cycle.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gengar_model_contract import (  # noqa: E402
    CONTRACT, CONTRACT_PATH, canonical_sha256, contract_definition_sha256,
)
from scripts.validate_gengar_model_v1 import GATE_EVIDENCE_SCHEMA  # noqa: E402


DEFAULT_OUTPUT = (
    ROOT / "extra_characters/Gengar/model-abi-v1-regression-evidence.json"
)
TEST_COMMAND = (
    sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect() -> dict:
    result = subprocess.run(
        list(TEST_COMMAND), cwd=ROOT, check=False,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    transcript = result.stdout + "\n" + result.stderr
    matches = re.findall(r"\bRan\s+(\d+)\s+tests?\b", transcript)
    if result.returncode != 0:
        if result.stdout:
            sys.stdout.write(result.stdout)
        if result.stderr:
            sys.stderr.write(result.stderr)
        raise RuntimeError(
            f"Model ABI regression suite failed with exit code {result.returncode}"
        )
    if len(matches) != 1 or int(matches[0]) <= 0:
        raise RuntimeError("could not determine a positive regression test count")

    character = ROOT / CONTRACT["outputs"]["character"]["path"]
    blend = ROOT / CONTRACT["outputs"]["blender"]["path"]
    return {
        "schema": GATE_EVIDENCE_SCHEMA,
        "evidence_kinds": ["test_suite"],
        "covered_gates": ["model_regression_suite"],
        "passed": True,
        "test_count": int(matches[0]),
        "command": ["python", "-m", "unittest", "discover", "-s", "tests", "-v"],
        "contract_definition_sha256": contract_definition_sha256(CONTRACT),
        "contract_semantic_sha256": canonical_sha256(CONTRACT),
        "contract_file_sha256": sha256(CONTRACT_PATH),
        "character_sha256": sha256(character),
        "source_blend_sha256": sha256(blend),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output.resolve()
    try:
        output.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise RuntimeError("regression evidence must stay inside the repository") from exc
    if output.suffix.lower() != ".json":
        raise RuntimeError("regression evidence output must be JSON")
    if CONTRACT["status"] == "frozen":
        raise RuntimeError(
            "frozen regression evidence is immutable; create an ABI revision"
        )

    evidence = collect()
    rendered = json.dumps(evidence, indent=2, sort_keys=True) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
