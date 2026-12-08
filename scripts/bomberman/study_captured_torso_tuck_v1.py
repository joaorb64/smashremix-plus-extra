"""One captured torso90/neck15 source study, constant offsets at all4 clocks.

Append one four-clock victim capture Action to the original Hero source53.

Source-only study: no packet, package, native code, orientation or installation
change. A matching preview must precede any export/build proposal.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/'scripts/ssb64_model')]
site = ROOT/'.venv/Lib/site-packages'
if str(site) not in sys.path:
    sys.path.append(str(site))
import bpy
import numpy as np
from mathutils import Matrix
import figatree as FT
import jointanim as JA
import model_files as MF
from blend_gamespace import _GameSpace
from scripts.bomberman import author_grabs_v8 as A
from scripts.bomberman import inspect_grab_source_reach_v1 as I
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman.prepare import REFERENCE

SCHEMA = 'bomberman-original53-captured-torso90-neck15-source-study-v1'
COMPOSED_PROOF = ROOT/'artifacts/bomberman/capture-torso90-neck15-feasibility-20261208-v1/torso-fold-feasibility.json'
COMPOSED_PROOF_SHA = '148b9e46b39a609ae9f1788400264f3881381a7ba6c81c241f6bb75ccc41282b'
GEOMETRY_PROOF = ROOT/'artifacts/bomberman/captured-local-basis-geometry-review-20261208-v1/mapping-geometry.json'
GEOMETRY_PROOF_SHA = '1b6d3f7c4b3700324a4725eaea66593b59860ae24bfa89a41216b59cb670413e'
V1_HELPER_SHA = '09ac0c2b852cf0c0ec0c80ffeb32468c553e3fddab66811d4eb408fc6214ee1c'
ACTION = 'BOMBERMAN_CAPTURE_TORSO90_NECK15_V1'
SOURCE_SCENE_SHA = 'e00e592a0409f496e5bcca516283490ba9ef2580b78e61bbde30af067aa188de'
PACKET_SHA = '5429a9fa0aaf3c0a451f5a6d4c6e7968910d60f41e02be089486bbf297818b36'
NATIVE_SHA = 'e471793e0792d263a0b4319d0ab6ca06916e0c4c9810e86d0a18a1d50701a921'
BUILD_SHA = 'f20f99ea952955964c7f18dcaf172bc28b40af073b99a0143db0cb16d8eb1859'
CANDIDATE_ACTIVE = (True,True,True,True)
TORSO_DEGREES = 90.
NECK_DEGREES = 15.
FLAGS = 0x80000001
EPS = 2e-5
RETAIN = ('BomberJetGreen','BomberJetShell')
HELPERS = ('scripts/bomberman/study_captured_torso_tuck_v1.py',
    'scripts/bomberman/study_captured_body_pitch_v4.py',
    'scripts/bomberman/study_capture_torso_neck_tuck_v1.py',
    'scripts/bomberman/study_captured_body_pitch_v3.py',
    'scripts/bomberman/study_captured_body_pitch_v2.py',
    'scripts/bomberman/diagnose_captured_local_basis_v1.py',
    'scripts/bomberman/analyze_capture_mapping_precision_v1.py',
    'scripts/bomberman/study_captured_body_pitch_v1.py',
    'scripts/bomberman/author_grabs_v8.py','scripts/bomberman/author.py',
    'scripts/bomberman/inspect_grab_source_reach_v1.py',
    'scripts/bomberman/hurt_audio_contract_v1.py','scripts/bomberman/hurt_audio_contract_v2.py',
    'scripts/bomberman/prepare.py','scripts/bomberman/grab_author_pair_v1.py',
    'scripts/ssb64_model/blend_gamespace.py','scripts/ssb64_model/model_files.py',
    'scripts/ssb64_model/figatree.py','scripts/ssb64_model/jointanim.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(value,message):
    if not value:
        raise ValueError(message)


def path(value,missing=False):
    p = Path(value)
    return V2.chain(p if p.is_absolute() else Path.cwd()/p,missing=missing)


def material_users():
    owners = bpy.data.user_map()
    return {m.name:dict(users=int(m.users),fake_user=bool(m.use_fake_user),
        owners=sorted((o.bl_rna.identifier,o.name_full) for o in owners.get(m,set())))
        for m in sorted(bpy.data.materials,key=lambda m:m.name)}


def local_matrix(values):
    matrix = np.eye(4)
    matrix[:3,:3] = MF.rot_zyx(values['rx'],values['ry'],values['rz']) * [values['sx'],values['sy'],values['sz']]
    matrix[:3,3] = [values['tx'],values['ty'],values['tz']]
    return Matrix(matrix.tolist())


def worst(expected,actual):
    records = [(abs(float(expected[n][r][c]-actual[n][r][c])),n,r,c)
        for n in expected for r in range(4) for c in range(4)]
    error,name,r,c = max(records)
    return dict(error=error,bone=name,row=r,column=c,
        expected=float(expected[name][r][c]),actual=float(actual[name][r][c]))


def assign_native_local_basis(gs, local):
    """Inverse of the actual FULL-inheritance rest/correction contract."""
    rig=gs.arm
    rig.animation_data.action=None
    a,ai=np.array(gs.A,dtype=float),np.array(gs.Ai,dtype=float)
    for name in sorted(gs.bones,key=lambda n:len(rig.data.bones[n].parent_recursive)):
        b,pb=rig.data.bones[name],rig.pose.bones[name]
        need(b.inherit_scale=='FULL' and b.use_inherit_rotation and b.use_local_location
             and not b.use_connect,'Unsupported source inheritance: '+name)
        parent=b.parent.name if b.parent is not None else None
        need(parent is None or parent in gs.bones,'Unmodeled source parent: '+name)
        rb=np.array(b.matrix_local,dtype=float);cb=np.array(gs.corr[name],dtype=float)
        rp=np.array(rig.data.bones[parent].matrix_local,dtype=float)if parent else np.eye(4)
        cp=np.array(gs.corr[parent],dtype=float)if parent else np.eye(4)
        basis=np.linalg.inv(rb)@rp@np.linalg.inv(cp)@a@np.array(local[name])@ai@cb
        need(np.isfinite(basis).all(),'Nonfinite derived source basis')
        location,quaternion,scale=Matrix(basis.tolist()).decompose()
        pb.location,pb.rotation_quaternion,pb.scale=location,quaternion,scale
    bpy.context.view_layer.update()


def mapping_metric(desired, actual, parents, domain, native_TopN_norm):
    """Named policy; old whole-matrix strict2e-5 acceptance is not claimed."""
    def worlds(local):
        out={};visiting=set()
        def get(n):
            need(n not in visiting,'Cyclic source parent graph')
            if n not in out:
                visiting.add(n);p=parents[n]
                out[n]=get(p)@np.array(local[n],dtype=float)if p else np.array(local[n],dtype=float)
                visiting.remove(n)
            return out[n]
        for n in local:get(n)
        return out
    dw,aw=worlds(desired),worlds(actual)
    rows=[]
    for n in desired:
        delta=np.abs(np.array(actual[n])-np.array(desired[n]));parent=parents[n]
        magnitude=max(1.,float(np.abs(dw[n][:3,3]).max()),
            float(np.abs(dw[parent][:3,3]).max())if parent else 0.)
        ulp=float(np.spacing(np.float32(magnitude)));budget=max(EPS,8*ulp)
        rows.append(dict(bone=n,linear_max=float(delta[:3,:3].max()),
            translation_max=float(delta[:3,3].max()),world_coordinate_magnitude=magnitude,
            Float32_world_coordinate_ULP=ulp,translation_budget=budget))
    corner_errors=[];bounds=[]
    for item in domain['body_points']:
        n=f"joint_{item['owner']:02d}";point=np.array([*item['point'],1.])
        corner_errors.append((float(np.linalg.norm((aw[n]@point-dw[n]@point)[:3])),
            item['mesh'],item['triangle'],item['corner']))
        delta=aw[n]-dw[n]
        bounds.append((float(np.linalg.norm(delta[:3,:3],2)*np.linalg.norm(point[:3])+
            np.linalg.norm(delta[:3,3])),n))
    def scale_x(local,n):
        value=float(np.linalg.norm(np.array(local[n])[:3,0]));p=parents[n]
        return value*(scale_x(local,p)if p else 1.)
    sprite_rows=[]
    for item in domain['sprites']:
        n=f"joint_{item['owner']:02d}";point=np.array([*item['center'],1.])
        anchor=float(np.linalg.norm((aw[n]@point-dw[n]@point)[:3]))
        scale_error=abs(scale_x(actual,n)-scale_x(desired,n))
        sprite_rows.append(dict(owner=item['owner'],anchor_error=anchor,
            any_camera_corner_bound=anchor+scale_error*item['maximum_camera_plane_corner_norm']))
    pre_TopN_bound=max(max(bounds)[0],max(x['any_camera_corner_bound']for x in sprite_rows))
    native_bound=pre_TopN_bound*native_TopN_norm
    finite=all(np.isfinite(x).all()for x in [*dw.values(),*aw.values()])
    passed=bool(finite and all(x['linear_max']<=EPS and x['translation_max']<=x['translation_budget']for x in rows)
        and native_bound<=.01)
    return dict(schema='bomberman-capture-source-Float32-linear-ULP8-native-geometry-policy-v1',
        passed=passed,finite=bool(finite),old_strict_contract_used_for_acceptance=False,
        strict_whole_matrix_within2e5=bool(worst(desired,actual)['error']<=EPS),
        old_whole_matrix_error=worst(desired,actual),linear_coefficient_cap=EPS,
        translation_policy='max(2e-5,8*Float32ULP(max(1,parentWorldT,childWorldT)))',
        locals=rows,maximum_body_corner_transport_pre_TopN=max(corner_errors),
        maximum_body_operator_bound_pre_TopN=max(bounds),sprite_bounds_pre_TopN=sprite_rows,
        maximum_geometry_bound_pre_TopN=pre_TopN_bound,
        observed_native_TopN_operator_norm=native_TopN_norm,
        maximum_geometry_bound_native_game_units=native_bound,native_game_unit_geometry_cap=.01)


def capture_control_pose(gs):
    ad=gs.arm.animation_data
    need(ad is not None and ad.action is not None,'Actual original control Action required')
    slot=getattr(ad,'action_slot',None)
    return dict(action=ad.action.name,slot_identifier=getattr(slot,'identifier',None),
        frame=bpy.context.scene.frame_current,subframe=bpy.context.scene.frame_subframe,
        bones={b.name:dict(mode=b.rotation_mode,location=list(b.location),
            quaternion=list(b.rotation_quaternion),scale=list(b.scale),
            location_RAW=struct.pack('>3f',*b.location).hex(),
            quaternion_RAW=struct.pack('>4f',*b.rotation_quaternion).hex(),
            scale_RAW=struct.pack('>3f',*b.scale).hex())for b in gs.arm.pose.bones})


def restore_control_pose(gs, control):
    need(set(control['bones'])==set(gs.arm.pose.bones.keys()),'Original control bone membership changed')
    action=bpy.data.actions[control['action']]
    gs.use(action)
    if control['slot_identifier'] is not None:
        slots=[s for s in action.slots if s.identifier==control['slot_identifier']]
        need(len(slots)==1,'Original control Action slot differs')
        gs.arm.animation_data.action_slot=slots[0]
    bpy.context.scene.frame_set(control['frame'],subframe=control['subframe'])
    for name,row in control['bones'].items():
        b=gs.arm.pose.bones[name]
        need(b.rotation_mode==row['mode']=='QUATERNION','Source control rotation mode changed')
        # Restore the exact authored channel values, never a decomposed matrix.
        b.location,b.rotation_quaternion,b.scale=row['location'],row['quaternion'],row['scale']
    bpy.context.view_layer.update()
    actual=capture_control_pose(gs)
    need(actual==control,'Complete original control context/channel restoration differs')


def asset_leaf_differences(before, after):
    rows=[];count=0
    def walk(a,b,path):
        nonlocal count
        if type(a) is not type(b):
            changed=True
        elif isinstance(a,dict):
            for k in sorted(set(a)|set(b)):
                if k not in a or k not in b:
                    count+=1
                    if len(rows)<100:rows.append(dict(path=path+[k],before=a.get(k),after=b.get(k)))
                else:walk(a[k],b[k],path+[k])
            return
        elif isinstance(a,(list,tuple)):
            if len(a)!=len(b):
                count+=1
                if len(rows)<100:rows.append(dict(path=path+['length'],before=len(a),after=len(b)))
            for i,(x,y)in enumerate(zip(a,b)):walk(x,y,path+[i])
            return
        else:changed=a!=b
        if changed:
            count+=1
            if len(rows)<100:rows.append(dict(path=path,before=a,after=b))
    walk(before,after,[])
    return dict(total_differing_leaves=count,first100_exact_leaves=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-package','capture','native-control','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    source,capture,native_path,out = (path(args.source_package),path(args.capture),
        path(args.native_control),path(args.output,True))
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own source study output required')
    for protected in (source,capture,native_path.parent,ROOT/'extra_characters/Bomberman'):
        need(not(out==protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
             'Source study overlaps a protected input')
    checked = V2.guard_v2(source)
    before = dict(checked.source_files)
    need(len(before)==275 and sha(before['bomberman.blend'])==SOURCE_SCENE_SHA,'Actual original Hero source53 required')
    build_raw = path(capture/'build.json').read_bytes()
    native_raw = native_path.read_bytes()
    need(sha(build_raw)==BUILD_SHA and sha(native_raw)==NATIVE_SHA,'Exact completed matched277/V7 context required')
    build,native = json.loads(build_raw),json.loads(native_raw)
    need(build['passed'] is True and native['passed'] is True
         and native['subject']['build_sha256']==BUILD_SHA,'Actual completed context required')
    need({n:sha(b) for n,b in before.items()}==build['canonical_predecessor275_RAW'],
         'Original275 predecessor differs from the actual native subject')
    matched277_before = V2.snapshot(path(capture/'inputs'),277)
    need({n:sha(b) for n,b in matched277_before.items()}==build['source_inputs_RAW'],
         'Preserved actual matched277 source differs')
    actor_raw = path(native_path.parent/'actor.json').read_bytes()
    need(sha(actor_raw)==native['actor_sha256'],'Actual native event receipt differs')
    actor = json.loads(actor_raw)
    readback_raw = path(capture/'compiled-readback.json').read_bytes()
    need(sha(readback_raw)==build['compiled_readback_sha256'],'Actual compiled resource receipt differs')
    resources = json.loads(readback_raw)['compiled_resources']
    resource = [r for r in resources if r['alias']=='BOMBERMAN_ANIM_COMPAT_079']
    need(len(resource)==1,'Unique actual CapturePulled resource required')
    resource = resource[0]
    packet = before['animations/COMPAT_079.bin']
    need(sha(packet)==PACKET_SHA==resource['sha256'] and len(packet)==resource['bytes']==712,
         'Exact consumed original CapturePulled packet required')
    target = actor['native_two_Man']['actors'][1]['gobj']
    status = [e for e in actor['events'] if e['kind']=='SetStatus' and e['args'][:2]==[target,171]]
    need(len(status)==1,'Actual target CapturePulled status entry required')
    loads = [e for e in actor['events'] if e['kind']=='FileLoad' and e['args'][0]==resource['file_id']
        and status[0]['id'] in e['ancestry'] and e['returned']]
    need(loads,'Capture source must be joined to its actual consumed native File')
    need(sha(path(ROOT/'scripts/bomberman/study_captured_body_pitch_v1.py').read_bytes())==V1_HELPER_SHA,
         'Preserve the exact failed V1 source helper')
    composed_raw=path(COMPOSED_PROOF).read_bytes()
    need(sha(composed_raw)==COMPOSED_PROOF_SHA,'Exact reviewed one-composition geometry required')
    composed=json.loads(composed_raw)
    need(composed['completed'] is True and composed['source_authored'] is False
        and composed['predeclared_source_spine2_local_X_degrees']==90
        and composed['signed_source_neck7_local_X_degrees']==15,'Actual tested fixed offsets required')
    need([r['tick']for r in composed['normal_samples']]==[6,7,17,20]
        and all(r['folded_helmet_surface']['transverse_surface_crossing_pairs']==0
            and r['folded_helmet_surface']['minimum_triangle_surface_distance']>0
            for r in composed['normal_samples']), 'Reviewed normal-pose surface clearance required')
    need([r['tick']for r in composed['inherited_flip_sample']]==[18]
        and composed['inherited_flip_sample'][0]['folded_helmet_surface']['transverse_surface_crossing_pairs']>0,
        'Preserve explicitly uncorrected inherited flip failure')
    geometry_raw=path(GEOMETRY_PROOF).read_bytes()
    need(sha(geometry_raw)==GEOMETRY_PROOF_SHA,'Exact measured geometry-domain proof required')
    geometry_proof=json.loads(geometry_raw)
    need(geometry_proof['measured'] is True and geometry_proof['source_author_passed'] is False
         and geometry_proof['old_strict2e5_passed'] is False,'Preserve strict failed mapping scope')
    domain=geometry_proof['domain']
    need(domain['body_triangles']==286 and domain['body_corner_occurrences']==858
         and len(domain['body_points'])==858 and len(domain['sprites'])==3,
         'Whole default-body and original3-sprite geometry domain required')
    geometry_inputs=dict(geometry_proof['inputs'])
    need(all(sha(path(n).read_bytes())==h for n,h in geometry_inputs.items()),'Geometry-domain subject differs')
    TopN_rows=[]
    for row in native['paired_pose_snapshots']:
        target_actor=row['actors']['target']
        if target_actor['status'] not in (171,172):
            continue
        node=target_actor['dobjs'][str(target_actor['TopN'])]
        scale=struct.unpack('>3f',bytes.fromhex(node['scale']))
        rotate=struct.unpack('>3f',bytes.fromhex(node['rotate']))
        linear=MF.rot_zyx(*rotate)*scale
        TopN_rows.append(dict(tick=row['tick'],status=target_actor['status'],gobj=target_actor['gobj'],
            FP=target_actor['FP'],TopN=target_actor['TopN'],scale_RAW=node['scale'],rotate_RAW=node['rotate'],
            linear_operator_norm=float(np.linalg.norm(linear,2))))
    need([r['tick']for r in TopN_rows]==[6,7,17,18,20],'Exact observed captured native TopN scope required')
    native_TopN_norm=max(r['linear_operator_norm']for r in TopN_rows)
    need(np.isfinite(native_TopN_norm) and native_TopN_norm>0,'Invalid observed native TopN transform')
    helpers = {name:sha(path(ROOT/name).read_bytes()) for name in HELPERS}
    out.mkdir(parents=True,exist_ok=False)
    report = dict(schema=SCHEMA,passed=False,source_saved=False,installed=False,
        native_or_GPU_or_gameplay_accepted=False,visual_review_accepted=False,
        source275_RAW={n:sha(b) for n,b in before.items()},helpers=helpers,
        native_control_sha256=NATIVE_SHA,build_sha256=BUILD_SHA,
        consumed_capture=dict(action=171,motion=150,source_packet='animations/COMPAT_079.bin',
            source_packet_sha256=PACKET_SHA,actual_File_id=resource['file_id'],flags=FLAGS,
            frames=4,native_status_event=status[0]['id'],native_File_events=[e['id'] for e in loads],
            CaptureWait_action=172,CaptureWait_motion=-2),
        action=ACTION,source_offsets_by_clock=[dict(clock=i,torso2_X_degrees=90,neck7_X_degrees=15)for i in range(4)],
        offsets_constant_all4_clocks=True,no_ramp_or_whole_body15_stacking=True,
        coupled_surface_feasibility_sha256=COMPOSED_PROOF_SHA,
        inherited_flip18_contact_blocked=True,native_alignment_helper_not_implemented=True,
        previous_failed_helper_sha256=V1_HELPER_SHA,
        source_mapping='Float64 direct local rest/basis inverse; actual GS.sample readback and named ULP/geometry policy',
        mapping_policy='bomberman-capture-source-Float32-linear-ULP8-native-geometry-policy-v1',
        geometry_proof_sha256=GEOMETRY_PROOF_SHA,geometry_domain=domain,
        geometry_reference_inputs=geometry_inputs,observed_native_TopN=TopN_rows,
        maximum_observed_native_TopN_operator_norm=native_TopN_norm,
        source_mapping_old_strict_whole_matrix2e5_accepted=False,
        scale_normalization_or_topology_change=False,
        baseline_roundtrip=[],candidate_samples=[],
        source_or_native_orientation_fix=False,
        limits=['One original-Hero victim Action with constant spine2+90/neck7+15 at all4 native clocks; no source ramp.',
            'Only authored spine2/neck7 localX rotations change; native per-clock T/S/root/prefix/legs are intended unchanged.',
            'Native inherited facing reset remains unchanged.',
            'Source and paired host-counterfactual visual review is required before packets/builds.'])
    try:
        cfg = json.loads(before['animation_sources.json'])
        need(len(cfg['owned'])==53 and cfg['compatibility']['COMPAT_079']['flags']==FLAGS
             and cfg['compatibility']['COMPAT_079']['frames']==4,'Actual53/native4-clock metadata required')
        f = MF.load(source/'main.bin',source/'character.bin',0x420,0,8)
        decoded = FT.load(f,packet,flags=FLAGS)
        need(not decoded.get('note') and decoded['frames']==4
             and FT.joint_order(f,FLAGS)==[2,*range(4,28)],'Actual XRotN plus24-body traversal required')
        bpy.ops.wm.open_mainfile(filepath=str(source/'bomberman.blend'),load_ui=False)
        rig = bpy.data.objects['fighter']
        gs = _GameSpace.make(REFERENCE)
        need(gs is not None and gs.arm==rig,'Original selected source rig/GameSpace required')
        need(len(bpy.data.actions)==53 and ACTION not in bpy.data.actions,'Append-only original53 study required')
        need(all(rig.pose.bones[n].rotation_mode=='QUATERNION' for n in gs.bones),
             'Preserve original quaternion pose-channel contract')
        need(not any(not c.mute for b in rig.pose.bones for c in b.constraints),
             'Active pose constraints require explicit source mapping')
        gs.use(bpy.data.actions['BOMBERMAN_IDLE']); gs.sample(0); bpy.context.view_layer.update()
        old_actions = {a.name:A.digest(A.record(a)) for a in bpy.data.actions}
        control_pose=capture_control_pose(gs)
        report['original_control_pose_context']=control_pose
        original_asset_records=I.asset_records(rig)
        old_assets=A.digest(original_asset_records)
        def check_assets(stage):
            actual=I.asset_records(rig)
            if A.digest(actual)!=old_assets:
                difference=asset_leaf_differences(original_asset_records,actual)
                report.setdefault('asset_record_differences',{})[stage]=difference
                with (out/('asset-control-differences-'+stage+'.json')).open('x',encoding='utf-8')as f:
                    json.dump(difference,f,indent=2,allow_nan=False);f.write('\n')
                raise ValueError('Selected immutable asset fields differ at restored control pose: '+stage)
            report.setdefault('restored_control_asset_checks',[]).append(stage)
        old_users = material_users()
        physical_parents = {n:rig.data.bones[n].parent.name if rig.data.bones[n].parent else None for n in gs.bones}
        # This is precisely the effective parent selection in _GameSpace.sample.
        parents = {}
        for n in gs.bones:
            bp = rig.data.bones[n].parent
            if bp is not None and bp.name in gs.bones:
                parent = bp.name
            elif n in gs.added_parent:
                parent = gs.added_parent[n]
            else:
                pi = gs.parent.get(gs.by_name[n])
                parent = gs.nodes[pi].get('name') if pi is not None else None
            parents[n] = parent if parent in gs.bones else None
        need(parents==physical_parents,'This source study requires effective and physical parent chains to agree')
        report['effective_exporter_parents'] = parents
        report['physical_source_parents'] = physical_parents
        report['effective_and_physical_parents_equal'] = True
        native_scale_tracks = {}
        for j in f.details['hi']['joints']:
            name = f'joint_{j.index:02d}'
            rest = JA.rest_values(j)
            values = decoded['values'].get(name,{})
            native_scale_tracks[name] = [[values.get(k,[rest[k]]*4)[fr]
                for k in ('sx','sy','sz')] for fr in range(4)]
        need(all(struct.pack('>f',x)==bytes.fromhex('3f800000')
            for rows in native_scale_tracks.values() for row in rows for x in row),
            'Actual inherited capture body scale words must remain unit')
        report['native_body_scale_tracks'] = native_scale_tracks
        report['all_native_body_scale_words_unit'] = True
        def exported_pose(frame):
            return {n:Matrix(m.tolist()) for n,m in gs.sample(frame).items()}
        def source_scale_triples():
            return {n:list(rig.pose.bones[n].scale) for n in gs.bones}
        def expected_pose(frame,apply_fold):
            local = {}
            for j in f.details['hi']['joints']:
                name = f'joint_{j.index:02d}'
                v = JA.rest_values(j)
                v.update({k:seq[frame] for k,seq in decoded['values'].get(name,{}).items()})
                if apply_fold and j.index==2:
                    v['rx'] += math.radians(TORSO_DEGREES)
                if apply_fold and j.index==7:
                    v['rx'] += math.radians(NECK_DEGREES)
                local[name] = local_matrix(v)
            for name in ('TransN','XRotN','YRotN'):
                v = dict(tx=0.,ty=0.,tz=0.,rx=0.,ry=0.,rz=0.,sx=1.,sy=1.,sz=1.)
                v.update({k:seq[frame] for k,seq in decoded['values'].get(name,{}).items()})
                local[name] = local_matrix(v)
            need(set(gs.bones)==set(local),'Actual full25/common source mapping differs')
            return local
        def apply_pose(local):
            assign_native_local_basis(gs,local)
            return exported_pose(frame)
        def check_mapping(desired,actual):
            return mapping_metric(desired,actual,parents,domain,native_TopN_norm)
        # Prove every unmodified native clock before attempting the new gesture.
        for frame in range(4):
            base = expected_pose(frame,False)
            actual = apply_pose(base)
            witness = check_mapping(base,actual)
            report['baseline_roundtrip'].append(dict(clock=frame,worst=witness,
                native_body4_T=list(base['joint_00'].translation),
                source_body4_T=list(actual['joint_00'].translation),
                source_local={n:I.matrix(m) for n,m in actual.items()},
                actual_source_pose_scale_triples=source_scale_triples(),
                exporter_snapped=sorted(gs.snapped)))
            need(witness['passed'],'Baseline source/native Float32/geometry mapping policy failed')
        report['all4_baseline_roundtrips_passed'] = True
        candidate_channels = []
        for frame,active in enumerate(CANDIDATE_ACTIVE):
            desired = expected_pose(frame,active)
            actual = apply_pose(desired)
            witness = check_mapping(desired,actual)
            need(witness['passed'],'Candidate source/native Float32/geometry mapping policy failed')
            report['candidate_samples'].append(dict(clock=frame,torso2_X_degrees=90,neck7_X_degrees=15,worst=witness,
                source_local={n:I.matrix(m) for n,m in actual.items()},
                actual_source_pose_scale_triples=source_scale_triples(),
                exporter_snapped=sorted(gs.snapped)))
            candidate_channels.append({b.name:(b.location.copy(),b.rotation_quaternion.copy(),b.scale.copy())
                for b in rig.pose.bones})
        action = bpy.data.actions.new(ACTION); action.use_fake_user=True
        action.use_frame_range=True; action.frame_start=0; action.frame_end=3
        for key,value in dict(n64_flags='80000001',n64_loop=False,bomberman_ticks=3,
                bomberman_source_role='victim_capture',bomberman_private_torso_tuck_study=True).items():
            action[key]=value
        gs.use(action)
        for frame,channels in enumerate(candidate_channels):
            bpy.context.scene.frame_set(frame)
            for b in rig.pose.bones:
                b.location,b.rotation_quaternion,b.scale = channels[b.name]
                for prop in ('location','rotation_quaternion','scale'):
                    b.keyframe_insert(prop,frame=frame,group=b.name)
        for curve in A.curves(action):
            for key in curve.keyframe_points:
                key.interpolation='LINEAR'
        action.pose_markers.new('native_capture_begin').frame=0
        action.pose_markers.new('retained_CaptureWait_pose').frame=3
        report['keyed_samples'] = []
        for frame in range(4):
            actual = exported_pose(frame)
            witness = check_mapping(expected_pose(frame,CANDIDATE_ACTIVE[frame]),actual)
            report['keyed_samples'].append(dict(clock=frame,worst=witness,
                actual_source_pose_scale_triples=source_scale_triples(),
                exporter_snapped=sorted(gs.snapped)))
            need(witness['passed'],'Keyed candidate source/native mapping policy failed')
        action_sha = A.digest(A.record(action))
        restore_control_pose(gs,control_pose)
        need(len(bpy.data.actions)==54 and all(A.digest(A.record(bpy.data.actions[n]))==h
            for n,h in old_actions.items()),'Original53 Actions changed')
        check_assets('pre-save')
        need(material_users()==old_users,'Source material ownership changed')
        # Same explicit two orphan-material retention policy as the saved55 study.
        for name in RETAIN:
            bpy.data.materials[name].use_fake_user=True
        expected_users = material_users()
        need(all(expected_users[n]==row for n,row in old_users.items() if n not in RETAIN),
             'Unrelated material persistence changed')
        check_assets('pre-save-retention')
        candidate = out/'bomberman-captured-torso90-neck15-source54.blend'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        candidate_sha=sha(candidate.read_bytes())
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=_GameSpace.make(REFERENCE)
        need(len(bpy.data.actions)==54 and all(A.digest(A.record(bpy.data.actions[n]))==h
            for n,h in old_actions.items()),'Saved source54 changed an original Action')
        need(A.digest(A.record(bpy.data.actions[ACTION]))==action_sha,'New Action did not survive save/reload')
        restore_control_pose(gs,control_pose)
        check_assets('reload')
        need(material_users()==expected_users,'Saved source54 material ownership readback differs')
        saved=[];gs.use(bpy.data.actions[ACTION])
        for frame in range(4):
            local=exported_pose(frame)
            witness=check_mapping(expected_pose(frame,CANDIDATE_ACTIVE[frame]),local)
            saved.append(dict(clock=frame,torso2_X_degrees=90,neck7_X_degrees=15,worst=witness,
                source_local={n:I.matrix(m) for n,m in local.items()},
                actual_source_pose_scale_triples=source_scale_triples(),
                exporter_snapped=sorted(gs.snapped)))
            need(witness['passed'],'Saved candidate source/native mapping policy failed')
        report.update(passed=True,source_saved=True,candidate=str(candidate),candidate_sha256=candidate_sha,
            source_Actions=54,original53_Action_records=old_actions,assets_sha256=old_assets,
            action_record_sha256=action_sha,saved_source_samples=saved,
            intended_common_prefix_bodyT_native_scale_words_preserved_with_named_mapping_precision=True,
            explicit_material_retention={'before':{n:old_users[n] for n in RETAIN},
                'after':{n:expected_users[n] for n in RETAIN}},
            source_native_axis_roundtrip_all4=True,paired_counterfactual_and_source_visual_review_pending=True)
    except BaseException:
        report['exception']=traceback.format_exc()
        raise
    finally:
        primary=sys.exc_info()[1];checks={};errors=[]
        for name,fn in (
            ('original275_RAW_exact',lambda:V2.snapshot(source,275)==before),
            ('matched277_RAW_exact',lambda:V2.snapshot(path(capture/'inputs'),277)==matched277_before),
            ('build_receipt_exact',lambda:path(capture/'build.json').read_bytes()==build_raw),
            ('native_V7_receipt_exact',lambda:native_path.read_bytes()==native_raw),
            ('native_actor_receipt_exact',lambda:path(native_path.parent/'actor.json').read_bytes()==actor_raw),
            ('compiled_resource_receipt_exact',lambda:path(capture/'compiled-readback.json').read_bytes()==readback_raw),
            ('declared_helpers_exact',lambda:helpers=={n:sha(path(ROOT/n).read_bytes()) for n in HELPERS}),
            ('geometry_transport_reference_exact',lambda:path(GEOMETRY_PROOF).read_bytes()==geometry_raw
                and all(sha(path(n).read_bytes())==h for n,h in geometry_inputs.items())),
            ('one_composed_feasibility_exact',lambda:path(COMPOSED_PROOF).read_bytes()==composed_raw)):
            try:
                checks[name]=fn()
            except Exception as error:
                errors.append(name+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors)
        if primary is not None or errors or not all(checks.values()):
            report['passed']=False
        with (out/'capture-body-study.json').open('x',encoding='utf-8') as stream:
            json.dump(report,stream,indent=2,allow_nan=False);stream.write('\n')
        if primary is None:
            need(report['passed'],'Source study input protection failed')
    print(json.dumps(dict(passed=report['passed'],candidate=report.get('candidate'),source_Actions=54)))


if __name__=='__main__':
    main()
