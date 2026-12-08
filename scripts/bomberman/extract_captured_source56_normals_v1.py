"""Matched captured-source56 scene extraction with saved new-Jet corner normals retained."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import extract_captured_source56_v1 as previous
from scripts.bomberman.jet_corner_normals_v1 import capture, restore


def main():
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--source-package', type=Path, required=True)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--blend', type=Path, required=True)
    p.add_argument('--sprites', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source_sha = hashlib.sha256(a.blend.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()), load_ui=False)
    records = capture()
    (a.work / 'Jet-saved-corner-normals.json').write_text(json.dumps(dict(source_scene_sha256=source_sha, objects=records)) + '\n', encoding='utf-8')
    previous.main()
    restore(a.work, records, source_sha)
    if hashlib.sha256(a.blend.read_bytes()).hexdigest() != source_sha:
        raise ValueError('Scene source changed during matched extraction')


if __name__ == '__main__':
    main()
