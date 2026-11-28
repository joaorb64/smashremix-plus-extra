"""Refine only measured arm-chain and first-air shin codec discrepancies.

Keep V7 mesh/rig, every original17 Action, every integer pose and all12 V7
native BINs exact. Four new active source takes align unquantized native-local
interpolation; their changed fractional source hand/world paths are reported.
"""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import shutil
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix, Euler

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman.author_visual_study import sha,inventory,apply_action
from scripts.rodman.author_kit import assets,action_record,digest,curves
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.zangief.pose_coverage import local

SLOTS={'PASS_GROUND','PASS_AIR','DUNK_GROUND','DUNK_AIR'}


def rotation(a,b):
    u,_,v=np.linalg.svd(a);a=u@v;u,_,v=np.linalg.svd(b);b=u@v
    return math.acos(float(np.clip((np.trace(a.T@b)-1)/2,-1,1)))


def transform(q,m):return q@m[:3,:3].T+m[:3,3]


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--export',dest='export_dir',type=Path,required=True)
    p.add_argument('--geometry',type=Path,required=True);p.add_argument('--measurement',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);prior,export_dir,geometry,out=[v.resolve() for v in (a.prior,a.export_dir,a.geometry,a.output)]
    a.measurement=a.measurement.resolve()
    if out.exists():raise FileExistsError('Preserve every measured codec attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,installed=False)
    def save():(out/'codec-author.json').write_text(json.dumps(result,indent=2)+'\n')
    try:
        author=json.loads((prior/'visual-study.json').read_bytes());exported=json.loads((export_dir/'model-report.json').read_bytes());audit=json.loads(geometry.read_bytes())
        if not author['pass_all'] or not exported['pass_all'] or exported['candidate_sha256']!=author['candidate_sha256'] or audit['source_sha256']!=author['candidate_sha256'] or audit['export_sha256']!=sha(export_dir/'model-report.json') or audit['pass_all'] or audit['quarter_rows']!=1780 or audit['clip_count']!=12 or audit['contact_violations'] or audit['maximum_grounded_absolute_sole']>2:
            raise ValueError('Exact complete1780 all-sole/contact-passed fractional-only V7 failure required')
        failures=audit['pose_violations']
        if len(failures)!=116 or {r['slot'] for r in failures}!=SLOTS or any(r['tick'].is_integer() for r in failures):raise ValueError('Actual116 fractional-only discrepancies in four pass/dunk clips required')
        before=inventory()
        if before!=author['canonical62_RAW'] or any(sha(export_dir/n)!=r['sha256'] for n,r in exported['files'].items()):raise ValueError('Canonical62 or actual V7 exported bytes changed')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(ROOT/'extra_characters/Rodman/profile.json')
        originals={x.name:digest(action_record(x)) for x in bpy.data.actions};original_assets=assets(rig)
        if originals!=author['all_source_Actions'] or len(originals)!=17:raise ValueError('Exact17 V7 original reference Actions required')
        C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();joints=profile['joints'];bind=runtime_world_matrices(profile)
        rest=[rig.data.bones[j['name']].matrix_local.copy() for j in joints];rest_inv=[m.inverted() for m in rest];names={j['name']:j['index'] for j in joints}
        size=audit['default_size_applied_once'];clouds={};all_clouds={}
        for obj in (o for o in bpy.context.scene.objects if o.type=='MESH'):
            for vertex in obj.data.vertices:
                weights=[g for g in vertex.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual rigid photo source ownership changed')
                owner=names[obj.vertex_groups[weights[0].group].name];q=bind[owner].inverted()@C@obj.matrix_world@vertex.co
                all_clouds.setdefault(owner,[]).append(list(q))
                if not obj.get('blitz_role'):clouds.setdefault(owner,[]).append([round(v) for v in q])
        clouds={i:np.asarray(q,float) for i,q in clouds.items()};all_clouds={i:np.asarray(q,float) for i,q in all_clouds.items()}
        def sample(name,tick):
            apply_action(rig,name,tick)
            values={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
            rig.animation_data.action=None
            return values
        def world(i):return C@rig.pose.bones[joints[i]['name']].matrix@rest_inv[i]@Ci@bind[i]
        measured=json.loads(a.measurement.read_bytes());affected={slot:set() for slot in SLOTS}
        if not measured['measurement_completed'] or measured['source_sha256']!=author['candidate_sha256'] or measured['geometry_sha256']!=sha(geometry) or measured['source_changed'] or len(measured['actual_rows'])!=612:
            raise ValueError('Exact completed612-row unchanged V8 source measurement required')
        for row in measured['actual_rows']:
            if row['prior_failed_pose']:
                affected[row['slot']].update(e['bone'] for e in row['local_rotation_failures'])
        expected={s:{'forearm.L','forearm.R','hand.L','hand.R'} for s in SLOTS}
        for s in ('DUNK_AIR','DUNK_GROUND'):expected[s].add('upper_arm.R')
        expected['DUNK_GROUND'].add('shin.L')
        shin_rows=[(r['slot'],r['tick']) for r in measured['actual_rows'] if any(e['bone']=='shin.L' for e in r['local_rotation_failures'])]
        if affected!=expected or shin_rows!=[('DUNK_GROUND',7.5)] or any(v>2 for v in measured['integer_TOTAL_maxima'].values()):
            raise ValueError('Actual measured joints/first-air shin domain differ from this narrow source correction')
        shutil.copyfile(a.measurement,out/'measurement.json')
        result.update(measurement_sha256=sha(out/'measurement.json'),measurement=measured['affected_source_bones'])
        active=copy.deepcopy(author['active_bindings']);new_actions={};deviations=[];maximum_integer=0.
        for slot in sorted(SLOTS):
            old=bpy.data.actions[active[slot]['action']];action=old.copy();action.name=old.name+'_NATIVE_COORD_V1';action.use_fake_user=True
            duration=round(old.frame_range[1]-old.frame_range[0]);changed=sorted(affected[slot],key=names.get);integers={tick:sample(old.name,tick) for tick in range(duration+1)}
            angles={name:[] for name in changed}
            for tick in integers:
                sample(old.name,tick)
                for name in changed:
                    i=names[name];m=world(joints[i]['parent']).inverted()@world(i);previous=angles[name][-1] if angles[name] else None
                    angles[name].append(m.to_euler('XYZ') if previous is None else m.to_euler('XYZ',previous))
            pending=[]
            for quarter in range(1,duration*4):
                if quarter%4==0:continue
                tick=quarter/4;left=math.floor(tick);f=tick-left;sample(old.name,tick);old_world=[np.asarray(world(i)) for i in range(26)];values={}
                for name in changed:
                    if name=='shin.L' and not 7<tick<8:continue
                    i=names[name];e=[(1-f)*x+f*y for x,y in zip(angles[name][left],angles[name][left+1])]
                    nl=Matrix.LocRotScale(joints[i]['bind_local']['translation'],Euler(e,'XYZ').to_quaternion(),joints[i]['bind_local']['scale'])
                    desired=world(joints[i]['parent'])@nl;bone=rig.pose.bones[name];bone.matrix=Ci@desired@bind[i].inverted()@C@rest[i];bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
                    values[name]=list(bone.matrix_basis.to_euler('XYZ',integers[left][name].to_euler('XYZ')))
                new_world=[np.asarray(world(i)) for i in range(26)]
                foot_deviation={side:float(np.linalg.norm(new_world[names['foot.'+side]][:3,3]-old_world[names['foot.'+side]][:3,3]))*size for side in ('L','R')}
                if not (slot=='DUNK_GROUND' and 7<tick<8) and max(foot_deviation.values())>.003:
                    raise ValueError('Measured source correction moved foot outside the declared first-air shin domain')
                deviations.append(dict(slot=slot,tick=tick,fractional_source_mesh_world_deviation_default=max(float(np.linalg.norm(transform(q,new_world[i])-transform(q,old_world[i]),axis=1).max())*size for i,q in all_clouds.items()),
                    hand_head_world_deviation_default={side:float(np.linalg.norm(new_world[names['hand.'+side]][:3,3]-old_world[names['hand.'+side]][:3,3]))*size for side in ('L','R')},
                    foot_head_world_deviation_default=foot_deviation,
                    actually_refined_bones=list(values)))
                pending.append((tick,values))
            rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];channels={(c.data_path,c.array_index):c for c in curves(action)}
            for tick,values in pending:
                for name,e in values.items():
                    for axis,value in enumerate(e):
                        key=channels[(f'pose.bones["{name}"].rotation_euler',axis)].keyframe_points.insert(tick,value,options={'FAST'});key.interpolation='LINEAR'
            for curve in channels.values():curve.update()
            action.update_tag()
            for tick,expected in integers.items():
                actual=sample(action.name,tick);error=max(abs(actual[n][r][c]-m[r][c]) for n,m in expected.items() for r in range(4) for c in range(4));maximum_integer=max(maximum_integer,error)
                if error>2e-5:raise ValueError('Source-only upper refinement changed an integer matrix')
            binary,_=export_action(profile,rig,action,loop=active[slot]['loop'])
            if binary!=(export_dir/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Source-only refinement changed actual V7 native BIN: '+slot)
            active[slot]['action']=action.name;new_actions[slot]=action.name
        if assets(rig)!=original_assets or {n:digest(action_record(bpy.data.actions[n])) for n in originals}!=originals or len(bpy.data.actions)!=21:raise ValueError('Fractional source correction changed original17 Actions/assets')
        candidate=out/'rodman-photo-codec-study.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        if assets(rig)!=original_assets or {n:digest(action_record(bpy.data.actions[n])) for n in originals}!=originals or len(bpy.data.actions)!=21:raise ValueError('Saved source lost original17 Actions/assets')
        for slot,binding in active.items():
            binary,_=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
            if binary!=(export_dir/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Saved21-Action scene changed one of12 V7 native clips')
        if inventory()!=before:raise ValueError('Source-only codec study changed canonical62')
        shutil.copyfile(prior/'grounding-author.json',out/'grounding-author.json')
        study=copy.deepcopy(author);study.update(candidate=str(candidate),candidate_sha256=sha(candidate),active_bindings=active,
            all_source_Actions={x.name:digest(action_record(x)) for x in bpy.data.actions},
            codec_refinement=dict(prior_source_sha256=author['candidate_sha256'],prior_author_sha256=sha(prior/'visual-study.json'),
                preserved17_reference_Actions=originals,new4_active_Actions=new_actions,all12_V7_native_BINs_exact=True,
                original_integer_matrices_exact=True,fractional_source_upper_hand_world_paths_changed_to_match_native=True,
                measured_arm_chain_and_first_air_shin_domain={s:sorted(v) for s,v in affected.items()},
                shin_L_refined_only_DUNK_GROUND_fractional7_to8=True,
                V7_upper_world_zero_claim_applies_only_to_V7=True,new_full1780_geometry_and_movies_pending=True))
        (out/'visual-study.json').write_text(json.dumps(study,indent=2)+'\n')
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=sha(candidate),prior_source_sha256=author['candidate_sha256'],
            all17_original_Actions=originals,all21_Actions=study['all_source_Actions'],original_assets_sha256=digest(original_assets),
            new_active_bindings=active,new4_actions=new_actions,maximum_integer_matrix_error=maximum_integer,
            all12_V7_native_BIN_sha256={slot:sha(export_dir/'animations'/(slot+'.bin')) for slot in active},
            preserved_grounding_author_sha256=sha(out/'grounding-author.json'),source_fractional_deviations=deviations,
            helper_sha256=sha(__file__),source_only=True,full1780_geometry_full_movies_and_native_acceptance_pending=True)
        save();print(json.dumps(dict(pass_all=True,source_Actions=21,all17_references_exact=True,all12_V7_BINs_exact=True,source=sha(candidate))))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception']);raise


if __name__=='__main__':main()
