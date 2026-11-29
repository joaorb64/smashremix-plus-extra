"""Read-only source/packet rotation witness; this never replaces the strict gate.

Coordinator-only Blender job. No export, save, native CPU, render or mutation of
the candidate on disk. SVD and Euler comparisons are diagnostics, not acceptance.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from mathutils import Euler, Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import figatree as FT
import model_files as MF
import shieldpose as SP
from scripts.blitz_humanoid.animation import CHANNELS, decode_tracks, unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.native_audit import local
from scripts.cu_chulainn.shield_study_data_v1 import STUDY, verify_author

AUTHOR_SHA = '39a5db9b6228eef5c2dc6f54f2bc334ff0fbb1b5951cabbf3b039c987829c4d3'
SOURCE_SHA = '0d9c1ce5ef9d713b31fa80fa2d566f587ec4d185b18cd28dbf2e5294bfa8e4d9'
AUTHOR_ROOT_SHA = '36eb6a13003c1f4a65994f18d785f3e0fe6f94d437e68a3245fe8235fa59fb7d'
FAILED_AUDIT_SHA = '023a75a49f2104da3c5e1b936a9d8efa4b29dab9fa3e6ec40e1f7c56e9ad122e'
FAILED_RAW_METRIC = 0.0047777580253446535
TICKS = (0., 9.25, 9.5, 9.75)
LOCAL_ROTATION_BOUND = .00401


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def audit_trace_angle(ls, ln):
    # Exact V2 expression: intentionally neither orthonormalized nor normalized.
    return math.acos(float(np.clip((np.trace(ls[:3,:3].T@ln[:3,:3])-1)/2,-1,1)))


def matrix_record(value):
    m = np.asarray(value, dtype=np.float64)
    r = m[:3, :3]
    gram = r.T @ r
    return dict(matrix=m.tolist(), gram=gram.tolist(), determinant=float(np.linalg.det(r)),
                maximum_gram_identity_difference=float(np.abs(gram-np.eye(3)).max()),
                raw_self_trace_angle=audit_trace_angle(m, m))


def proper_rotation(value):
    u, singular, vt = np.linalg.svd(np.asarray(value, dtype=np.float64)[:3, :3])
    correction = np.eye(3)
    correction[2, 2] = np.linalg.det(u @ vt)
    return u @ correction @ vt, singular


def diagnostic_rotations(ls, ln, source_euler):
    sr, ss = proper_rotation(ls)
    nr, ns = proper_rotation(ln)
    # atan2 avoids cancellation at zero, unlike acos(trace), but is diagnostic only.
    delta = sr.T @ nr
    sine = np.linalg.norm((delta[2,1]-delta[1,2], delta[0,2]-delta[2,0],
                           delta[1,0]-delta[0,1])) / 2
    cosine = (np.trace(delta)-1) / 2
    pure_source = np.asarray(local((*source_euler, 0., 0., 0., 1., 1., 1.)), float)
    return dict(diagnostic_only=True, source_singular_values=ss.tolist(),
                native_singular_values=ns.tolist(), source_SO3=sr.tolist(), native_SO3=nr.tolist(),
                SVD_geodesic_atan2_radians=float(math.atan2(sine, cosine)),
                Float64_Euler_matrix_trace_angle=audit_trace_angle(pure_source, ln),
                raw_trace_excess_over_SO3_not_a_bound_change=True)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing coordinator sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--readiness-sha256', required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(sha(a.readiness) == a.readiness_sha256, 'Reviewed readiness RAW mismatch')
    ready = read(a.readiness)
    need(ready['schema'] == 'cu-shield-quarter-diagnostic-ready-v1'
         and ready['actual_diagnostic_positive'] is None,
         'Use the reviewed, unexecuted diagnostic recipe')
    frozen = {**ready['helper_sha256'], **ready['actual_input_RAW_sha256']}
    need(all(sha(ROOT/n) == h for n, h in frozen.items()), 'Frozen helper/input changed before witness')
    out = a.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='cu-shield-quarter-diagnostic-v1', diagnostic_completed=False,
                  strict_geometry_acceptance=False, native_CPU_or_gameplay_acceptance=False,
                  source_or_packet_modified=False, rows=[], summary=[],
                  unchanged_strict_local_rotation_bound=LOCAL_ROTATION_BOUND,
                  readiness_sha256=a.readiness_sha256, helper_sha256=sha(__file__))

    def save():
        (out/'rotation-witness.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n',
                                               encoding='utf-8', newline='\n')

    try:
        study = a.study_dir.resolve()
        author = verify_author(study, SOURCE_SHA, AUTHOR_SHA)
        need(ready['actual_author_root_sha256'] == AUTHOR_ROOT_SHA,
             'Actual source29 author/root lineage required')
        failed_path = study/'audit-v2/source-native-shield-audit.json'
        need(sha(failed_path) == FAILED_AUDIT_SHA, 'Preserve the actual failed V2 audit')
        failed = read(failed_path)
        need(not failed['pass_all'] and failed['active_row']['slot'] == 'SHIELD_COMPACT_STUDY'
             and failed['active_row']['tick'] == 9.5
             and failed['active_row']['local_rotation'] == FAILED_RAW_METRIC,
             'Exact failed compact9.5 witness required')
        package = inspect.PACKAGE
        profile = read(package/'profile.json')
        bindings = read(package/'animation_sources.json')
        need(len(bindings) == 16 and len(profile['joints']) == 26
             and [j['index'] for j in profile['joints']] == list(range(26)),
             'Actual original16/profile26 contract required')
        fighter = MF.load(package/'main.bin', package/'character.bin',
                          main_int_head=profile['donor']['main']['table_head'],
                          main_ext_head=profile['donor']['main']['resource_head'],
                          char_int_head=profile['donor']['character']['table_head'])
        bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
        rig = bpy.data.objects['HumanoidRig']; scene = bpy.context.scene
        actions = {**author['old27_actions'], **author['new2_actions']}
        need(len(bpy.data.actions) == 29 and scene.render.fps == 60 and scene.render.fps_base == 1.
             and inspect.digest(inspect.assets()) == author['source_assets_sha256']
             and all(inspect.digest(inspect.action_record(bpy.data.actions[n])) == h
                     for n, h in actions.items()), 'Actual source29/assets/60Hz changed')
        original_action = rig.animation_data.action
        original_slot = rig.animation_data.action_slot
        original_frame = scene.frame_current, scene.frame_subframe
        original_basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
        conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion)
        bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32]
        rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
        idle_basis={n:Matrix(m)for n,m in author['idle_basis'].items()}

        def source_pose(action,tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=idle_basis[b.name]
            act=bpy.data.actions[action];rig.animation_data.action=act;rig.animation_data.action_slot=act.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]

        cases = [('SHIELD_COMPACT_STUDY', STUDY['SHIELD_COMPACT_STUDY']['action'],
                  study/'animations/SHIELD_COMPACT_STUDY.bin', STUDY['SHIELD_COMPACT_STUDY']['duration'], False)]
        cases += [(slot, row['action'], package/'animations'/(slot+'.bin'),
                   row['duration_ticks'], True) for slot, row in bindings.items()]
        result.update(actual_author_sha256=AUTHOR_SHA, actual_author_root_sha256=AUTHOR_ROOT_SHA,
                      source_sha256=SOURCE_SHA, failed_V2_audit_sha256=FAILED_AUDIT_SHA,
                      ticks=list(TICKS), old16_control_slots=list(bindings),
                      source_frame_convention='Exact auditV2 Float32 Blender matrices, promoted to NumPy Float64; same bind transport',
                      packet_units='unpack_pose applies rx/ry/rz512, tx/ty/tz4, scale4096 exactly once',
                      original_strict_failure_preserved=True)
        try:
            for slot, action, packet, duration, control in cases:
                need(duration >= max(TICKS), 'No clipped or substituted control clocks')
                packet_sha = sha(packet)
                expected = (author['original16_native_SHA256'][slot] if control else
                            author['new_animation_reports'][slot]['sha256'])
                need(packet_sha == expected, 'Actual packet RAW differs: '+slot)
                tracks = decode_tracks(packet.read_bytes(), 26)
                independent = FT.load(fighter, packet.read_bytes(), 0, 1)
                need(independent['entries'] == 26 and independent['frames'] == duration+1
                     and FT.joint_order(fighter, 1) == list(range(4,29)),
                     'Actual independent ordinary25 body contract differs')
                independent_error = 0.
                for integer in (0, 9, 10, duration):
                    for i in range(25):
                        own = unpack_pose(tracks[i].sample(integer))
                        got = independent['values'][SP.joint_name(i+4)]
                        independent_error = max(independent_error,
                            max(abs(got[k][integer]-v) for k,v in zip(CHANNELS, own)))
                need(independent_error <= 1e-9, 'Independent actual packet integer decode differs')
                for tick in TICKS:
                    s = source_pose(action, tick)
                    rows = []
                    for j in profile['joints']:
                        i = j['index']; parent = j['parent']; name = j['name']
                        v = unpack_pose(tracks[i].sample(tick))
                        ls = s[i] if parent is None else np.linalg.inv(s[parent])@s[i]
                        ln = np.asarray(local(v))
                        # Compatible Euler extraction is an additional diagnostic, never the gate.
                        source_local_mathutils = Matrix(ls.tolist())
                        e = tuple(source_local_mathutils.to_euler('XYZ', Euler(v[:3], 'XYZ')))
                        source_local_scale = tuple(source_local_mathutils.decompose()[2])
                        source_channels = (*e, *ls[:3,3], *source_local_scale)
                        source_euler_local = np.asarray(local((*e, 0., 0., 0., 1., 1., 1.)), float)
                        delta = [math.atan2(math.sin(x-y), math.cos(x-y)) for x,y in zip(e, v[:3])]
                        native_global = ln if parent is None else rows[parent]['_world']@ln
                        row = dict(slot=slot, action=action, tick=tick, joint=i, bone=name, parent=parent,
                            protected_original16_control=control, packet_sha256=packet_sha,
                            independent_integer_channel_error=independent_error,
                            source_world=matrix_record(s[i]), source_local=matrix_record(ls),
                            native_packet_world=matrix_record(native_global), native_packet_local=matrix_record(ln),
                            raw_audit_trace_angle=audit_trace_angle(ls, ln),
                            raw_audit_trace_argument=float((np.trace(ls[:3,:3].T@ln[:3,:3])-1)/2),
                            raw_audit_exceeds_unchanged_bound=audit_trace_angle(ls, ln)>LOCAL_ROTATION_BOUND,
                            source_pose_basis=matrix_record(rig.pose.bones[name].matrix_basis),
                            source_authored_basis_Euler=list(rig.pose.bones[name].rotation_euler),
                            source_runtime_local_Euler=list(e), native_unpacked_channels=list(v),
                            source_runtime_local_channels=list(source_channels),
                            all_channel_source_minus_native=[float(x-y) for x,y in zip(source_channels, v)],
                            native_packed_sample=list(tracks[i].sample(tick)),
                            endpoint_native_channels={str(t):list(unpack_pose(tracks[i].sample(t))) for t in (9,10)},
                            runtime_Euler_wrapped_component_errors=delta,
                            maximum_runtime_Euler_wrapped_component_error=max(map(abs, delta)),
                            runtime_local_translation_error=float(np.abs(ls[:3,3]-ln[:3,3]).max()),
                            source_Euler_local_matrix=source_euler_local.tolist(),
                            diagnostics=diagnostic_rotations(ls, ln, e))
                        rows.append(dict(_world=native_global, row=row))
                    records = [r['row'] for r in rows]
                    worst = max(records, key=lambda r:r['raw_audit_trace_angle'])
                    result['rows'].extend(records)
                    result['summary'].append(dict(slot=slot,tick=tick,protected_original16_control=control,
                        raw_audit_maximum=worst['raw_audit_trace_angle'], worst_joint=worst['joint'],worst_bone=worst['bone'],
                        maximum_SO3_geodesic_diagnostic=max(r['diagnostics']['SVD_geodesic_atan2_radians'] for r in records)))
        finally:
            rig.animation_data.action = None
            for b in rig.pose.bones:b.matrix_basis = original_basis[b.name]
            rig.animation_data.action = original_action
            if original_action is not None:rig.animation_data.action_slot = original_slot
            scene.frame_set(original_frame[0], subframe=original_frame[1]);bpy.context.view_layer.update()
        witness = next(r for r in result['summary'] if r['slot']=='SHIELD_COMPACT_STUDY' and r['tick']==9.5)
        result['reproduced_failed_raw_metric'] = witness
        result['failed_raw_metric_difference'] = abs(witness['raw_audit_maximum']-FAILED_RAW_METRIC)
        need(result['failed_raw_metric_difference'] <= 1e-12, 'Exact V2 raw metric was not reproduced; keep diagnostic failure')
        need(len(result['rows']) == 68*26 and len(result['summary']) == 68,
             'All68 source poses/1768 joint records required')
        need(inspect.digest(inspect.assets()) == author['source_assets_sha256']
             and all(inspect.digest(inspect.action_record(bpy.data.actions[n])) == h for n,h in actions.items())
             and all(sha(ROOT/n) == h for n,h in frozen.items()),
             'Candidate assets/Actions/current42/frozen inputs changed')
        result.update(diagnostic_completed=True, source_pose_count=68, joint_record_count=1768,
                      all_original27_Actions_and16_packets_and_current42_exact=True,
                      all_study_source29_and2_packets_exact=True,
                      decision='Measurements only; root must review attribution before any source/export successor')
        save()
        print(json.dumps(dict(diagnostic_completed=True, raw_failure_reproduced=witness,
                              strict_geometry_acceptance=False)), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc();save()
        (out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n')
        raise


if __name__ == '__main__':
    main()
