"""Fresh ignored unbound seven-motion study; source44/native43 remain exact."""
import argparse,json,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix

sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import ground_study_data_v2 as D
import ground_study_scene_v3 as S


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='achilles-unbound-ground-source-refinement-v2',pass_all=False,unbound_source_study=True,installed=False,gameplay_binding=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        rejected=D.reference_inventory();before=D.inventory();D.need(len(before)==86 and before['achilles.blend']==D.SOURCE,'Exact current accepted86/source44 base')
        bpy.ops.wm.open_mainfile(filepath=str(D.PACKAGE/'achilles.blend'),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];manifest=D.read(D.PACKAGE/'source-manifest.json')
        profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and len(manifest['animations'])==43,'Saved60/1 and protected43')
        old=S.actions();expected={r['action']for r in manifest['animations'].values()}|{'ACHILLES_ARTICULATION_CHECK'}
        D.need(len(old)==44 and set(old)==expected and not any('ACHILLES_'+s in old for s in D.MOTIONS),
               'Inspect exact44 ledger first; fail if any owned locomotion already exists')
        original_assets=D.digest(S.assets(rig));old_exports=S.protected43(profile,rig,manifest)
        anim=out/'animations';anim.mkdir();reports={}
        for slot,row in D.MOTIONS.items():
            frames=[]
            for tick in range(row['duration']+1):
                scene.frame_set(tick);S.pose(rig,slot,tick);frames.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            action=S.key(rig,'ACHILLES_'+slot,frames,profile)
            data,report=S.export_action(profile,rig,action,loop=row['loop'])
            (anim/(slot+'.bin')).write_bytes(data);reports[slot]=dict(action=action.name,sha256=D.sha(anim/(slot+'.bin')),report=report)
        D.need(D.digest(S.assets(rig))==original_assets and all(S.actions()[n]==h for n,h in old.items()),'Old44/assets changed')
        S.protected43(profile,rig,manifest,anim)
        S.bind(rig,bpy.data.actions['ACHILLES_IDLE'],0)
        candidate=out/'achilles-ground-study.blend';scene['achilles_ground_study_unbound']=json.dumps(dict(base_source=D.SOURCE,
            original44=old,motions=D.MOTIONS,no_gameplay_root_trajectory=True,no_slot_or_attribute_changes=True))
        bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and len(bpy.data.actions)==51 and
               D.digest(S.assets(rig))==original_assets and all(S.actions()[n]==h for n,h in old.items()),'Saved/readback51 or old44/assets differ')
        S.protected43(profile,rig,manifest)
        for slot,row in reports.items():
            data,_=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=D.MOTIONS[slot]['loop'])
            D.need(__import__('hashlib').sha256(data).hexdigest()==row['sha256'],'Saved new packet differs: '+slot)
        D.need(D.inventory()==before and D.reference_inventory()==rejected,'Canonical86 or rejected51/50/movies changed')
        result.update(pass_all=True,base_source_sha256=D.SOURCE,candidate_sha256=D.sha(candidate),old44_Actions_exact=True,
            protected43_packets_exact=True,saved_readback_verified=True,all51_Actions=S.actions(),old44_Actions=old,
            original_assets_sha256=original_assets,protected_export_recipe='Existing export_action(profile,rig,Action,loop=manifest report loop), default sampling; checked before append/before save/after reload',
            protected43_exports=old_exports,actions=reports,complete_package_RAW_before=before,complete_package_RAW_after=before,
            in_place_no_root_TransN_or_gameplay_velocity=True,timing_defaults=D.MOTIONS,
            live_foot_synchronization_verified=False,source51_and_native50_study_only=True,author_sha256=D.sha(__file__),
            rejected_reference_RAW=rejected,source_refinement_cause_sha256=D.REFERENCE_PINS['encoded-v1/worker-full-ground-visual-review-v1.json'],
            declared_visual_body_pose_choice=D.BODY_POSE_CHOICE,own_source_leg_lengths_m={s:S.leg_length(rig,s)for s in 'LR'},
            root0_engine4_immutable_and_pelvis1_engine5_authored=True)
        save();print(json.dumps(dict(pass_all=True,Actions=51,protected_packets=43,new_unbound_packets=7)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
