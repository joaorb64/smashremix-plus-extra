"""One private owned56->58 source step study; no packet, binding or package write.

The coordinator alone executes this under the existing lease. Native DK inputs
justify research, not acceptance of this pose. Visual/source-surface review is next.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
site=ROOT/'.venv/Lib/site-packages'
if str(site)not in sys.path:sys.path.append(str(site))
import bpy
import numpy as np
import yaml
from mathutils import Matrix,Vector
from scripts.bomberman.owned56_source_guard_blender_v1 import load_guard
OWN,GUARD_CONTEXT=load_guard()
from scripts.bomberman import study_grab_lower_reach_v6 as L
from scripts.bomberman import study_captured_torso_tuck_v1 as H

SCHEMA='bomberman-owned56-private58-one-leading-foot-step-source-study-v3'
BASE_V2_SHA='3faeb3248c95338b57bf6f84d057679d04bde31b0bc464ba037e22dbe815335b'
BASE_AUTHOR_SHA='a466fabf9cf7afccebc69c30e0fed83c61fb868ab366a6f5f521162cd8a1d8f2'
LOWER_SHA='bf0b4a092672e69ddf31584df36679973dcc7be5d4a2331ad0fe039a8dfe4515'
REFERENCE_SHA='4fc8fb57d038c24c85cc0253637be856708788fd375ea45f86c9c3c8194434b2'
FEASIBILITY_SHA='9782c8194c23022d64fadf5477dd11fb98f5eb768f01228dfeb74bf3c7d0525d'
SURFACE_SHA='c164410712c20edc8a3af6ff141b5804852136c43c4f180bfad5fb2628e76180'
PREVIEW_SHA='7dd4072d85159ab6e01dd41805bb482ffff0017cf0fc0255aefaaa717ea6a6c7'
PLAN_SCHEMA='bomberman-owned56-private58-step-source-plan-v1'
PLAN_SHA='37d9a4594c4e95b441673de33d9ff394d2f2695498d5f998dd5a9ce69b8fb49c'
EPS=2e-5
SPECS=(('GRAB_STEP_RESEARCH_V1','GRAB_LOWER_REACH_STUDY_V1',28),
       ('GRAB_PULL_STEP_RESEARCH_V1','GRAB_PULL_LOWER_REACH_STUDY_V1',12))
BORROW=('glove_center','restore_channels','set_body','solve_chain_once','solve_chain')
HELPERS=(__file__,ROOT/'scripts/bomberman/author_owned_grab_step58_v2.py',ROOT/'scripts/bomberman/owned56_source_guard_blender_v1.py',ROOT/'scripts/bomberman/author_owned_grab_step58_v1.py',OWN.__file__,L.__file__,H.__file__,L.A.__file__,L.I.__file__,
    ROOT/'scripts/ssb64_model/blend_gamespace.py',ROOT/'scripts/bomberman/author.py',
    ROOT/'scripts/bomberman/captured_tuck_matched_contract_v2.py',
    ROOT/'scripts/bomberman/hurt_audio_contract_v1.py',ROOT/'scripts/bomberman/hurt_audio_contract_v2.py',
    ROOT/'scripts/bomberman/prepare.py',*(ROOT/p for p in L.HELPERS),*(ROOT/p for p in H.HELPERS))


def sha(raw):return hashlib.sha256(raw).hexdigest()


def phase(slot,t):
    """One fixed timing recipe. No radius/pose search or success-driven timing."""
    s=L.smooth
    if slot==SPECS[0][0]:
        weight=s((t-4)/4)if t<8 else 1. if t<=11 else 1-s((t-11)/4)
        if t<=6:lead=40*s(t/6);lift=6*math.sin(math.pi*t/6)**2
        elif t<=15:lead,lift=40.,0.
        elif t<23:lead=40*(1-s((t-15)/8));lift=6*math.sin(math.pi*(t-15)/8)**2
        else:lead,lift=0.,0.
    else:
        weight=1-s(t/4)
        if t<=3:lead,lift=40.,0.
        elif t<8:lead=40*(1-s((t-3)/5));lift=6*math.sin(math.pi*(t-3)/5)**2
        else:lead,lift=0.,0.
    return weight,Vector((0.,lift,lead)),Vector((0.,11*weight,25*weight))


def solver_namespace(context):
    raw=Path(L.__file__).read_bytes();OWN.need(sha(raw)==LOWER_SHA,'Exact proven source IK helper required')
    tree=ast.parse(raw);main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
    functions=[n for n in ast.walk(main)if isinstance(n,ast.FunctionDef)and n.name in BORROW]
    OWN.need(len(functions)==len(BORROW)and {n.name for n in functions}==set(BORROW),'Exact borrowed source-only function allowlist required')
    namespace=dict(L.__dict__);namespace.update(context)
    module=ast.fix_missing_locations(ast.Module(body=functions,type_ignores=[]))
    exec(compile(module,'<private exact lower-v6 source IK functions>','exec'),namespace)
    provenance={n.name:sha(ast.dump(n,include_attributes=False).encode())for n in functions}
    return namespace,provenance


def channels(rig):
    return {b.name:(b.location.copy(),b.scale.copy(),b.rotation_quaternion.copy())for b in rig.pose.bones}


def carrier_offset_model(gs,rig,glove_world):
    glove_armature=rig.matrix_world.inverted()@glove_world
    return gs.Ai.to_3x3()@(rig.pose.bones['joint_24'].matrix.translation-glove_armature)


def mesh_sample(gs,meshes,full_body=False):
    rows={};deps=bpy.context.evaluated_depsgraph_get()
    for obj in meshes:
        evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        try:
            points=[gs.Ai@evaluated.matrix_world@v.co for v in mesh.vertices]
            rows[obj.name]=dict(min=[min(p[i]for p in points)for i in range(3)],max=[max(p[i]for p in points)for i in range(3)])
            if full_body or obj.name in('hi_j08_piece001','hi_j08_piece002')or obj.get('bomberman_sprite'):
                OWN.need(all(len(face.vertices)==3 for face in mesh.polygons),'Selected source must retain triangle topology')
                OWN.need(len(mesh.vertices)==len(obj.data.vertices)
                    and [list(f.vertices)for f in mesh.polygons]==[list(f.vertices)for f in obj.data.polygons],
                    'Source pose evaluation must preserve original vertex/triangle identity')
                rigid=[]
                for vertex in obj.data.vertices:
                    groups=[(obj.vertex_groups[g.group].name,g.weight)for g in vertex.groups if g.weight>0]
                    OWN.need(len(groups)==1 and groups[0][1]==1. and groups[0][0].startswith('joint_'),
                        'Actual selected source mesh must retain exact rigid ownership')
                    rigid.append(int(groups[0][0].split('_')[1]))
                rows[obj.name].update(vertices=[list(v)for v in points],triangles=[list(f.vertices)for f in mesh.polygons],
                    rigid_source_owner_indices=rigid,source_sprite=bool(obj.get('bomberman_sprite')))
        finally:evaluated.to_mesh_clear()
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('source-package','plan','output'):p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator resource lease required')
    source,plan_path,out=OWN.chain(args.source_package),OWN.chain(args.plan),OWN.chain(args.output,missing=True)
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh private study output required')
    for protected in(source,plan_path.parent,ROOT/'extra_characters/Bomberman'):
        OWN.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Output overlaps protected input')
    checked=OWN.guard(source);before=dict(checked['files']);plan_raw=plan_path.read_bytes();plan=json.loads(plan_raw)
    OWN.need(sha((ROOT/'scripts/bomberman/author_owned_grab_step58_v1.py').read_bytes())==BASE_AUTHOR_SHA,
        'Original unexecuted author V1 changed')
    OWN.need(sha(plan_raw)==PLAN_SHA and plan['schema']==PLAN_SCHEMA and plan['source_scene_sha256']==OWN.SCENE_SHA
        and plan['source_actions']==56 and plan['candidate_actions']==58
        and plan['pelvis_forward']==40 and plan['leading_foot']==23 and plan['free_foot']==18
        and plan['peak_catch_point_model']==[-30.77945103182873,140.,141.39051559231916]
        and plan['catch_radius']==30 and plan['push_range_width']==72,'Exact one-step plan required')
    evidence={ROOT/'artifacts/bomberman/owned-grab30-step-feasibility-20261208-v1/feasibility.json':FEASIBILITY_SHA,
        ROOT/'artifacts/bomberman/owned-grab46-visible-surface-gap-20261208-v1/analysis.json':SURFACE_SHA,
        ROOT/'artifacts/bomberman/owned-grab46-native-DK-paired-preview-20261208-v3/paired-preview.json':PREVIEW_SHA,
        L.REFERENCE/'model.gltf':REFERENCE_SHA}
    OWN.need(all(sha(path.read_bytes())==h for path,h in evidence.items()),'Exact actual source/native planning authority changed')
    catch=b'Moveset.HITBOX(16,0,0,3,2,1,30,1,1,0,0,0,0,0,0,100,281,0,1)'
    OWN.need(before['grabs_data.asm'].count(catch)==1
        and yaml.safe_load(before['config.yaml'])['attributes']['push_range_width']==72,
        'Original source R30 event/push72 must remain exact')
    OWN.need(sha((ROOT/'scripts/bomberman/author_owned_grab_step58_v2.py').read_bytes())==BASE_V2_SHA,'Frozen V2 import-negative source changed')
    helpers={str(path):sha(Path(path).read_bytes())for path in(*HELPERS,*(ROOT/n for n in GUARD_CONTEXT['source_SHA256']))}
    out.mkdir(parents=True,exist_ok=False)
    report=dict(schema=SCHEMA,passed=False,source_saved=False,installed=False,source_Actions=58,
        source_scene_sha256=OWN.SCENE_SHA,source_required_core_files=280,source_physical_files=len(before),
        source_RAW={n:sha(b)for n,b in before.items()},plan_sha256=sha(plan_raw),helpers=helpers,
        evidence={str(path):h for path,h in evidence.items()},integer_rows=[],quarter_rows=[],
        source_guard_import_context=GUARD_CONTEXT,base_V2_source_sha256=BASE_V2_SHA,
        no_packet_export_binding_build_native_or_GPU_acceptance=True,
        research_choice_not_accepted_acting=True,physical_metric='unchanged direct-rest/basis Float64 links2e-5 and exact physical location/scale words')
    rig=gs=control=None;old=assets=owners=None
    try:
        bpy.ops.wm.open_mainfile(filepath=str(source/OWN.SCENE),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=L._GameSpace.make(L.REFERENCE)
        OWN.need(gs is not None and gs.arm==rig and len(bpy.data.actions)==56,'Actual owned56 scene required')
        identity_words=struct.pack('>16f',*(v for row in Matrix.Identity(4)for v in row))
        actual_rig_words=struct.pack('>16f',*(v for row in rig.matrix_world for v in row))
        report['actual_owned56_rig_world']=dict(matrix=L.I.matrix(rig.matrix_world),RAW=actual_rig_words.hex(),
            exact_F32_identity=actual_rig_words==identity_words)
        OWN.need(actual_rig_words==identity_words,'This actual source/model-space study requires the authenticated identity rig object transform')
        owned=json.loads(before['animation_sources.json'])['owned'];profile=json.loads(before['profile.json'])
        OWN.need(len(owned)==56 and {r['action']for r in owned.values()}==set(bpy.data.actions.keys()),'Actual56 owned Action membership differs')
        OWN.need(all(owned[parent]['ticks']==duration and owned[parent]['flags']==0x10000001 for _slot,parent,duration in SPECS),
            'Exact existing lower Grab/Pull durations/metadata required')
        control=H.capture_control_pose(gs);old={a.name:L.A.digest(L.A.record(a))for a in bpy.data.actions}
        assets=L.I.asset_records(rig);asset_sha=L.A.digest(assets);owners=H.material_users()
        OWN.need(all(b.rotation_mode=='QUATERNION'for b in rig.pose.bones)
            and not any(not c.mute for b in rig.pose.bones for c in b.constraints),'Exact unmuted-free quaternion rig required')
        c0=bpy.data.collections['Costume 0'];meshes=[o for o in c0.all_objects if o.type=='MESH'and o.get('bomberman_source_object')]
        solids=[o for o in meshes if not o.get('bomberman_sprite')]
        weighted_root=[]
        for obj in meshes:
            if any(any(obj.vertex_groups[g.group].name in('joint_00','joint_01')and g.weight>0 for g in v.groups)for v in obj.data.vertices):
                weighted_root.append(obj.name)
        report['direct_root0_or_pelvis1_mesh_ownership']=weighted_root
        OWN.need(not weighted_root,'Visual pelvis shift cannot strand directly root/pelvis-owned geometry')
        glove=bpy.data.objects['hi_j12_piece006']
        OWN.need(glove in meshes and all(n in bpy.data.objects for n in('hi_j08_piece001','hi_j08_piece002')),'Exact source glove/helmet ownership required')
        namespace,borrowed=solver_namespace(dict(rig=rig,gs=gs,profile=profile,report=report,glove=glove,EPS=EPS))
        report['borrowed_exact_function_AST']=borrowed
        def sample(action,t):
            H.restore_control_pose(gs,control);gs.use(bpy.data.actions[action])
            bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update()
            local,global_,body=L.body_pose(gs,profile)
            return dict(local=local,global_=global_,body=body,basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones},channels=channels(rig))
        def protect(stage):
            H.restore_control_pose(gs,control)
            OWN.need(old=={n:L.A.digest(L.A.record(bpy.data.actions[n]))for n in old},'Original56 Action changed')
            current=L.I.asset_records(rig)
            if L.A.digest(current)!=asset_sha:
                report.setdefault('asset_differences',{})[stage]=H.asset_leaf_differences(assets,current)
                raise ValueError('Complete original source asset record changed: '+stage)
            OWN.need(H.material_users()==owners,'Original material ownership/retention changed')
            report.setdefault('complete_control_asset_checks',[]).append(stage)
        reference=sample(owned[SPECS[0][1]]['action'],8)
        catch_point=Vector((3.,2.,1.));ref_point=reference['body'][12]@catch_point
        arm_pole=L.pole_of(reference['body'][10].translation,reference['body'][11].translation,ref_point)
        crouch=sample(owned['CROUCH_DOWN']['action'],owned['CROUCH_DOWN']['ticks'])
        poles={chain:L.pole_of(*(crouch['body'][i].translation for i in chain))for chain in((15,16,18),(20,21,23))}
        goal=Vector(plan['peak_catch_point_model']);peak=None;variants={};saved_rows={}
        for slot,parent,duration in SPECS:
            name='BOMBERMAN_'+slot;OWN.need(name not in bpy.data.actions,'Append-only new Action names required');poses=[]
            for tick in range(duration+1):
                report['active_construction']=dict(slot=slot,tick=tick)
                base=sample(owned[parent]['action'],tick);old_glove=namespace['glove_center']();weight,lead,free=phase(slot,tick)
                old_carrier_offset=carrier_offset_model(gs,rig,old_glove)
                foot_goals={23:base['body'][23].copy(),18:base['body'][18].copy()}
                foot_goals[23].translation+=lead;foot_goals[18].translation+=free
                if(slot==SPECS[0][0]and 6<=tick<=15)or(slot==SPECS[1][0]and tick<=3):
                    foot_goals[23]=reference['body'][23].copy();foot_goals[23].translation+=Vector((0.,0.,40.))
                namespace['restore_channels'](base['channels'])
                reuse=(slot==SPECS[0][0]and 8<tick<=11)or(slot==SPECS[1][0]and tick==0)
                if reuse:
                    OWN.need(peak is not None,'Grab8 must precede plateau/Pull0');namespace['restore_channels'](peak)
                elif weight>0 or lead.length>0 or free.length>0:
                    common=base['global_']['joint_00']@base['body'][0].inverted()
                    if weight>0:
                        target=base['body'][1].copy();target.translation+=Vector((0.,0.,40*weight))
                        namespace['set_body'](1,target,base,common,allow_location=True)
                    for h,k,f in((20,21,23),(15,16,18)):
                        namespace['solve_chain'](h,k,f,foot_goals[f].translation,base,common,poles[h,k,f],end_orientation=foot_goals[f])
                    if weight>0:
                        _l,_g,current=L.body_pose(gs,profile)
                        pole=current[2].to_3x3()@reference['body'][2].to_3x3().inverted()@arm_pole
                        point=(base['body'][12]@catch_point).lerp(goal,weight)
                        namespace['solve_chain'](10,11,12,point,base,common,pole,point=catch_point)
                        new_glove=namespace['glove_center']();heavy=rig.pose.bones['joint_24'];target=heavy.matrix.copy()
                        delta_world=new_glove-old_glove
                        delta_armature=rig.matrix_world.inverted().to_3x3()@delta_world
                        report.setdefault('carrier_frame_conversions',[]).append(dict(slot=slot,tick=tick,
                            delta_world=list(delta_world),delta_armature=list(delta_armature),
                            rig_world_RAW=struct.pack('>16f',*(v for row in rig.matrix_world for v in row)).hex()))
                        target.translation+=delta_armature;heavy.matrix=target
                        heavy.rotation_quaternion=base['channels']['joint_24'][2];heavy.scale=base['channels']['joint_24'][1]
                        bpy.context.view_layer.update()
                local,global_,body=L.body_pose(gs,profile);detail=L.numeric_guard_details(base,local,body,rig,gs)
                new_carrier_offset=carrier_offset_model(gs,rig,namespace['glove_center']())
                carrier_error=max(abs(v)for v in(new_carrier_offset-old_carrier_offset))
                heavy_quaternion_words=struct.pack('>4f',*rig.pose.bones['joint_24'].rotation_quaternion).hex()
                expected_heavy_quaternion_words=struct.pack('>4f',*base['channels']['joint_24'][2]).hex()
                foot_error=max(L.matrix_error(body[i],foot_goals[i])for i in(18,23))
                root=max(L.matrix_error(local[n],base['local'][n])for n in('joint_00','TransN','XRotN','YRotN'))
                report['integer_rows'].append(dict(slot=slot,tick=tick,weight=weight,
                    desired_foot_world={str(i):L.I.matrix(m)for i,m in foot_goals.items()},foot_goal_error=foot_error,
                    root_common_error=root,guard_details=detail,hand_point_model=list(body[12]@catch_point),
                    heavy_origin_model=list(body[24].translation),actual_glove_centroid_model=list(gs.Ai@namespace['glove_center']()),
                    carrier_model_offset_before=list(old_carrier_offset),carrier_model_offset_after=list(new_carrier_offset),
                    carrier_model_offset_component_error=carrier_error,heavy_quaternion_RAW=heavy_quaternion_words))
                OWN.need(carrier_error<=EPS and heavy_quaternion_words==expected_heavy_quaternion_words,
                    'Frame-correct heavy carrier offset or original rotation changed')
                OWN.need(detail['physical_translation']['basis_location_words_exact']and detail['basis_scale_words_exact'],
                    'Physical location/scale words changed outside virtual pelvis1/heavy24')
                OWN.need(max(foot_error,root,detail['physical_translation']['error'],detail['physical_fixed_chain']['error'])<=EPS,
                    'Unchanged integer foot/root/direct-physical2e-5 guard failed')
                current_channels=channels(rig)
                if slot==SPECS[0][0]and tick==8:peak=current_channels
                poses.append(current_channels)
            action=bpy.data.actions.new(name);action.use_fake_user=True
            original=bpy.data.actions[owned[parent]['action']]
            for key in original.keys():action[key]=original[key]
            action['bomberman_native_slot']=slot;action['bomberman_unbound_owned56_step_study']=True
            gs.use(action)
            for tick,row in enumerate(poses):
                bpy.context.scene.frame_set(tick)
                for bone in rig.pose.bones:
                    bone.location,bone.scale,bone.rotation_quaternion=row[bone.name]
                    for prop in('location','rotation_quaternion','scale'):bone.keyframe_insert(prop,frame=tick,group=bone.name)
            for curve in L.A.curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            for marker in original.pose_markers:action.pose_markers.new(marker.name).frame=marker.frame
            variants[slot]=dict(action=name,parent=parent,duration=duration,record_sha256=L.A.digest(L.A.record(action)))
        OWN.need(len(bpy.data.actions)==58,'Exactly original56 plus two new Actions required')
        def audit_samples(stage):
            rows=[]
            for slot,parent,duration in SPECS:
                for quarter in range(duration*4+1):
                    t=quarter/4;base=sample(owned[parent]['action'],t)
                    baseline_carrier_offset=carrier_offset_model(gs,rig,namespace['glove_center']())
                    candidate=sample(variants[slot]['action'],t)
                    body=candidate['body'];detail=L.numeric_guard_details(base,candidate['local'],body,rig,gs)
                    OWN.need(detail['physical_translation']['basis_location_words_exact']and detail['basis_scale_words_exact']
                        and max(detail['physical_translation']['error'],detail['physical_fixed_chain']['error'])<=EPS,
                        'Quarter physical word/link guard failed')
                    quarter_glove=bpy.data.objects['hi_j12_piece006']
                    evaluated=quarter_glove.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
                    try:glove_world=sum((evaluated.matrix_world@v.co for v in mesh.vertices),Vector())/len(mesh.vertices)
                    finally:evaluated.to_mesh_clear()
                    carrier_delta=carrier_offset_model(gs,rig,glove_world)-baseline_carrier_offset
                    OWN.need(max(abs(v)for v in carrier_delta)<=2.,'Quarter source carrier interpolation exceeds original2-unit transport budget')
                    geometry=mesh_sample(gs,meshes,full_body=t.is_integer());floor=min(row['min'][1]for name,row in geometry.items()if not bpy.data.objects[name].get('bomberman_sprite'))
                    OWN.need(floor>=-2.,'Original2-unit solid-floor bound failed')
                    plant=None
                    if(slot==SPECS[0][0]and 6<=t<=15)or(slot==SPECS[1][0]and t<=3):
                        target=reference['body'][23].copy();target.translation+=Vector((0.,0.,40.))
                        plant=L.matrix_error(body[23],target)
                        OWN.need(plant<=2.,'Quarter planted-leading-foot matrix exceeds original2-unit budget')
                    row=dict(slot=slot,tick=t,world=[L.I.matrix(body[i])for i in range(25)],
                        local={n:L.I.matrix(m)for n,m in candidate['local'].items()},source_solid_min_y=floor,
                        planted_leading_foot_quarter_matrix_error=plant,carrier_model_offset_delta=list(carrier_delta),meshes=geometry)
                    rows.append(row)
            active=[row for row in rows if row['slot']==SPECS[0][0]and 8<=row['tick']<=11]
            OWN.need(len(active)==13 and all(row['world']==active[0]['world']and row['local']==active[0]['local']for row in active),
                'All25 active-quarter local/world plateau must remain exact')
            if stage=='keyed':
                for row in rows:saved_rows[row['slot'],row['tick']]=row
                report['quarter_rows']=rows
            else:
                OWN.need(all(row==saved_rows[row['slot'],row['tick']]for row in rows),'Saved58 full source sample readback differs')
                report['reload_sample_rows_exact']=len(rows)
            protect(stage)
        audit_samples('keyed')
        joins=[]
        pairs=(((variants[SPECS[0][0]]['action'],0),(owned[SPECS[0][1]]['action'],0)),
            ((variants[SPECS[0][0]]['action'],28),(owned[SPECS[0][1]]['action'],28)),
            ((variants[SPECS[1][0]]['action'],12),(owned[SPECS[1][1]]['action'],12)),
            ((variants[SPECS[0][0]]['action'],8),(variants[SPECS[0][0]]['action'],11)),
            ((variants[SPECS[0][0]]['action'],8),(variants[SPECS[1][0]]['action'],0)))
        for left,right in pairs:
            a,b=sample(*left)['body'],sample(*right)['body'];error=max(L.matrix_error(a[i],b[i])for i in range(25))
            joins.append(dict(left=left,right=right,error=error));OWN.need(error<=EPS,'All25 endpoint/plateau/Pull join failed')
        protect('before-save');candidate=out/'bomberman-owned-grab-step-source58.blend'
        bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        candidate_sha=sha(candidate.read_bytes());bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=L._GameSpace.make(L.REFERENCE)
        glove=bpy.data.objects['hi_j12_piece006']
        namespace.update(rig=rig,gs=gs,glove=glove)
        OWN.need(len(bpy.data.actions)==58 and all(L.A.digest(L.A.record(bpy.data.actions[v['action']]))==v['record_sha256']for v in variants.values()),
            'Saved58 new Action records differ')
        c0=bpy.data.collections['Costume 0'];meshes=[o for o in c0.all_objects if o.type=='MESH'and o.get('bomberman_source_object')]
        audit_samples('reload')
        report.update(passed=True,source_saved=True,candidate=str(candidate),candidate_sha256=candidate_sha,
            old56_Action_records=old,assets_sha256=asset_sha,material_ownership=owners,variants=variants,all25_joins=joins,
            original_complete_control=control,source_visual_or_DK_surface_clearance_accepted=False)
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        checks={};errors=[]
        for name,fn in(
            ('owned280_full_source_exact',lambda:dict(OWN.guard(source)['files'])==before),
            ('plan_exact',lambda:plan_path.read_bytes()==plan_raw),
            ('actual_native_surface_and_reference_evidence_exact',lambda:all(sha(p.read_bytes())==h for p,h in evidence.items())),
            ('helpers_exact',lambda:all(sha(Path(p).read_bytes())==h for p,h in helpers.items()))):
            try:checks[name]=bool(fn())
            except BaseException as error:checks[name]=False;errors.append(name+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values())and not errors)
        report['passed']=report['passed']and report['final_protection']['all_exact']
        (out/'source-step58-study.json').write_bytes(OWN.encode(report))
    OWN.need(report['passed'],'Source58 study protection failed')
    print(json.dumps(dict(passed=True,source_Actions=58,candidate_sha256=candidate_sha)))


if __name__=='__main__':main()
