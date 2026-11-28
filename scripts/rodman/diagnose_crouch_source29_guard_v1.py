"""Read-only witness for each frozen source29 author's initial guard clause.

Open actual V5 source25 first, in the same order as the failed author. Compare
all Action fingerprints and unmodified assets to their exact declared hashes.
Then read current canonical21 only as a possible full asset/reference record.
No save, pose assignment, curve edit, export, tolerance or normalization.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.rodman import crouch_motion_data as D
from scripts.rodman import visual_contract as V
from scripts.rodman.author_kit import assets,action_record,digest,sha
from scripts.blitz_humanoid.profile import load_profile


def need(value,message):
    if not value:raise ValueError(message)


def differences(expected,actual,path='$'):
    """Every unequal leaf/count/type, compared exactly; no float threshold."""
    rows=[]
    if isinstance(expected,dict)and isinstance(actual,dict):
        for key in sorted(set(expected)|set(actual)):
            where=path+'.'+str(key)
            if key not in expected:rows.append(dict(path=where,kind='extra',actual=actual[key]))
            elif key not in actual:rows.append(dict(path=where,kind='missing',expected=expected[key]))
            else:rows.extend(differences(expected[key],actual[key],where))
    elif isinstance(expected,(list,tuple))and isinstance(actual,(list,tuple)):
        if len(expected)!=len(actual):rows.append(dict(path=path,kind='length',expected=len(expected),actual=len(actual)))
        for i,(left,right)in enumerate(zip(expected,actual)):rows.extend(differences(left,right,path+f'[{i}]'))
    elif expected!=actual:
        row=dict(path=path,kind='value',expected=expected,actual=actual)
        if type(expected)in(int,float)and type(actual)in(int,float):row['absolute_numeric_difference']=abs(expected-actual)
        rows.append(row)
    return rows


def snapshot(path,profile):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    rig=bpy.data.objects['HumanoidRig']
    # Match author_crouch_motion.py123 ordering exactly: Actions then assets.
    records={a.name:action_record(a)for a in bpy.data.actions}
    hashes={name:digest(record)for name,record in records.items()}
    record_assets=assets(rig)
    return dict(actual_source=str(path.resolve()),actual_source_sha256=sha(path),
        actions=records,action_sha256=hashes,assets=record_assets,asset_sha256=digest(record_assets),
        actual_action_count=len(hashes),actual_rig_pose_bone_count=len(rig.pose.bones),
        actual_rig_data_bone_count=len(rig.data.bones),actual_profile_joint_count=len(profile['joints']),
        actual_rig_pose_bone_names=list(rig.pose.bones.keys()),
        actual_profile_joint_names=[j['name']for j in profile['joints']],
        actual_scene_frame=bpy.context.scene.frame_current,actual_scene_subframe=bpy.context.scene.frame_subframe,
        actual_active_action=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,
        actual_blender_data_dirty=bpy.data.is_dirty)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required for Blender witness')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--contract',type=Path,required=True)
    p.add_argument('--failed-author',type=Path,required=True)
    p.add_argument('--failed-author-sha256',required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='rodman-source29-initial-integrity-guard-readonly-witness-v1',
        observation_completed=False,source_or_animation_authored=False,source_saved=False,installed=False)
    def save():(out/'guard-diagnosis.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        package=ROOT/'extra_characters/Rodman';V.guard(package);before=V.inventory(package)
        author_path=a.base/'authoring.json';audit_path=a.base/'audit-v1/source-native-tilt-audit.json'
        base=json.loads(author_path.read_bytes());audit=json.loads(audit_path.read_bytes());source=Path(base['candidate'])
        need((sha(source),sha(author_path),sha(audit_path),sha(a.contract))==
             (D.SOURCE25,D.AUTHOR25,D.AUDIT524,D.CONTRACT),'Exact original source25/author/strict524/contract required')
        need(base['pass_all']and audit['pass_all']and audit['quarter_rows']==524 and base['canonical63_RAW']==before,
             'Actual positive V5 and current63 must remain exact')
        need(sha(a.failed_author)==a.failed_author_sha256,'Actual source29 failed receipt must remain immutable')
        failed=json.loads(a.failed_author.read_bytes())
        need(not failed['pass_all']and not failed['source_saved']and
             'Actual28 source bones/25 native body+unused29 and all25 photographic references required'in failed['exception'],
             'Actual preserved first source29 compound-guard failure required')
        expected={**base['all21_reference_Actions'],**base['new4_Actions']}
        profile=load_profile(package/'profile.json')
        source25=snapshot(source,profile)
        checks=dict(action_count25=source25['actual_action_count']==25,
            exact_all25_Action_fingerprint_map=source25['action_sha256']==expected,
            exact_historical_asset_fingerprint=source25['asset_sha256']==base['original_source_assets_sha256'],
            source_rig_pose_bones28=source25['actual_rig_pose_bone_count']==28,
            profile_joint_count26=source25['actual_profile_joint_count']==26)
        # Historical hash remains the authority. Reference data is called an
        # expected asset record ONLY if its exact fingerprint really matches.
        reference=package/'rodman.blend'
        need(sha(reference)==base['canonical63_RAW']['rodman.blend'],'Protected actual canonical source21 differs')
        source21=snapshot(reference,profile)
        baseline_is_expected=source21['asset_sha256']==base['original_source_assets_sha256']
        asset_delta=differences(source21['assets'],source25['assets'])
        per_action=[]
        for name in sorted(set(expected)|set(source25['actions'])):
            actual=source25['action_sha256'].get(name);wanted=expected.get(name)
            row=dict(name=name,expected_sha256=wanted,actual_sha256=actual,exact_match=actual==wanted)
            if name in source21['actions']:
                row['canonical_reference_sha256']=source21['action_sha256'][name]
                row['canonical_reference_matches_expected']=source21['action_sha256'][name]==wanted
                row['exact_raw_delta_from_current21_reference']=differences(source21['actions'][name],source25['actions'].get(name))
            else:row['expected_raw_record_available']=False
            per_action.append(row)
        for label,data in(('source25',source25),('current21-reference',source21)):
            (out/(label+'-assets.json')).write_text(json.dumps(data['assets'],indent=2)+'\n',encoding='utf-8',newline='\n')
            (out/(label+'-Actions.json')).write_text(json.dumps(data['actions'],indent=2)+'\n',encoding='utf-8',newline='\n')
        need(V.inventory(package)==before and sha(source)==D.SOURCE25 and sha(author_path)==D.AUTHOR25 and
             sha(audit_path)==D.AUDIT524 and sha(a.failed_author)==a.failed_author_sha256,
             'Read-only witness changed protected source/current63/failed evidence')
        result.update(observation_completed=True,original_author_guard_clauses=checks,
            original_author_compound_guard_would_pass=all(checks.values()),
            expected_Action_count=len(expected),actual_Action_count=source25['actual_action_count'],
            expected_asset_sha256=base['original_source_assets_sha256'],actual_source25_asset_sha256=source25['asset_sha256'],
            current21_reference_asset_sha256=source21['asset_sha256'],current21_reference_matches_historical_expected_assets=baseline_is_expected,
            exact_source25_minus_current21_asset_delta=asset_delta,
            asset_delta_is_against_verified_historical_expected_record=baseline_is_expected,
            every_declared_Action_comparison=per_action,
            actual_source25_rig_and_profile={k:v for k,v in source25.items()if k not in('actions','assets','action_sha256')},
            actual_source21_rig_and_profile={k:v for k,v in source21.items()if k not in('actions','assets','action_sha256')},
            action_or_asset_normalization_performed=False,float_tolerance_applied=False,
            input_source_sha256=D.SOURCE25,base_author_sha256=D.AUTHOR25,original_failed_author_sha256=a.failed_author_sha256,
            original_current63_RAW=before,all63_and_all_original_inputs_RAW_unchanged=True,helper_sha256=sha(__file__),
            snapshot_files_sha256={p.name:sha(p)for p in out.glob('*.json')if p.name!='guard-diagnosis.json'},
            colourspace_warning_causality='Undetermined until actual differing fields are inspected; warnings alone are not a source change proof',
            source29_author_acceptance=False)
        save()
        print(json.dumps(dict(observation_completed=True,original_guard_clauses=checks,
            mismatching_Actions=[r['name']for r in per_action if not r['exact_match']],
            asset_delta_fields=len(asset_delta),reference_matches_expected_assets=baseline_is_expected)))
    except BaseException:
        result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
