"""Actual-source knife grip and dedicated throw checks; never save the scene."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import snapshot, compare
from scripts.boris.weapons import load_weapons
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.export_model import export_model
from scripts.humanoid.knife_throw import KNIFE_MARKERS, build_knife_data
from scripts.humanoid.neutral_special import action_schedule
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-dir', type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    original = snapshot()
    if args.baseline:
        compare(json.loads(args.baseline.read_text()), original)
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    knife = bpy.data.objects['BorisThrowingKnife']
    weapons = load_weapons()
    weapon = next(w for w in weapons if w['key'] == 'throwing_knife')
    assert weapon['flash_mesh'] is None and weapon['flash_duration'] == 0
    assert knife.matrix_world == Matrix.Identity(4)
    assert all(tuple((knife.vertex_groups[g.group].name, g.weight) for g in v.groups)
               == (('hand.R', 1.),) for v in knife.data.vertices)
    assert not any(o.get('boris_role') == 'weapon_flash' and
                   o.get('boris_weapon_id') == 'throwing_knife' for o in bpy.data.objects)

    # Work in the same hand-local native coordinates used by the display list,
    # including the actual fist vertices rather than just a wrist bone origin.
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    to_native = runtime_world_matrices(profile)[12].inverted() @ conversion
    grip = Vector(knife['boris_muzzle_local'])
    points = {}
    for name, materials in (('handle', {0, 1}), ('guard', {2, 3}), ('blade', {4, 5})):
        ids = {i for p in knife.data.polygons if p.material_index in materials for i in p.vertices}
        points[name] = [to_native @ knife.data.vertices[i].co for i in ids]
    # Part centers define the length axis even when the fist grasps the blade.
    centroid = lambda vertices: sum(vertices, Vector()) / len(vertices)
    axis = (centroid(points['blade']) - centroid(points['handle'])).normalized()
    points['hand'] = [to_native @ v.co for o in bpy.context.scene.objects
                     if o.type == 'MESH' and not o.get('boris_role')
                     for v in o.data.vertices
                     if any(o.vertex_groups[g.group].name == 'hand.R' for g in v.groups)]
    assert len(points['hand']) >= 4
    bounds = [[min(p[i] for p in points['hand']), max(p[i] for p in points['hand'])]
              for i in range(3)]
    assert all(high - low > 20 for low, high in bounds)
    assert all(low < grip[i] < high for i, (low, high) in enumerate(bounds))
    intervals = {name: [min((p - grip).dot(axis) for p in vertices),
                        max((p - grip).dot(axis) for p in vertices)]
                 for name, vertices in points.items()}
    assert knife['boris_grip_part'] == 'blade'
    assert intervals['blade'][0] < intervals['hand'][0] - 10
    assert intervals['blade'][1] > intervals['hand'][1] + 15
    assert intervals['guard'][1] < intervals['hand'][0] - 10
    assert intervals['handle'][1] < intervals['hand'][0] - 15
    assert 178.9 < intervals['blade'][1] - intervals['handle'][0] < 179.1
    assert knife['boris_held_cant_degrees'] == -40

    scene = bpy.context.scene
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_frame, saved_subframe = scene.frame_current, scene.frame_subframe
    saved_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    rest = rig.data.bones['hand.R'].matrix_local
    schedules, binaries, exports, trajectories = {}, {}, {}, {}
    bindings = load_bindings(ROOT / 'extra_characters/Boris/animation_sources.json')

    def pose(action, frame):
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        deform = rig.pose.bones['hand.R'].matrix @ rest.inverted()
        return {
            'wrist': rig.pose.bones['hand.R'].head.copy(),
            'release': deform @ to_native.inverted() @ grip,
            'handle_center': deform @ to_native.inverted() @ centroid(points['handle']),
            'blade_axis': (deform.to_3x3() @ to_native.inverted().to_3x3() @ axis).normalized(),
            'matrices': {b.name: b.matrix.copy() for b in rig.pose.bones},
        }

    try:
        gun_pose = pose(bpy.data.actions['BORIS_NSP_GROUND'], 12)
        for slot in ('KNIFE_GROUND', 'KNIFE_AIR'):
            assert bindings[slot] == {'action': 'BORIS_' + slot, 'loop': False}
            action = bpy.data.actions[bindings[slot]['action']]
            assert action.get('boris_knife_throw') and not action.get('boris_placeholder')
            assert tuple(action.frame_range) == (0., 34.)
            assert {m.name: m.frame for m in action.pose_markers} == {'KNIFE_RELEASE': 12, 'KNIFE_REARM': 28}
            binary, report = export_action(profile, rig, action, loop=False)
            assert report['duration_ticks'] == 34 and report['samples'] == 35
            assert report['maximum_local_rotation_error_radians'] < .002
            assert report['maximum_local_translation_error_runtime_units'] < .13
            schedules[slot] = action_schedule([(m.name, m.frame) for m in action.pose_markers], report, KNIFE_MARKERS)
            binaries[slot], exports[slot] = binary, report
            samples = {frame: pose(action, frame) for frame in (0, 5, 8, 11, 12, 14, 18, 28, 34)}
            ready, wind, release, follow = (samples[i] for i in (0, 8, 12, 18))
            # Authoring forward is -Y. Handle extends up/forward from the fist;
            # the grasped silver blade points down/back beneath the character.
            assert ready['blade_axis'].z < -.7 and ready['blade_axis'].y > .6
            assert ready['handle_center'].y < ready['release'].y - .12
            assert ready['handle_center'].z > ready['release'].z + .18
            assert wind['wrist'].z > 1.7 and wind['wrist'].z - ready['wrist'].z > .7
            assert wind['wrist'].y > ready['wrist'].y + .1  # Wind-up behind shoulder.
            assert release['wrist'].y < -.45
            assert wind['wrist'].y - release['wrist'].y > .65
            assert (release['wrist'] - gun_pose['wrist']).length > .2
            assert release['wrist'].z - follow['wrist'].z > .3
            # Shoulder and elbow both participate, rather than moving a rigid arm.
            for bone in ('upper_arm.R', 'forearm.R'):
                delta = wind['matrices'][bone].to_quaternion().rotation_difference(
                    release['matrices'][bone].to_quaternion()).angle
                assert delta > .5
            for frame in (28, 34):
                assert max(abs(a - b) for name, matrix in ready['matrices'].items()
                           for row_a, row_b in zip(matrix, samples[frame]['matrices'][name])
                           for a, b in zip(row_a, row_b)) < 1e-5
            trajectories[slot] = {frame: {k: list(value) for k, value in sample.items() if k != 'matrices'}
                                  for frame, sample in samples.items()}
        assert binaries['KNIFE_GROUND'] == binaries['KNIFE_AIR']
        _, model, model_report = export_model(profile, rig,
            (args.native_dir / 'main.bin').read_bytes(), (args.native_dir / 'character.bin').read_bytes(), weapons)
        assert len(model) <= 256000
        attachment = model_report['attachments']['throwing_knife']
        assert 'flash_display_offset' not in attachment and 'flash_geometry_display_offset' not in attachment
        generated, metadata = build_knife_data(attachment, schedules, weapon)
        assert generated and metadata
    finally:
        rig.animation_data.action = saved_action
        rig.animation_data.action_slot = saved_slot
        scene.frame_set(saved_frame, subframe=saved_subframe)
        for name, basis in saved_basis.items():
            rig.pose.bones[name].matrix_basis = basis
        bpy.context.view_layer.update()
    compare(original, snapshot())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    evidence = dict(source_sha256=source_hash, native_grip=list(grip), native_fist_bounds=bounds,
                    native_part_intervals=intervals, schedules=schedules, trajectories=trajectories,
                    exports=exports, model_bytes=len(model), preserved_baseline=bool(args.baseline))
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(evidence, indent=2) + '\n')
    print('Blender knife contract passed: native fist entirely inside silver blade interval; handle and guard '
          'above and forward of fist; mirrored blade grasp at ready; shoulder/elbow wind-up and forward release; '
          'follow-through and exact recovery; matched 34-tick Actions and 12/28 markers; native export; '
          'all pre-existing authored assets and source preserved')


if __name__ == '__main__':
    main()
