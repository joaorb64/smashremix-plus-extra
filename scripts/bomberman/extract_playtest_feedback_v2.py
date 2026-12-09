"""Replay only the twelve new saved Actions inside Blender's own Python ABI."""
from pathlib import Path
import argparse,hashlib,json,sys,os
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import author_playtest_feedback_v2 as A

def main():
    p=argparse.ArgumentParser();p.add_argument('--source-package',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1';source=a.source_package
    profile=json.loads((source/'feedback_source/profile.json').read_text())
    scene=source/profile['active_scene'];assert A.sha(scene.read_bytes())==profile['active_scene_sha256']
    A.bpy.ops.wm.open_mainfile(filepath=str(scene),load_ui=False)
    reference=ROOT/'artifacts/bomberman/authoring-reference'
    assert A.sha((reference/'model.gltf').read_bytes())==profile['reference_gltf_SHA256']
    gs=A._GameSpace.make(reference);control=json.loads((source/profile['parent_control_profile']).read_bytes())['complete_original_control_context']
    A.restore_control(gs,control);assert A.digest(A.assets(gs.arm))==profile['asset_sha256']
    restore=gs.keep()
    assert {n:A.digest(A.record(A.bpy.data.actions[n]))for n in profile['original_Actions']}==profile['original_Actions']
    f=A.MF.load(source/'main.bin',source/'character.bin',0x420,0,8,{})
    a.output.mkdir(parents=True,exist_ok=False);(a.output/'animations').mkdir()
    for slot in profile['changed_slots']:
        row=profile['clips'][slot];act=A.bpy.data.actions[row['action']]
        frames,values,keys=A.sample_action(gs,act)
        raw=A.linear_animation(f,1,values,row['loop']);assert frames==row['frames'] and A.sha(raw)==row['sha256'],slot
        (a.output/'animations'/f'{slot}.bin').write_bytes(raw)
    (a.output/'replay.json').write_text(json.dumps(dict(passed=True,actual_replayed_clips=12,rig_unchanged=True))+'\n')

if __name__=='__main__':main()
