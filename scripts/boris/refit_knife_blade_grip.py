"""One-time held-knife translation: grasp the silver blade with handle above.

The mesh keeps its shape, materials, scale and 40-degree cant. The release
center and all nine existing Actions remain unchanged. Builds use boris.blend.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import snapshot, compare
from scripts.humanoid.export_model import export_model
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native-dir', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    parser.add_argument('--replace-source', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing source requires --replace-source')
    knife = bpy.data.objects['BorisThrowingKnife']
    if knife.get('boris_grip_part') == 'blade':
        raise ValueError('Blade grip is already authored; do not translate it again')
    before = snapshot()
    before['meshes'].pop(knife.name)
    assert len(before['actions']) == 9
    source_hash = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    profile = load_profile()
    to_native = runtime_world_matrices(profile)[12].inverted() @ Matrix(profile['authoring_to_runtime']).to_4x4()
    grip = Vector(knife['boris_muzzle_local'])
    ids = {name: {i for p in knife.data.polygons if p.material_index in materials for i in p.vertices}
           for name, materials in [('handle', {0, 1}), ('guard', {2, 3}), ('blade', {4, 5})]}

    def points():
        result = {name: [to_native @ knife.data.vertices[i].co for i in indices]
                  for name, indices in ids.items()}
        result['hand'] = [to_native @ v.co for o in bpy.context.scene.objects
                          if o.type == 'MESH' and not o.get('boris_role')
                          for v in o.data.vertices
                          if any(o.vertex_groups[g.group].name == 'hand.R' for g in v.groups)]
        return result

    def centroid(vertices):
        return sum(vertices, Vector()) / len(vertices)

    original = points()
    axis = (centroid(original['blade']) - centroid(original['handle'])).normalized()

    def intervals(parts):
        return {name: [min((v - grip).dot(axis) for v in vertices),
                       max((v - grip).dot(axis) for v in vertices)]
                for name, vertices in parts.items()}

    old_intervals = intervals(original)
    assert old_intervals['blade'][0] > old_intervals['hand'][1]
    delta = to_native.inverted().to_3x3() @ (-100 * axis)
    for vertex in knife.data.vertices:
        vertex.co += delta
    knife.data.update()
    knife['boris_grip_part'] = 'blade'
    knife['authoring_note'] = ('Blade grasp: silver blade passes through the fist; ribbed brown handle and '
        'gold guard extend above the hand. Held length 179 units, cant 40 degrees. '
        'Only held mesh placement changed; grip-center release and all throwing Actions unchanged.')
    changed = points()
    fitted = intervals(changed)
    assert fitted['blade'][0] < fitted['hand'][0] - 10
    assert fitted['blade'][1] > fitted['hand'][1] + 15
    assert fitted['guard'][1] < fitted['hand'][0] - 10
    assert fitted['handle'][1] < fitted['hand'][0] - 15
    assert 178.9 < fitted['blade'][1] - fitted['handle'][0] < 179.1
    assert list(grip) == list(knife['boris_muzzle_local'])
    compare(before, snapshot())
    main_binary, model_binary, model_report = export_model(profile, bpy.data.objects['HumanoidRig'],
        (args.native_dir / 'main.bin').read_bytes(), (args.native_dir / 'character.bin').read_bytes())
    assert len(model_binary) <= 256000
    compare(before, snapshot())
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(source_before_sha256=source_hash,
        source_after_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        preserved_original_blocks={kind: len(blocks) for kind, blocks in before.items()},
        native_axis=list(axis), native_grip=list(grip), translation_native=list(-100 * axis),
        before_part_intervals=old_intervals, native_part_intervals=fitted,
        held_length_native=fitted['blade'][1] - fitted['handle'][0], model_bytes=len(model_binary))
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    (args.evidence_dir / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n')
    (args.evidence_dir / 'model-report.json').write_text(json.dumps(model_report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
