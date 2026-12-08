"""Read-only saved quarter-pose wrists against the declared construction target."""
import argparse,hashlib,json,math,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for n in('previous-author','current-author'):p.add_argument('--'+n,type=Path,required=True);p.add_argument('--'+n+'-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.output.exists():raise ValueError('Fresh source wrist diagnostic required')
    import bpy
    from mathutils import Vector
    from scripts.rodman.author_kit import sample
    from scripts.rodman.kit_pose import guide_from_idle
    from scripts.rodman.crouch_motion_data import crouch_weight
    from scripts.rodman.visual_contract import inventory
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();package=ROOT/'extra_characters/Rodman';before=inventory(package);bindings=json.loads((package/'animation_sources.json').read_bytes())['bindings'];cases=[];reference_bodies={}
    for name,author,wanted in[('previous',a.previous_author,a.previous_author_sha256),('current',a.current_author,a.current_author_sha256)]:
        j=json.loads(author.read_bytes());source=Path(j['candidate'])
        if sha(author)!=wanted or not j['pass_all']or j['source_Actions']!=33 or sha(source)!=j['candidate_sha256']or j['canonical63_RAW']!=before:raise ValueError('Exact actual source33/current63 required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];idle=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0);guides=guide_from_idle(rig,idle);up,forward=Vector((0,0,1)),Vector((0,-1,0));outward={s:Vector((1 if rig.pose.bones['upper_arm.'+s].head.x>rig.pose.bones['spine'].head.x else-1,0,0))for s in('L','R')};rows=[]
        spans={}
        for s in('L','R'):
            upper,lower,hand=[rig.pose.bones[n+'.'+s]for n in('upper_arm','forearm','hand')];spans[s]=(lower.bone.head_local-upper.bone.head_local).length+(hand.bone.head_local-lower.bone.head_local).length
        for slot,duration in[('CROUCH_DOWN',8),('CROUCH_UP',10)]:
            action=bpy.data.actions[j['new_animation_reports'][slot]['action']]
            for q in range(duration*4+1):
                t=q/4;sample(rig,action,t);carry=rig.pose.bones['spine'].matrix.to_quaternion()@guides['spine'].inverted();w=crouch_weight(slot,t)
                for s in('L','R'):
                    shoulder=rig.pose.bones['upper_arm.'+s].head.copy();wrist=rig.pose.bones['hand.'+s].head.copy();body=tuple(float(rig.pose.bones['spine'].matrix[i][k])for i in range(4)for k in range(4));key=(slot,t,s)
                    if name=='previous':reference_bodies[key]=dict(shoulder=shoulder.copy(),carry=carry.copy(),body=body,wrist=wrist.copy(),idle_offset=guides['arms'][s]['offset'].copy())
                    ref=reference_bodies[key]
                    if tuple(shoulder)!=tuple(ref['shoulder'])or body!=ref['body']or tuple(guides['arms'][s]['offset'])!=tuple(ref['idle_offset']):raise ValueError('Protected actual shoulder/spine/Idle offset drift; no absorbed body reference')
                    guard=(outward[s]*.4+forward*.85-up*.35).normalized()*spans[s]*.72;offset=ref['idle_offset'].lerp(guard,w);target=ref['shoulder']+ref['carry']@offset;delta=wrist-target;error=delta.length
                    if not math.isfinite(error)or(q%4==0 and error>5e-5):raise ValueError('Integer authored wrist moved from unchanged construction target')
                    rows.append(dict(slot=slot,tick=t,side=s,w=w,target=list(target),actual_wrist=list(wrist),error_m=error,error_vector_m=list(delta),previous_wrist_difference_m=(wrist-ref['wrist']).length,body_reference_exact=True,integer_pose=q%4==0))
        if len(rows)!=148:raise ValueError('Every saved Down/Up quarter/arm required')
        cases.append(dict(name=name,source_sha256=sha(source),author_sha256=wanted,rows=rows,maximum_quarter_error=max(rows,key=lambda x:x['error_m']),maximum_integer_error=max(x['error_m']for x in rows if x['integer_pose'])))
    if inventory(package)!=before:raise ValueError('Read-only diagnostic changed current63')
    report=dict(passed=True,cases=cases,source_only=True,reference='Original constructor target formula at declared w with protected sampled body; actual shoulder/spine/Idle offset exact between subjects, previous body used for both. Fractional Euler interpolation not asserted to follow exact IK',fractional_error_diagnostic_only=True,existing_integer_tolerance_m=5e-5,visual_native_or_install_accepted=False,source_saved=False,canonical_changed=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,rows=296,integer_target_tolerance_m=5e-5,fractional_acceptance=False)))

if __name__=='__main__':main()
