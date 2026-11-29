"""Append nine ordinary-air source studies to exact accepted23; no bindings."""
import argparse,os,sys,traceback
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import air_motion_data_v1 as D
from scripts.zangief import air_motion_scene_v1 as S


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='zangief-source23-original-air9-v1',pass_all=False,installed=False,native_binding_or_gameplay_accepted=False)
    def save():(out/'authoring.json').write_bytes(D.encode(result))
    try:
        old,export,proof=D.base();source=Path(old['candidate']);before=D.inventory(D.PACKAGE)
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.),'Actual source23 must be saved60/1; never silently retime')
        profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        old_actions=S.actions();asset=S.I.digest(S.I.assets(rig))
        D.need(old_actions==proof['all23_Actions']and len(old_actions)==23 and asset==proof['source_asset_sha256'],
            'Exact accepted23 source required; never replace it with source17 or an unexecuted ground study')
        protected=S.protected23(rig,profile,proof,output=out);commands={}
        for name in('moves_data.asm','tilt_data.asm','jab_data.asm'):
            (out/name).write_bytes((D.EXPORT/name).read_bytes());commands[name]=D.sha(out/name)
        idle=S.I.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0);guides=S.guide(rig,idle)
        refs={name:S.reference(rig,idle,guides,name)for name in('IDLE','LAUNCH','FALL')}
        new={};construction=[];joins=[];max_key=0.
        for slot,row in D.MOTIONS.items():
            D.need(row['action']not in bpy.data.actions,'Never duplicate an existing owned source Action')
            poses=[]
            for tick in range(row['native_duration']+1):
                detail=S.pose(rig,idle,guides,slot,tick);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
                construction.append(dict(slot=slot,animation_tick=tick,nominal_presentation_tick=tick/row['rate'],**detail))
            action=bpy.data.actions.new(row['action']);action.use_fake_user=True
            action['original_design']='Original measured-leg wrestler air silhouette; root physics and native callbacks unbound'
            action['nominal_presentation_rate']=row['rate'];action['nominal_presentation_intervals']=row['duration']
            if slot=='AIR_SQUAT':action.pose_markers.new('SOURCE_LAUNCH_JOIN').frame=row['native_duration']
            max_key=max(max_key,S.key(rig,action,poses,profile))
            data,report=S.export_action(profile,rig,action,loop=row['loop'])
            D.need((report['duration_ticks'],report['loop'],report['source_fps'])==(row['native_duration'],row['loop'],60),
                'Saved Action/native animation-clock/source60Hz identity changed')
            path=out/'animations'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(data)
            new[slot]=dict(action=action.name,loop=row['loop'],sha256=D.sha(path),report=report,
                nominal_presentation_rate=row['rate'],nominal_presentation_intervals=row['duration'],actual_native_updates_unproved=True)
            for tick,label in((0,row['start']),(row['native_duration'],row['end'])):
                actual=S.I.sample(rig,action,tick);expected=refs[label]
                error=max(abs(actual[n][r][c]-m[r][c])for n,m in expected.items()for r in range(4)for c in range(4))
                D.need(error<=2e-5,'Actual source air endpoint failed its explicit owned reference')
                joins.append(dict(slot=slot,animation_tick=tick,reference=label,basis_error=error))
        D.need(S.I.digest(S.I.assets(rig))==asset and all(S.actions().get(n)==h for n,h in old_actions.items()),
            'Air study changed protected23 Actions or selected persistent assets')
        S.protected23(rig,profile,proof);candidate=out/'zangief-air9.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);saved=D.sha(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        D.need((bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.)and len(bpy.data.actions)==32 and
            S.I.digest(S.I.assets(rig))==asset and all(S.actions().get(n)==h for n,h in old_actions.items()),
            'Saved/readback source32 changed60Hz, protected23 Actions or selected assets')
        S.protected23(rig,profile,proof)
        for slot,row in new.items():
            again,_=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            D.need(again==(out/'animations'/(slot+'.bin')).read_bytes(),'Readback changed a new air packet')
        D.need(D.sha(source)==D.SOURCE and D.inventory(D.PACKAGE)==before and D.sha(candidate)==saved,
            'Study changed original source23/current43 or saved candidate')
        result.update(pass_all=True,base_source_sha256=D.SOURCE,base_author_sha256=D.AUTHOR,base_export_sha256=D.SOURCE_EXPORT,
            candidate=str(candidate),candidate_sha256=saved,actual_source_Actions=32,preserved23_actions=old_actions,
            new9_actions={r['action']:S.actions()[r['action']]for r in new.values()},all32_actions=S.actions(),source_asset_sha256=asset,
            protected23_exports=protected,new_animation_reports=new,canonical43_RAW=before,
            protected23_save_reload_reexports_exact=True,old4093_model_Main_reexports_exact=True,
            source_integer_construction=construction,source_endpoint_joins=joins,maximum_keyed_basis_error=max_key,
            source60Hz_native_animation_intervals={k:r['native_duration']for k,r in D.MOTIONS.items()},
            nominal_presentation_intervals={k:r['duration']for k,r in D.MOTIONS.items()},
            nominal_rates={k:r['rate']for k,r in D.MOTIONS.items()},heavy22_is_nominal11_div_half_not_observed_game_updates=True,
            helper_sha256=D.sha(__file__),data_sha256=D.sha(D.__file__),scene_helper_sha256=D.sha(S.__file__),
            protected_command_streams=commands,strict861_full_source_packed_visuals_pending=True,
            all_old_special_fall_landing_SPD_lariat_and_jabs_exact=True,no_native_root_TransN_hiddenXRotN_or_physics_change=True)
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
