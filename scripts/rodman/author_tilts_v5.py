"""Retime the original unquantized INTEGER native-local orientation path.

V3 sampled source-basis Euler keys between independently refined quarters;
that interpolation can follow a different orientation winding. This version
uses V1's evaluated integer local matrices and its continuous XYZ convention,
then converts the interpolated local matrices back into the editable rig.
Active/Idle poses retain the original source basis keys. No native values or
BINs replace evaluated source channels; unchanged strict524 remains decisive.
"""
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Euler,Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import author_tilts_v4 as V4
from scripts.rodman import author_tilts_v3 as V3
from scripts.rodman import tilt_branch_export as E
from scripts.rodman import author_tilts as A
from scripts.rodman.author_kit import sample
from scripts.rodman.tilt_data import TILTS
from scripts.blitz_humanoid.animation import decode_tracks,pack_pose
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices

V4_HELPER='5c75b22e04fdf5eaebcacc19621e10327c8b6cd88951b2d04d57fb2a16bc349e'
V4_EXPORT_HELPER='28c4828af77e239a7331e03e98c5c45e5098be6db735b9b81cafe001d41bc76a'
ORIGINAL_PREPARE=V3.prepare_v1
ORIGINAL_SOURCE_SOLVE=V3.solve
INTEGER_ANGLES={};CONVENTION_ROWS=[];POSE_ROWS=[];BIND=None;REST=None;CONV=None


def reference_angles(slot,name,time):
    rows=INTEGER_ANGLES[slot][name];left=min(len(rows)-1,math.floor(time));right=min(len(rows)-1,left+1);f=time-left
    return [(1-f)*a+f*b for a,b in zip(rows[left],rows[right])]


def prepare(folder):
    global BIND,REST,CONV
    ORIGINAL_PREPARE(folder)
    rig=bpy.data.objects['HumanoidRig'];profile=load_profile(ROOT/'extra_characters/Rodman/profile.json');joints=profile['joints'];names={j['name']:j['index']for j in joints}
    C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();bind=runtime_world_matrices(profile);rest=[rig.data.bones[j['name']].matrix_local.copy()for j in joints];inverse=[m.inverted()for m in rest]
    BIND=bind;REST=rest;CONV=C
    for slot in('FTILT_HIGH','UP_TILT'):
        row=TILTS[slot];action=bpy.data.actions[row['action']];tracks=decode_tracks((folder/'animations'/(slot+'.bin')).read_bytes(),26);angles={n:[]for n in E.DOMAIN}
        for tick in range(row['duration']+1):
            sample(rig,action,tick);evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            world=[C@(evaluated.pose.bones[j['name']].matrix@inverse[j['index']])@Ci@bind[j['index']]for j in joints]
            for name in E.DOMAIN:
                i=names[name];parent=joints[i]['parent'];local=world[parent].inverted()@world[i];previous=angles[name][-1]if angles[name]else None
                chosen=local.to_euler('XYZ')if previous is None else local.to_euler('XYZ',Euler(previous,'XYZ'))
                if tuple(pack_pose((*chosen,*local.translation,1.,1.,1.))[:3])!=tuple(tracks[i].sample(tick)[:3]):raise ValueError('Original evaluated integer Euler convention does not reproduce immutable V1 native rotation channels')
                angles[name].append(list(chosen))
        INTEGER_ANGLES[slot]=angles
        for name in E.DOMAIN:
            new=[reference_angles(slot,name,V3.source_tick(slot,t))for t in range(row['duration']+1)]
            maximum=max(abs(a-b)for left,right in zip(new,new[1:])for a,b in zip(left,right))
            if maximum>math.pi+1e-5:raise ValueError('Whole-interval original local path has no coherent declared <=180 degree integer branch sequence')
            CONVENTION_ROWS.append(dict(slot=slot,joint=name,unquantized_V1_integer_XYZ=angles[name],new_integer_original_source_times=[V3.source_tick(slot,t)for t in range(row['duration']+1)],new_integer_XYZ_compatibility=new,maximum_consecutive_component_step_radians=maximum,actual_active_and_Idle_branch_anchors_preserved=True))


