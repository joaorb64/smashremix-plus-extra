"""Append nine original ordinary-air body takes; preserve qualified source44/native43."""
import argparse,json,os,sys,traceback
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(Path(__file__).parent)]
from scripts.achilles import air_study_data_v1 as D,air_study_scene_v1 as S


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=a.output_dir.resolve();D.need(not out.exists(),'Preserve every source attempt');out.mkdir(parents=True)
    result=dict(schema='achilles-unbound-air-source53-v1',pass_all=False,unbound_source_study=True,installed=False,gameplay_binding=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    try:
        before,reference=D.baseline();bpy.ops.wm.open_mainfile(filepath=str(D.PACKAGE/'achilles.blend'),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];manifest=D.read(D.PACKAGE/'source-manifest.json')
        profile=S.load_profile(D.PACKAGE/'profile.json');S.require_mapping(profile)
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and len(manifest['animations'])==43,'Actual saved60/1/source44/native43 required')
        old=S.actions();expected={r['action']for r in manifest['animations'].values()}|{'ACHILLES_ARTICULATION_CHECK'}
        D.need(len(old)==44 and set(old)==expected and not any('ACHILLES_'+s in old for s in D.MOTIONS),'Exact44 ledger; no duplicate ordinary air source')
        assets=D.digest(S.assets(rig));protected=S.protected43(profile,rig,manifest)
        (out/'animations').mkdir();reports={}
        for slot,row in D.MOTIONS.items():
            frames=[]
            for tick in range(row['duration']+1):
                scene.frame_set(tick);S.pose(rig,slot,tick);frames.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            action=S.key(rig,'ACHILLES_'+slot,frames,profile)
            action['achilles_unbound_ordinary_air_study']=True;action['gameplay_binding']=False
            for name,tick in (('START',0),('TERMINAL',row['duration'])):action.pose_markers.new(name).frame=tick
            if slot=='AIR_SQUAT':action.pose_markers.new('HELD_OWN_AIR_CONTACT_BASE').frame=3
            data,report=S.export_action(profile,rig,action,loop=row['loop'])
            D.need(report['duration_ticks']==row['duration']and report['loop']==row['loop'],'Own measured source resource timing')
            (out/'animations'/(slot+'.bin')).write_bytes(data)
            reports[slot]=dict(action=action.name,sha256=D.sha(out/'animations'/(slot+'.bin')),report=report,policy=row['policy'])
        D.need(D.digest(S.assets(rig))==assets and all(S.actions()[n]==h for n,h in old.items()),'Original44/assets changed')
        S.protected43(profile,rig,manifest,out/'animations');S.bind(rig,bpy.data.actions['ACHILLES_IDLE'],0)
        scene['achilles_air_source_study']=json.dumps(dict(base_source=D.SOURCE,motions=D.MOTIONS,
            root_TransN_velocity_gravity_jump_count_and_Size_unchanged=True,body_only_no_inherited_XRotN_composite=True))
        candidate=out/'achilles-air-study.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate));bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and len(S.actions())==53 and D.digest(S.assets(rig))==assets and
               all(S.actions()[n]==h for n,h in old.items()),'Saved/readback53/old44/assets must remain exact')
        S.protected43(profile,rig,manifest)
        for slot,row in reports.items():
            data,_=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=D.MOTIONS[slot]['loop'])
            D.need(__import__('hashlib').sha256(data).hexdigest()==row['sha256'],'Readback new packet differs: '+slot)
        D.need(D.baseline()[0]==before,'Canonical86 or ground39/1705 changed')
        result.update(pass_all=True,base_source_sha256=D.SOURCE,candidate_sha256=D.sha(candidate),old44_Actions_exact=True,
            protected43_packets_exact=True,saved_readback_verified=True,all53_Actions=S.actions(),old44_Actions=old,
            original_assets_sha256=assets,protected43_exports=protected,actions=reports,
            complete_package_RAW_before=before,complete_package_RAW_after=before,
            measured_own46_reference_sha256=D.REFERENCE_SHA,motion_defaults=D.MOTIONS,
            declared_body_pose='Pelvis descriptor1/engine5 modest source-world-Z lowering; root0/engine4 and TopN/TransN/physics stay unchanged',
            measured_own_leg_lengths_m={s:S.leg_length(rig,s)for s in'LR'},
            body_only26_no_hidden_root_transport_or_native_binding=True,
            inherited_XRotN_and_actual_squat_visible_cut_heavy_half_rate_pending=True,
            existing_owned_helpless_and_six_landing_categories_not_replaced=True,
            source53_native52_study_not_a_complete_package=True,helper_sha256=D.sha(__file__))
        save();print(json.dumps(dict(pass_all=True,Actions=53,protected_packets=43,new_source_body_packets=9)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
