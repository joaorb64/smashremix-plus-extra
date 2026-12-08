"""Read-only selected saved-scene elbow endpoints and once-carried plane checks."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def endpoint_metrics(shoulder,elbow,wrist,forearm_head,upper_tail,forearm_tail,up,outward,forward):
    values=(shoulder,elbow,wrist,forearm_head,upper_tail,forearm_tail,up,outward,forward)
    if any(not isinstance(v,tuple)or len(v)!=3 or any(isinstance(x,bool)or not isinstance(x,(int,float))or not math.isfinite(x)for x in v)for v in values):raise ValueError('Finite tuple3 coordinates required')
    sub=lambda a,b:tuple(x-y for x,y in zip(a,b))
    dot=lambda a,b:sum(x*y for x,y in zip(a,b))
    length=lambda a:math.sqrt(dot(a,a))
    axes=(up,outward,forward)
    if any(abs(dot(a,a)-1)>1e-6 for a in axes)or any(abs(dot(axes[i],axes[j]))>1e-6 for i in range(3)for j in range(i)):raise ValueError('Cached Idle axes must be unit and orthogonal')
    def project(v):return dict(height=dot(v,up),lateral=dot(v,outward),forward=dot(v,forward))
    a,b=sub(forearm_head,shoulder),sub(wrist,forearm_head)
    cross=(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]);la,lb,lc=length(a),length(b),length(cross)
    sine=lc/(la*lb)if la*lb else None
    state='degenerate'if sine is None else('nearstraight'if dot(a,b)>=0 else'nearfolded')if sine<=1e-6 else'bent'
    return dict(elbow_from_shoulder=project(sub(elbow,shoulder)),elbow_from_wrist=project(sub(elbow,wrist)),joint_head_link_lengths=[la,lb],elbow_landmark_to_forearm_head=length(sub(elbow,forearm_head)),upper_tail_to_forearm_head_gap=length(sub(upper_tail,forearm_head)),forearm_tail_to_wrist_gap=length(sub(forearm_tail,wrist)),joint_head_plane=dict(state=state,normal=[x/lc for x in cross]if state=='bent'else None,sine=sine,near_collinear_sine_limit=1e-6))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in('previous-author','current-author'):p.add_argument('--'+name,type=Path,required=True);p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.output.exists():raise ValueError('Fresh endpoint witness required')
    import bpy
    from mathutils import Vector
    from scripts.rodman.author_kit import sample
    from scripts.rodman.kit_pose import guide_from_idle
    from scripts.rodman.crouch_motion_data import crouch_weight,hand_weight
    from scripts.rodman.lower_elbow_guide_v4 import lower_defensive_guide as previous_guide
    from scripts.rodman.lower_elbow_guide_v5 import lower_defensive_guide as current_guide
    from scripts.rodman.visual_contract import inventory
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    package=ROOT/'extra_characters/Rodman';before=inventory(package);bindings=json.loads((package/'animation_sources.json').read_bytes())['bindings'];cases=[]
    samples=[('CROUCH_DOWN',0),('CROUCH_DOWN',3),('CROUCH_DOWN',4),('CROUCH_DOWN',8),('CROUCH_WAIT',0),('DOWN_TILT',10),('CROUCH_UP',5),('CROUCH_UP',10)]
    for name,author_path,wanted,guide_fn in [('previous',a.previous_author,a.previous_author_sha256,previous_guide),('current',a.current_author,a.current_author_sha256,current_guide)]:
        author=json.loads(author_path.read_bytes());source=Path(author['candidate'])
        if sha(author_path)!=wanted or not author['pass_all']or author['source_Actions']!=33 or sha(source)!=author['candidate_sha256']or author['canonical63_RAW']!=before:raise ValueError('Actual saved source33/current63 identity required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];idle=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0);guides=guide_from_idle(rig,idle)
        up,forward=Vector((0,0,1)),Vector((0,-1,0));outward={side:Vector((1 if rig.pose.bones['upper_arm.'+side].head.x>rig.pose.bones['spine'].head.x else-1,0,0))for side in('L','R')};rows=[]
        for slot,tick in samples:
            action=author['new_animation_reports'][slot]['action'];sample(rig,bpy.data.actions[action],tick);carry=rig.pose.bones['spine'].matrix.to_quaternion()@guides['spine'].inverted()
            for side in('L','R'):
                upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')];shoulder,elbow,wrist=[v.copy()for v in(upper.head,lower.head,hand.head)]
                values=[tuple(float(x)for x in v)for v in(shoulder,elbow,wrist,lower.head,upper.tail,lower.tail,up,outward[side],forward)]
                row=dict(slot=slot,tick=tick,side=side,shoulder=list(shoulder),elbow=list(elbow),wrist=list(wrist),metrics=endpoint_metrics(*values))
                if crouch_weight(slot,tick)>0 and row['metrics']['joint_head_plane']['state']=='bent':
                    if name=='current':
                        aa=(lower.bone.head_local-upper.bone.head_local).length;bb=(hand.bone.head_local-lower.bone.head_local).length;w=crouch_weight(slot,tick);h=hand_weight(tick)if slot=='DOWN_TILT'else 0.
                        guard=(outward[side]*.4+forward*.85-up*.35).normalized()*(aa+bb)*.72;low=(outward[side]*.1+forward*.60-up*.79).normalized()*(aa+bb)*.90
                        destination=guard.lerp(low,h)if side=='R'else guard;offset=guides['arms'][side]['offset'].lerp(destination,w)
                        edited=guide_fn(guides['arms'][side],outward[side],forward,up,w,aa,bb,offset,destination)
                    else:edited=guide_fn(guides['arms'][side],outward[side],forward,up,crouch_weight(slot,tick))
                    pole=carry@edited['pole'];direction=(wrist-shoulder).normalized();projected=pole-direction*pole.dot(direction)
                    aa=(lower.bone.head_local-upper.bone.head_local).length;bb=(hand.bone.head_local-lower.bone.head_local).length;distance=(wrist-shoulder).length;along=(aa*aa-bb*bb+distance*distance)/(2*distance);height=math.sqrt(max(0,aa*aa-along*along));expected=shoulder+direction*along+projected.normalized()*height
                    error=(expected-elbow).length
                    if error>5e-5:raise ValueError('Saved elbow does not match the once-carried fixed-link solution')
                    row['once_carried_elbow_error_m']=error;row['pole_length_error_m']=abs(pole.length-guides['arms'][side]['pole'].length)
                rows.append(row)
        cases.append(dict(name=name,source_sha256=sha(source),authoring_sha256=wanted,rows=rows))
    comparisons=[]
    for old,new in zip(cases[0]['rows'],cases[1]['rows']):
        if(old['slot'],old['tick'],old['side'])!=(new['slot'],new['tick'],new['side']):raise ValueError('Mismatched endpoint subjects')
        d={key:math.dist(old[key],new[key])for key in('shoulder','wrist')}
        if max(d.values())>5e-5:raise ValueError('Changing elbow plane moved protected shoulder/wrist target')
        comparisons.append(dict(slot=new['slot'],tick=new['tick'],side=new['side'],displacement_m=d))
    if inventory(package)!=before:raise ValueError('Read-only endpoint witness changed canonical63')
    report=dict(passed=True,units='author metres',cases=cases,comparisons=comparisons,source_saved=False,visual_or_native_or_install_accepted=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,selected_endpoint_rows=sum(len(c['rows'])for c in cases),protected_target_tolerance_m=5e-5,visual_accepted=False)),flush=True)


if __name__=='__main__':main()
