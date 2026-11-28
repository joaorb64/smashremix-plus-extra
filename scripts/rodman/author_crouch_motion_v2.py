"""Append four source-only crouch/low-hand Actions to actual V5 source25.

No inherited pose import, native callback/binding/package edit or adoption.
Only the new takes get interpolation keys; all25 references remain exact.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Euler,Matrix,Quaternion,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import crouch_motion_data as D
from scripts.rodman import visual_contract as V
from scripts.rodman.author_kit import assets,action_record,curves,digest,sample,sha
from scripts.rodman.author_grounded_visual import apply,guide,solve
from scripts.rodman.kit_pose import guide_from_idle
from scripts.rodman.tilt_branch_export import export_action
from scripts.rodman.tilt_data import TILTS
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices

# Exact source/data/profile names from actual read-only witness636c771a.
EXPECTED_SOURCE_RIG_NAMES = ('root', 'pelvis', 'spine', 'shoulder.L', 'upper_arm.L', 'forearm.L', 'hand.L', 'neck', 'head', 'shoulder.R', 'upper_arm.R', 'forearm.R', 'hand.R', 'item_light', 'accessory', 'hip.L', 'thigh.L', 'shin.L', 'ankle.L', 'foot.L', 'hip.R', 'thigh.R', 'shin.R', 'ankle.R', 'foot.R', 'item_heavy')


def scene_state(rig):
    """Preserve visibility, rotation modes and custom branch/ownership metadata."""
    def plain(v):
        if hasattr(v,'to_dict'):return {k:plain(x)for k,x in v.to_dict().items()}
        if hasattr(v,'to_list'):return [plain(x)for x in v.to_list()]
        if isinstance(v,(list,tuple)):return [plain(x)for x in v]
        if isinstance(v,dict):return {k:plain(x)for k,x in v.items()}
        return v
    return dict(objects={o.name:dict(hide_render=o.hide_render,hide_viewport=o.hide_viewport,
        hide_get=o.hide_get(),properties={k:plain(o[k]) for k in o.keys()}) for o in bpy.data.objects},
        rotation_modes={b.name:b.rotation_mode for b in rig.pose.bones},
        scene_properties={k:plain(bpy.context.scene[k]) for k in bpy.context.scene.keys()})


def solve_hand(rig,idle,target,g):
    """Actual Rodman source-X elbow hinge and complete fixed-chain aim.

    Same measured hinge construction as the prior right-arm study. Its source
    rest frame is checked in native coordinates before use; no guessed pole.
    """
    upper,lower,hand=[rig.pose.bones[n+'.R']for n in ('upper_arm','forearm','hand')]
    start=upper.head.copy();a=(lower.head-upper.head).length;b=(hand.head-lower.head).length
    reference=g['upper_q'];upper.matrix=Matrix.LocRotScale(start,reference,(1,1,1));upper.location=(0,0,0);upper.scale=(1,1,1)
    lower.matrix_basis=idle[lower.name];hand.matrix_basis=idle[hand.name];bpy.context.view_layer.update()
    u=lower.head-upper.head;v=hand.head-lower.head;axis=(lower.matrix.to_quaternion()@Vector((1,0,0))).normalized()
    parallel=axis*v.dot(axis);perpendicular=v-parallel;aa=2*u.dot(perpendicular);bb=2*u.dot(axis.cross(v));constant=u.length_squared+v.length_squared+2*u.dot(parallel);radius=math.hypot(aa,bb);distance=(target-start).length
    if radius<1e-9 or not abs(a-b)+1e-6<distance<=a+b+5e-6:raise ValueError('Actual Rodman right hand target/hinge is degenerate or unreachable')
    ratio=(distance*distance-constant)/radius
    if not -1-2e-5<=ratio<=1+2e-5:raise ValueError('Low-hand target exceeds actual measured source hinge range')
    beta=math.atan2(bb,aa)+math.acos(max(-1.,min(1.,ratio)));beta=(beta+math.pi)%(2*math.pi)-math.pi
    if abs(beta)>math.radians(140):raise ValueError('Low-hand check exceeds prior140degree elbow flex bound')
    lower.matrix_basis=idle[lower.name]@Matrix.Rotation(beta,4,'X');bpy.context.view_layer.update();chain=hand.head-upper.head
    if chain.length<1e-6:raise ValueError('Degenerate actual Rodman low-hand chain')
    rotation=chain.normalized().rotation_difference((target-upper.head).normalized())@reference;upper.matrix=Matrix.LocRotScale(upper.head,rotation,(1,1,1));upper.location=(0,0,0);upper.scale=(1,1,1);bpy.context.view_layer.update()
    error=(hand.head-target).length;links=[abs((lower.head-upper.head).length-a),abs((hand.head-lower.head).length-b)]
    if error>5e-5 or max(links)>2e-5:raise ValueError('Measured low-hand fixed-chain solve missed original Rodman target/links')
    return dict(target_m=list(target),target_error_m=error,fixed_link_errors_m=links,source_hinge_angle_radians=beta,actual_native_hinge_axis=g['native_hinge_axis'],actual_source_hinge_axis=[1.,0.,0.],prior_pole_not_used=True)


def refine(profile,rig,action,slot,binary):
    """New-take quarters follow its unquantized integer native-local path.

    This is source interpolation authoring, not a packed-corner substitution.
    Source/packed surfaces, feet and shoulders still face the independent audit.
    """
    domain=D.changed(slot);joints=profile['joints'];C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted()
    bind=runtime_world_matrices(profile);rest=[rig.data.bones[j['name']].matrix_local.copy()for j in joints]
    def world(i):return C@rig.pose.bones[joints[i]['name']].matrix@rest[i].inverted()@Ci@bind[i]
    duration=D.TAKES[slot]['duration'];integers={t:sample(rig,action,t)for t in range(duration+1)};local={n:[]for n in domain}
    for t in integers:
        sample(rig,action,t)
        for j in joints:
            if j['name']not in domain:continue
            i=j['index'];parent=j['parent'];m=world(i)if parent is None else world(parent).inverted()@world(i)
            e=m.to_euler('XYZ',Euler(local[j['name']][-1][0],'XYZ'))if local[j['name']]else m.to_euler('XYZ')
            local[j['name']].append((list(e),list(m.translation)))
    pending=[]
    for q in range(1,duration*4):
        if q%4==0:continue
        t=q/4;left=math.floor(t);f=t-left;sample(rig,action,t);desired={};values={}
        for j in joints:
            i=j['index'];name=j['name'];parent=j['parent']
            if name in domain:
                a,b=local[name][left:left+2];e=[(1-f)*x+f*y for x,y in zip(a[0],b[0])];p=[(1-f)*x+f*y for x,y in zip(a[1],b[1])]
                m=Matrix.LocRotScale(p,Euler(e,'XYZ').to_quaternion(),j['bind_local']['scale']);desired[i]=m if parent is None else desired[parent]@m
                bone=rig.pose.bones[name];bone.matrix=Ci@desired[i]@bind[i].inverted()@C@rest[i]
                if i not in profile['authoring']['translation_joints']:bone.location=(0,0,0)
                bone.scale=(1,1,1);bpy.context.view_layer.update();basis=bone.matrix_basis
                values[name]=(list(basis.to_euler('XYZ',integers[left][name].to_euler('XYZ'))),list(bone.location))
            else:desired[i]=world(i)
        pending.append((t,values))
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];table={(c.data_path,c.array_index):c for c in curves(action)}
    for t,values in pending:
        for name,(e,p)in values.items():
            for prop,vector in [('rotation_euler',e)]+([('location',p)]if name=='pelvis'else []):
                for axis,value in enumerate(vector):table[(f'pose.bones["{name}"].{prop}',axis)].keyframe_points.insert(t,value,options={'FAST'}).interpolation='LINEAR'
    for curve in table.values():curve.update()
    action.update_tag();maximum=0.
    for t,wanted in integers.items():
        actual=sample(rig,action,t);maximum=max(maximum,max(abs(actual[n][r][c]-m[r][c])for n,m in wanted.items()for r in range(4)for c in range(4)))
    if maximum>2e-5 or export_action(profile,rig,action,loop=D.TAKES[slot]['loop'])[0]!=binary:raise ValueError('New source fractional interpolation changed its integer pose/packet')
    return dict(integer_basis_error=maximum,inserted_quarters=len(pending),native_integer_BIN_exact=True,source_surface_acceptance_pending=True)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,installed=False,source_only=True,source_saved=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        package=ROOT/'extra_characters/Rodman';V.guard(package);before=V.inventory(package);base=json.loads((a.base/'authoring.json').read_bytes());audit=json.loads((a.base/'audit-v1/source-native-tilt-audit.json').read_bytes());source=Path(base['candidate']);contract=json.loads(a.contract.read_bytes())
        if (sha(source),sha(a.base/'authoring.json'),sha(a.base/'audit-v1/source-native-tilt-audit.json'),sha(a.contract))!=(D.SOURCE25,D.AUTHOR25,D.AUDIT524,D.CONTRACT):raise ValueError('Exact actual positive V5 source25/strict524 and inherited negative contract required')
        if not base['pass_all']or not audit['pass_all']or audit['quarter_rows']!=524 or not contract['pass_all']or contract['source_or_crouch_pose_accepted']or base['canonical63_RAW']!=before:raise ValueError('Actual immutable current63 and independent positive524 required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(package/'profile.json')
        expected={**base['all21_reference_Actions'],**base['new4_Actions']};old={x.name:digest(action_record(x))for x in bpy.data.actions};old_assets=digest(assets(rig));state=scene_state(rig)
        if len(old)!=25 or old!=expected or old_assets!=base['original_source_assets_sha256']or len(rig.pose.bones)!=26 or len(rig.data.bones)!=26 or tuple(rig.pose.bones.keys())!=EXPECTED_SOURCE_RIG_NAMES or tuple(rig.data.bones.keys())!=EXPECTED_SOURCE_RIG_NAMES or len(profile['joints'])!=26 or tuple(j['name']for j in profile['joints'])!=EXPECTED_SOURCE_RIG_NAMES:raise ValueError('Exact measured26 source/data/profile bone names and all25 photographic references required')
        bindings=json.loads((package/'animation_sources.json').read_bytes())['bindings'];old_native={};base_tilts={s:sha(a.base/'animations'/(s+'.bin'))for s in TILTS}
        def preserved():
            if digest(assets(rig))!=old_assets or scene_state(rig)!=state or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in old.items()):raise ValueError('An original Action/asset/visibility/rig/branch contract changed')
            for s,row in bindings.items():
                data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
                if data!=(package/'animations'/(s+'.bin')).read_bytes():raise ValueError('Original12 native BIN changed: '+s)
                old_native[s]=sha(package/'animations'/(s+'.bin'))
            for s,row in TILTS.items():
                data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
                if data!=(a.base/'animations'/(s+'.bin')).read_bytes():raise ValueError('Existing V5 new tilt packet/branch changed: '+s)
        preserved();idle=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0);legs=guide(rig,idle);arms=guide_from_idle(rig,idle);span=sum(g['a']+g['b']for g in legs.values())/2;depth=span*D.DEPTH_FRACTION
        lower=rig.pose.bones['forearm.R'];joint=next(j for j in profile['joints']if j['name']==lower.name);native=runtime_world_matrices(profile)[joint['index']].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()@lower.bone.matrix_local;axis=(native.to_3x3()@Vector((1,0,0))).normalized();principal=max(range(3),key=lambda i:abs(axis[i]));unit=Vector((0,0,0));unit[principal]=1 if axis[principal]>=0 else -1
        if(axis-unit).length>2e-5:raise ValueError('Measure changed nonprincipal own right elbow frame before selecting source-X hinge')
        arms['arms']['R']['native_hinge_axis']=list(axis)
        reports={};construction=[];new={}
        def pose(slot,t):
            apply(rig,idle);w=D.crouch_weight(slot,t);details=[]
            if w:
                m=rig.pose.bones['pelvis'].matrix.copy();m.translation+=Vector((0,0,-depth*w));rig.pose.bones['pelvis'].matrix=m;bpy.context.view_layer.update();details=[solve(rig,s,legs[s])for s in ('L','R')]
            hand=None;h=D.hand_weight(t)if slot=='DOWN_TILT'else 0.
            if h:
                # Own Idle span direction -> low forward check at86% measured
                # reach. Both directions/radii are actual Rodman arm measures.
                g=arms['arms']['R'];first=g['offset'];length=(rig.pose.bones['forearm.R'].head-rig.pose.bones['upper_arm.R'].head).length+(rig.pose.bones['hand.R'].head-rig.pose.bones['forearm.R'].head).length
                last=Vector((.08,-.78,-.62)).normalized()*length*.86;swing=first.normalized().rotation_difference(last.normalized());direction=Quaternion().slerp(swing,h)@first.normalized();target=rig.pose.bones['upper_arm.R'].head+direction*(first.length*(1-h)+last.length*h)
                hand=solve_hand(rig,idle,target,g)
            fixed=max(abs(b.matrix_basis[r][c]-idle[b.name][r][c])for b in rig.pose.bones if b.name not in D.changed(slot)for r in range(4)for c in range(4))
            if fixed>2e-5:raise ValueError('Undeclared crouch/low-hand source basis changed')
            return dict(slot=slot,tick=t,crouch_weight=w,low_hand_weight=h,legs=details,hand=hand,maximum_unchanged_basis_error=fixed)
        (out/'animations').mkdir()
        for slot,row in D.TAKES.items():
            if row['action']in bpy.data.actions:raise ValueError('Append only; never overwrite an original take')
            poses=[]
            for tick in range(row['duration']+1):construction.append(pose(slot,tick));poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            action=bpy.data.actions.new(row['action']);action.use_fake_user=True;action['original_design']='Reversible first-pass defensive crouch / low physical hand check; gameplay tuning and binding pending';rig.animation_data.action=action;previous={}
            for tick,bases in enumerate(poses):
                bpy.context.scene.frame_set(tick)
                for b in rig.pose.bones:b.matrix_basis=bases[b.name]
                for j in profile['joints']:
                    if j['index']in profile['authoring']['immutable_joints']:continue
                    b=rig.pose.bones[j['name']];b.rotation_euler=b.matrix_basis.to_euler('XYZ',previous[b.name])if b.name in previous else b.matrix_basis.to_euler('XYZ');previous[b.name]=b.rotation_euler.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                    if j['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
            for c in curves(action):
                for key in c.keyframe_points:key.interpolation='LINEAR'
            for name,tick in row['markers'].items():action.pose_markers.new(name).frame=tick
            binary,report=export_action(profile,rig,action,loop=row['loop']);refinement=refine(profile,rig,action,slot,binary);path=out/'animations'/(slot+'.bin');path.write_bytes(binary);reports[slot]=dict(action=action.name,sha256=sha(path),report=report,refinement=refinement);new[action.name]=digest(action_record(action))
        if len(bpy.data.actions)!=29:raise ValueError('Exactly old25 plus four new takes required')
        preserved();apply(rig,idle);candidate=out/'rodman-crouch-low-hand.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);candidate_hash=sha(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig'];preserved()
        for slot,row in D.TAKES.items():
            if digest(action_record(bpy.data.actions[row['action']]))!=new[row['action']]or export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])[0]!=(out/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Saved/reloaded new source/native take differs')
        if V.inventory(package)!=before or sha(source)!=D.SOURCE25 or sha(candidate)!=candidate_hash:raise ValueError('Source-only pass changed protected source25/current63')
        result.update(pass_all=True,source_saved=True,candidate=str(candidate),candidate_sha256=candidate_hash,source_Actions=29,base_source_sha256=D.SOURCE25,base_author_sha256=D.AUTHOR25,base_audit_sha256=D.AUDIT524,contract_sha256=D.CONTRACT,qualified63_receipt_sha256=base['qualified63_receipt_sha256'],canonical63_RAW=before,all25_reference_Actions=old,new4_Actions=new,original_source_assets_sha256=old_assets,source_scene_state=state,all12_current_native_BINs_exact=old_native,all4_V5_tilt_BINs_exact=base_tilts,new_animation_reports=reports,source_integer_construction=construction,actual_leg_guides={s:dict(a=g['a'],b=g['b'],foot_target_m=list(g['target']),actual_straight_leg_basis_guide=g['actual_straight_leg_basis_guide'])for s,g in legs.items()},pelvis_drop_fraction_of_measured_leg_span=D.DEPTH_FRACTION,pelvis_drop_m=depth,helper_sha256=sha(__file__),data_sha256=sha(D.__file__),source_only_gate_pending='840 quarters, explicit9 joins, unchanged original11 regional envelopes, full source/packed front+side/timed review',native_flags_callbacks_bindings_damage_knockback_pending=True,inherited_crouch_299_jump_retained_as_negative=True,live_gameplay_verified=False)
        save();print(json.dumps(dict(pass_all=True,source_Actions=29,candidate_sha256=candidate_hash,quarters_and_full_movies_pending=True)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
