"""V3 shoulder-safe path with source-saved equivalent-XYZ branch references.

References select matrix.to_euler compatibility only; the actual evaluated
matrix supplies every exported channel. Quarter source refinement follows the
same unquantized convention. Existing packing and strict524 bounds stay fixed.
"""
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Euler, Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import author_tilts_v3 as V3
from scripts.rodman import author_tilts as A
from scripts.rodman import tilt_branch_export as E
from scripts.rodman.author_kit import action_record,assets,curves,digest,sample
from scripts.rodman.tilt_data import TILTS
from scripts.blitz_humanoid import export_animation as GENERIC
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices

V3_HELPER='2344e11bac1ba50b9efd3f04f038909171e97107520591fce4afefc0f755e674'
V3_SOURCE='75c65dfa021cfc7e95290c37d493bab1138702e7eda41dd2d09e7bcbfbe094d8'
DIAGNOSIS='0a351b2b73517e9fcfc0c91e7387268104e0a52b8c068cb729bbc4734f059464'
STUDY=ROOT/'artifacts/rodman/tilts-20261128'


def author_export(profile,rig,action,**options):
    selected={v['action']:s for s,v in TILTS.items()if s in('FTILT_HIGH','UP_TILT')}
    if action.name in selected and E.PROPERTY not in action:
        slot=selected[action.name];row=TILTS[slot];tracks=decode_tracks((STUDY/'source-v1/animations'/(slot+'.bin')).read_bytes(),26)
        indices={j['name']:j['index']for j in profile['joints']}
        hints=dict(schema=E.SCHEMA,source_reference_sha256=E.REFERENCE_SOURCE,slot=slot,duration=row['duration'],joint_domain=list(E.DOMAIN),
            meaning='Equivalent XYZ compatibility references only; evaluated source matrix is exported, never these numeric references',
            integer_XYZ_compatibility={n:[list(unpack_pose(tracks[indices[n]].sample(V3.source_tick(slot,t)))[:3])for t in range(row['duration']+1)]for n in E.DOMAIN})
        action[E.PROPERTY]=json.dumps(hints,sort_keys=True,separators=(',',':'))
    return E.export_action(profile,rig,action,**options)


def refine_saved_branch(profile,rig,action,slot,binary):
    """Replace only new right-chain fractional keys using actual local matrices."""
    hints=E.read_hints(action);row=TILTS[slot];joints=profile['joints'];names={j['name']:j['index']for j in joints}
    C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();bind=runtime_world_matrices(profile)
    rest=[rig.data.bones[j['name']].matrix_local.copy()for j in joints];inverse=[m.inverted()for m in rest]
    def world(i):return C@rig.pose.bones[joints[i]['name']].matrix@inverse[i]@Ci@bind[i]
    integers={t:sample(rig,action,t)for t in range(row['duration']+1)};angles={n:[]for n in E.DOMAIN}
    for tick in integers:
        sample(rig,action,tick)
        for name in E.DOMAIN:
            i=names[name];parent=joints[i]['parent'];local=world(parent).inverted()@world(i)
            angles[name].append(local.to_euler('XYZ',Euler(hints['integer_XYZ_compatibility'][name][tick],'XYZ')))
    pending=[]
    for quarter in range(1,row['duration']*4):
        if quarter%4==0:continue
        tick=quarter/4;left=math.floor(tick);f=tick-left;sample(rig,action,tick);desired={};values={}
        for j in joints:
            i=j['index'];name=j['name'];parent=j['parent']
            if name in E.DOMAIN:
                e=[(1-f)*a+f*b for a,b in zip(angles[name][left],angles[name][left+1])]
                local=Matrix.LocRotScale(j['bind_local']['translation'],Euler(e,'XYZ').to_quaternion(),j['bind_local']['scale']);desired[i]=desired[parent]@local
                bone=rig.pose.bones[name];bone.matrix=Ci@desired[i]@bind[i].inverted()@C@rest[i];bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
                values[name]=list(bone.matrix_basis.to_euler('XYZ',integers[left][name].to_euler('XYZ')))
            else:desired[i]=world(i)
        pending.append((tick,values))
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];channels={(c.data_path,c.array_index):c for c in curves(action)}
    for tick,values in pending:
        for name,vector in values.items():
            for axis,value in enumerate(vector):
                curve=channels[(f'pose.bones["{name}"].rotation_euler',axis)]
                found=[k for k in curve.keyframe_points if abs(k.co.x-tick)<1e-6]
                if len(found)>1:raise ValueError('Duplicate actual source quarter keys')
                if found:key=found[0];key.co.y=value
                else:key=curve.keyframe_points.insert(tick,value,options={'FAST'})
                if key is None:raise ValueError('Quarter key insertion did not return a key')
                key.interpolation='LINEAR'
    for curve in channels.values():curve.update()
    action.update_tag();maximum=0.
    for tick,expected in integers.items():
        actual=sample(rig,action,tick);maximum=max(maximum,max(abs(actual[n][r][c]-m[r][c])for n,m in expected.items()for r in range(4)for c in range(4)))
    if maximum>2e-5 or E.export_action(profile,rig,action,loop=False)[0]!=binary:raise ValueError('Branch-aware fractional source refinement changed actual integer matrices/native BIN')
    return dict(joint_domain=list(E.DOMAIN),source_quarter_keys_updated=len(pending),maximum_integer_basis_error=maximum,native_BIN_exact=True,unquantized_evaluated_source_local_angles=True,no_native_channel_or_BIN_override=True)


