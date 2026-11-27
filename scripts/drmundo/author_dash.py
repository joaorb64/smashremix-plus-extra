"""Save one original physical shoulder/forearm dash, preserving the complete35clip fighter."""
import argparse
import hashlib
import json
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
from scripts.drmundo.author_recovery import scalar, two_link
from scripts.drmundo.author_combat import fit_left_wrist
from scripts.drmundo.dash_data import DASH, markers, native_clip, content_digest, executable_root_bytes

PACKAGE = ROOT/'extra_characters/DrMundo'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pose(rig, tick, wrist_fit):
    """Classic heavy cleaver-leading check; external native TransN supplies travel."""
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    weight = scalar(tick, [(0, 0), (5, 1), (17, 1), (40, 0)])
    hit = scalar(tick, [(0, 0), (5, 0), (9, 1), (16, 1), (40, 0)])
    if weight < 1e-10:
        return {}
    rest = {bone.name: bone.head_local.copy() for bone in rig.data.bones}
    pelvis = rig.pose.bones['pelvis']
    pelvis.matrix = Matrix.Translation((0, 0, -.006*weight)) @ pelvis.matrix
    bpy.context.view_layer.update()
    spine = rig.pose.bones['spine']
    rotation = Matrix.Rotation(.10*hit, 4, 'X') @ Matrix.Rotation(.11*hit, 4, 'Z')
    spine.matrix = Matrix.Translation(spine.head) @ rotation @ spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4()
    spine.location = (0, 0, 0); bpy.context.view_layer.update()
    for side, sign in (('L', 1), ('R', -1)):
        gather = Vector((.70, -.07, 1.23)) if side == 'L' else Vector((-.76, -.04, 1.31))
        contact = Vector((.67, -.12, 1.28)) if side == 'L' else Vector((-.54, -.56, 1.43))
        target = rest['hand.'+side].lerp(gather, weight).lerp(contact, hit)
        two_link(rig, 'upper_arm.'+side, 'forearm.'+side, 'hand.'+side, target, (sign, .18, -.30))
        if side == 'L':
            wrist_fit('DASH_ATTACK', tick)
        else:
            # Keep the actual right hand and cleaver rigid to the calibrated
            # forearm's rest-relative basis, preserving its existing hurt box.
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
    parser.add_argument('--reference-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder = args.output_dir.resolve(); target = folder/'drmundo-dash.blend'
    if folder.exists():
        raise FileExistsError('Keep earlier candidates; use a fresh output folder')
    source = Path(bpy.data.filepath).resolve()
    manifest = json.loads((PACKAGE/'source-manifest.json').read_text())
    reference = json.loads((args.reference_dir/'reference.json').read_text())
    if sha(source) != manifest['blend_sha256'] or sha(source) != reference['source_sha256']:
        raise ValueError('Use the qualified canonical classic Mundo scene')
    if not manifest.get('own_grabs') or len(manifest['animations']) != 35:
        raise ValueError('Expected complete35clip fighter')
    names = set(manifest['generated_files']) | {'source-manifest.json'}
    baseline = {name: sha(PACKAGE/name) for name in names}
    baseline_content = {name: content_digest(name, (PACKAGE/name).read_bytes()) for name in baseline}
    if baseline != reference['canonical229_files'] or len(baseline) != 229:
        raise ValueError('Current source differs from actual own capture preflight')
    if 'DRMUNDO_DASH_ATTACK' in bpy.data.actions:
        raise ValueError('Do not replace an accepted Action')
    profile = load_profile(PACKAGE/'profile.json'); rig = bpy.data.objects['HumanoidRig']; scene = bpy.context.scene
    before = snapshot(); retained = retain_original_ids()
    old_markers = {a.name: [(m.name, m.frame) for m in a.pose_markers] for a in bpy.data.actions}
    bindings = json.loads((PACKAGE/'animation_sources.json').read_text())['bindings']
    if len(bindings) != 35 or not {v['action'] for v in bindings.values()} <= set(before['actions']):
        raise ValueError('All35 native bindings must resolve; preserve every additional diagnostic Action')
    old_native = {}
    for slot, binding in bindings.items():
        data, unused = export_action(profile, rig, bpy.data.actions[binding['action']], loop=binding['loop'])
        if data != (PACKAGE/'animations'/(slot+'.bin')).read_bytes():
            raise ValueError('Original source/native mismatch: '+slot)
        old_native[slot] = hashlib.sha256(data).hexdigest()
    rig.animation_data.action = None; wrist_records = []; wrist_fit = fit_left_wrist(rig, profile, PACKAGE, wrist_records); poses = []; guides = []; endpoints = []
    for tick in range(DASH['duration']+1):
        scene.frame_set(tick); targets = pose(rig, tick, wrist_fit)
        poses.append({b.name: b.matrix_basis.copy() for b in rig.pose.bones})
        if targets:
            errors = {s: (rig.pose.bones['foot.'+s].head-targets[s]).length for s in 'LR'}
            guides.append(dict(frame=tick, actual_support_ankle_error_m=errors))
            if max(errors.values()) > .002:
                raise ValueError('Actual source support misses unchanged2mm target: '+str(guides[-1]))
        if tick in (0, DASH['duration']):
            error = max(abs(m[r][c]-float(r == c)) for m in poses[-1].values() for r in range(4) for c in range(4))
            endpoints.append(dict(frame=tick, maximum_matrix_error=error))
            if error > 2e-5:
                raise ValueError('Source exact owned-stance endpoint differs')
    action = bpy.data.actions.new('DRMUNDO_DASH_ATTACK'); action.use_fake_user = True
    rig.animation_data.action = action; previous = {}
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
    for curve in _curves(action):
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    for label, tick in markers().items():
        action.pose_markers.new(label).frame = tick
    body, detail = export_action(profile, rig, action)
    root = (args.reference_dir/'original-transn-script.bin').read_bytes()
    root_end = executable_root_bytes(root)
    native = native_clip(body, root, reference['native_dash'])
    differences = compare(before, snapshot())
    if differences:
        raise ValueError('Original35Action/art/rig/pixels changed: '+json.dumps(differences))
    report = dict(source_sha256=sha(source), profile_sha256=sha(PACKAGE/'profile.json'),
                  model_sha256=sha(PACKAGE/'character.bin'), baseline229_files=baseline, baseline229_content_sha256=baseline_content,
                  original_native_clips=old_native, original_pose_markers=old_markers,
                  original_source_contract_sha256=hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
                  retained_zero_user_ids=retained, support_guides=guides, rest_boundaries=endpoints,
                  actions={'DASH_ATTACK': dict(sha256=hashlib.sha256(native).hexdigest(), body_sha256=hashlib.sha256(body).hexdigest(), report=detail, markers=list(markers().items()))},
                  native_reference=reference['native_dash'], reference_capture=reference['capture'],
                  original_root_script_hex=root.hex(), executable_root_bytes=root_end, preserved_unexecuted_original_tail_bytes=len(root)-root_end, executable_root_sha256=hashlib.sha256(root[:root_end]).hexdigest(),
                  root_is_external_native_world_carrier=True, body_world_carry_baked=False, left_wrist_fit=wrist_records,
                  tuning=DASH, adaptation='Original physical classic cleaver-leading/shoulder Smash dash; no imported League motion/timing, armor, healing, magic or native root/physics tuning')
    report['preserved_source_action_count'] = len(before['actions'])
    if len(before['actions']) != 36:raise ValueError('All36 prior source Actions including articulation must remain')
    scene['drmundo_dash_authoring'] = json.dumps(report)
    scene['drmundo_dash_original_source_contract'] = json.dumps(before)
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    scene.frame_start = 0; scene.frame_end = 40; scene.render.fps = 60; scene.frame_set(0)
    bpy.context.view_layer.update(); bpy.context.preferences.filepaths.save_version = 0
    folder.mkdir(parents=True); (folder/'animations').mkdir()
    (folder/'body-animation.bin').write_bytes(body); (folder/'animations/DASH_ATTACK.bin').write_bytes(native)
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False)
    differences = compare(before, snapshot())
    if differences:
        raise ValueError('Saved/reloaded original source changed: '+json.dumps(differences))
    rig = bpy.data.objects['HumanoidRig']
    for name, expected in old_markers.items():
        if [(m.name, m.frame) for m in bpy.data.actions[name].pose_markers] != expected:
            raise ValueError('Saved original markers changed: '+name)
    for slot, binding in bindings.items():
        data, unused = export_action(profile, rig, bpy.data.actions[binding['action']], loop=binding['loop'])
        if hashlib.sha256(data).hexdigest() != old_native[slot]:
            raise ValueError('Saved original native clip changed: '+slot)
    saved, unused = export_action(profile, rig, bpy.data.actions['DRMUNDO_DASH_ATTACK'])
    if saved != body or native_clip(saved, root, reference['native_dash']) != native:
        raise ValueError('Saved new source/native payload differs')
    if any(sha(PACKAGE/name) != value for name, value in baseline.items()):
        raise ValueError('Canonical package changed')
    report.update(candidate=str(target), candidate_sha256=sha(target), saved_reload_full_source_guard_passed=True)
    (folder/'authoring.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(candidate=str(target), sha256=sha(target), preserved_actions=len(before['actions']), preserved_clips=35, canonical_files=229, native_bytes=len(native))))


if __name__ == '__main__':
    main()