def solve(rig,side,target,carry,guide):
    slot,tick=V3.CURRENT
    if side!='R'or slot not in INTEGER_ANGLES:return V3.ORIGINAL_SOLVE(rig,side,target,carry,guide)
    row=TILTS[slot];on,off=row['markers']['HIT_ON'],row['markers']['HIT_OFF']
    if tick<=1 or on<=tick<=off or tick>=row['duration']:
        return ORIGINAL_SOURCE_SOLVE(rig,side,target,carry,guide)
    old_time=V3.source_tick(slot,tick);profile=A.read(ROOT/'extra_characters/Rodman/profile.json');joints=profile['joints'];names={j['name']:j['index']for j in joints};C=CONV;Ci=C.inverted()
    desired={}
    for name in E.DOMAIN:
        i=names[name];j=joints[i];parent=j['parent']
        parent_world=desired[parent]if parent in desired else C@rig.pose.bones[joints[parent]['name']].matrix@REST[parent].inverted()@Ci@BIND[parent]
        e=reference_angles(slot,name,old_time);local=Matrix.LocRotScale(j['bind_local']['translation'],Euler(e,'XYZ').to_quaternion(),j['bind_local']['scale']);desired[i]=parent_world@local
        bone=rig.pose.bones[name];bone.matrix=Ci@desired[i]@BIND[i].inverted()@C@REST[i];bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
    hand=rig.pose.bones['hand.R'].head.copy();record=dict(slot=slot,tick=tick,actual_V1_source_tick=old_time,actual_hand_m=list(hand),unwarped_planned_target_m=list(target),hand_deviation_from_original_linear_target_m=(hand-target).length,orientation_source='V1 evaluated INTEGER native-local unquantized XYZ path, linearly interpolated then retimed; source-basis quarter-key interpolation not used')
    POSE_ROWS.append(record);V3.USED.append(record);return dict(side=side,**record)


def author_export(profile,rig,action,**options):
    selected={TILTS[s]['action']:s for s in INTEGER_ANGLES}
    if action.name in selected and E.PROPERTY not in action:
        slot=selected[action.name];row=TILTS[slot]
        hints=dict(schema=E.SCHEMA,source_reference_sha256=E.REFERENCE_SOURCE,slot=slot,duration=row['duration'],joint_domain=list(E.DOMAIN),
            meaning='Whole-interval continuous compatibility references from actual original integer local matrices; no native channel substitution',
            path_domain='Unquantized original evaluated INTEGER native-local XYZ, same convention as V1 quarter refiner',
            integer_XYZ_compatibility={n:[reference_angles(slot,n,V3.source_tick(slot,t))for t in range(row['duration']+1)]for n in E.DOMAIN})
        action[E.PROPERTY]=json.dumps(hints,sort_keys=True,separators=(',',':'))
    return E.export_action(profile,rig,action,**options)


def main():
    argv=sys.argv[sys.argv.index('--')+1:];out=Path(argv[argv.index('--output')+1]).resolve()
    if out.exists():raise FileExistsError('Fresh V5 unquantized integer-local path output required')
    try:
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or A.sha(V4.__file__)!=V4_HELPER or A.sha(E.__file__)!=V4_EXPORT_HELPER:raise ValueError('Frozen original V4 attempt/exporter and sole coordinator lease required')
        failed=V4.STUDY/'source-v4';path=failed/'authoring.json'
        if not path.is_file()or A.read(path)['pass_all']or 'Euler change exceeds 180 degrees'not in str(A.read(path)):raise ValueError('Preserve actual failed V4 >180-degree source attempt')
        preserved={str(p):A.sha(p)for p in failed.rglob('*')if p.is_file()};V3.prepare_v1=prepare;V3.solve=solve;V4.author_export=author_export;V4.main()
        result=A.read(out/'authoring.json');result.update(helper_sha256=A.sha(__file__),unquantized_integer_native_local_path_v5=dict(
            previous_V4_author_sha256=V4_HELPER,preserved_failed_V4_files_sha256=preserved,
            source_basis_interpolation_failure='V3 sampled basis Euler curves at arbitrary non-quarter times, between quarter keys that used independent integer-left compatibility anchors; this can materially change free orientations',
            actual_original_integer_path_and_new_coherent_references=CONVENTION_ROWS,changed_free_HIGH_UP_right_integer_construction=POSE_ROWS,
            active_and_Idle_original_source_basis_keys_retained=True,all_active_Idle_native_channels_checked_exact=True,no_quantized_channel_override=True,
            source_quarter_refinement_uses_same_unquantized_native_local_convention=True,unchanged_180_degree_guard_and_independent524_geometry_and_point05_2_contacts_pending=True))
        if any(A.sha(p)!=h for p,h in preserved.items()):raise ValueError('V5 changed actual failed V4 evidence')
        (out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(pass_all=True,source_Actions=25,unquantized_original_integer_local_path=True,strict524_and_full_movies_pending=True)))
    except BaseException:
        out.mkdir(parents=True,exist_ok=True);failure=traceback.format_exc();(out/'exception-v5.txt').write_text(failure,encoding='utf-8',newline='\n');path=out/'authoring.json'
        if path.exists():
            result=A.read(path);result.update(pass_all=False,V5_exception=failure);path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
        raise


if __name__=='__main__':main()
