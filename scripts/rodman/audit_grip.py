"""Read-only short pose/muzzle audit; writes evidence, never the authored scene."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.render_preview import measure_pose
from scripts.blitz_humanoid.profile import load_profile


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--annotate-manifest',type=Path);p.add_argument('--step',type=int,default=2)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath)
    before=hashlib.sha256(source.read_bytes()).hexdigest();profile=load_profile(ROOT/'extra_characters/Rodman/profile.json')
    rig=bpy.data.objects['HumanoidRig'];ball=bpy.data.objects['Rodman_basketball']
    expected=json.loads((ROOT/'extra_characters/Rodman/source-manifest.json').read_text())['basketball']['hand_grip_native']
    saved=list(ball['native_hand_grip']) if 'native_hand_grip' in ball else None
    rows=[]
    for action_name in ('RODMAN_PASS_GROUND','RODMAN_DUNK_GROUND'):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        rig.animation_data.action=bpy.data.actions[action_name]
        for frame in (0,5,12,15,20):
            bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
            if saved is not None:ball['native_hand_grip']=saved
            elif 'native_hand_grip' in ball:del ball['native_hand_grip']
            default=measure_pose(rig,profile)
            ball['native_hand_grip']=expected;actual=measure_pose(rig,profile)
            rows.append(dict(action=action_name,frame=frame,old_helper_default=default,installed_native_grip=actual))
    report=dict(source_sha256=before,saved_native_hand_grip=saved,actual_exported_native_grip=expected,poses=rows,source_saved=False)
    if args.annotate_manifest:
        from scripts.rodman.render_signatures import annotate_preview
        report['existing_png_validation']=annotate_preview(args.annotate_manifest,args.step)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Grip audit changed source')


if __name__=='__main__':main()
