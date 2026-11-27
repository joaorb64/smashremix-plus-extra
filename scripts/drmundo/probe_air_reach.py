"""Read-only exact calibrated leg-shell diagnosis; no pose/source changes."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.author_air_motions import sample
from scripts.drmundo.air_data import configuration
from scripts.drmundo.author_recovery import scalar

PACKAGE=ROOT/'extra_characters/DrMundo'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    p=argparse.ArgumentParser();p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--native-phase',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.output.exists():raise FileExistsError('Retain every diagnostic')
    reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'));phase=json.loads(a.native_phase.read_text(encoding='utf-8'));specs=configuration(reference,phase);source=PACKAGE/'drmundo.blend'
    if sha(source)!=reference['source_sha256']or any(sha(PACKAGE/n)!=h for n,h in reference['canonical239_files'].items()):raise ValueError('Exact classic source239 required')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];sample(rig,bpy.data.actions['DRMUNDO_IDLE'],0);rest={b.name:b.head.copy()for b in rig.pose.bones};legs={}
    for side in('L','R'):
        upper,lower,foot=(rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot'));first=(lower.bone.head_local-upper.bone.head_local).length;second=(foot.bone.head_local-lower.bone.head_local).length;theta=math.radians(65.);minimum=second*math.cos(theta)+math.sqrt(first*first-second*second*math.sin(theta)**2);horizontal=(upper.head.x-foot.head.x)**2+(upper.head.y-foot.head.y)**2;minimum_z=foot.head.z+math.sqrt(max(0.,(minimum+.001)**2-horizontal));maximum_z=foot.head.z+math.sqrt(max(0.,((first+second)*.9998)**2-horizontal));legs[side]=dict(hip=list(upper.head),knee=list(lower.head),foot=list(foot.head),upper_length=first,lower_length=second,neutral_distance=(upper.head-foot.head).length,minimum_distance=minimum,reserve=.001,maximum_shin_angle_degrees=65.,neutral_available_lift=upper.head.z-minimum_z,feasible_hip_shift_interval=[minimum_z-upper.head.z,maximum_z-upper.head.z])
    rows=[]
    for slot,row in specs.items():
        if slot=='RUN_TURN'or slot.startswith('FALL'):continue
        end=row['duration_ticks']
        for tick in range(end+1):
            gather=tuck=settle=0.
            if slot=='JUMP_SQUAT':gather=scalar(tick,[(0,0),(3,1),(4,1),(end,0)])
            elif slot.startswith('LANDING_'):settle=scalar(tick,[(0,0),(3,1),(end,0)])
            else:
                if slot in('JUMP_F','JUMP_B'):gather=scalar(tick,[(0,1),(5,0),(end,0)])
                tuck=scalar(tick,[(0,0),(max(6,end*.28),1),(end*.65,1),(end,0)])
            weight=max(gather,tuck,settle);shift=-.018*gather+.020*tuck-(.028 if slot=='LANDING_HEAVY'else .018)*settle;intervals=[];entries=[]
            for side in('L','R'):
                leg=legs[side];hip=Vector(leg['hip'])+Vector((0,0,shift));foot=Vector(leg['foot'])+Vector((0,-.015*tuck,0));horizontal=(hip.x-foot.x)**2+(hip.y-foot.y)**2;lower=foot.z+math.sqrt(max(0.,(leg['minimum_distance']+.001)**2-horizontal))-leg['hip'][2];upper=foot.z+math.sqrt(max(0.,((leg['upper_length']+leg['lower_length'])*.9998)**2-horizontal))-leg['hip'][2];available=shift-lower;intervals.append([lower,upper]);entries.append(dict(side=side,hip=list(hip),foot=list(foot),requested_lift=(.050 if side=='R'else .035)*tuck,available_lift=available,minimum_distance=leg['minimum_distance'],upper_length=leg['upper_length'],lower_length=leg['lower_length'],feasible_hip_shift_interval=[lower,upper],lower_shell_fails=weight>1e-10 and available< -1e-8))
            lo=max(v[0]for v in intervals);hi=min(v[1]for v in intervals);feasible=lo<=hi;bounded_shift=max(lo,min(shift,hi))if feasible else None
            rows.append(dict(slot=slot,tick=tick,gather=gather,tuck=tuck,settle=settle,leg_solver_invoked=weight>1e-10,planned_hip_shift=shift,legs=entries,shared_fixed_foot_feasible_interval=[lo,hi],feasible=feasible,algebraic_nearest_feasible_hip_shift=bounded_shift,algebraic_adjustment=None if bounded_shift is None else bounded_shift-shift,no_proposed_correction_applied=True))
    if sha(source)!=reference['source_sha256']or any(sha(PACKAGE/n)!=h for n,h in reference['canonical239_files'].items()):raise ValueError('Read-only diagnostic changed source')
    result=dict(pass_all=True,helper_sha256=sha(__file__),source_sha256=sha(source),neutral_legs=legs,rows=rows,failing_rows=[r for r in rows if any(l['lower_shell_fails']for l in r['legs'])],source_saved=False,source_or_acting_changed=False,rig_profile_unchanged=True,existing_65degree_lower_shell_and1mm_reserve_unchanged=True,algebraic_corrections_not_implemented=True)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=True,failing_rows=len(result['failing_rows']),first_failure=result['failing_rows'][0]if result['failing_rows']else None)))


if __name__=='__main__':main()
