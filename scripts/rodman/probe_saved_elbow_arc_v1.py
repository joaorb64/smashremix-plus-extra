"""Compare saved defensive source arcs and exact full-weight domains, read-only."""
import argparse,hashlib,json,math,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def scalar_stats(rows,key):
    values=[r[key]for r in rows]
    if not all(math.isfinite(v)for v in values):raise ValueError('Nonfinite actual saved metric')
    def at(i):return dict(tick=rows[i]['tick'],weight=rows[i]['w'],value=values[i])
    travel=sum(abs(b-a)for a,b in zip(values,values[1:]));net=values[-1]-values[0]
    return dict(min=at(min(range(len(values)),key=values.__getitem__)),max=at(max(range(len(values)),key=values.__getitem__)),total_variation=travel,backtracking_travel=max(0.,travel-abs(net))/2)

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Sole existing outer lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for n in('previous-author','current-author'):p.add_argument('--'+n,type=Path,required=True);p.add_argument('--'+n+'-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.output.exists():raise ValueError('Fresh saved-arc report required')
    import bpy
    from mathutils import Vector
    from scripts.rodman.author_kit import sample
    from scripts.rodman.crouch_motion_data import TAKES,crouch_weight
    from scripts.rodman.visual_contract import inventory
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    package=ROOT/'extra_characters/Rodman';before=inventory(package);subjects=[];poses={};traces={};arc=[]
    for name,author,wanted in[('previous',a.previous_author,a.previous_author_sha256),('current',a.current_author,a.current_author_sha256)]:
        j=json.loads(author.read_bytes());source=Path(j['candidate'])
        if sha(author)!=wanted or not j['pass_all']or j['source_Actions']!=33 or j['canonical63_RAW']!=before or sha(source)!=j['candidate_sha256']:raise ValueError('Actual source33/current63 identity required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];rows=[];pose={};trace={};count=0
        idle_name=json.loads((package/'animation_sources.json').read_bytes())['bindings']['IDLE']['action'];sample(rig,bpy.data.actions[idle_name],0);outwards={side:Vector((1 if rig.pose.bones['upper_arm.'+side].head.x>rig.pose.bones['spine'].head.x else-1,0,0))for side in('L','R')}
        for slot,take in TAKES.items():
            action=bpy.data.actions[j['new_animation_reports'][slot]['action']]
            for q in range(take['duration']*4+1):
                tick=q/4;bases=sample(rig,action,tick);count+=1
                if slot in('CROUCH_WAIT','DOWN_TILT'):pose[(slot,tick)]={n:tuple(float(m[i][k])for i in range(4)for k in range(4))for n,m in bases.items()}
                else:
                    for side in('L','R'):
                        s,e,w=[rig.pose.bones[n+'.'+side].head.copy()for n in('upper_arm','forearm','hand')];outward=outwards[side];reach=w-s;length=reach.length
                        if length<=1e-12:raise ValueError('Degenerate actual saved arm span')
                        relative=e-s;perp=relative-reach*(relative.dot(reach)/(length*length));row=dict(slot=slot,tick=tick,w=crouch_weight(slot,tick),side=side,shoulder=list(s),elbow=list(e),wrist=list(w),height=(e-s).z,lateral=(e-s).dot(outward),wrist_height=(e-w).z,bend_height=perp.length)
                        rows.append(row);trace[(slot,tick,side)]=row
        if count!=840:raise ValueError('Complete actual saved840 domains required')
        groups=[]
        for slot in('CROUCH_DOWN','CROUCH_UP'):
            for side in('L','R'):
                rr=[x for x in rows if x['slot']==slot and x['side']==side];rr.sort(key=lambda x:x['tick'])
                if any(y['tick']-x['tick']!=.25 for x,y in zip(rr,rr[1:])):raise ValueError('Missing quarter tick')
                zero,one=(rr[0],rr[-1])if rr[0]['w']==0 else(rr[-1],rr[0]);ex=[]
                for x in rr:ex.append(dict(tick=x['tick'],w=x['w'],**{k:x[k]-((1-x['w'])*zero[k]+x['w']*one[k])for k in('height','lateral','wrist_height','bend_height')}))
                adjacent=[dict(from_tick=x['tick'],tick=y['tick'],absolute_elbow_displacement=math.dist(x['elbow'],y['elbow']))for x,y in zip(rr,rr[1:])]
                groups.append(dict(slot=slot,side=side,samples=len(rr),metrics={k:scalar_stats(rr,k)for k in('height','lateral','wrist_height','bend_height')},endpoint_interpolation_excess={k:scalar_stats(ex,k)for k in('height','lateral','wrist_height','bend_height')},peak_adjacent=max(adjacent,key=lambda x:x['absolute_elbow_displacement'])))
        subjects.append(dict(name=name,author_SHA256=wanted,source_SHA256=sha(source),quarter_samples=840,arc_rows=rows,groups=groups));poses[name]=pose;traces[name]=trace
    maximum=0.
    if poses['previous'].keys()!=poses['current'].keys():raise ValueError('Mismatched full-weight domains')
    for key,old in poses['previous'].items():
        new=poses['current'][key]
        if old.keys()!=new.keys():raise ValueError('Mismatched source rig')
        maximum=max(maximum,max(abs(x-y)for n,v in old.items()for x,y in zip(v,new[n])))
    if maximum>2e-5:raise ValueError('Full-weight Wait/DTilt source basis changed')
    programs={}
    for slot in('CROUCH_WAIT','DOWN_TILT'):
        old=a.previous_author.parent/'animations'/(slot+'.bin');new=a.current_author.parent/'animations'/(slot+'.bin')
        if old.read_bytes()!=new.read_bytes():raise ValueError('Unchanged full-weight packed program differs')
        programs[slot]=dict(RAW_exact=True,bytes=len(new.read_bytes()),SHA256=sha(new))
    deltas=[]
    for key,old in traces['previous'].items():
        new=traces['current'][key];deltas.append(dict(slot=key[0],tick=key[1],side=key[2],shoulder=math.dist(old['shoulder'],new['shoulder']),wrist=math.dist(old['wrist'],new['wrist'])))
    if inventory(package)!=before:raise ValueError('Read-only diagnostic changed canonical63')
    report=dict(passed=True,source_only=True,subjects=subjects,full_weight_quarter_pose_count=len(poses['current']),maximum_full_weight_basis_difference=maximum,full_weight_programs=programs,arc_target_differences=deltas,maximum_arc_shoulder_difference=max(x['shoulder']for x in deltas),maximum_arc_wrist_difference=max(x['wrist']for x in deltas),no_aesthetic_bound_or_visual_acceptance=True,no_tiny_bend_plane_normalization=True,source_saved=False,canonical_changed=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,saved_samples_per_scene=840,arc_rows_per_scene=148,full_weight_poses=len(poses['current']),full_weight_RAW_exact=True,visual_accepted=False)))

if __name__=='__main__':main()
