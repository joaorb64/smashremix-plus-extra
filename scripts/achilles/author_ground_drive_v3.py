"""Append two drive Actions in a separate source53 branch, never replace V2."""
import argparse,json,os,sys,traceback
from pathlib import Path
import bpy
sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import ground_drive_data_v3 as D
import ground_drive_scene_v3 as S


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='achilles-unbound-ground-body-drive-source-v3',pass_all=False,unbound_source_study=True,installed=False,gameplay_binding=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        references=D.reference_inventory();before=D.inventory();old_author=D.read(D.REFERENCE/'authoring.json')
        D.need(len(before)==86 and before['achilles.blend']==D.SOURCE,'Exact accepted86/source44 base')
        bpy.ops.wm.open_mainfile(filepath=str(D.REFERENCE/'achilles-ground-study.blend'),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];manifest=D.read(D.PACKAGE/'source-manifest.json')
        profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        old51=S.actions();assets=D.digest(S.assets(rig))
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.) and old51==old_author['all51_Actions'] and
               len(old51)==51 and assets==old_author['original_assets_sha256'],'Exact V2 source51/60Hz/assets')
        original_dir=out/'v2-protected-animations';original_dir.mkdir()
        original50=S.protected50(profile,rig,manifest,original_dir)
        anim=out/'animations';anim.mkdir();S.protected43(profile,rig,manifest,anim)
        reports={}
        for slot,row in D.MOTIONS.items():
            if slot in D.CHANGED:
                frames=[]
                for tick in range(row['duration']+1):
                    scene.frame_set(tick);S.pose(rig,slot,tick)
                    frames.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
                action=S.key(rig,D.ACTIONS[slot],frames,profile)
            else:action=bpy.data.actions[D.ACTIONS[slot]]
            data,report=S.export_action(profile,rig,action,loop=row['loop'])
            if slot not in D.CHANGED:D.need(data==(D.REFERENCE/'animations'/(slot+'.bin')).read_bytes(),'One of the five active V2 packets changed')
            (anim/(slot+'.bin')).write_bytes(data);reports[slot]=dict(action=action.name,sha256=D.sha(anim/(slot+'.bin')),report=report)
        D.need(len(S.actions())==53 and all(S.actions()[n]==h for n,h in old51.items()) and
               D.digest(S.assets(rig))==assets,'Original51 Actions/assets changed before save')
        S.protected50(profile,rig,manifest)
        S.bind(rig,bpy.data.actions['ACHILLES_IDLE'],0)
        candidate=out/'achilles-ground-study.blend'
        scene['achilles_ground_drive_v3_unbound']=json.dumps(dict(V2_source=D.REFERENCE_PINS['achilles-ground-study.blend'],
            original51=old51,active_actions=D.ACTIONS,drive_defaults=D.DRIVE,no_gameplay_root_trajectory=True,no_slot_or_attribute_changes=True))
        bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.) and len(S.actions())==53 and
               all(S.actions()[n]==h for n,h in old51.items()) and D.digest(S.assets(rig))==assets,'Saved53/old51/assets readback changed')
        S.protected50(profile,rig,manifest)
        for slot,row in reports.items():
            data,_=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=D.MOTIONS[slot]['loop'])
            D.need(data==(anim/(slot+'.bin')).read_bytes(),'Saved active packet changed: '+slot)
        D.need(D.inventory()==before and D.reference_inventory()==references,'Canonical86 or V1/V2 references changed')
        result.update(pass_all=True,base_source_sha256=D.SOURCE,input_V2_source_sha256=D.REFERENCE_PINS['achilles-ground-study.blend'],
            candidate_sha256=D.sha(candidate),all53_Actions=S.actions(),old51_V2_Actions=old51,old44_Actions=old_author['old44_Actions'],
            old44_Actions_exact=True,old51_V2_Actions_exact=True,protected43_packets_exact=True,protected50_V2_packets_exact=True,
            unchanged_five_active_packets_exact=True,saved_readback_verified=True,original_assets_sha256=assets,
            actions=reports,active_action_names=D.ACTIONS,protected50_V2_exports=original50,
            complete_package_RAW_before=before,complete_package_RAW_after=before,rejected_reference_RAW=references,
            timing_defaults=D.MOTIONS,declared_visual_body_pose_choice=D.BODY_POSE_CHOICE,drive_defaults=D.DRIVE,
            cause_full96_review_sha256=D.REFERENCE_PINS['encoded-v2/worker-full-visual-review-v2.json'],
            root0_engine4_immutable_and_pelvis1_engine5_authored=True,in_place_no_root_TransN_or_gameplay_velocity=True,
            source53_ground_branch_not_air_study=True,source53_active7_plus_protected50_only=True,
            author_sha256=D.sha(__file__),live_foot_synchronization_verified=False)
        save();print(json.dumps(dict(pass_all=True,Actions=53,protected_V2_packets=50,new_drive_packets=2,unchanged_active_packets=5)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
