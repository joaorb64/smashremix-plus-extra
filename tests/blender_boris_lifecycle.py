"""Boris lifecycle source/export fidelity; offline only, no emulator."""
import argparse,json,sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.boris.lifecycle import SLOTS,build_data
from scripts.boris.source_snapshot import snapshot,compare
from scripts.boris.create_melee_actions import sample
from scripts.humanoid.profile import load_profile
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.export_animation import export_action

def difference(a,b):
    return max(abs(a[n][r][c]-b[n][r][c]) for n in a for r in range(4) for c in range(4))

def main():
    p=argparse.ArgumentParser();p.add_argument('--authoring-report',type=Path,required=True);p.add_argument('--package-dir',type=Path);p.add_argument('--report',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);before=snapshot();compare(json.loads(a.authoring_report.read_text())['preserved'],before)
    rig=bpy.data.objects['HumanoidRig'];profile=load_profile();bindings=load_bindings(ROOT/'extra_characters/Boris/animation_sources.json')
    reports={};idle=sample(rig,bpy.data.actions['USER_IDLE'],0)
    for slot,loop in SLOTS.items():
        action=bpy.data.actions[bindings[slot]['action']];assert action['boris_lifecycle']==slot
        data,reports[slot]=export_action(profile,rig,action,loop=loop)
        if a.package_dir:assert data==(a.package_dir/'animations'/f'{slot}.bin').read_bytes(),slot
        start=sample(rig,action,0);end=sample(rig,action,action.frame_range[1])
        if loop:assert difference(start,end)<2e-5,slot
        if slot in ('GRAB','THROW_F','THROW_B','ENTRY'):assert difference(end,idle)<2e-5,slot
    pull=sample(rig,bpy.data.actions['BORIS_GRAB_PULL'],12)
    for slot in ('THROW_F','THROW_B'):
        assert difference(pull,sample(rig,bpy.data.actions['BORIS_'+slot],0))<2e-5,slot
    data,lifecycle=build_data(rig,bindings,reports,profile)
    if a.package_dir:assert data==(a.package_dir/'lifecycle_data.asm').read_bytes()
    f=lifecycle['THROW_F']['anchor'];b=lifecycle['THROW_B']['anchor']
    assert f[13][2]>f[7][2]+80,'Shove must carry the victim forward'
    assert b[20][2]<-80,'Rear toss must carry the victim behind Boris'
    assert all(240<point[1]<450 for slot in ('THROW_F','THROW_B') for point in lifecycle[slot]['anchor']), 'No overhead Falcon lift'
    compare(before,snapshot())
    a.report.write_text(json.dumps(dict(status='offline_passed',actions=reports,lifecycle=lifecycle,unchanged_original_assets=True),indent=2)+'\n')
    print('PASS ten bound lifecycle Actions, held grab, joins, native export parity and carry paths')

if __name__=='__main__':main()
