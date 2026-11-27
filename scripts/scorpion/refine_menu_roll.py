"""Transport actual Idle arm roll; change only two new menu Actions' arm keys.

The original menu solver aims rest vectors and therefore drops the current
Idle twist as soon as its weight becomes positive. Retain the exact solved
elbow/hand targets but swing the transported *posed* Idle link orientations.
No shared solver/exporter, source geometry or existing fighter Action changes.
"""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,curves,action_fingerprint,assert_preserved,digest
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.menu_data import MENU
from scripts.scorpion.menu_pose import pose as original_pose
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import native_clip
from scripts.scorpion.air_contract import json_record
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks

FIRST_SOURCE='3a58347bddbdb4c44c674738064659e7dd7548fae182cbc580c24e2f922dd954'
SIDES={'MENU_VICTORY_2':('R',),'MENU_SELECTED':('L','R')}


def curve_record(curve):
    return [curve.data_path,curve.array_index,curve.extrapolation,
        [[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type]
         for k in curve.keyframe_points]]


def protected_action(action,changed):
    paths={f'pose.bones["{part}.{side}"].rotation_euler'for side in changed for part in('upper_arm','forearm')}
    return digest(dict(curves=[curve_record(c)for c in curves(action)if c.data_path not in paths],
        markers=[(m.name,m.frame)for m in action.pose_markers],frame_range=list(action.frame_range),fake_user=action.use_fake_user))


