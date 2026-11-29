"""Append seven unbound original ground Actions to the actual accepted23 source."""
import argparse,os,sys,traceback
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import ground_reach_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root-owned existing sole heavy lease required')
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='zangief-source23-original-ground7-reach-v2',pass_all=False,installed=False,native_binding_or_gameplay_accepted=False)
    def save():(out/'authoring.json').write_bytes(D.encode(result))
    try:
        old,export,proof=D.base();source=Path(old['candidate']);before=D.inventory(D.PACKAGE)
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.),'Actual source23 must already be saved60/1; never silently retime')
        profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        old_actions=S.actions();asset=S.I.digest(S.I.assets(rig))
        D.need(old_actions==proof['all23_Actions']and len(old_actions)==23 and asset==proof['source_asset_sha256'],
            'Exact accepted23 Actions/assets required, never reset to source17')
        protected=S.protected23(rig,profile,proof,output=out)
        protected_commands={}
        for name in('moves_data.asm','tilt_data.asm','jab_data.asm'):
            data=(D.EXPORT/name).read_bytes();(out/name).write_bytes(data);protected_commands[name]=D.sha(out/name)
        idle=S.I.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0);g=S.guide(rig,idle)
        new={};construction=[];joins=[];max_key=0.
        for slot,row in D.MOTIONS.items():
            D.need(row['action']not in bpy.data.actions,'Never duplicate an existing owned ground Action')
            poses=[]
            for tick in range(row['duration']+1):
                detail=S.pose(rig,idle,g,slot,tick);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
                construction.append(dict(slot=slot,tick=tick,**detail))
            action=bpy.data.actions.new(row['action']);action.use_fake_user=True
            action['original_design']='Original measured-leg wrestler locomotion; unbound source-only, no extracted motion or velocity retuning'
            max_key=max(max_key,S.key(rig,action,poses,profile))
            data,report=S.export_action(profile,rig,action,loop=row['loop'])
            D.need((report['duration_ticks'],report['loop'],report['source_fps'])==(row['duration'],row['loop'],60),
                'New own clock/loop/source60Hz changed')
            path=out/'animations'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(data)
            new[slot]=dict(action=action.name,loop=row['loop'],sha256=D.sha(path),report=report)
            for tick in(0,row['duration']):
                actual=S.I.sample(rig,action,tick)
                error=max(abs(actual[n][r][c]-m[r][c])for n,m in idle.items()for r in range(4)for c in range(4))
                D.need(error<=2e-5,'Ground endpoint failed exact ownIdle join')
                joins.append(dict(slot=slot,tick=tick,reference='IDLE',basis_error=error))
        D.need(S.I.digest(S.I.assets(rig))==asset and all(S.actions().get(n)==h for n,h in old_actions.items()),
            'Ground study changed protected23 Actions/selected persistent assets')
        S.protected23(rig,profile,proof)
        candidate=out/'zangief-ground7.blend';bpy.context.preferences.filepaths.save_version=0
        scene.render.fps=60;scene.render.fps_base=1
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        saved=D.sha(candidate);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        D.need((bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.)and len(bpy.data.actions)==30 and
            S.I.digest(S.I.assets(rig))==asset and all(S.actions().get(n)==h for n,h in old_actions.items()),
            'Saved/readback source30 changed60Hz,protected23 or selected assets')
        S.protected23(rig,profile,proof)
        for slot,row in new.items():
            again,_=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            D.need(again==(out/'animations'/(slot+'.bin')).read_bytes(),'Readback changed a new source/packed clip')
        D.need(D.sha(source)==D.SOURCE and D.inventory(D.PACKAGE)==before and D.sha(candidate)==saved,
            'Study changed original source23/current43 or saved candidate')
        result.update(pass_all=True,base_source_sha256=D.SOURCE,base_author_sha256=D.AUTHOR,base_export_sha256=D.SOURCE_EXPORT,
            candidate=str(candidate),candidate_sha256=saved,actual_source_Actions=30,
            preserved23_actions=old_actions,new7_actions={r['action']:S.actions()[r['action']]for r in new.values()},
            all30_actions=S.actions(),source_asset_sha256=asset,protected23_exports=protected,new_animation_reports=new,
            canonical43_RAW=before,protected23_save_reload_reexports_exact=True,old4093_model_Main_reexports_exact=True,
            source_integer_construction=construction,source_endpoint_joins=joins,maximum_keyed_basis_error=max_key,
            measured_legs={side:dict(length_m=guide['leg_length_m'],upper_m=guide['upper_length_m'],lower_m=guide['lower_length_m'],
                measured_Idle_pole_magnitude_m=guide['measured_Idle_pole_magnitude_m'],
                authored_basis_guide_used=guide['authored_basis_guide_used'])for side,guide in g.items()},
            helper_sha256=D.sha(__file__),data_sha256=D.sha(D.__file__),scene_helper_sha256=D.sha(S.__file__),
            protected_command_streams=protected_commands,strict1347_and_full_source_packed_visuals_pending=True,
            no_native_root_TransN_velocity_input_or_physics_change=True,
            actual_causal_witness_sha256=D.WITNESS_SHA,original_solve_leg_and_epsilon_unchanged=True,
            declared_reach_reserve_fraction=D.RESERVE_FRACTION,declared_lowering_bound_fraction=D.MAX_LOWERING_FRACTION,
            maximum_actual_lowering_source_m=max(row['lowering_source_m']for row in construction),
            maximum_actual_reserve_source_m=max(row['reserve_source_m']for row in construction),
            reach_correction_summaries={slot:dict(
                actual_corrected_integer_poses=sum(row['lowering_source_m']>0 for row in construction if row['slot']==slot),
                maximum_actual_lowering_source_m=max(row['lowering_source_m']for row in construction if row['slot']==slot),
                maximum_consecutive_correction_delta_source_m=max(abs(a['lowering_source_m']-b['lowering_source_m'])for a,b in zip(
                    [r for r in construction if r['slot']==slot],[r for r in construction if r['slot']==slot][1:])),
                first_and_last_correction_source_m=[r['lowering_source_m']for r in construction if r['slot']==slot and r['tick']in(0,tuning['duration'])])
                for slot,tuning in D.MOTIONS.items()})
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