def main():
    argv=sys.argv[sys.argv.index('--')+1:];out=Path(argv[argv.index('--output')+1]).resolve()
    if out.exists():raise FileExistsError('Fresh V4 branch-reference source required')
    try:
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or A.sha(V3.__file__)!=V3_HELPER:raise ValueError('Exact frozen V3 path author and existing sole lease required')
        failed=STUDY/'source-v3';diagnosis=failed/'native-exact-domain-delta-v1.json'
        if A.sha(failed/'rodman-basketball-tilts.blend')!=V3_SOURCE or A.sha(diagnosis)!=DIAGNOSIS or A.read(failed/'authoring.json')['pass_all']:raise ValueError('Actual failed V3 branch/winding evidence required')
        preserved={str(p):A.sha(p)for p in failed.rglob('*')if p.is_file()}
        GENERIC.export_action=author_export
        V3.main()
        result=A.read(out/'authoring.json');(out/'path-authoring-before-branch-refinement.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
        profile=load_profile(ROOT/'extra_characters/Rodman/profile.json');rig=bpy.data.objects['HumanoidRig'];before_assets=digest(assets(rig));bins={s:(out/'animations'/(s+'.bin')).read_bytes()for s in TILTS};reports={}
        for slot in('FTILT_HIGH','UP_TILT'):
            reports[slot]=refine_saved_branch(profile,rig,bpy.data.actions[TILTS[slot]['action']],slot,bins[slot])
        if digest(assets(rig))!=before_assets:raise ValueError('Quarter branch convention changed photographic source assets')
        source=Path(result['candidate']);bpy.ops.wm.save_as_mainfile(filepath=str(source),relative_remap=False);bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        bindings=A.read(ROOT/'extra_characters/Rodman/animation_sources.json')['bindings']
        if digest(assets(rig))!=before_assets or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in result['all21_reference_Actions'].items()):raise ValueError('Saved branch source changed original21 reference Actions/assets')
        for slot,row in bindings.items():
            if E.export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])[0]!=(ROOT/'extra_characters/Rodman/animations'/(slot+'.bin')).read_bytes():raise ValueError('One of current12 native reexports changed')
        for slot,row in TILTS.items():
            binary,report=E.export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            if binary!=bins[slot]:raise ValueError('Source-save branch-aware reexport changed new BIN')
            result['new_animation_reports'][slot]['report']=report
            if slot in reports:result['new_animation_reports'][slot]['branch_aware_interpolation']=reports[slot]
        if any(A.sha(p)!=h for p,h in preserved.items()):raise ValueError('V4 changed archived V3 failure evidence')
        result.update(candidate_sha256=A.sha(source),helper_sha256=A.sha(__file__),new4_Actions={r['action']:digest(action_record(bpy.data.actions[r['action']]))for r in TILTS.values()},
            source_saved_branch_convention=dict(schema=E.SCHEMA,export_helper_sha256=A.sha(E.__file__),underlying_unchanged_export_helper_sha256=E.BASE_SHA256,
                preserved_failed_V3_files_sha256=preserved,actual_branch_diagnosis_sha256=DIAGNOSIS,
                observed_V3_equivalent_branch_quantized_local_matrix_delta=A.read(diagnosis)["rows"][0]["rows"][0]["maximum_local_matrix_delta"],observed_UP_endpoint_winding_native_units=-6434,observed_UP_endpoint_winding_radians='approximately -4*pi',
                new_HIGH_UP_source_properties_choose_equivalent_matrix_XYZ_branch_only=True,all_channels_from_actual_evaluated_source_matrices=True,
                source_quarter_refiner_uses_same_unquantized_branch_convention=reports,old21_current12_canonical63_exact=True,
                all_active_Idle_integer_native_channels_and_Mid_Low_preserved_by_V3_exact_guard=True,
                strict524_independent_world_geometry_soles_hurt_and_source_point05_native2_shoulders_pending=True))
        (out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(pass_all=True,source_Actions=25,branch_convention_saved_in_source=True,strict524_and_full_movies_pending=True)))
    except BaseException:
        out.mkdir(parents=True,exist_ok=True);failure=traceback.format_exc();(out/'exception-v4.txt').write_text(failure,encoding='utf-8',newline='\n');path=out/'authoring.json'
        if path.exists():
            result=A.read(path);result.update(pass_all=False,V4_exception=failure);path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
        raise


if __name__=='__main__':main()
