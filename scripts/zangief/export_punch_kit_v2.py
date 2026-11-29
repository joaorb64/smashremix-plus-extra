"""Gated source23/native23 exporter and canonical-only complete51 repeat.

No source save, reauthoring, installation or old proof rebasing. First export
requires actual full316/movie acceptance; canonical repeat uses only its actual
installed source/proof plus explicit original donor files, never ignored studies.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import traceback
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import punch_contract_v2 as C
from scripts.zangief import inspect_tilt_source as I
from scripts.zangief.punch_data import PUNCHES
from scripts.zangief.signature_data import move_data,artifact_digest
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=ROOT/'extra_characters/Zangief');p.add_argument('--donor-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--canonical',action='store_true')
    for name in('study','audit','review','operands','dispatch','capture'):p.add_argument('--'+name,type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);package,donor,out=map(lambda q:q.resolve(),(a.package,a.donor_dir,a.output));out.mkdir(parents=True,exist_ok=False);result=dict(pass_all=False,installed=False,source_saved=False,canonical_only=a.canonical)
    def save():(out/'punch-export.json').write_bytes(C.encode(result))
    try:
        before=C.inventory(package)
        if a.canonical:
            if any((a.study,a.audit,a.review,a.operands,a.dispatch,a.capture)):raise ValueError('Canonical-only repeat refuses ignored study/review/export fallback')
            proof,_=C.guard(package);source=package/'zangief.blend'
        else:
            if not all((a.study,a.audit,a.review,a.operands,a.dispatch,a.capture)):raise ValueError('Actual same-source complete author/strict/movie/dispatch/qualified43 inputs required')
            proof=C.prepare(package,a.study,a.audit,a.review,a.operands,a.dispatch,a.capture);source=Path(json.loads(proof['author_RAW'])['candidate'])
        if C.sha(source)!=C.SOURCE:raise ValueError('Exact actual saved23 source required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(package/'profile.json')
        def source_guard():
            if I.digest(I.assets(rig))!=proof['source_asset_sha256']or {x.name:I.digest(I.action_record(x))for x in bpy.data.actions}!=proof['all23_Actions']or len(bpy.data.actions)!=23:raise ValueError('Actual old17/new6 Actions/selected mesh/skins/rig changed')
        source_guard();main,model,model_report=export_model(profile,rig,(donor/'main.bin').read_bytes(),(donor/'character.bin').read_bytes());old=proof['predecessor43_RAW']
        if hashlib.sha256(main).hexdigest()!=old['main.bin']or hashlib.sha256(model).hexdigest()!=old['character.bin']:raise ValueError('Actual source export changed acquired4093 model/Main/profile native pair')
        files={'main.bin':main,'character.bin':model,'zangief.blend':source.read_bytes()};clips={}
        for slot,row in proof['animations'].items():
            action=bpy.data.actions[row['action']];binary,report=export_action(profile,rig,action,loop=row['loop'])
            if hashlib.sha256(binary).hexdigest()!=row['sha256']:raise ValueError('Saved source23 native clip differs: '+slot)
            if slot in PUNCHES and(report['duration_ticks'],report['loop'],report['source_fps'])!=(PUNCHES[slot]['duration'],PUNCHES[slot]['loop'],60):raise ValueError('Actual six-punch clock/loop/60Hz changed')
            if slot not in PUNCHES and hashlib.sha256(binary).hexdigest()!=old['animations/'+slot+'.bin']:raise ValueError('Preserved17 ground/SPD/lariat native clip changed')
            files['animations/'+slot+'.bin']=binary;clips[slot]=dict(action=action.name,report=report,markers=[(m.name,m.frame)for m in action.pose_markers])
        actual_old_moves=move_data(profile,clips)
        if artifact_digest('moves_data.asm',actual_old_moves)!=artifact_digest('moves_data.asm',(package/'moves_data.asm').read_bytes()):raise ValueError('Actual old SPD/lariat source timing or native commands changed')
        files['moves_data.asm']=(package/'moves_data.asm').read_bytes();files['tilt_data.asm']=(package/'tilt_data.asm').read_bytes();files['jab_data.asm']=C.commands(proof);source_guard()
        for name,data in files.items():
            path=out/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        (out/'punch-proof-base.json').write_bytes(C.encode(proof))
        if a.canonical:
            complete=out/'package';shutil.copytree(package,complete)
            for name,data in files.items():(complete/name).write_bytes(data)
            (complete/'main.asm').write_bytes(C.main_source(proof));(complete/'animation_sources.json').write_bytes(C.source_bindings(proof));(complete/'export-manifest.json').write_bytes(C.encode(C.manifest(complete,proof)));C.guard(complete)
            if C.inventory(complete)!=before:raise ValueError('Full canonical51 source reproduction differs RAW')
        if C.inventory(package)!=before or C.sha(source)!=C.SOURCE:raise ValueError('Read-only export changed actual canonical/source inputs')
        result.update(pass_all=True,source_sha256=C.SOURCE,source_Actions=23,native_clips=23,all_old17_BINs_model_Main_and_ground_SPD_lariat_RAW_exact=True,all_source_Actions_assets_exact=True,current_inputs_RAW=before,source_base_proof_sha256=C.sha(out/'punch-proof-base.json'),model_report=model_report,animations=clips,files={n:dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())for n,data in files.items()},helper_sha256=C.sha(__file__),full51_RAW_repeat_exact=True if a.canonical else None,new_compiled_native_qualification_pending=True,live_gameplay_verified=False)
        save();print(json.dumps(dict(pass_all=True,source_Actions=23,native_clips=23,canonical_only=a.canonical,installed=False)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
