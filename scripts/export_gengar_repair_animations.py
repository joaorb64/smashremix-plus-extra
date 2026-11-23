"""Export the repaired Gengar animation family from its derivative Blender scene.

Then run repair_gengar_special_attachments.py to align the auxiliary tracks.
The source fallback aerial jumps supply untouched native TransN movement.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.export_gengar_action_figatree import main as export_action
from scripts.gengar_action_contract import PACKAGE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=PACKAGE / "animations")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    manifest = json.loads((PACKAGE / "animation-actions.json").read_text())
    if manifest.get("ghost_pose_book"):
        raise RuntimeError("The full ghost pass supersedes this repair-only exporter. "
                           "Run scripts/build_gengar_ghost_animations.py, then "
                           "scripts/repair_gengar_special_attachments.py instead.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for stem in manifest["authored_files"]:
        source = manifest["hover_sources"].get(stem, f"GENGAR_{stem}_ABI_V1")
        root = manifest["root_motion_sources"].get(stem)
        flags = 0x40000001 if root else 0x10000001 if stem.startswith(("NSP", "DSP")) else 1
        loop = stem in ("HOVER_IDLE", "HOVER_RUN", "HOVER_FALL", "NSPG_CHARGE", "NSPA_CHARGE")
        sys.argv = ["blender", "--", source, str(args.output_dir / f"{stem}.bin"),
                    "--motion-flags", hex(flags), "--hover-height", str(manifest["visual_hover_height"])]
        if loop:
            sys.argv.append("--loop")
        if root:
            sys.argv.extend(["--root-motion-from", str(PACKAGE / "animations" / f"{root}.bin")])
        export_action()


if __name__ == "__main__":
    main()
