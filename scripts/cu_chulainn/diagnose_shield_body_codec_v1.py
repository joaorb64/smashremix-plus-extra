"""Read-only compact20 spear-point attribution; never a replacement for TOTAL2.

Coordinator-only Blender witness. No source save, packet export, native CPU,
render, pose repair, quantizer change or geometry-acceptance decision.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
from collections import Counter

import bpy
import numpy as np
from mathutils import Euler, Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.shield_body_data_v1 import (
    STUDY, verify_author, require_mapping, reference_inventory)
from scripts.cu_chulainn.native_audit import local
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import (
    CHANNELS, FACTORS, decode_tracks, unpack_pose, pack_pose)

AUTHOR_SHA = '423fdba2b77eaf633cd4832d655f6a14c33d03caa63ea430f3e014e254c1f64e'
SOURCE_SHA = '56f3530ebc077c393292239243de40c9c982c4404ad48255903c97d2f2bfd670'
FAILED_SHA = 'b83540927497a00d82538132240c5faef5ef9321a66197ccd9a5267cd2fb8f40'
ROOT_REVIEW_SHA = '28d7b4a62d377e0af6936a2688a11c527ff077d9f8e1d6126daf42e9008fb1b9'
FAILED_TOTAL = 2.045276743577519
FAILED_MOTION = 1.639272702651899
TICKS = (0., 19., 19.75, 20., 20.25, 21., 72.)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def worlds(profile, tracks, tick):
    result = []
    for j in profile['joints']:
        m = np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))), float)
        result.append(m if j['parent'] is None else result[j['parent']] @ m)
    return result


def forward(locals_, profile):
    result = []
    for j in profile['joints']:
        m = locals_[j['index']]
        result.append(m if j['parent'] is None else result[j['parent']] @ m)
    return result


def point(matrix, q):
    return matrix[:3, :3] @ q + matrix[:3, 3]


def length(value):
    return float(np.linalg.norm(value))


def raw_angle(a, b):
    return math.acos(float(np.clip((np.trace(a[:3,:3].T @ b[:3,:3])-1)/2, -1, 1)))


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--readiness-sha256', required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    a = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(sha(a.readiness) == a.readiness_sha256, 'Reviewed readiness RAW changed')
    ready = read(a.readiness)
    need(ready['schema'] == 'cu-supported-body-codec-point-diagnostic-ready-v1'
         and ready['actual_diagnostic_positive'] is None, 'Use the unexecuted diagnostic recipe')
    frozen = {**ready['helper_sha256'], **ready['actual_input_RAW_sha256']}
    need(all(sha(ROOT/n) == h for n, h in frozen.items()), 'Frozen closure changed before witness')
    study = ROOT/'artifacts/cu_chulainn/shield-study-20261129/body-source-v1'
    need(sha(study/'audit-v1/source-native-shield-audit.json') == FAILED_SHA
         and sha(ROOT/ready['negative_root_review']) == ROOT_REVIEW_SHA,
         'Actual negative audit/root review must remain immutable')
    failed = read(study/'audit-v1/source-native-shield-audit.json')
    need(not failed['pass_all'] and len(failed['quarters']) == 80
         and len(failed['hurt_rows']) == 880
         and failed['active_row']['tick'] == 20.
         and failed['active_row']['actual_source_native'] == FAILED_TOTAL
         and failed['active_row']['worst_actual_point']['source_vertex'] == 40,
         'Require the actual compact20 spear40 negative')
    a.source_sha256, a.author_sha256 = SOURCE_SHA, AUTHOR_SHA
    out = a.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='cu-supported-body-codec-point-diagnostic-v1',
                  diagnostic_completed=False, strict642_or_geometry_acceptance=False,
                  native_CPU_GPU_or_gameplay_acceptance=False, source_or_packet_modified=False,
                  actual_author_sha256=AUTHOR_SHA, source_sha256=SOURCE_SHA,
                  actual_negative_audit_sha256=FAILED_SHA,
                  negative_root_review_sha256=ROOT_REVIEW_SHA,
                  readiness_sha256=a.readiness_sha256, helper_sha256=sha(__file__),
                  unchanged_TOTAL_bound=2., unchanged_motion_bound=2.,
                  no_error_component_subtracted_from_TOTAL=True, rows=[])

    def save():
        (out/'point-witness.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n',
                                             encoding='utf-8', newline='\n')

    try:
        author=verify_author(study,a.source_sha256,a.author_sha256);source=Path(author['candidate']);package=inspect.PACKAGE;baseline=author['baseline42_RAW']
        profile=read(package/'profile.json');require_mapping(profile);main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0];candidate_model=(package/'character.bin').read_bytes();bindings=read(package/'animation_sources.json')
        fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];model,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']]);native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in model.tris)
        if len(model.tris)!=4174:raise ValueError('All actual old4174 default actor/spear/shield faces required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;actions={**author['old27_actions'],**author['new2_actions']};original_action=rig.animation_data.action;original_slot=rig.animation_data.action_slot;original_frame=(scene.frame_current,scene.frame_subframe);original_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
        if len(bpy.data.actions)!=29 or scene.render.fps!=60 or scene.render.fps_base!=1. or inspect.digest(inspect.assets())!=author['source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items()):raise ValueError('Actual source29/original27/assets/60Hz required')
        conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32];rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];canonical_conversion=Matrix(profile['authoring_to_runtime']).to_4x4();canonical_inverse=[m.inverted()for m in bind32];names={j['name']:j['index']for j in profile['joints']};objects=[];groups={};floats={};rounded={};source_round={};meta=[];source_faces=Counter();body_clouds={};cursor=0
        for name in inspect.ACTOR_MESHES:
            obj=bpy.data.objects[name];mesh=obj.data;used=sorted({i for f in mesh.polygons for i in f.vertices});owners={};quantized={};positions={};modifiers=[m for m in obj.modifiers if m.type=='ARMATURE']
            if len(modifiers)!=1 or modifiers[0].object!=rig or max(abs(obj.matrix_world[r][c]-Matrix.Identity(4)[r][c])for r in range(4)for c in range(4))>1e-6:raise ValueError('Actual rigid source mesh transform/armature ownership differs')
            local_matrices={j:np.linalg.inv(bind[j])@conversion@np.asarray(obj.matrix_world)for j in range(26)}
            for i in used:
                v=mesh.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual actor/weapon needs one full-weight native owner')
                j=names[obj.vertex_groups[weights[0].group].name];q=(local_matrices[j]@np.asarray((*v.co,1.)))[:3];integer=tuple(round(x)for x in canonical_inverse[j]@canonical_conversion@v.co);independent=tuple(round(float(x))for x in q);owners[i]=j;quantized[i]=integer;positions[i]=cursor;groups.setdefault(j,[]).append(cursor);floats.setdefault(j,[]).append(q);rounded.setdefault(j,[]).append(integer);source_round.setdefault(j,[]).append(independent);meta.append(dict(object=name,source_vertex=i,owner=j,bone=profile['joints'][j]['name'],native_q=integer,independent_float64_rounded=independent))
                if name=='CuChulainnOriginalWarrior':body_clouds.setdefault(j,set()).add(integer)
                cursor+=1
            for f in mesh.polygons:
                if len(f.vertices)!=3 or len({owners[i]for i in f.vertices})!=1:raise ValueError('Every actual source triangle must have one native owner')
                source_faces[owners[f.vertices[0]],tuple(sorted(quantized[i]for i in f.vertices))]+=1
            objects.append((obj,used,positions))
        if source_faces!=native_faces:raise ValueError('All4174 old actor/held-spear/shield source/native face identities required')
        groups={j:np.asarray(v,int)for j,v in groups.items()};floats={j:np.asarray(v,float)for j,v in floats.items()};rounded={j:np.asarray(v,float)for j,v in rounded.items()};source_round={j:np.asarray(v,float)for j,v in source_round.items()};body_clouds={j:np.asarray(sorted(v),float)for j,v in body_clouds.items()};idle_basis={n:Matrix(m)for n,m in author['idle_basis'].items()}
        def source_pose(action,tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=idle_basis[b.name]
            act=bpy.data.actions[action];rig.animation_data.action=act;rig.animation_data.action_slot=act.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
        def rigid(matrices,kind='native'):
            points=np.empty((cursor,3));cloud=rounded if kind=='native'else source_round if kind=='motion'else floats
            for j,ids in groups.items():points[ids]=cloud[j]@matrices[j][:3,:3].T+matrices[j][:3,3]
            return points
        def skin():
            points=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                e=obj.evaluated_get(graph);mesh=e.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Actual evaluated actor/weapon topology changed')
                    m=conversion@np.asarray(e.matrix_world)
                    for i in used:points[positions[i]]=(m@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:e.to_mesh_clear()
            return points
        target_ids = [i for i, m in enumerate(meta)
                      if m['object'] == 'CuChulainnVisualSpear' and m['source_vertex'] == 40]
        need(len(target_ids) == 1, 'The preserved failed source point must be unique')
        target_id = target_ids[0]
        owner = meta[target_id]['owner']
        need(owner == 12 and profile['joints'][owner]['name'] == 'hand.R'
             and meta[target_id]['native_q'] == (246, -15, 40)
             and meta[target_id]['independent_float64_rounded'] == (246, -15, 40),
             'Actual unchanged source/native spear40 ownership or VTX words changed')
        qposition = list(groups[owner]).index(target_id)
        qfloat, qint = floats[owner][qposition], rounded[owner][qposition]
        chain = []
        i = owner
        while i is not None:
            chain.append(i)
            i = profile['joints'][i]['parent']
        chain.reverse()
        conversion32 = Matrix(profile['authoring_to_runtime']).to_4x4()
        inverse32 = conversion32.inverted()
        source_rest_inverse32 = [rig.data.bones[j['name']].matrix_local.inverted()
                                 for j in profile['joints']]
        result.update(actual_default_Size_once=size, full4174_face_identity_exact=True,
                      target_source_point=meta[target_id], float64_local=qfloat.tolist(),
                      model_grid_rounding_vector=(qfloat-qint).tolist(),
                      owner_chain=[dict(index=i, bone=profile['joints'][i]['name']) for i in chain],
                      packet_format='ordinary16 flags00000001; 26 tracks, actual25 body engine4..28, compatibility slot25 unused',
                      real_native_player_not_executed=True,
                      default_export_integer_sampling_60Hz=True,
                      default_encoder_equal_slope_compression_is_lossless=True)
        compact = 'SHIELD_COMPACT_BODY_STUDY'
        cases = [(compact, STUDY[compact]['action'], study/'animations'/(compact+'.bin'), TICKS, False)]
        cases += [(slot, row['action'], study/'animations'/(slot+'.bin'), (0.,), False)
                  for slot, row in STUDY.items() if slot != compact]
        cases += [(slot, row['action'], package/'animations'/(slot+'.bin'), (0.,), True)
                  for slot, row in bindings.items()]
        try:
            for slot, action, packet, ticks, control in cases:
                expected = (author['original16_native_SHA256'][slot] if control else
                            author['new_animation_reports'][slot]['sha256'])
                need(sha(packet) == expected, 'Protected packet changed: '+slot)
                tracks = decode_tracks(packet.read_bytes(), 26)
                independent = FT.load(fighter, packet.read_bytes(), 0, 1)
                duration = (bindings[slot]['duration_ticks'] if control else STUDY[slot]['duration'])
                need(independent['entries'] == 26 and independent['frames'] == duration+1
                     and FT.joint_order(fighter, 1) == list(range(4, 29)),
                     'Actual ordinary body order/header changed')
                ft_error = 0.
                for tick in set([0, math.floor(min(ticks)), math.ceil(max(ticks))]):
                    for j in range(25):
                        v = unpack_pose(tracks[j].sample(tick))
                        own = independent['values'][SP.joint_name(j+4)]
                        ft_error = max(ft_error, max(abs(own[k][tick]-value) for k, value in zip(CHANNELS, v)))
                need(ft_error <= 1e-9, 'Existing independent integer packet reader disagrees')
                for tick in ticks:
                    s = source_pose(action, tick)
                    n = worlds(profile, tracks, tick)
                    actual, sf, sq, nq = skin(), rigid(s, 'float'), rigid(s, 'motion'), rigid(n)
                    totals = np.linalg.norm(actual-nq, axis=1)*size
                    motions = np.linalg.norm(sq-nq, axis=1)*size
                    rigid_errors = np.linalg.norm(actual-sf, axis=1)*size
                    worst = int(totals.argmax())
                    vskin = (actual[target_id]-sf[target_id])*size
                    vgrid = (sf[target_id]-sq[target_id])*size
                    vcodec = (sq[target_id]-nq[target_id])*size
                    vtotal = (actual[target_id]-nq[target_id])*size
                    need(length(vskin+vgrid+vcodec-vtotal) <= 1e-10,
                         'Same-point vector accounting failed; no residual may be discarded')
                    source_locals = [s[j['index']] if j['parent'] is None else
                                     np.linalg.inv(s[j['parent']]) @ s[j['index']]
                                     for j in profile['joints']]
                    native_locals = [np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))), float)
                                     for j in profile['joints']]
                    evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
                    target32 = [conversion32 @ (evaluated.pose.bones[j['name']].matrix @
                                source_rest_inverse32[j['index']]) @ inverse32 @ bind32[j['index']]
                                for j in profile['joints']]
                    joints = []
                    for j in profile['joints']:
                        i, parent = j['index'], j['parent']
                        ls, ln = source_locals[i], native_locals[i]
                        packed = tracks[i].sample(tick)
                        v = unpack_pose(packed)
                        # The compatible Euler branch is diagnostic, not a different exporter.
                        le = target32[i] if parent is None else target32[parent].inverted() @ target32[i]
                        translation, quaternion, scale = le.decompose()
                        angles = le.to_euler('XYZ', Euler(v[:3], 'XYZ'))
                        desired = (*angles, *translation, *scale)
                        joints.append(dict(joint=i, bone=j['name'], parent=parent,
                            source_local=ls.tolist(), native_local=ln.tolist(),
                            source_world=s[i].tolist(), native_world=n[i].tolist(),
                            source_pose_basis=[list(row) for row in rig.pose.bones[j['name']].matrix_basis],
                            exact_exporter_Float32_local=[list(row) for row in le],
                            exporter_compatible_branch_channels=list(desired),
                            native_packed_channels=list(packed), native_unpacked_channels=list(v),
                            source_minus_native_channels=[float(x-y) for x, y in zip(desired, v)],
                            quantization_factors=list(FACTORS),
                            nearest_default_codes_on_compatible_branch=list(pack_pose(desired)),
                            nearest_codes_equal_saved_at_integer=(list(pack_pose(desired)) == list(packed)) if tick.is_integer() else None,
                            unchanged_audit_local_rotation=raw_angle(ls, ln),
                            unchanged_audit_translation_max=float(np.abs(ls[:3,3]-ln[:3,3]).max())))
                    mixed = [m.copy() for m in source_locals]
                    old_point = point(forward(mixed, profile)[owner], qint)
                    contributions = []
                    for i in chain:
                        mixed[i] = native_locals[i]
                        new_point = point(forward(mixed, profile)[owner], qint)
                        contributions.append(dict(joint=i, bone=profile['joints'][i]['name'],
                            diagnostic_only=True, native_minus_previous_world_vector=((new_point-old_point)*size).tolist(),
                            vector_length=length((new_point-old_point)*size)))
                        old_point = new_point
                    need(length(old_point-nq[target_id]) <= 1e-9,
                         'Full-chain substitution failed to reach saved packet point')
                    row = dict(slot=slot, action=action, tick=tick, protected_original16_control=control,
                        packet_sha256=expected, independent_integer_channel_error=ft_error,
                        source_point_world=(actual[target_id]*size).tolist(),
                        source_rigid_float_world=(sf[target_id]*size).tolist(),
                        source_rigid_int16_world=(sq[target_id]*size).tolist(),
                        packet_rigid_int16_world=(nq[target_id]*size).tolist(),
                        same_point_vectors_world=dict(skin_residual=vskin.tolist(), vertex_rounding=vgrid.tolist(),
                                                      motion_codec=vcodec.tolist(), TOTAL=vtotal.tolist()),
                        same_point_lengths_world=dict(skin_residual=length(vskin), vertex_rounding=length(vgrid),
                                                       motion_codec=length(vcodec), TOTAL=length(vtotal)),
                        vector_sum_closure_error=length(vskin+vgrid+vcodec-vtotal),
                        whole_actor_max_TOTAL=float(totals.max()), whole_actor_max_motion=float(motions.max()),
                        whole_actor_max_rigid=float(rigid_errors.max()), worst_actual_point=meta[worst],
                        all26_joint_records=joints, chain_telescope=contributions,
                        source_rotation_native_translation_diagnostic_error=length((actual[target_id]-point(
                            forward([np.block([[ls[:3,:3], ln[:3,3:4]], [np.array([[0.,0.,0.]]), np.ones((1,1))]])
                                     for ls, ln in zip(source_locals, native_locals)], profile)[owner], qint))*size))
                    result['rows'].append(row)
        finally:
            rig.animation_data.action = None
            for b in rig.pose.bones:
                b.matrix_basis = original_basis[b.name]
            rig.animation_data.action = original_action
            if original_action is not None:
                rig.animation_data.action_slot = original_slot
            scene.frame_set(original_frame[0], subframe=original_frame[1])
            bpy.context.view_layer.update()
        witness = next(r for r in result['rows'] if r['slot'] == compact and r['tick'] == 20.)
        need(abs(witness['whole_actor_max_TOTAL']-FAILED_TOTAL) <= 1e-10
             and abs(witness['whole_actor_max_motion']-FAILED_MOTION) <= 1e-10
             and witness['worst_actual_point'] == meta[target_id],
             'The actual failed whole-cloud point/metric was not reproduced')
        need(len(result['rows']) == 24 and len(result['rows'])*26 == 624,
             'Require exact24 measured poses/624 joint records, no dropped controls')
        need(inspect.digest(inspect.assets()) == author['source_assets_sha256']
             and all(inspect.digest(inspect.action_record(bpy.data.actions[n])) == h for n, h in actions.items())
             and reference_inventory() == author['rejected_reference_RAW']
             and all(sha(ROOT/n) == h for n, h in frozen.items()),
             'Original source27/current42/protected16/body29/two packets/rejected studies changed')
        result.update(diagnostic_completed=True, actual_failed_point_reproduced=True,
                      source_pose_count=24, joint_record_count=624,
                      all_original_and_study_source_packets_unchanged=True,
                      decision='Attribution only; no codec/pose successor accepted or generated')
        save()
        print(json.dumps(dict(diagnostic_completed=True, actual_failed_point_reproduced=True,
                              same_point_lengths_world=witness['same_point_lengths_world'])), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        (out/'exception.txt').write_text(result['exception'], encoding='utf-8', newline='\n')
        raise


if __name__ == '__main__':
    main()
