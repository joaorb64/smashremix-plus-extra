"""One-time Boris grab, shove/toss, glasses entrance and results choreography."""
import argparse,hashlib,json,sys
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.create_melee_actions import sample,apply,solve_chain,orient_hand,pose_blend,smooth
from scripts.boris.author_gun_cadence import bake
from scripts.boris.source_snapshot import snapshot,compare
from scripts.humanoid.profile import load_profile
from scripts.humanoid.export_animation import export_action


def pose(rig,idle,kind):
    apply(rig,idle)
    targets={'L':(.32,-.43,1.02),'R':(-.32,-.43,1.02)}
    twist=0.;lean=0.
    if kind=='reach':targets={'L':(.24,-.64,.99),'R':(-.24,-.64,.99)};lean=.10
    elif kind=='wind':targets={'L':(.26,-.28,1.09),'R':(-.26,-.28,1.09)};lean=-.08
    elif kind=='shove':targets={'L':(.22,-.77,1.10),'R':(-.22,-.77,1.10)};lean=.16
    elif kind=='side':targets={'L':(.55,-.17,1.15),'R':(.23,-.22,1.15)};twist=-.5
    elif kind=='toss':targets={'L':(.32,.60,1.22),'R':(-.10,.66,1.22)};twist=-1.0;lean=-.05
    elif kind=='glasses':targets={'L':(.36,.03,.98),'R':(-.18,-.20,1.83)}
    elif kind=='proud':targets={'L':(.40,.02,1.05),'R':(-.4,.02,1.05)};lean=-.025
    elif kind=='fist':targets={'L':(.35,.01,1.02),'R':(-.45,-.12,2.02)}
    elif kind=='clap_open':targets={'L':(.30,-.35,1.35),'R':(-.30,-.35,1.35)}
    elif kind=='clap_closed':targets={'L':(.07,-.37,1.35),'R':(-.07,-.37,1.35)}
    rig.pose.bones['spine'].rotation_euler.x+=lean
    rig.pose.bones['spine'].rotation_euler.y+=twist
    bpy.context.view_layer.update()
    for side in ('L','R'):
        solve_chain(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,targets[side],(1 if side=='L' else -1,.05,-.5))
        orient_hand(rig,side,(0,-.8,.2),(-1 if side=='L' else 1,0,0))
    return {b.name:b.matrix_basis.copy() for b in rig.pose.bones}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--evidence-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.evidence_dir.mkdir(parents=True,exist_ok=True)
    source=Path(bpy.data.filepath);sha=hashlib.sha256(source.read_bytes()).hexdigest();before=snapshot()
    rig=bpy.data.objects['HumanoidRig'];profile=load_profile();saved=rig.animation_data.action;frame=bpy.context.scene.frame_current
    idle=sample(rig,bpy.data.actions['USER_IDLE'],0)
    poses={k:pose(rig,idle,k) for k in ('hold','reach','wind','shove','side','toss','glasses','proud','fist','clap_open','clap_closed')}
    flex=sample(rig,bpy.data.actions['BORIS_TAUNT'],73)
    specs={
        'GRAB':(24,{0:idle,6:poses['reach'],9:poses['reach'],24:idle},{'CATCH_ON':6,'CATCH_OFF':10}),
        'GRAB_PULL':(12,{0:poses['reach'],12:poses['hold']},{}),
        'GRAB_WAIT':(40,{0:poses['hold'],20:poses['wind'],40:poses['hold']},{}),
        'THROW_F':(34,{0:poses['hold'],7:poses['wind'],13:poses['shove'],17:poses['shove'],34:idle},{'RELEASE':13}),
        'THROW_B':(42,{0:poses['hold'],9:poses['side'],20:poses['toss'],24:poses['toss'],42:idle},{'RELEASE':20}),
        'ENTRY':(42,{0:poses['proud'],12:poses['glasses'],23:poses['glasses'],42:idle},{}),
        'SELECTED':(52,{0:idle,12:poses['glasses'],23:poses['glasses'],38:poses['fist'],52:poses['proud']},{}),
        'VICTORY_1':(120,{0:idle,24:flex,85:flex,120:poses['proud']},{}),
        'VICTORY_2':(100,{0:idle,18:poses['glasses'],35:poses['glasses'],58:poses['proud'],100:poses['proud']},{}),
        'VICTORY_3':(110,{0:idle,25:poses['fist'],65:poses['fist'],90:poses['proud'],110:poses['proud']},{}),
        'CLAP':(40,{0:poses['clap_open'],10:poses['clap_closed'],20:poses['clap_open'],30:poses['clap_closed'],40:poses['clap_open']},{})}
    reports={}
    try:
        for slot,(duration,keys,markers) in specs.items():
            ordered=sorted(keys);samples=[]
            for f in range(duration+1):
                l=max(k for k in ordered if k<=f);r=min(k for k in ordered if k>=f)
                samples.append(pose_blend(keys[l],keys[r],0 if l==r else smooth((f-l)/(r-l))))
            name='BORIS_'+slot
            bake(rig,profile,name,samples,dict(markers,DURATION=duration),'lifecycle-authoring')
            action=bpy.data.actions[name];del action['boris_weapon_cadence'];action['boris_lifecycle']=slot
            action['authoring_note']='Boris: two-handed shove / awkward rear toss; glasses and boastful presentation. Native rig unchanged.'
            binary,report=export_action(profile,rig,action,loop=slot in ('GRAB_WAIT','CLAP'))
            reports[slot]=report
    finally:
        rig.animation_data.action=saved
        if saved:rig.animation_data.action_slot=saved.slots[0]
        bpy.context.scene.frame_set(frame)
    compare(before,snapshot());assert hashlib.sha256(source.read_bytes()).hexdigest()==sha
    if a.output.exists():raise FileExistsError(a.output)
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(a.output.resolve()))
    (a.evidence_dir/'authoring.json').write_text(json.dumps(dict(source_sha256=sha,preserved=before,actions=reports),indent=2)+'\n')
    print(json.dumps(dict(candidate=str(a.output),actions=len(reports),preserved=True)))

if __name__=='__main__':main()
