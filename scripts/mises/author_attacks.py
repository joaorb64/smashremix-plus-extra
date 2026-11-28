"""Author a source-only original book-normal group over the qualified7 clips.

Run in Blender through the coordinator's existing heavy lease. No installed
source, model, move binding or gameplay behavior changes in this study.
"""
import argparse
import json
import os
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises.source_contract import (PACKAGE, sha, scene_fingerprint,
    action_fingerprint, actual_book_contract, curves)
from scripts.mises.pose import Posing, copy_pose, apply_pose, blend
from scripts.mises.attack_data import ATTACKS, proposal
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

SOURCE = 'b82287921de1b40d6bd72a817dee3ddfebc13dfda9f624fe1f87c58041207cce'


def smooth(x):
    return x * x * (3 - 2 * x)


def keys(posing, idle, slot, row):
    on, off = row['on'], row['off']
    prepare = max(3, on - 4)
    common = dict(right=(-.25, -.04, 1.16))
    if slot == 'JAB_1':
        gather = posing.pose(left=(.32, -.04, 1.13), **common)
        hit = posing.pose(left=(.27, -.35, 1.19), lean=.025, **common)
        follow = posing.pose(left=(.28, -.37, 1.19), lean=.025, **common)
    elif slot == 'JAB_2':
        gather = posing.pose(left=(.39, .015, 1.18), book_yaw=.12, **common)
        hit = posing.pose(left=(.26, -.43, 1.17), lean=.045, crouch=.025, **common)
        follow = posing.pose(left=(.25, -.44, 1.16), lean=.04, crouch=.025, **common)
    elif slot.startswith('FTILT'):
        gather = posing.pose(left=(.38, .015, 1.19), book_yaw=.20, **common)
        hit = posing.pose(left=(.25, -.44, row['height']), crouch=.035,
                          lean=.035, yaw=-.025, **common)
        follow = posing.pose(left=(.25, -.46, row['height'] - .015),
                             crouch=.035, lean=.025, yaw=-.025, **common)
    elif slot == 'UTILT':
        gather = posing.pose(left=(.24, -.11, 1.09), crouch=.035, **common)
        hit = posing.pose(left=(.16, -.22, 1.80), lean=-.015,
                          head=-.04, book_yaw=-.08, **common)
        follow = posing.pose(left=(.15, -.18, 1.82), lean=-.015,
                             head=-.04, book_yaw=-.08, **common)
    else:
        gather = posing.pose(left=(.36, -.015, 1.05), crouch=.055, **common)
        hit = posing.pose(left=(.25, -.40, .79), crouch=.095,
                          lean=.075, book_yaw=-.12, **common)
        follow = posing.pose(left=(.27, -.43, .82), crouch=.085,
                             lean=.065, book_yaw=.05, **common)
    return {0: idle, prepare: gather, on: hit, off - 1: follow,
            row['recover']: idle, row['duration']: idle}


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every original move study')
    source = PACKAGE / 'mises.blend'
    if sha(source) != SOURCE:
        raise ValueError('Use the actual qualified7-Action original source')
    before_raw = {p.relative_to(PACKAGE).as_posix(): sha(p)
                  for p in PACKAGE.rglob('*') if p.is_file()}
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text())
    bindings = json.loads((PACKAGE / 'animation_sources.json').read_text())
    if len(bindings) != 7:
        raise ValueError('Complete seven original bindings required')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    profile = load_profile(PACKAGE / 'profile.json')
    original_scene = scene_fingerprint()
    original_actions = {a.name: action_fingerprint(a) for a in bpy.data.actions}
    if len(original_actions) != 7 or set(original_actions) != {b['action'] for b in bindings.values()}:
        raise ValueError('Preserve the exact seven original source Actions')

    def old_clips_exact():
        for slot, binding in bindings.items():
            data, _ = export_action(profile, rig, bpy.data.actions[binding['action']], loop=binding['loop'])
            if data != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
                raise ValueError('Actual original saved/native clip differs: ' + slot)

    old_clips_exact()
    book = actual_book_contract(profile, (PACKAGE / 'character.bin').read_bytes())
    if book['native_actual_faces_matched'] != 48 or book['engine_joint'] != 10:
        raise ValueError('The held original48-face book owns these normals')
    action = bpy.data.actions['MISES_IDLE']
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.frame_set(0)
    idle = copy_pose(rig)
    posing = Posing(rig, idle)
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    reports = {}
    visible = {o: (o.hide_get(), o.hide_viewport) for o in scene.objects if o.type == 'MESH'}
    try:
        for obj in visible:
            obj.hide_set(True)
            obj.hide_viewport = True
        for slot, row in ATTACKS.items():
            rig.animation_data.action = None
            poses = keys(posing, idle, slot, row)
            ordered = sorted(poses)
            name = 'MISES_' + slot
            if name in bpy.data.actions:
                raise ValueError('Do not overwrite a source Action: ' + name)
            action = bpy.data.actions.new(name)
            action.use_fake_user = True
            action['mises_original_game_design'] = True
            action['historical_move_claim'] = False
            markers = dict(HIT_1_ON=row['on'], HIT_1_OFF=row['off'])
            if 'combo' in row:
                markers['COMBO'] = row['combo']
            for marker, frame in markers.items():
                action.pose_markers.new(marker).frame = frame
            previous = {}
            for frame in range(row['duration'] + 1):
                low, high = max(t for t in ordered if t <= frame), min(t for t in ordered if t >= frame)
                weight = 0 if low == high else smooth((frame - low) / (high - low))
                rig.animation_data.action = None
                scene.frame_set(frame)
                apply_pose(rig, blend(poses[low], poses[high], weight))
                if frame not in (0, row['recover'], row['duration']):
                    posing.plant_feet()
                rig.animation_data.action = action
                for joint in profile['joints']:
                    if joint['index'] in profile['authoring']['immutable_joints']:
                        continue
                    bone = rig.pose.bones[joint['name']]
                    bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                    previous[bone.name] = bone.rotation_euler.copy()
                    bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
                    if joint['index'] in profile['authoring']['translation_joints']:
                        bone.keyframe_insert('location', frame=frame, group=bone.name)
                rig.animation_data.action = None
            for curve in curves(action):
                for key in curve.keyframe_points:
                    key.interpolation = 'LINEAR'
            data, report = export_action(profile, rig, action, loop=False)
            report.update(markers=markers, grounded=True, physical_surface='original left-hand book')
            reports[slot] = report
            (output / 'animations' / (slot + '.bin')).write_bytes(data)
    finally:
        for obj, (hidden, viewport) in visible.items():
            obj.hide_set(hidden)
            obj.hide_viewport = viewport
    if original_scene != scene_fingerprint() or any(action_fingerprint(bpy.data.actions[name]) != digest
                                                    for name, digest in original_actions.items()):
        raise ValueError('Original body/book/art/rig/Idle/signature Actions changed')
    old_clips_exact()
    report = dict(baseline_scene_sha256=SOURCE, original7_native_clips={slot: sha(PACKAGE / 'animations' / (slot + '.bin')) for slot in bindings},
                  preserved_assets=original_scene, preserved_actions=original_actions,
                  profile_sha256=sha(PACKAGE / 'profile.json'), animation_reports=reports,
                  actual_book=book, attack_contracts=ATTACKS, original_fictional_design=True,
                  all_original_geometry_rig_book_idle_preserved=True,
                  complete_package_RAW_before=before_raw, source_canonical_unchanged=True,
                  source_game_or_historical_attack_claimed=False, installed=False,
                  native_binding_and_move_data_pending=True, live_gameplay_verified=False,
                  unresolved_native_endpoints={'DTILT': 'Current source-only sweep ends at Idle; actual own inherited CrouchWait return must be measured and matched before native binding'})
    scene['mises_original_A_authoring'] = json.dumps(report)
    rig.animation_data.action = bpy.data.actions['MISES_IDLE']
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    scene.frame_set(0)
    target = output / 'mises-attacks.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    if original_scene != scene_fingerprint() or any(action_fingerprint(bpy.data.actions[name]) != digest
                                                    for name, digest in original_actions.items()):
        raise ValueError('Saved/read-back original source differs')
    old_clips_exact()
    for slot, row in reports.items():
        data, _ = export_action(profile, rig, bpy.data.actions['MISES_' + slot], loop=False)
        if sha(output / 'animations' / (slot + '.bin')) != row['sha256'] or data != (output / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Saved/read-back new source/native clip differs: ' + slot)
    if any(sha(PACKAGE / name) != digest for name, digest in before_raw.items()):
        raise ValueError('Canonical package changed during source-only study')
    report.update(candidate=str(target), candidate_sha256=sha(target), saved_readback_passed=True,
                  original7_source_and_native_clips_exact=True, total_editable_Actions=len(bpy.data.actions))
    move_proposal, binding_proposal = proposal(reports, book)
    (output / 'attacks_data.asm').write_bytes(move_proposal)
    (output / 'attack-bindings.asm').write_bytes(binding_proposal)
    (output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(candidate=str(target), pass_all=True, clips=7, old_clips_exact=7,
                          total_Actions=len(bpy.data.actions), actual_book_faces=48)))


if __name__ == '__main__':
    main()
