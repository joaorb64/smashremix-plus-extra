"""Four original free-left-hand grab/toss Actions on the exact classic combat source."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector, Quaternion

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.drmundo.source_contract import snapshot, compare, retain_original_ids
from scripts.drmundo.image_identity import relocation
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.runtime_ledger import select
from scripts.drmundo.author_recovery import scalar, two_link
from scripts.drmundo.author_combat import fit_left_wrist
from scripts.drmundo.grab_data import GRABS, markers, LEFT_HAND_ENGINE, PALM_LOCAL_NATIVE


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pose(rig, slot, tick, wrist_fit):
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    row = GRABS[slot]; hit = 0.
    if slot == 'GRAB':
        weight = scalar(tick, [(0, 0), (10, 1), (13, 1), (26, 0)]); hold = 0.
    elif slot == 'GRAB_PULL':
        weight = 1.; hold = scalar(tick, [(0, 0), (18, 1)])
    else:
        release = row['release']; hold = 1.
        weight = scalar(tick, [(0, 1), (release+5, 1), (row['duration'], 0)])
        hit = scalar(tick, [(0, 0), (8, 0), (release, 1), (release+5, 1), (row['duration'], 0)])
    if weight < 1e-10:
        return {}
    rest = {bone.name: bone.head_local.copy() for bone in rig.data.bones}
    pelvis = rig.pose.bones['pelvis']; pelvis.matrix = Matrix.Translation((0, 0, -.006*weight)) @ pelvis.matrix
    bpy.context.view_layer.update()
    spine = rig.pose.bones['spine']
    yaw = .035*weight+(-.28*hit if slot == 'THROW_B' else .08*hit)
    rotation = Matrix.Rotation(.035*weight+.055*hit, 4, 'X') @ Matrix.Rotation(yaw, 4, 'Z')
    spine.matrix = Matrix.Translation(spine.head) @ rotation @ spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4()
    spine.location = (0, 0, 0); bpy.context.view_layer.update()
    # Reach and retract with the actual free hand. The source has a large
    # existing palm; native attachment will use its measured local grip point,
    # not silently transplant a right-hand zero-local convention.
    reach = Vector((.45, -.68, 1.36)); held = Vector((.53, -.47, 1.29))
    left = reach.lerp(held, hold)
    if slot == 'THROW_F':
        left = left.lerp(Vector((.44, -.77, 1.39)), hit)
    elif slot == 'THROW_B':
        left = left.lerp(Vector((.54, .46, 1.42)), hit)
    two_link(rig, 'upper_arm.L', 'forearm.L', 'hand.L', rest['hand.L'].lerp(left, weight), (1, .18, -.30))
    wrist_fit(slot, tick)
    # The right weapon remains the original held geometry. Keep its wrist
    # position outboard/low, following the real forearm's rest-relative basis
    # so the unchanged body hurtbox also encloses its palm.
    two_link(rig, 'upper_arm.R', 'forearm.R', 'hand.R', rest['hand.R'], (-1, .18, -.30))
    hand = rig.pose.bones['hand.R']; basis = hand.matrix_basis
    hand.matrix_basis = Matrix.LocRotScale(basis.translation, Quaternion((1, 0, 0, 0)), basis.to_scale())
    bpy.context.view_layer.update()
    targets = {}
    for side, sign in (('L', 1), ('R', -1)):
        target = rest['foot.'+side].copy(); targets[side] = target
        two_link(rig, 'thigh.'+side, 'shin.'+side, 'foot.'+side, target, (sign*.2, -1, .1))
    return targets


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the existing shared heavy lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True); parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source = Path(bpy.data.filepath).resolve(); package = ROOT/'extra_characters/DrMundo'
    manifest = json.loads((package/'source-manifest.json').read_text())
    if sha(source) != manifest['blend_sha256'] or manifest['source_variant'] != 'classic-11.11' or not manifest.get('native_engine_abi_preserved'):
        raise ValueError('Exact reviewed classic no-syringe combat source required')
    if args.output.exists():
        raise FileExistsError('Keep earlier candidates; use a fresh ignored source path')
    select(package)
    baseline = dict(manifest['generated_files']); baseline['source-manifest.json'] = artifact_digest('source-manifest.json', (package/'source-manifest.json').read_bytes())
    if len(baseline) != 223 or len(manifest['animations']) != 31 or not manifest.get('own_combat'):
        raise ValueError('Start from the complete223file/31clip classic combat checkpoint')
    for name, value in baseline.items():
        if artifact_digest(name, (package/name).read_bytes()) != value:
            raise ValueError('Current qualified classic baseline changed: '+name)
    profile = load_profile(package/'profile.json'); rig = bpy.data.objects['HumanoidRig']; scene = bpy.context.scene
    if profile['joints'][6]['name'] != 'hand.L' or profile['joints'][6]['engine_id'] != LEFT_HAND_ENGINE:
        raise ValueError('Actual free-left-hand native contract differs')
    before = snapshot(); retained = retain_original_ids(); old_markers = {a.name: [(m.name, m.frame) for m in a.pose_markers] for a in bpy.data.actions}
    bindings = json.loads((package/'animation_sources.json').read_text())['bindings']
    if len(before['actions']) != 32 or len(bindings) != 31:
        raise ValueError('Preserve all32 original Actions, including articulation, and31 native bindings')
    old_native = {}
    for slot, binding in bindings.items():
        data, unused = export_action(profile, rig, bpy.data.actions[binding['action']], loop=binding['loop'])
        if data != (package/'animations'/(slot+'.bin')).read_bytes():
            raise ValueError('Original saved source/native payload differs: '+slot)
        old_native[slot] = hashlib.sha256(data).hexdigest()
    scene.render.fps = 60; reports = {}; guides = []; endpoints = []; wrist_records = []; poses_by_slot = {}; encoded = {}
    wrist_fit = fit_left_wrist(rig, profile, package, wrist_records)
    for slot, row in GRABS.items():
        if 'DRMUNDO_'+slot in bpy.data.actions:
            raise ValueError('Do not replace an accepted source Action')
        rig.animation_data.action = None; poses = []
        for tick in range(row['duration']+1):
            scene.frame_set(tick); targets = pose(rig, slot, tick, wrist_fit); poses.append({b.name: b.matrix_basis.copy() for b in rig.pose.bones})
            if targets:
                error = max((rig.pose.bones['foot.'+side].head-targets[side]).length for side in 'LR')
                guides.append(dict(slot=slot, tick=tick, boot_cuff_target_error_m=error))
                if error > .002:
                    raise ValueError('Actual calibrated boot cuff target differs: '+str(guides[-1]))
        poses_by_slot[slot] = poses
        if slot == 'GRAB' or slot.startswith('THROW_'):
            for tick in ((0, row['duration']) if slot == 'GRAB' else (row['duration'],)):
                error = max(abs(m[r][c]-float(r == c)) for m in poses[tick].values() for r in range(4) for c in range(4))
                endpoints.append(dict(slot=slot, tick=tick, maximum_matrix_error=error))
                if error > 2e-5:
                    raise ValueError('Exact source neutral endpoint differs')
        action = bpy.data.actions.new('DRMUNDO_'+slot); action.use_fake_user = True; rig.animation_data.action = action; previous = {}
        for tick, matrices in enumerate(poses):
            scene.frame_set(tick)
            for bone in rig.pose.bones:
                bone.matrix_basis = matrices[bone.name]
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:
                    continue
                bone = rig.pose.bones[joint['name']]; bone.rotation_mode = 'XYZ'
                bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                previous[bone.name] = bone.rotation_euler.copy(); bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:
                    bone.keyframe_insert('location', frame=tick, group=bone.name)
        for label, tick in markers(slot).items():
            action.pose_markers.new(label).frame = tick
        for curve in _curves(action):
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
        data, detail = export_action(profile, rig, action); encoded[slot] = data
        reports[slot] = dict(report=detail, markers=[[m.name, m.frame] for m in action.pose_markers], sha256=hashlib.sha256(data).hexdigest())
    joins = []
    from scripts.drmundo.native_recovery import worlds
    import numpy as np
    for (left, lt), (right, rt) in ((('GRAB', 10), ('GRAB_PULL', 0)), (('GRAB_PULL', 18), ('THROW_F', 0)), (('GRAB_PULL', 18), ('THROW_B', 0))):
        source_error = max(abs(poses_by_slot[left][lt][name][r][c]-poses_by_slot[right][rt][name][r][c]) for name in poses_by_slot[left][lt] for r in range(4) for c in range(4))
        a, b = worlds(profile, encoded[left], lt), worlds(profile, encoded[right], rt)
        rotation = max(float(np.abs(np.asarray(x)[:3, :3]-np.asarray(y)[:3, :3]).max()) for x, y in zip(a, b))
        translation = max(float(np.abs(np.asarray(x)[:3, 3]-np.asarray(y)[:3, 3]).max()) for x, y in zip(a, b))
        joins.append(dict(left=[left, lt], right=[right, rt], source_error=source_error, native_rotation_error=rotation, native_translation_error=translation))
        if source_error > 2e-5 or rotation > .004 or translation > .25:
            raise ValueError('Actual source/native search-pull-held-throw join differs: '+str(joins[-1]))
    differences = compare(before, snapshot())
    if differences:
        raise ValueError('Original32Actions/classic source art/rig changed: '+json.dumps(differences))
    report = dict(source_sha256=sha(source), profile_sha256=manifest['profile_sha256'], model_sha256=manifest['character_sha256'],
        baseline223_files=baseline, original_native_clips=old_native, original_pose_markers=old_markers, actions=reports,
        original_source_contract_sha256=hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
        retained_zero_user_ids=retained, ground_guides=guides, rest_boundaries=endpoints, joins=joins, left_wrist_fit=wrist_records,
        actual_grabbing_hand=dict(name='hand.L', descriptor=6, engine=LEFT_HAND_ENGINE, native_palm_local=PALM_LOCAL_NATIVE, actual_faces=261),
        original_right_held_cleaver_preserved=True, native_wait_sentinel=0x3FE, wait_retains_terminal_pull=True,
        adaptation='Original finite physical free-left-hand grab/shove/back toss; no recovered League motion/timing, pre-release damage, new ice/effects, healing or armor',
        native_world_victim_and_facing_turn_omitted=True)
    scene['mundo_grabs_authoring'] = json.dumps(report); scene['mundo_grabs_original_source_contract'] = json.dumps(before)
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    scene.frame_set(0); bpy.context.view_layer.update(); bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True); args.evidence_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    bpy.ops.wm.open_mainfile(filepath=str(args.output.resolve()), load_ui=False); after = snapshot(); differences = compare(before, after)
    if differences:
        raise ValueError('Saved/reloaded original source changed: '+json.dumps(differences))
    rig = bpy.data.objects['HumanoidRig']
    for name, expected in old_markers.items():
        if [(m.name, m.frame) for m in bpy.data.actions[name].pose_markers] != expected:
            raise ValueError('Saved original markers changed: '+name)
    for slot, binding in bindings.items():
        data, unused = export_action(profile, rig, bpy.data.actions[binding['action']], loop=binding['loop'])
        if hashlib.sha256(data).hexdigest() != old_native[slot]:
            raise ValueError('Saved original31native clips changed: '+slot)
    (args.evidence_dir/'animations').mkdir(exist_ok=True)
    for slot, row in reports.items():
        data, unused = export_action(profile, rig, bpy.data.actions['DRMUNDO_'+slot])
        if hashlib.sha256(data).hexdigest() != row['sha256']:
            raise ValueError('Saved new native payload changed: '+slot)
        (args.evidence_dir/'animations'/(slot+'.bin')).write_bytes(data)
    if any(artifact_digest(name, (package/name).read_bytes()) != value for name, value in baseline.items()):
        raise ValueError('Canonical223matched files changed')
    report.update(candidate_sha256=sha(args.output), saved_reload_full_source_guard_passed=True,
                  image_path_relocations=[r for name, image in before['images'].items() if (r := relocation(name, image, after['images'][name]))])
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(candidate=str(args.output), sha256=sha(args.output), preserved_actions=32, preserved_clips=31, baseline_files=223, new_actions=4)))


if __name__ == '__main__':
    main()
