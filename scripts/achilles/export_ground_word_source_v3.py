"""Original54 source exports + immutable source55 + matched derived active50."""
import argparse,json,os,shutil,sys,traceback
from pathlib import Path
import bpy
ROOT=Path.cwd().resolve();sys.path[:0]=[str(ROOT)]
from scripts.achilles import ground_word_export_contract_v3 as C
from scripts.achilles import ground_word_policy_v2 as P
from scripts.achilles import ground_reach_data_v4 as D
from scripts.achilles import ground_reach_scene_v4 as S


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease only')
    ap=argparse.ArgumentParser();ap.add_argument('--output-dir',type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);interval=C.interval_guard()
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    r=dict(schema='achilles-source55-protected54-active50-derived-two-word-export-v3',pass_all=False,
        installed=False,source_pose_or_Actions_changed=False,full1319_visual_native_or_GPU_accepted=False)
    def save():(out/'derived-export.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    try:
        author=P.guard();before=D.inventory();refs=D.reference_inventory();oldfiles=C.inventory(P.STUDY)
        ledger=C.ledger54(author);profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        (out/'protected54').mkdir();(out/'animations').mkdir()
        for name in('main.bin','character.bin','profile.json'):shutil.copyfile(D.PACKAGE/name,out/name)
        shutil.copyfile(P.STUDY/'achilles-ground-study.blend',out/'achilles-ground-study.blend')
        active={};protected={};candidates=[];policies=[];source_manifest=D.read(D.PACKAGE/'source-manifest.json')
        for attempt,source in enumerate((P.STUDY/'achilles-ground-study.blend',out/'achilles-ground-study.blend')):
            bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
            D.need(S.actions()==author['all55_Actions']and D.digest(S.assets(rig))==author['original_assets_sha256']and
                   (scene.render.fps,scene.render.fps_base)==(60,1.),'Exact saved/copy-readback55 assets/clock required')
            for name,row in sorted(ledger.items()):
                data,report=S.export_action(profile,rig,bpy.data.actions[name],loop=row['report']['loop'])
                D.need(report['sha256']==row['sha256'],'Original54 source export changed: '+name)
                filename='protected54/'+name+'.bin'
                if attempt==0:(out/filename).write_bytes(data);protected[name]=dict(file=filename,**row)
                else:D.need((out/filename).read_bytes()==data,'Copied saved-source original54 reexport differs: '+name)
            candidate,report,policy=P.export_run(profile,rig,bpy.data.actions[author['actions']['GROUND_RUN']['action']])
            D.need(report['sha256']==interval['candidate_Run_sha256'],'Same interval policy/actual candidate must reproduce')
            candidates.append(candidate);policies.append(policy)
            for path in sorted((P.STUDY/'animations').glob('*.bin')):
                slot=path.stem;data=candidate if slot=='GROUND_RUN'else path.read_bytes()
                if attempt==0:
                    (out/'animations'/path.name).write_bytes(data)
                    source_row=author['actions'][slot]if slot in D.MOTIONS else source_manifest['animations'][slot]
                    active[slot]=dict(action=source_row['action'],sha256=D.sha(out/'animations'/path.name),
                        original_packet_sha256=D.sha(path),policy_applied=slot=='GROUND_RUN')
                else:D.need((out/'animations'/path.name).read_bytes()==data,'Copied source active50 determinism differs')
            D.need(S.actions()==author['all55_Actions']and D.digest(S.assets(rig))==author['original_assets_sha256'],
                   'Source exporter changed original55 Actions/assets')
        D.need(candidates[0]==candidates[1]and policies[0]==policies[1]and len(active)==50 and len(protected)==54 and
               D.inventory()==before and D.reference_inventory()==refs and C.inventory(P.STUDY)==oldfiles,
               'Complete source/old54/active50/reference/current86 preservation required')
        files=C.inventory(out);files.pop('derived-export.json',None)
        D.need(len(files)==108,'Complete physical source/model/profile/54protected/50active transport required')
        r.update(pass_all=True,source55_sha256=P.SOURCE,original_author_sha256=P.AUTHOR,
            actual_interval_sha256=C.INTERVAL_SHA,actual_interval_root_review_sha256=C.ROOT_REVIEW_SHA,
            copied_source55_RAW_exact=D.sha(out/'achilles-ground-study.blend')==P.SOURCE,
            all55_Actions_assets_readback_exact=True,original54_reexports_twice_RAW_exact=True,
            derived_Run_reexports_twice_RAW_equal=True,all55_Actions=author['all55_Actions'],
            original_assets_sha256=author['original_assets_sha256'],canonical86_RAW=before,
            protected54=protected,active50=active,source_to_word_policy=policies[0],files_RAW_sha256=files,
            matched_Main_model_profile_RAW_exact=True,ordinary_flags1_body25_unused_compat26=True,
            model_or_mesh_or_material_or_UV_or_pixel_or_rig_or_physics_changed=False,
            protected_old52_plus_V4_Run_Dash54_unique=True,helper_sha256=D.sha(__file__),
            policy_helper_sha256=D.sha(P.__file__),contract_helper_sha256=D.sha(C.__file__))
        save()
    except BaseException:r['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(r['exception']);raise


if __name__=='__main__':main()