def continuous_pose(rig,idle,slot,tick,guide):
    row=original_pose(rig,idle,slot,tick,guide)
    carry=rig.pose.bones['spine'].matrix.to_quaternion()@guide['spine_rotation'].inverted()
    for item in row['arms']:
        side=item['side'];upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')]
        elbow=lower.head.copy();target=hand.head.copy();before_hand_basis=hand.matrix_basis.copy()
        reference=guide['arms'][side]
        for name,tip,key in (('upper_arm',elbow,'upper'),('forearm',target,'lower')):
            bone=rig.pose.bones[name+'.'+side];bpy.context.view_layer.update()
            direction=carry@reference[key+'_direction']
            swing=direction.rotation_difference((tip-bone.head).normalized())
            rotation=swing@carry@reference[key+'_rotation']
            bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1)
            bpy.context.view_layer.update()
        elbow_error=(lower.head-elbow).length;target_error=(hand.head-target).length
        local_error=max(abs(hand.matrix_basis[r][c]-before_hand_basis[r][c])for r in range(4)for c in range(4))
        if max(elbow_error,target_error)>5e-5 or local_error>2e-5:
            raise ValueError('Actual solved targets/closed hand changed: '+str((slot,tick,side,elbow_error,target_error,local_error)))
        item.update(original_solved_elbow_error_m=elbow_error,original_solved_hand_error_m=target_error,
                    closed_hand_basis_error=local_error,roll_reference='actual posed Idle transported by spine; minimum swing')
    return row


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reference-study',type=Path,required=True);p.add_argument('--diagnosis',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=args.reference_study.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve the first source/audit and every refinement attempt')
    old=json.loads((study/'authoring.json').read_text(encoding='utf-8'));source=Path(old['candidate']);diagnosis=json.loads(args.diagnosis.read_text(encoding='utf-8'))
    if sha(source)!=FIRST_SOURCE or old['candidate_sha256']!=FIRST_SOURCE or diagnosis['source_sha256']!=FIRST_SOURCE or not diagnosis['measurement_only']:
        raise ValueError('Use the actual first-source and measured zero-weight twist diagnosis')
    baseline=old['canonical_package_sha256']
    if len(baseline)!=165 or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Canonical165 files changed')
    profile=load_profile(PACKAGE/'profile.json');bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    air_author=json_record(json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8')),'authoring');dash_root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;assert_preserved(old['preserved_assets'])
    all_before={a.name:action_fingerprint(a)for a in bpy.data.actions};changed_names={MENU[s]['action']:SIDES[s]for s in SIDES}
    if len(all_before)!=59 or any(all_before[n]!=h for n,h in{**old['preserved_actions'],**old['new_action_fingerprints']}.items()):raise ValueError('Exact55 old/four new source Actions required')
    protected={n:h for n,h in all_before.items()if n not in changed_names};non_arm={n:protected_action(bpy.data.actions[n],sides)for n,sides in changed_names.items()}
    def clear():
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    def sample(name,tick):
        clear();action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update();value=copy_pose(rig);rig.animation_data.action=None;return value
    idle=sample(bindings['IDLE']['action'],0);apply_pose(rig,idle);guide=dict(spine_rotation=rig.pose.bones['spine'].matrix.to_quaternion(),arms={})
    for side in'LR':
        upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')];offset=hand.head-upper.head;direction=offset.normalized();pole=lower.head-upper.head;pole-=direction*pole.dot(direction)
        if pole.length<1e-5:raise ValueError('Actual Idle elbow plane degenerate')
        guide['arms'][side]=dict(offset=offset.copy(),pole=pole.normalized(),upper_rotation=upper.matrix.to_quaternion(),lower_rotation=lower.matrix.to_quaternion(),
            upper_direction=(lower.head-upper.head).normalized(),lower_direction=(hand.head-lower.head).normalized())
    # A weight approaching zero must approach the *actual* Idle basis, for both
    # selected arms and the right acknowledgment. This detects the old roll jump.
    continuity=[]
    for slot,sides in SIDES.items():
        clear();continuous_pose(rig,idle,slot,1e-6,guide)
        for side in sides:
            for part in('upper_arm','forearm'):
                name=part+'.'+side;error=max(abs(rig.pose.bones[name].matrix_basis[r][c]-idle[name][r][c])for r in range(4)for c in range(4))
                if error>2e-5:raise ValueError('Zero-weight source roll still switches: '+str((slot,name,error)))
                continuity.append(dict(slot=slot,bone=name,tick=1e-6,maximum_basis_delta_from_actual_idle=error))
    guards=[];key_operations=0;integer1_bases={}
    for slot,sides in SIDES.items():
        action=bpy.data.actions[MENU[slot]['action']];lookup={(c.data_path,c.array_index):c for c in curves(action)};previous={}
        names=[part+'.'+side for side in sides for part in('upper_arm','forearm')]
        for tick in range(MENU[slot]['duration_ticks']+1):
            clear();scene.frame_set(tick);row=continuous_pose(rig,idle,slot,tick,guide);guards.append(dict(slot=slot,frame=tick,**row))
            if tick==1:integer1_bases[action.name]={n:rig.pose.bones[n].matrix_basis.copy()for n in names}
            for name in names:
                bone=rig.pose.bones[name];angles=bone.matrix_basis.to_euler('XYZ',previous[name])if name in previous else bone.matrix_basis.to_euler('XYZ');previous[name]=angles.copy()
                for axis,value in enumerate(angles):
                    curve=lookup[(f'pose.bones["{name}"].rotation_euler',axis)];keys=[k for k in curve.keyframe_points if k.co.x==tick]
                    if len(keys)!=1:raise ValueError('Only existing integer arm rotation keys may change')
                    key=keys[0];delta=value-key.co.y;key.co.y=value;key.handle_left.y+=delta;key.handle_right.y+=delta;key_operations+=1
        action.update_tag()
        if protected_action(action,sides)!=non_arm[action.name]:raise ValueError('A non-arm curve/key/marker changed')
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in protected.items()):raise ValueError('An old55 or protected two new Action changed')
    keyed_readback=[]
    def check_integer1(phase):
        for name,expected in integer1_bases.items():
            sampled=sample(name,1)
            for bone,matrix in expected.items():
                error=max(abs(sampled[bone][r][c]-matrix[r][c])for r in range(4)for c in range(4))
                if error>2e-5:raise ValueError('New keyed source integer1 does not match continuous construction: '+str((phase,name,bone,error)))
                keyed_readback.append(dict(phase=phase,action=name,bone=bone,frame=1,maximum_basis_error=error))
    check_integer1('before_export_and_save')
    assert_preserved(old['preserved_assets']);out.mkdir(parents=True);(out/'animations').mkdir();reports=copy.deepcopy(old['animation_reports'])
    def export_old(slot):
        clear();binding=bindings[slot];data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if slot=='DASH_ATTACK':data=dash_clip(data,dash_root)
        elif slot in AIR_MOTIONS:
            row=air_author['original_hidden_roots'].get(slot,{});data=native_clip(slot,data,bytes.fromhex(row.get('original_span_hex','')),bytes.fromhex(row.get('executed_program_hex','')))
        return data
    def export_four(compare=False):
        for slot,spec in MENU.items():
            clear();data,entry=export_action(profile,rig,bpy.data.actions[spec['action']],loop=spec['loop'])
            if slot not in SIDES and data!=(study/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Protected Victory1/Lose native changed')
            if slot in SIDES:
                previous_tracks=decode_tracks((study/'animations'/f'{slot}.bin').read_bytes(),26);new_tracks=decode_tracks(data,26)
                changed_ids={j['index']for j in profile['joints']if j['name']in {part+'.'+side for side in SIDES[slot]for part in('upper_arm','forearm')}}
                for i in range(26):
                    if i in changed_ids:continue
                    for quarter in range(spec['duration_ticks']*4+1):
                        if new_tracks[i].sample(quarter/4)!=previous_tracks[i].sample(quarter/4):
                            raise ValueError('Untouched non-arm native sampled channel changed: '+str((slot,quarter/4,i)))
            path=out/'animations'/f'{slot}.bin'
            if compare:
                if path.read_bytes()!=data:raise ValueError('Saved refined source/native reexport differs: '+slot)
            else:
                path.write_bytes(data);entry.update(markers=old['animation_reports'][slot]['markers'],source_action=spec['action']);reports[slot]=entry
    export_four();new_fingerprints={MENU[s]['action']:action_fingerprint(bpy.data.actions[MENU[s]['action']])for s in MENU}
    clear();apply_pose(rig,idle);scene.frame_set(0);target=out/'scorpion-menu-study.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    assert_preserved(old['preserved_assets'])
    for name,value in{**protected,**new_fingerprints}.items():
        if action_fingerprint(bpy.data.actions[name])!=value:raise ValueError('Saved source curve identity changed: '+name)
    for name,sides in changed_names.items():
        if protected_action(bpy.data.actions[name],sides)!=non_arm[name]:raise ValueError('Saved non-arm fields changed')
    for kind,names in old['original_datablock_ids'].items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Original source datablock purged')
    check_integer1('after_saved_source_reload')
    export_four(compare=True)
    for slot in bindings:
        if export_old(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('One of52 original native clips changed: '+slot)
    if sha(source)!=FIRST_SOURCE or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Original source/canonical165 modified')
    result=copy.deepcopy(old);result.update(candidate=str(target),candidate_sha256=sha(target),new_action_fingerprints=new_fingerprints,animation_reports=reports,
        source_pose_guards=[r for r in old['source_pose_guards']if r['slot']not in SIDES]+guards)
    result['idle_roll_refinement']=dict(version=1,reference_candidate_sha256=FIRST_SOURCE,reference_authoring_sha256=sha(study/'authoring.json'),diagnosis_sha256=sha(args.diagnosis),helper_sha256=sha(Path(__file__)),
        changed_actions={s:list(v)for s,v in SIDES.items()},changed_rotation_bones=changed_names,protected_other57_action_fingerprints=protected,
        non_arm_curve_key_and_marker_sha256=non_arm,all_original52_native_exact=True,protected_victory1_and_lose_native_exact=True,
        untouched_native_channels_exact_at_every_quarter=True,
        source_zero_weight_continuity=continuity,source_integer_pose_guards=guards,existing_arm_key_operations=key_operations,
        changed_action_update_tag_called=True,new_source_integer1_construction_readback=keyed_readback,
        original_cartesian_elbow_and_hand_targets_preserved=True,minimum_swing_of_transported_actual_idle_roll=True,shared_solver_or_exporter_changed=False,
        unchanged_strict_audit_and_source_packed_visual_review_pending=True)
    (out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(candidate_sha256=sha(target),changed_actions=2,protected_actions=57,original_native_exact=52,arm_key_operations=key_operations)))


if __name__=='__main__':main()
