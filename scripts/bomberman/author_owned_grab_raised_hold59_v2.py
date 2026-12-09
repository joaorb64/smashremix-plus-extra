"""One appended raised two-hand Pull/held source acting study on actual58.

Source only. No capture frame, target pose, packet, runtime, ROM or canonical
package is changed. Root executes through the existing sole heavy lease.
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

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
site=ROOT/'.venv/Lib/site-packages'
if str(site) not in sys.path:sys.path.append(str(site))
import bpy
from mathutils import Matrix,Vector
from scripts.bomberman.owned58_source_guard_blender_v1 import load_guard
from scripts.bomberman import author_owned_grab_step58_v3 as TOOLS

OWN,GUARD_CONTEXT=load_guard()
L,H=TOOLS.L,TOOLS.H
SCHEMA='bomberman-owned58-private59-raised-bracing-Pull-source-study-v2'
PLAN=Path(__file__).with_name('grab_raised_hold59_source_plan_v2.json')
PLAN_SHA='23590def974c0aac0576ffb4481029e7883309b80415da97a194d7625fba7fe5'
ACTION='BOMBERMAN_GRAB_PULL_RAISED_HOLD_RESEARCH_V1'
SLOT='GRAB_PULL_RAISED_HOLD_RESEARCH_V1'
PARENT='GRAB_PULL_STEP_RESEARCH_V1'
EPS=2e-5
WRIST_GOAL_BUDGET=.001
GOALS={6:Vector((65.,155.,35.)),12:Vector((-65.,155.,35.))}
AUTHOR58_SHA='392a3d1fee4f1ff1f91b105b90c9f8d88f225e44f9efa6805930fb446e2125ec'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def words(values):return struct.pack('>'+str(len(values))+'f',*values).hex()


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('source-package','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole existing resource lease required')
    source,out=OWN.chain(a.source_package),OWN.chain(a.output,missing=True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own output required')
    for path in (source,ROOT/'extra_characters/Bomberman',PLAN.parent):
        OWN.need(not(out==path or out.is_relative_to(path) or path.is_relative_to(out)),'Output overlaps protected input')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact one-candidate source plan required')
    plan=json.loads(plan_raw);checked=OWN.guard_matched(source);before=dict(checked['files'])
    authority=checked['profile']['authority']
    OWN.need(sha(Path(TOOLS.__file__).read_bytes())==AUTHOR58_SHA,'Exact tested58 author utilities required')
    watched={ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({Path(__file__):sha(Path(__file__).read_bytes()),PLAN:PLAN_SHA})
    for name in GUARD_CONTEXT['source_SHA256']:watched[ROOT/name]=GUARD_CONTEXT['source_SHA256'][name]
    for path in TOOLS.HELPERS:watched[Path(path)]=sha(Path(path).read_bytes())
    OWN.need(all(sha(p.read_bytes())==h for p,h in watched.items()),'Frozen source/helper authority changed')
    out.mkdir();report=dict(schema=SCHEMA,passed=False,source_saved=False,installed=False,
        source58_scene_SHA256=OWN.SCENE_SHA,source_RAW={n:sha(v) for n,v in before.items()},
        source_Actions=58,candidate_Actions=59,plan_SHA256=PLAN_SHA,guard_context=GUARD_CONTEXT,
        candidate_count=1,no_angle_or_amplitude_sweep=True,integer_rows=[],quarter_rows=[],
        no_capture_frame_or_victim_or_packet_or_native_or_contact_approval=True)
    try:
        bpy.ops.wm.open_mainfile(filepath=str(source/OWN.SCENE),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=L._GameSpace.make(L.REFERENCE)
        OWN.need(gs is not None and gs.arm==rig and len(bpy.data.actions)==58,'Actual saved58 source required')
        OWN.need(words([v for row in rig.matrix_world for v in row])==words([v for row in Matrix.Identity(4) for v in row]),'Pinned source rig must retain identity object transform')
        profile=json.loads(before['profile.json']);owned=json.loads(before['animation_sources.json'])['owned']
        OWN.need(len(owned)==58 and owned[PARENT]['ticks']==12 and owned[PARENT]['flags']==0x10000001,'Actual Pull13/25 metadata differs')
        expected=dict(authority['old56_Action_records'])
        expected.update({v['action']:v['record_sha256'] for v in authority['variants'].values()})
        OWN.need(set(expected)==set(bpy.data.actions.keys()) and all(L.A.digest(L.A.record(bpy.data.actions[n]))==h for n,h in expected.items()),'Complete original58 records differ')
        control=authority['complete_original_control_context']
        H.restore_control_pose(gs,control)
        assets=L.I.asset_records(rig);asset_sha=L.A.digest(assets);owners=H.material_users()
        OWN.need(asset_sha==authority['assets_sha256'] and L.A.digest(owners)==L.A.digest(authority['material_ownership']),'Complete original assets/material ownership differ')
        c0=bpy.data.collections['Costume 0'];meshes=[o for o in c0.all_objects if o.type=='MESH' and o.get('bomberman_source_object')]
        observed_mesh_names=sorted(o.name for o in meshes)
        report['source_mesh_census']=dict(expected_names=plan['exact_source_mesh_names'],
            observed_names=observed_mesh_names,observed_count=len(meshes),
            authority=plan['mesh_census_authority'])
        OWN.need(observed_mesh_names==plan['exact_source_mesh_names'],
            'Exact protected16-name source58 mesh census differs: '+repr(observed_mesh_names))
        glove=bpy.data.objects['hi_j12_piece006']
        namespace,borrowed=TOOLS.solver_namespace(dict(rig=rig,gs=gs,profile=profile,report=report,glove=glove,EPS=EPS))
        report['borrowed_exact_IK_functions']=borrowed
        OWN.need(all(b.rotation_mode=='QUATERNION' for b in rig.pose.bones) and not any(not c.mute for b in rig.pose.bones for c in b.constraints),'Quaternion/unconstrained rig contract differs')
        def sample(action,t):
            H.restore_control_pose(gs,control);gs.use(bpy.data.actions[action])
            bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update()
            local,global_,body=L.body_pose(gs,profile)
            return dict(local=local,global_=global_,body=body,channels=TOOLS.channels(rig),
                basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones})
        def protect(stage):
            H.restore_control_pose(gs,control)
            OWN.need(all(L.A.digest(L.A.record(bpy.data.actions[n]))==h for n,h in expected.items()),'An original58 Action changed')
            now=L.I.asset_records(rig)
            if L.A.digest(now)!=asset_sha:
                report.setdefault('asset_differences',{})[stage]=H.asset_leaf_differences(assets,now)
                raise ValueError('Complete original assets differ: '+stage)
            OWN.need(H.material_users()==owners,'Live material ownership/retention changed')
            report.setdefault('complete_control_asset_checks',[]).append(stage)
        def physical(base,local,body):
            detail=L.numeric_guard_details(base,local,body,rig,gs)
            all_location_scale_words=all(words(b.location)==words(base['channels'][b.name][0]) and words(b.scale)==words(base['channels'][b.name][1]) for b in rig.pose.bones)
            root=max(L.matrix_error(local[n],base['local'][n]) for n in ('joint_00','joint_01','joint_24','TransN','XRotN','YRotN'))
            feet=max(L.matrix_error(body[i],base['body'][i]) for i in (18,23))
            OWN.need(all_location_scale_words and detail['physical_translation']['basis_location_words_exact'] and detail['basis_scale_words_exact'],'Physical source T/S words changed')
            OWN.need(max(root,feet,detail['physical_translation']['error'],detail['physical_fixed_chain']['error'])<=EPS,'Unchanged2e-5 physical/root/feet guard failed')
            return dict(all_location_scale_words_exact=all_location_scale_words,root_pelvis_heavy_common_error=root,foot_matrix_error=feet,detail=detail)
        original=bpy.data.actions[owned[PARENT]['action']];original_name=original.name
        OWN.need(ACTION not in bpy.data.actions,'Append-only research Action required')
        poses=[]
        for tick in range(13):
            report['active_construction']=dict(tick=tick)
            base=sample(original_name,tick);namespace['restore_channels'](base['channels'])
            helmet_objects=[bpy.data.objects[n] for n in ('hi_j08_piece001','hi_j08_piece002')]
            old_helmet=TOOLS.mesh_sample(gs,helmet_objects)
            old_points=[Vector(p) for m in old_helmet.values() for p in m['vertices']]
            old_centroid=sum(old_points,Vector())/len(old_points)
            u=tick/12.;weight=u*u*(3.-2.*u);rotation=Matrix.Rotation(math.radians(-15.*weight),4,'X')
            common=base['global_']['joint_00']@base['body'][0].inverted()
            if weight:
                target=base['body'][2].copy();target3=rotation.to_3x3()@target.to_3x3()
                for r in range(3):
                    for c in range(3):target[r][c]=target3[r][c]
                namespace['set_body'](2,target,base,common)
                for shoulder,elbow,wrist in ((4,5,6),(10,11,12)):
                    pole=rotation.to_3x3()@L.pole_of(*(base['body'][i].translation for i in (shoulder,elbow,wrist)))
                    goal=base['body'][wrist].translation.lerp(GOALS[wrist],weight)
                    namespace['solve_chain'](shoulder,elbow,wrist,goal,base,common,pole)
            local,global_,body=L.body_pose(gs,profile);guard=physical(base,local,body)
            wrist_error=max((body[j].translation-base['body'][j].translation.lerp(GOALS[j],weight)).length for j in GOALS)
            OWN.need(wrist_error<=WRIST_GOAL_BUDGET,'Actual evaluated wrist misses declared IK goal')
            new_helmet=TOOLS.mesh_sample(gs,helmet_objects)
            new_points=[Vector(p) for m in new_helmet.values() for p in m['vertices']]
            centroid_delta=sum(new_points,Vector())/len(new_points)-old_centroid
            if tick==12:OWN.need(centroid_delta.z<0.,'Declared torso lean did not move the actual helmet backward; no automatic sign flip')
            row=dict(tick=tick,weight=weight,model_X_torso_degrees=-15.*weight,
                wrist_goal_error=wrist_error,predeclared_wrist_goal_budget=WRIST_GOAL_BUDGET,
                actual_solid_helmet_centroid_delta=list(centroid_delta),
                wrists={str(j):list(body[j].translation) for j in GOALS},guard=guard)
            report['integer_rows'].append(row);poses.append(TOOLS.channels(rig))
        action=bpy.data.actions.new(ACTION);action.use_fake_user=True
        for key in original.keys():action[key]=original[key]
        action['bomberman_native_slot']=SLOT;action['bomberman_unbound_raised_hold59_study']=True
        gs.use(action)
        for tick,channels in enumerate(poses):
            bpy.context.scene.frame_set(tick)
            for bone in rig.pose.bones:
                bone.location,bone.scale,bone.rotation_quaternion=channels[bone.name]
                for prop in ('location','rotation_quaternion','scale'):bone.keyframe_insert(prop,frame=tick,group=bone.name)
        for curve in L.A.curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        for marker in original.pose_markers:action.pose_markers.new(marker.name).frame=marker.frame
        record_sha=L.A.digest(L.A.record(action));saved={}
        def audit(stage):
            rows=[]
            for n in range(49):
                t=n/4.;base=sample(original_name,t);candidate=sample(ACTION,t)
                guard=physical(base,candidate['local'],candidate['body'])
                geometry=TOOLS.mesh_sample(gs,meshes,full_body=t.is_integer())
                floor=min(v['min'][1] for name,v in geometry.items() if not bpy.data.objects[name].get('bomberman_sprite'))
                OWN.need(floor>=-2.,'Original2-unit source solid-floor bound failed')
                row=dict(slot=SLOT,tick=t,world=[L.I.matrix(candidate['body'][i]) for i in range(25)],
                    local={name:L.I.matrix(m) for name,m in candidate['local'].items()},source_solid_min_y=floor,guard=guard,meshes=geometry)
                if stage=='keyed':saved[t]=row
                else:OWN.need(row==saved[t],'Saved59 full source sample differs')
                rows.append(row)
            for t in (13.,16.,20.):
                base=sample(original_name,12.);held=sample(ACTION,t);end=sample(ACTION,12.)
                OWN.need(all(L.matrix_error(held['body'][i],end['body'][i])<=EPS for i in range(25)),'Held suffix does not retain full endpoint')
                physical(base,held['local'],held['body'])
            a,b=sample(original_name,0.),sample(ACTION,0.)
            join=max(L.matrix_error(a['body'][i],b['body'][i]) for i in range(25))
            OWN.need(join<=EPS,'Existing Catch/Pull0 all25 join changed')
            if stage=='keyed':report['quarter_rows']=rows;report['Pull0_join_error']=join
            else:report['reload_sample_rows_exact']=len(rows)
            protect(stage)
        audit('keyed');protect('before-save')
        candidate_path=out/'bomberman-raised-hold-source59.blend'
        bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate_path),relative_remap=False)
        candidate_sha=sha(candidate_path.read_bytes());bpy.ops.wm.open_mainfile(filepath=str(candidate_path),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=L._GameSpace.make(L.REFERENCE);glove=bpy.data.objects['hi_j12_piece006']
        namespace.update(rig=rig,gs=gs,glove=glove)
        OWN.need(len(bpy.data.actions)==59 and L.A.digest(L.A.record(bpy.data.actions[ACTION]))==record_sha,'Saved59 Action count/record differs')
        c0=bpy.data.collections['Costume 0'];meshes=[o for o in c0.all_objects if o.type=='MESH' and o.get('bomberman_source_object')]
        audit('reload')
        report.update(passed=True,source_saved=True,candidate=str(candidate_path),candidate_SHA256=candidate_sha,
            new_Action=ACTION,new_Action_record_SHA256=record_sha,old58_Action_records=expected,
            assets_SHA256=asset_sha,material_ownership=owners,complete_original_control=control,
            held_suffix_clocks=[13,16,20],source_visual_or_contact_or_frame_accepted=False,
            limits=['New owner acting pose only; hidden24/game28 remains the current unselected track. It is not claimed to follow the new glove or to be a valid native grasp.',
                'No target carrier, Y, facing, scale, radius, push, collision result or runtime is changed. A full shared capture frame and any new captured-body role remain separate source/native design work.',
                'Source geometry/poses are for immediate natural-posture/own helmet-glove-knob and foot review, before packet work.'])
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        checks={};errors={}
        for name,fn in (
            ('actual284_whole_source_exact',lambda:dict(OWN.guard_matched(source)['files'])==before),
            ('plan_exact',lambda:PLAN.read_bytes()==plan_raw),
            ('helpers_and_evidence_exact',lambda:all(sha(p.read_bytes())==h for p,h in watched.items()))):
            try:checks[name]=bool(fn())
            except BaseException:checks[name]=False;errors[name]=traceback.format_exc()
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values()) and not errors)
        report['passed']=report['passed'] and report['final_protection']['all_exact']
        (out/'raised-hold59-source-study.json').write_bytes(OWN.encode(report))
    OWN.need(report['passed'],'Source59 protection failed')
    print(json.dumps(dict(passed=True,source_Actions=59,candidate_SHA256=candidate_sha)))


if __name__=='__main__':main()
