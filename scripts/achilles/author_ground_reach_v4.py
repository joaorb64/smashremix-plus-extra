"""Append two reach-supported drive Actions in a fresh source55 ground branch."""
import argparse,json,os,sys,traceback
from pathlib import Path
import bpy
sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import ground_reach_data_v4 as D
import ground_reach_scene_v4 as S


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='achilles-unbound-ground-reach-source-v4',pass_all=False,unbound_source_study=True,installed=False,gameplay_binding=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        references=D.reference_inventory();before=D.inventory();old_author=D.read(D.REFERENCE/'authoring.json')
        D.need(len(before)==86 and before['achilles.blend']==D.SOURCE,'Exact accepted86/source44 base')
        bpy.ops.wm.open_mainfile(filepath=str(D.REFERENCE/'achilles-ground-study.blend'),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];manifest=D.read(D.PACKAGE/'source-manifest.json')
        profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        old53=S.actions();assets=D.digest(S.assets(rig))
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.) and old53==old_author['all53_Actions'] and
               len(old53)==53 and assets==old_author['original_assets_sha256'],'Exact V3 source53/60Hz/assets')
        (out/'v2-protected-animations').mkdir();(out/'v3-protected-animations').mkdir()
        original52,protected50_V3=S.protected52(profile,rig,manifest,out)
        anim=out/'animations';anim.mkdir();S.protected43(profile,rig,manifest,anim)
        reports={};reach_rows=[]
        for slot,row in D.MOTIONS.items():
            if slot in D.CHANGED:
                frames=[]
                for tick in range(row['duration']+1):
                    scene.frame_set(tick);reach_rows.append(dict(slot=slot,tick=tick,**S.pose(rig,slot,tick)))
                    frames.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
                action=S.key(rig,D.ACTIONS[slot],frames,profile)
            else:action=bpy.data.actions[D.ACTIONS[slot]]
            data,report=S.export_action(profile,rig,action,loop=row['loop'])
            if slot not in D.CHANGED:D.need(data==(D.REFERENCE/'animations'/(slot+'.bin')).read_bytes(),'One of the five active V2 packets changed')
            (anim/(slot+'.bin')).write_bytes(data);reports[slot]=dict(action=action.name,sha256=D.sha(anim/(slot+'.bin')),report=report)
        D.need(len(S.actions())==55 and all(S.actions()[n]==h for n,h in old53.items()) and
               D.digest(S.assets(rig))==assets,'Original53 Actions/assets changed before save')
        S.protected52(profile,rig,manifest)
        S.bind(rig,bpy.data.actions['ACHILLES_IDLE'],0)
        candidate=out/'achilles-ground-study.blend'
        scene['achilles_ground_reach_v4_unbound']=json.dumps(dict(V3_source=D.REFERENCE_PINS['achilles-ground-study.blend'],
            original53=old53,active_actions=D.ACTIONS,drive_defaults=D.DRIVE,no_gameplay_root_trajectory=True,no_slot_or_attribute_changes=True))
        bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.) and len(S.actions())==55 and
               all(S.actions()[n]==h for n,h in old53.items()) and D.digest(S.assets(rig))==assets,'Saved55/old53/assets readback changed')
        S.protected52(profile,rig,manifest)
        for slot,row in reports.items():
            data,_=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=D.MOTIONS[slot]['loop'])
            D.need(data==(anim/(slot+'.bin')).read_bytes(),'Saved active packet changed: '+slot)
        D.need(D.inventory()==before and D.reference_inventory()==references,'Canonical86 or V1/V2 references changed')
        result.update(pass_all=True,base_source_sha256=D.SOURCE,input_V3_source_sha256=D.REFERENCE_PINS['achilles-ground-study.blend'],
            candidate_sha256=D.sha(candidate),all55_Actions=S.actions(),old53_V3_Actions=old53,old44_Actions=old_author['old44_Actions'],
            old44_Actions_exact=True,old53_Actions_exact=True,protected43_packets_exact=True,protected52_unique_old_packet_exports_exact=True,
            unchanged_five_active_packets_exact=True,saved_readback_verified=True,original_assets_sha256=assets,
            actions=reports,active_action_names=D.ACTIONS,protected52_unique_old_exports=original52,protected50_V3_exports=protected50_V3,
            complete_package_RAW_before=before,complete_package_RAW_after=before,rejected_reference_RAW=references,
            timing_defaults=D.MOTIONS,declared_visual_body_pose_choice=D.BODY_POSE_CHOICE,drive_defaults=D.DRIVE,
            cause_actual_foot_witness_sha256=D.WITNESS_SHA,reach_rows=reach_rows,
            maximum_actual_lowering_source_m=max(row['lowering_source_m'] for row in reach_rows),
            maximum_actual_reserve_source_m=max(row['reserve_source_m'] for row in reach_rows),
            declared_lowering_bound_fraction=D.MAX_LOWERING_FRACTION,declared_reserve_fraction=D.RESERVE_FRACTION,
            root0_engine4_immutable_and_pelvis1_engine5_authored=True,in_place_no_root_TransN_or_gameplay_velocity=True,
            source55_ground_branch_not_air_study=True,source55_active7_plus_protected52_unique_only=True,
            author_sha256=D.sha(__file__),live_foot_synchronization_verified=False)
        save();print(json.dumps(dict(pass_all=True,Actions=55,protected_unique_old_packets=52,new_reach_packets=2,unchanged_active_packets=5)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
