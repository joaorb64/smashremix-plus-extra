#!/usr/bin/env python3
"""Run Gengar's offline mechanical qualification in phase-gated order.

The renderer exits nonzero when a contract pose fails any mechanical gate.  By
running each stage synchronously, this wrapper guarantees that leg evidence is
never produced after a failed arm gate and that the tracked compact ledger is
only collected after all five reports pass.  It intentionally performs no
emulator or runtime-lifecycle validation.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gengar_model_contract import CONTRACT  # noqa: E402


DEFAULT_BLENDER = Path(
    r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
)
DEFAULT_BLEND = ROOT / CONTRACT["outputs"]["blender"]["path"]
DEFAULT_REPORTS = ROOT / "artifacts/gengar-model-v1/qualification"
DEFAULT_LEDGER = ROOT / "extra_characters/Gengar/model-abi-v1-qualification.json"
STAGE_ORDER = ("right_arm", "left_arm", "right_leg", "left_leg", "full_model")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender", type=Path)
    parser.add_argument("--blend", type=Path, default=DEFAULT_BLEND)
    parser.add_argument("--reports-root", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--output", type=Path, default=DEFAULT_LEDGER)
    return parser.parse_args()


def resolve_file(path: Path, description: str) -> Path:
    resolved = path.resolve()
    if not resolved.is_file():
        raise RuntimeError(f"{description} does not exist: {resolved}")
    return resolved


def run(command: list[str]) -> None:
    print("+", subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> None:
    args = parse_args()
    blender_argument = args.blender
    if blender_argument is None and os.environ.get("BLENDER_EXE"):
        blender_argument = Path(os.environ["BLENDER_EXE"])
    blender = resolve_file(
        blender_argument or DEFAULT_BLENDER, "Blender 5.2 executable"
    )
    blend = resolve_file(args.blend, "canonical Blender scene")
    reports_root = args.reports_root.resolve()
    renderer = resolve_file(
        ROOT / "scripts/render_gengar_qualification_poses.py",
        "qualification renderer",
    )
    collector = resolve_file(
        ROOT / "scripts/collect_gengar_model_qualification.py",
        "qualification collector",
    )

    for stage in STAGE_ORDER:
        run([
            str(blender),
            "--background",
            "--python",
            str(renderer),
            "--",
            "--stage",
            stage,
            "--blend",
            str(blend),
            "--output-dir",
            str(reports_root / stage),
        ])

    run([
        sys.executable,
        str(collector),
        "--reports-root",
        str(reports_root),
        "--output",
        str(args.output.resolve()),
    ])
    print(
        "offline mechanical qualification passed; runtime qualification remains pending",
        flush=True,
    )


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode or 1) from error
    except Exception as error:
        print(f"ERROR: qualification run failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
