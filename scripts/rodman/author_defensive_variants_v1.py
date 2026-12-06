"""Append four supported basketball defensive poses to saved source29.

No mesh/rig/source-reference edits. Existing own link solvers, interpolation,
and serializer are used; new posing is explicit and remains unbound.
"""
import argparse,json,math,os,sys,traceback
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if(p/'Pipfile').is_file())
sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT)]
import bpy
from mathutils import Matrix,Vector,Quaternion
import defensive_data_v1 as D
from scripts.rodman import visual_contract as V
from scripts.rodman.author_kit import assets,action_record,curves,digest,sample,sha
from scripts.rodman.author_grounded_visual import apply,guide,solve
from scripts.rodman.kit_pose import guide_from_idle,solve as solve_arm
from scripts.rodman.author_crouch_motion_v2 import scene_state,EXPECTED_SOURCE_RIG_NAMES
from scripts.rodman.tilt_branch_export import export_action
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from mathutils import Euler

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
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing coordinator sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve()
    D.guard_readiness(a.readiness)
    if not out.is_relative_to(ROOT/'artifacts/rodman')or out.exists():raise ValueError('Fresh Rodman artifact output required')
    out.mkdir(parents=True);result=dict(pass_all=False,source_only=True,installed=False,source_saved=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    try:
        package=ROOT/'extra_characters/Rodman';V.guard(package);before=V.inventory(package);parent=ROOT/D.PARENT
        required={'authoring.json':D.AUTHOR29,'audit-v1/source-native-crouch-audit.json':D.STRICT840,
                  'encoded-v1/root-full-visual-review-v1.json':D.VISUAL29,
                  'matched-native-export-v1/crouch-export.json':D.EXPORT20,
                  'matched-native-export-v1/crouch-proof-base.json':D.PROOF20}
        if any(sha(parent/k)!=v for k,v in required.items()):raise ValueError('Exact source29/strict840/full historical visual/matched20 evidence required')
        base=json.loads((parent/'authoring.json').read_bytes());proof=json.loads((parent/'matched-native-export-v1/crouch-proof-base.json').read_bytes());source=Path(base['candidate'])
        if sha(source)!=D.SOURCE29 or not base['pass_all']or base['source_Actions']!=29 or base['canonical63_RAW']!=before:raise ValueError('Actual saved29 and unchanged current63 required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(package/'profile.json')
        old={x.name:digest(action_record(x))for x in bpy.data.actions};old_assets=digest(assets(rig));state=scene_state(rig)
        if old!={**base['all25_reference_Actions'],**base['new4_Actions']}or len(old)!=29 or old!=proof['all29_Actions']or old_assets!=base['original_source_assets_sha256']or state!=base['source_scene_state']:raise ValueError('Exact old29 Actions/assets/visibility/source metadata required')
        if tuple(rig.pose.bones.keys())!=EXPECTED_SOURCE_RIG_NAMES or tuple(rig.data.bones.keys())!=EXPECTED_SOURCE_RIG_NAMES or tuple(j['name']for j in profile['joints'])!=EXPECTED_SOURCE_RIG_NAMES:raise ValueError('Exact measured26 source/data/profile names required')
        protected=proof['animations'];protected_raw={};(out/'protected20/animations').mkdir(parents=True);(out/'animations').mkdir();(out/'variants').mkdir()
        if len(protected)!=20:raise ValueError('Actual20 old clip identities required')
        for slot,row in protected.items():
            raw=(parent/'matched-native-export-v1/animations'/(slot+'.bin')).read_bytes()
            if sha(parent/'matched-native-export-v1/animations'/(slot+'.bin'))!=row['sha256']:raise ValueError('Old20 RAW hash mismatch '+slot)
            protected_raw[slot]=raw;(out/'protected20/animations'/(slot+'.bin')).write_bytes(raw)
        preserve_passes=[]
        def preserved(phase):
            if digest(assets(rig))!=old_assets or scene_state(rig)!=state or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in old.items()):raise ValueError('Protected old29 Action/asset/visibility/branch changed')
            for slot,row in protected.items():
                first,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop']);second,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
                if first!=second or first!=protected_raw[slot]:raise ValueError('Twice reproducible old20 source export changed '+slot)
            preserve_passes.append(phase)
        preserved('before_new_actions')
        bindings=json.loads((package/'animation_sources.json').read_bytes())['bindings'];idle=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0)
        legs=guide(rig,idle);arms=guide_from_idle(rig,idle);span=sum(g['a']+g['b']for g in legs.values())/2
        up=Vector((0,0,1));forward=Vector((0,-1,0));axis=up.cross(forward).normalized();pelvis_idle=rig.pose.bones['pelvis'].matrix.copy()
        guides={s:dict(a=g['a'],b=g['b'],foot_target_m=list(g['target']),foot_quaternion=list(g['foot_q']),actual_straight_leg_basis_guide=g['actual_straight_leg_basis_guide'])for s,g in legs.items()}
        armguides={s:dict(actual_Idle_pole_magnitude_m=g['actual_Idle_pole_magnitude_m'],authored_fallback_pole_used=g['authored_fallback_pole_used'])for s,g in arms['arms'].items()}
        reports={};construction=[];new={}
        def pose(slot,t):
            apply(rig,idle);w=D.crouch_weight(slot,t);h=D.hand_weight(t)if slot=='DOWN_TILT'else 0.;details=[];hands=[];lowering=0.;reach_rows=[]
            if w:
                pitch=math.radians(D.PELVIS_PITCH_DEGREES+D.ACTIVE_EXTRA_PITCH_DEGREES*h)*w
                m=Matrix.LocRotScale(pelvis_idle.translation,Quaternion(axis,pitch)@pelvis_idle.to_quaternion(),(1,1,1));rig.pose.bones['pelvis'].matrix=m;bpy.context.view_layer.update()
                # Closed-form desired flex from actual links; only visual pelvis Z changes.
                knee=math.radians(D.KNEE_FLEX_DEGREES+D.ACTIVE_EXTRA_KNEE_DEGREES*h)
                for side,g in legs.items():
                    delta=rig.pose.bones['thigh.'+side].head-g['target'];distance=delta.length
                    crouched=math.sqrt(g['a']**2+g['b']**2+2*g['a']*g['b']*math.cos(knee));desired=distance*(1-w)+crouched*w
                    square=desired*desired-delta.x*delta.x-delta.y*delta.y
                    if square<=0 or delta.z<=0:raise ValueError('Own leg geometry cannot support proposed defensive flex')
                    down=max(0.,delta.z-math.sqrt(square));lowering=max(lowering,down);reach_rows.append(dict(side=side,desired_distance_m=desired,required_lowering_m=down))
                if lowering>D.MAX_PELVIS_LOWER_FRACTION*span:raise ValueError('Proposed pelvis pose exceeds declared .30 own-leg span bound')
                m=rig.pose.bones['pelvis'].matrix.copy();m.translation-=up*lowering;rig.pose.bones['pelvis'].matrix=m;bpy.context.view_layer.update()
                details=[solve(rig,s,legs[s])for s in ('L','R')]
                spine=rig.pose.bones['spine'];spine.matrix=Matrix.LocRotScale(spine.head,Quaternion(axis,math.radians(D.SPINE_EXTRA_DEGREES+D.ACTIVE_EXTRA_PITCH_DEGREES*h)*w)@spine.matrix.to_quaternion(),(1,1,1));spine.location=(0,0,0);bpy.context.view_layer.update()
                for name,part in [('neck',.4),('head',.6)]:
                    bone=rig.pose.bones[name];bone.matrix=Matrix.LocRotScale(bone.head,Quaternion(axis,-math.radians(D.HEAD_COUNTER_DEGREES)*w*part)@bone.matrix.to_quaternion(),(1,1,1));bone.location=(0,0,0);bpy.context.view_layer.update()
                carry=spine.matrix.to_quaternion()@arms['spine'].inverted()
                for side in ('L','R'):
                    upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in ('upper_arm','forearm','hand')];aa=(lower.bone.head_local-upper.bone.head_local).length;bb=(hand.bone.head_local-lower.bone.head_local).length
                    outward=Vector((1 if upper.head.x>spine.head.x else -1,0,0))
                    guard=(outward*.4+forward*.85-up*.35).normalized()*(aa+bb)*.72
                    low=(outward*.1+forward*.60-up*.79).normalized()*(aa+bb)*.90
                    destination=guard.lerp(low,h)if side=='R'else guard
                    offset=arms['arms'][side]['offset'].lerp(destination,w);target=upper.head+carry@offset
                    row=solve_arm(rig,side,target,carry,arms['arms'][side]);errors=[abs((lower.head-upper.head).length-aa),abs((hand.head-lower.head).length-bb)]
                    if max(errors)>2e-5:raise ValueError('Own fixed arm links changed')
                    row['fixed_link_errors_m']=errors;hands.append(row)
            fixed=max(abs(b.matrix_basis[r][c]-idle[b.name][r][c])for b in rig.pose.bones if b.name not in D.changed(slot)for r in range(4)for c in range(4))
            if fixed>2e-5:raise ValueError('Undeclared root/hip/hand/compatibility source basis changed')
            return dict(slot=slot,tick=t,crouch_weight=w,low_hand_weight=h,pelvis_lowering_m=lowering,pelvis_lower_fraction=lowering/span,reach_construction=reach_rows,legs=details,arms=hands,maximum_unchanged_basis_error=fixed)
        for slot,row in D.TAKES.items():
            if row['action']in bpy.data.actions:raise ValueError('Append only new variants')
            poses=[]
            for tick in range(row['duration']+1):construction.append(pose(slot,tick));poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            action=bpy.data.actions.new(row['action']);action.use_fake_user=True;action['original_design']='Unbound defensive basketball body-pose refinement; same old crouch timing/markers; no gameplay adoption';rig.animation_data.action=action;previous={}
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
            keyed_error=0.
            for tick,wanted in enumerate(poses):
                observed=sample(rig,action,tick);keyed_error=max(keyed_error,max(abs(observed[n][r][c]-m[r][c])for n,m in wanted.items()for r in range(4)for c in range(4)))
            if keyed_error>2e-5:raise ValueError('Keyed new source differs from its own solved body pose')
            binary,report=export_action(profile,rig,action,loop=row['loop']);refinement=refine(profile,rig,action,slot,binary);refinement['integer_keyed_pose_error']=keyed_error
            active=out/'animations'/(slot+'.bin');active.write_bytes(binary);unique=out/'variants'/(row['action']+'.bin');unique.write_bytes(binary)
            reports[slot]=dict(action=action.name,sha256=sha(active),unique_file=str(unique),report=report,refinement=refinement);new[action.name]=digest(action_record(action))
        if len(bpy.data.actions)!=33:raise ValueError('Measured29 plus four appended Actions required')
        preserved('after_new_actions');apply(rig,idle);candidate=out/'rodman-defensive-crouch-source33.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);candidate_hash=sha(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig'];preserved('after_save_reload')
        for slot,row in D.TAKES.items():
            first,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop']);second,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if digest(action_record(bpy.data.actions[row['action']]))!=new[row['action']]or first!=second or first!=(out/'animations'/(slot+'.bin')).read_bytes():raise ValueError('New saved-source twice export differs '+slot)
        if V.inventory(package)!=before or sha(source)!=D.SOURCE29 or sha(candidate)!=candidate_hash:raise ValueError('Protected source29/current63 changed')
        active20={**{s:r for s,r in protected.items()if s not in D.TAKES},**{s:dict(action=r['action'],loop=r['loop'],sha256=reports[s]['sha256'])for s,r in D.TAKES.items()}}
        if len(active20)!=20:raise ValueError('Exactly old16 and four new active choices required')
        result.update(pass_all=True,source_saved=True,candidate=str(candidate),candidate_sha256=candidate_hash,source_Actions=33,base_source_sha256=D.SOURCE29,base_author_sha256=D.AUTHOR29,base_audit_sha256=D.STRICT840,canonical63_RAW=before,qualified63_receipt_sha256=base['qualified63_receipt_sha256'],all29_reference_Actions=old,new4_Actions=new,original_source_assets_sha256=old_assets,source_scene_state=state,protected20_native=protected,protected20_twice_export_passes=preserve_passes,all12_current_native_BINs_exact=base['all12_current_native_BINs_exact'],all4_V5_tilt_BINs_exact=base['all4_V5_tilt_BINs_exact'],new_animation_reports=reports,active20_selection=active20,unique_export_identities=24,source_integer_construction=construction,actual_leg_guides=guides,actual_arm_guides=armguides,maximum_pelvis_lowering_m=max(x['pelvis_lowering_m']for x in construction),body_pose_choice=dict(pelvis_vertical_only=True,pelvis_rotation_declared=True,root_TransN_FP_unchanged=True,body_domain=sorted(D.BODY_DOMAIN)),helper_sha256=sha(__file__),data_sha256=sha(D.__file__),full840_geometry_visual_native_binding_and_package_pending=True,live_gameplay_verified=False)
        save();print(json.dumps(dict(pass_all=True,source_Actions=33,active_native_choices=20,unique_exports=24,candidate_sha256=candidate_hash)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise
if __name__=='__main__':main()
