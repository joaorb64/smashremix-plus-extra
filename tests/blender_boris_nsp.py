"""Actual-source RC-P90/Action integration checks; never save the open scene."""
from pathlib import Path
import argparse
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tests'))
from boris_model_fixture import export_model
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.neutral_special import action_schedule, build_neutral_data
from scripts.humanoid.profile import load_profile, target
from scripts.humanoid.rig import RIG_NAME
from blender_humanoid_model import skeleton_snapshot, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    profile = load_profile()
    rig = bpy.data.objects[RIG_NAME]
    gun = bpy.data.objects['BorisRCP90']
    bindings = load_bindings(ROOT / 'extra_characters/Boris/animation_sources.json')
    assert gun['boris_role'] == 'weapon' and gun['boris_weapon_id'] == 'rcp90'
    native_main = (args.native_dir / 'main.bin').read_bytes()
    native_model = (args.native_dir / 'character.bin').read_bytes()
    snapshot = skeleton_snapshot(rig)
    export = lambda: export_model(profile, rig, native_main, native_model)
    initial_main, initial_model, report = export()
    attachment = report['attachments']['rcp90']
    assert attachment['joint'] == 12 and attachment['triangles'] == len(gun.data.polygons)
    assert attachment['display_offset'] != attachment['normal_display_offset']
    assert report['triangles'] == sum(len(obj.data.polygons) for obj in bpy.context.scene.objects if obj.type == 'MESH')
    for visual in profile['visuals']['model_variants']:
        if visual['joint'] == 12:
            assert target(initial_main, visual['field']) == attachment['normal_display_offset']

    # Moving the authored gun must reach its extra display while preserving the
    # normal hand, body vertices, all native forms and the skeleton contract.
    points = [vertex.co.copy() for vertex in gun.data.vertices]
    try:
        for vertex in gun.data.vertices:
            vertex.co.x += .009
        changed_main, changed_model, changed = export()
        assert changed_main == initial_main
        assert changed_model != initial_model
        assert changed['display_offsets'] == report['display_offsets']
        assert changed['attachments'] == report['attachments']
        first_difference = next(i for i, (a, b) in enumerate(zip(initial_model, changed_model)) if a != b)
        assert first_difference > max(report['display_offsets'].values())
    finally:
        for vertex, point in zip(gun.data.vertices, points):
            vertex.co = point
    assert export()[:2] == (initial_main, initial_model)

    schedules = {}
    binaries = {}
    for slot in ('NSP_GROUND', 'NSP_AIR'):
        action = bpy.data.actions[bindings[slot]['action']]
        binary, animation = export_action(profile, rig, action, loop=False)
        schedules[slot] = action_schedule([(m.name, m.frame) for m in action.pose_markers], animation)
        binaries[slot] = binary
    data, metadata = build_neutral_data(profile, attachment, schedules)
    assert metadata['schedule'] == schedules['NSP_GROUND'] == schedules['NSP_AIR']
    assert metadata['hand_engine_id'] == 16

    # Marker editing changes the generated runtime timing without changing the
    # sampled skeletal motion. A mismatched air timeline must be rejected.
    action = bpy.data.actions[bindings['NSP_GROUND']['action']]
    marker = action.pose_markers['SHOT_1']
    original_name, original_frame = marker.name, marker.frame
    try:
        marker.name = 'MISSING_SHOT_MARKER'
        same_motion, animation = export_action(profile, rig, action, loop=False)
        assert same_motion == binaries['NSP_GROUND']
        rejected(lambda: action_schedule([(m.name, m.frame) for m in action.pose_markers], animation), 'missing markers')
        marker.name = original_name
        # Use a whole game-tick step where the authored schedule has room.
        # The pure schedule tests cover tightly packed legal timelines too.
        step = animation['source_fps'] / 60
        if step.is_integer() and original_frame + step < action.pose_markers['SHOT_2'].frame:
            marker.frame = original_frame + int(step)
            changed_schedule = action_schedule([(m.name, m.frame) for m in action.pose_markers], animation)
            rejected(lambda: build_neutral_data(profile, attachment, {**schedules, 'NSP_GROUND': changed_schedule}), 'must match')
            new_data, _ = build_neutral_data(profile, attachment, {slot: changed_schedule for slot in schedules})
            assert new_data != data
    finally:
        marker.name, marker.frame = original_name, original_frame
    restored = skeleton_snapshot(rig)
    for before, after in zip(snapshot, restored):
        assert before[:3] == after[:3], 'Rest skeleton changed'
        assert max(abs(a - b) for row_a, row_b in zip(before[3], after[3])
                   for a, b in zip(row_a, row_b)) < 5e-6, 'Current pose was not restored'
    assert export()[:2] == (initial_main, initial_model)
    print('Blender RC-P90 contract passed: separate gun geometry, normal variants preserved, '
          'editable geometry and event timing, matching decoded ground/air Actions, immutable skeleton, deterministic restoration')


if __name__ == '__main__':
    main()
