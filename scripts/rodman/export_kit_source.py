"""Blender source authority for the matched Rodman kit, never an installer.

Reuses the unchanged character-specific signature exporter for the actual
model, ball and all seven old Actions, then exports the five reviewed Actions.
Host validation/preservation and matched assembly stay outside Blender; only
its stock compatible NumPy is used. The canonical/study scene is never saved.
"""
import argparse,hashlib,json,sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import export_signatures
from scripts.rodman.author_kit import action_record,assets,digest
from scripts.rodman.kit_data import KIT
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--donor',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--author-proof',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    proof=json.loads(a.author_proof.read_text(encoding='utf-8'));source=Path(bpy.data.filepath);before=sha(source);package=ROOT/'extra_characters/Rodman'
    if not proof['pass_all']or before!=proof['candidate_sha256']:raise ValueError('Actual reviewed saved source must be the open Blender authority')
    rig=bpy.data.objects['HumanoidRig'];profile=load_profile(package/'profile.json');all_actions={**proof['preserved_actions'],**proof['new_actions']}
    if len(all_actions)!=13 or set(all_actions)!={x.name for x in bpy.data.actions}:raise ValueError('Every original/new source Action must remain present, without extras')
    if any(digest(action_record(bpy.data.actions[n]))!=h for n,h in all_actions.items())or digest(assets(rig))!=proof['all_old_source_assets_sha256']:raise ValueError('Actual source Action/mesh/packed pixel/rig/material preservation failed')
    original_argv=sys.argv[:]
    try:
        sys.argv=[str(ROOT/'scripts/rodman/export_signatures.py'),'--','--donor',str(a.donor),'--output',str(a.output)]
        export_signatures.main() # real model/ball and all seven original source exports
    finally:sys.argv=original_argv
    old=json.loads((a.output/'report.json').read_text(encoding='utf-8'));new={}
    if set(old['animations'])!=set(proof['preserved7_native']):raise ValueError('Actual seven original source exports are incomplete')
    for slot,expected in proof['preserved7_native'].items():
        if sha(a.output/'animations'/(slot+'.bin'))!=expected:raise ValueError('An original native source reexport changed: '+slot)
    for slot,tuning in KIT.items():
        action=bpy.data.actions[tuning['action']];payload,report=export_action(profile,rig,action,loop=False)
        expected=proof['new_animation_reports'][slot];markers=[(m.name,m.frame)for m in action.pose_markers]
        if report['sha256']!=expected['report']['sha256']or dict(markers)!=tuning['markers']or report['duration_ticks']!=tuning['duration']or report['loop']:raise ValueError('Actual new source reexport/timing/markers changed: '+slot)
        destination=a.output/'animations'/(slot+'.bin');destination.write_bytes(payload);new[slot]=dict(action=action.name,report=report,markers=markers,actual_file_sha256=sha(destination))
    if sha(source)!=before or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in all_actions.items())or digest(assets(rig))!=proof['all_old_source_assets_sha256']:raise ValueError('Read-only matched source export mutated scene, Action or selected assets')
    result=dict(pass_all=True,schema='rodman-kit-source-reexport-v1',source_sha256=before,source_not_saved=True,actual_source_Action_count=len(bpy.data.actions),actual_old_clip_reexports=7,actual_new_clip_reexports=5,
                model_sha256=sha(a.output/'character.bin'),main_sha256=sha(a.output/'main.bin'),basketball_sha256=sha(a.output/'basketball.bin'),all_old_source_assets_exact=True,all13_source_Action_fingerprints_exact=True,
                old_manifest=old,new_animations=new,helper_sha256=sha(__file__),signature_exporter_sha256=sha(ROOT/'scripts/rodman/export_signatures.py'),author_proof_sha256=sha(a.author_proof))
    (a.output/'kit-reexport.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(pass_all=True,source_sha256=before,actual_source_actions=13,old_reexports=7,new_reexports=5)))


if __name__=='__main__':main()
