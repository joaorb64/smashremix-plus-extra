"""One-time authored Klobb resize about the grip, retaining the smaller flash.

Ordinary builds never run this script. Back up the source before use. Gun
vertices and muzzle position scale together; flash vertices only translate
to that muzzle, preserving their dimensions. No rig, body or Action is edited.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import RIG_NAME, runtime_world_matrices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--factor', type=float, default=2.0)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--replace-source', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if not math.isfinite(args.factor) or args.factor <= 0:
        raise ValueError('Resize factor must be finite and positive')
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing authored source requires --replace-source')
    previous_hash = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    profile = load_profile()
    rig = bpy.data.objects[RIG_NAME]
    gun, flash = bpy.data.objects['BorisKlobb'], bpy.data.objects['BorisKlobbMuzzleFlash']
    grip = rig.data.bones['hand.R'].matrix_local.translation
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    native_hand = runtime_world_matrices(profile)[12]
    to_local = native_hand.inverted() @ conversion
    old_muzzle = to_local.inverted() @ Vector(gun['boris_muzzle_local'])
    new_muzzle = grip + (old_muzzle - grip) * args.factor
    for vertex in gun.data.vertices:
        vertex.co = grip + (vertex.co - grip) * args.factor
    gun['boris_muzzle_local'] = list(to_local @ new_muzzle)
    for vertex in flash.data.vertices:
        vertex.co += new_muzzle - old_muzzle
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(factor=args.factor, grip=list(grip),
                  muzzle_before_local=list(to_local @ old_muzzle),
                  muzzle_local=list(gun['boris_muzzle_local']),
                  flash_dimensions_preserved=True, flash_translation=list(new_muzzle - old_muzzle),
                  source_before_sha256=previous_hash,
                  source_after_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
