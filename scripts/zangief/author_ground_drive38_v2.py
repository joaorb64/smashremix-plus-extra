"""Append three Run/Dash/Brake acting variants to exact saved35, never install."""
import argparse
import os
from pathlib import Path
import sys
import traceback
import bpy
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.zangief import ground_drive38_data_v2 as D
from scripts.zangief import ground_drive38_scene_v2 as A
S=A.S


def markers(action):
    return [dict(name=m.name,frame=m.frame)for m in action.pose_markers]


def preserve_parent7(rig,profile,out,write):
    result={}
    for slot,row in D.PARENT.MOTIONS.items():
        data,report=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        D.need(data==(D.BASE/'animations'/(slot+'.bin')).read_bytes()and
               report['sha256']==D.PARENT.PACKET_SHA[slot],'Protected saved35 packet changed: '+slot)
        result[slot]=report['sha256']
        if write:
            path=out/'parent-active7'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(data)
            if slot not in D.SLOTS:
                path=out/'animations'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(data)
    return result


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=args.output.resolve()
    D.need(out==D.STUDY.resolve()and not out.exists(),'Fresh named source38 study only')
    parent=D.require_parent();old,export,proof=S.D.base();before=D.inventory(D.PACKAGE)
    out.mkdir(parents=True)
    result=dict(schema='zangief-source38-three-acting-variants-v2',pass_all=False,
        installed=False,full319_or1347_native_or_visual_accepted=False)
    def save():(out/'authoring.json').write_bytes(D.encode(result))
    try:
        bpy.ops.wm.open_mainfile(filepath=parent['candidate'],load_ui=False)
        scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=S.load_profile(D.PACKAGE/'profile.json')
        S.D.require_mapping(profile)
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and
               S.actions()==parent['all35_actions']and
               S.I.digest(S.I.assets(rig))==parent['source_asset_sha256'],
               'Exact saved35/60Hz/assets required, never source17/source23 reset')
        preserved=S.actions();protected=S.protected23(rig,profile,proof,output=out)
        original7=preserve_parent7(rig,profile,out,True)
        for name in parent['protected_command_streams']:
            (out/name).write_bytes((D.BASE/name).read_bytes())
        idle_name=proof['animations']['IDLE']['action']
        idle=S.I.sample(rig,bpy.data.actions[idle_name],0);guides=S.guide(rig,idle)
        new={};construction=[];joins=[];maximum_key=0.;marker_records={}
        for slot,row in D.MOTIONS.items():
            base_name=D.PARENT.MOTIONS[slot]['action'];base=bpy.data.actions[base_name]
            D.need(row['action']not in bpy.data.actions,'Never replace or duplicate a historical Action')
            old_markers=markers(base);poses=[]
            for tick in range(row['duration']+1):
                detail=A.pose(rig,idle,guides,slot,tick)
                poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
                construction.append(detail)
            action=base.copy();action.name=row['action'];action.use_fake_user=True
            action['uninstalled_acting_variant_of']=base_name
            action['actual_old_source35_visual_review_sha256']=D.REASON_SHA
            action['source38_study_only_no_gameplay_binding']=True
            rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
            maximum_key=max(maximum_key,S.key(rig,action,poses,profile))
            D.need(markers(action)==old_markers,'Every original timing marker must copy exactly')
            marker_records[slot]=old_markers
            data,report=S.export_action(profile,rig,action,loop=row['loop'])
            D.need((report['duration_ticks'],report['loop'],report['source_fps'])==
                   (row['duration'],row['loop'],60),'Original clock/loop/60Hz changed')
            path=out/'animations'/(slot+'.bin');path.write_bytes(data)
            new[slot]=dict(action=action.name,loop=row['loop'],sha256=D.sha(path),report=report)
            for tick in (0,row['duration']):
                actual=S.I.sample(rig,action,tick)
                error=max(abs(actual[n][r][c]-m[r][c])for n,m in idle.items()for r in range(4)for c in range(4))
                D.need(error<=2e-5,'Original exact ownIdle source join bound failed')
                joins.append(dict(slot=slot,tick=tick,reference='IDLE',basis_error=error))
            result['construction_progress']=dict(completed_slot=slot,integer_rows=len(construction));save()
        all38=S.actions()
        D.need(len(all38)==38 and all(all38.get(n)==h for n,h in preserved.items())and
               S.I.digest(S.I.assets(rig))==parent['source_asset_sha256']and len(construction)==82,
               'New study changed historical35 Actions/assets or exact82 pose domain')
        S.protected23(rig,profile,proof);D.need(preserve_parent7(rig,profile,out,False)==original7,'Old seven changed')
        S.I.sample(rig,bpy.data.actions[idle_name],0)
        candidate=out/'zangief-ground-drive38.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        saved=D.sha(candidate);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        rig=bpy.data.objects['HumanoidRig']
        D.need((bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.)and
               S.actions()==all38 and S.I.digest(S.I.assets(rig))==parent['source_asset_sha256'],
               'Full save/readback changed all38 Actions/assets/60Hz')
        D.need(S.protected23(rig,profile,proof)==protected and
               preserve_parent7(rig,profile,out,False)==original7,'Readback changed old23 or saved35 seven exports')
        for slot,row in D.MOTIONS.items():
            data,report=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            D.need(data==(out/'animations'/(slot+'.bin')).read_bytes()and report==new[slot]['report']and
                   markers(bpy.data.actions[row['action']])==marker_records[slot],
                   'Readback changed a new exact packet/report/marker ledger')
        D.need(D.sha(candidate)==saved and D.inventory(D.PACKAGE)==before and
               D.sha(parent['candidate'])==D.PARENT.SOURCE_SHA,'Author changed saved35/current43 or candidate')
        D.require_parent()
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=saved,
            base_source35_sha256=D.PARENT.SOURCE_SHA,base_source35_author_sha256=D.PARENT.AUTHOR_SHA,
            parent_visual_review_sha256=D.REASON_SHA,actual_source_Actions=38,active_packet_count=30,
            preserved35_actions=preserved,appended3_actions={n:h for n,h in all38.items()if n not in preserved},
            all38_actions=all38,source_asset_sha256=parent['source_asset_sha256'],canonical43_RAW=before,
            protected23_exports=protected,parent_active7_packet_sha256=original7,
            motions=D.MOTIONS,acting_defaults=D.ACTING,new_animation_reports=new,markers=marker_records,
            loop_pelvis_drop_recipe=D.POSE_RECIPE,actual_V1_failure_witness_sha256=D.WITNESS_SHA,
            source_integer_construction=construction,source_endpoint_joins=joins,maximum_keyed_basis_error=maximum_key,
            unchanged_walks_Turn_and_all_historical35=True,
            old_exact_foot_reference_is_historical_not_a_new_variant_acceptance_predicate=True,
            new_feet_require_own_source_packed_absolute2_stance2_floor_minus2=True,
            source_fps=60,source_fps_base=1.,helper_sha256=D.sha(__file__),
            scene_helper_sha256=D.sha(A.__file__),data_helper_sha256=D.sha(D.__file__),
            actual_prefix18_sha256=None,actual_full319_or1347_sha256=None,actual_visual_or_native_approval=None,
            root_TransN_native_physics_model_rig_profile_pixels_or_canonical_changed=False)
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save()
        (out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
