"""Create an ignored Idle/salute source study, preserving the qualified41 clips.

The coordinator runs this in Blender through the existing heavy lease. Native
binding, full packed visual review and a matched export follow separately.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.achilles.author_signatures import snapshot, action_snapshot, scalar
from scripts.achilles.identity_data import IDENTITY
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.profile import load_profile

PACKAGE = ROOT / 'extra_characters/Achilles'
SOURCE = 'f8ed98d3be7595dca0e673f37a2f6948767a4ccf19655defd05c2a2acf3feed1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pose(rig, slot, tick):
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    if slot == 'IDLE':
        # Rotation-only breathing leaves the entire grounded lower body exact.
        breath = math.sin(math.tau * tick / IDENTITY[slot]['duration'])
        rig.pose.bones['spine'].rotation_mode = 'XYZ'
        rig.pose.bones['spine'].rotation_euler.x = .012 * breath
        rig.pose.bones['neck'].rotation_mode = 'XYZ'
        rig.pose.bones['neck'].rotation_euler.x = -.006 * breath
    else:
        # A modest shield lift, upright spear acknowledgment and head nod.
        # No root translation, new prop, speech or gameplay effect is authored.
        salute = scalar(tick, [(0, 0), (10, 0), (24, 1), (34, 1), (54, 0), (60, 0)])
        nod = scalar(tick, [(0, 0), (22, 0), (30, 1), (42, 0), (60, 0)])
        angles = {
            'spine': (.025 * salute, 0., -.025 * salute),
            'neck': (.07 * nod, 0., 0.),
            'upper_arm.L': (-.12 * salute, 0., -.045 * salute),
            'forearm.L': (-.16 * salute, 0., 0.),
            'upper_arm.R': (-.045 * salute, 0., .035 * salute),
            'forearm.R': (-.055 * salute, 0., 0.),
        }
        for name, rotation in angles.items():
            bone = rig.pose.bones[name]
            bone.rotation_mode = 'XYZ'
            bone.rotation_euler = rotation
    bpy.context.view_layer.update()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the coordinator existing heavy lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve previous candidate studies')
    source = Path(bpy.data.filepath)
    if sha(source) != SOURCE or sha(PACKAGE / 'achilles.blend') != SOURCE:
        raise ValueError('Start from the exact qualified recovery source')
    manifest = json.loads((PACKAGE / 'source-manifest.json').read_text())
    if len(manifest['animations']) != 41:
        raise ValueError('Preserve the complete qualified41-clip predecessor')
    package_before = {p.relative_to(PACKAGE).as_posix(): sha(p)
                      for p in PACKAGE.rglob('*') if p.is_file()}
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    profile = load_profile(PACKAGE / 'profile.json')
    original_scene = snapshot(rig)
    original_actions = {a.name: action_snapshot(a) for a in bpy.data.actions}
    if len(original_actions) != 42:
        raise ValueError('Expected41 authored clips and one articulation diagnostic')

    def old_clips_exact():
        for slot, row in manifest['animations'].items():
            data, _ = export_action(profile, rig, bpy.data.actions[row['action']],
                                    loop=row['report']['loop'])
            if data != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
                raise ValueError('Original authored/native clip differs: ' + slot)

    old_clips_exact()
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    rig.animation_data_create()
    rig.animation_data.action = None
    scene.render.fps = 60
    scene.render.fps_base = 1.
    reports, grounded = {}, []
    foot_rest = {side: rig.data.bones['foot.' + side].head_local.copy() for side in 'LR'}
    for slot, row in IDENTITY.items():
        name = 'ACHILLES_' + slot
        if name in bpy.data.actions:
            raise ValueError('Do not overwrite an existing Action: ' + name)
        frames = []
        rig.animation_data.action = None
        for tick in range(row['duration'] + 1):
            scene.frame_set(tick)
            pose(rig, slot, tick)
            frames.append({b.name: b.matrix_basis.copy() for b in rig.pose.bones})
            drift = max((rig.pose.bones['foot.' + side].head - foot_rest[side]).length for side in 'LR')
            grounded.append(dict(slot=slot, tick=tick, foot_joint_drift_m=drift))
            if drift > 1e-6:
                raise ValueError('Quiet identity study must keep both exact original feet')
        for tick in (0, row['duration']):
            error = max(abs(matrix[r][c] - float(r == c)) for matrix in frames[tick].values()
                        for r in range(4) for c in range(4))
            if error > 1e-6:
                raise ValueError('Original rest endpoint differs: ' + slot)
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        rig.animation_data.action = action
        previous = {}
        for tick, matrices in enumerate(frames):
            scene.frame_set(tick)
            for bone in rig.pose.bones:
                bone.matrix_basis = matrices[bone.name]
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:
                    continue
                bone = rig.pose.bones[joint['name']]
                bone.rotation_mode = 'XYZ'
                bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', previous.get(bone.name)) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                previous[bone.name] = bone.rotation_euler.copy()
                bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:
                    bone.keyframe_insert('location', frame=tick, group=bone.name)
        for curve in _curves(action):
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
        data, encoded = export_action(profile, rig, action, loop=row['loop'])
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
        reports[slot] = dict(action=name, report=encoded,
                             sha256=hashlib.sha256(data).hexdigest())
    if snapshot(rig) != original_scene or any(action_snapshot(bpy.data.actions[name]) != record
                                             for name, record in original_actions.items()):
        raise ValueError('Original meshes, source art, rig or Actions changed')
    old_clips_exact()
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    scene['achilles_identity_authoring'] = json.dumps(dict(
        original_source_sha256=SOURCE,
        original_body_props_textures_rest_exact=True,
        original_reviewed_animation_bytes={slot: sha(PACKAGE / 'animations' / (slot + '.bin'))
                                           for slot in manifest['animations']},
        original_action_names=sorted(original_actions), actions=reports,
        source_game_motion_supplied=False,
        design='Original quiet armed guard and shield/spear acknowledgment; no sound or gameplay effect'))
    candidate = output / 'achilles-identity.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    if snapshot(rig) != original_scene or any(action_snapshot(bpy.data.actions[name]) != record
                                             for name, record in original_actions.items()):
        raise ValueError('Saved/read-back predecessor differs')
    old_clips_exact()
    for slot, row in reports.items():
        data, _ = export_action(profile, rig, bpy.data.actions[row['action']],
                                loop=IDENTITY[slot]['loop'])
        if hashlib.sha256(data).hexdigest() != row['sha256']:
            raise ValueError('Saved/read-back new Action differs: ' + slot)
    after = {p.relative_to(PACKAGE).as_posix(): sha(p)
             for p in PACKAGE.rglob('*') if p.is_file()}
    if package_before != after or sha(source) != SOURCE:
        raise ValueError('Canonical predecessor changed during the study')
    report = dict(pass_all=True, source_sha256=SOURCE, candidate_sha256=sha(candidate),
                  original41_clips_and42_Actions_exact=True,
                  source_body_props_textures_rig_exact=True, readback_verified=True,
                  actions=reports, source_foot_guides=grounded,
                  complete_package_RAW_before=package_before, complete_package_RAW_after=after,
                  source_game_motion_supplied=False, installed=False,
                  native_binding_and_strict_packed_visual_review_pending=True,
                  design='Original quiet armed guard and shield/spear acknowledgment; no sound or gameplay effect')
    (output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, candidate=str(candidate), clips=2,
                          old_clips_exact=41, saved_Actions=len(bpy.data.actions))))


if __name__ == '__main__':
    main()
