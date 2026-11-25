"""Validate the actual saved Slapper source and its ordinary export path."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT / 'tests'))
from scripts.boris.source_snapshot import compare, snapshot
from boris_model_fixture import collect_triangles, export_model
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.humanoid.model import build_model
from scripts.humanoid.profile import load_profile, set_walk_animation_length
from scripts.humanoid.rig import runtime_world_matrices
from scripts.boris.melee import load_melee


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-dir',type=Path,required=True)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--package-dir',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    profile, rig = load_profile(), bpy.data.objects['HumanoidRig']
    config = load_melee(ROOT/'extra_characters/Boris/melee.json')
    scales = {2: config['hand_scales']['normal'], 4: config['hand_scales']['smash']}
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    runtime = runtime_world_matrices(profile)
    if args.baseline:
        compare(json.loads(args.baseline.read_text()),snapshot())
    triangles = collect_triangles(profile,rig)
    before = snapshot()
    native_main, native_model = [(args.native_dir/name).read_bytes() for name in ('main.bin','character.bin')]
    main, model, report = export_model(profile,rig,native_main,native_model)
    if args.package_dir:
        # Package assembly adds the exported walk duration and its projectile
        # dependency after the pure mesh export. Verify those real transforms.
        binding = load_bindings(ROOT/'extra_characters/Boris/animation_sources.json')['WALK']
        _, walk = export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        timed_main = set_walk_animation_length(main,profile,walk['duration_ticks'])
        packaged_main, _, _ = append_bullet_dependency(profile,timed_main)
        assert packaged_main == (args.package_dir/'main.bin').read_bytes()
        assert model == (args.package_dir/'character.bin').read_bytes()
    assert len(model) <= 256000, len(model)
    assert set(report['hand_variants']) == {f'slapper_{size}x_{side}' for size in (2,4) for side in ('l','r')}
    original_main, _, original_report = build_model(profile,native_main,native_model,
        [t for t in triangles if t.get('role') != 'hand_variant'])
    assert original_main == main
    assert original_report['display_offsets'] == report['display_offsets']
    assert original_report['attachments'] == {
        key:{field:value for field,value in weapon.items() if field != 'muzzle_local'}
        for key,weapon in report['attachments'].items()}
    original_packed = [t for t in report['packed_triangles'] if t.get('role') != 'hand_variant']
    assert original_packed == original_report['packed_triangles']
    all_points = {}
    for size in (2,4):
        for side,joint in (('L',6),('R',12)):
            obj = bpy.data.objects[f'BorisSlapper{size}x.{side}']
            scale = scales[size]
            assert obj['boris_hand_scale'] == scale
            assert report['hand_variants'][f'slapper_{size}x_{side.lower()}']['scale'] == scale
            points = [runtime[joint].inverted()@conversion@v.co for v in obj.data.vertices]
            all_points[size,side] = points
            reference = list(obj['boris_slapper_reference_native'])
            seam = set(obj['boris_slapper_wrist_vertices'])
            collar = set(obj.get('boris_slapper_collar_vertices', []))
            assert seam
            for index,point in enumerate(points):
                if index in collar:
                    assert abs(point.length-obj['boris_slapper_collar_radius_native']) < .001
                    continue
                natural = Vector(reference[index*3:index*3+3])
                if side == 'L':
                    natural.y = -natural.y
                if index in seam:
                    expected = Vector((-2,natural.y,natural.z))
                else:
                    factor = scale
                    expected = natural*factor
                assert (point-expected).length < .001, (obj.name,index,point,expected)
                weights = [(obj.vertex_groups[g.group].name,g.weight) for g in obj.data.vertices[index].groups]
                assert weights == [(f'hand.{side}',1.0)]
            assert max(point.x for point in points) > scale*60
            for direction,expected in [('finger_direction',(0,1,0)),('palm_normal',(0,0,-1))]:
                assert (Vector(obj['boris_hand_'+direction])-Vector(expected)).length < 1e-5
    for size in (2,4):
        left,right = [bpy.data.objects[f'BorisSlapper{size}x.{side}'] for side in ('L','R')]
        for a,b in zip(all_points[size,'L'],all_points[size,'R']):
            assert (a-Vector((b.x,-b.y,b.z))).length < .001
        for a,b in zip(left.data.polygons,right.data.polygons):
            assert tuple(a.vertices) == tuple(reversed(b.vertices)), 'Reflection must reverse winding'
    for side in ('L','R'):
        obj = bpy.data.objects[f'BorisSlapper2x.{side}']
        for index in obj['boris_slapper_wrist_vertices']:
            assert (all_points[2,side][index]-all_points[4,side][index]).length < .001
    # Invalid identity/ownership and incomplete variants cannot silently export.
    obj = bpy.data.objects['BorisSlapper2x.L']
    obj['boris_hand_side'] = 'R'
    try:
        collect_triangles(profile,rig)
        raise AssertionError('Invalid hand metadata was accepted')
    except ValueError as error:
        assert 'hand variant metadata' in str(error)
    finally:
        obj['boris_hand_side'] = 'L'
    compare(before,snapshot())
    assert export_model(profile,rig,native_main,native_model)[:2] == (main,model)
    print(json.dumps(dict(ok=True,model_bytes=len(model),variants=report['hand_variants'],
                         preserved_old_displays=True,exact_scale_and_fixed_wrist=True,mirrored_winding=True)))


if __name__ == '__main__':
    main()
