"""Replace only the two saved cleaver throws, preserving the complete source scene."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.drmundo.author_signatures import bake,snapshot
from scripts.drmundo.signature_data import THROW_DURATION,RELEASE


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--evidence-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:
        raise FileExistsError('Preserve the source; write a fresh candidate')
    profile=load_profile(ROOT/'extra_characters/DrMundo/profile.json')
    rig=bpy.data.objects['HumanoidRig'];before=snapshot(rig)
    changed={'DRMUNDO_BONESAW_GROUND','DRMUNDO_BONESAW_AIR'}
    preserved={a.name:export_action(profile,rig,a,loop=a.name=='DRMUNDO_IDLE')[0]
        for a in bpy.data.actions if a.name not in changed}
    clips={}
    for slot in ('BONESAW_GROUND','BONESAW_AIR'):
        rig.animation_data.action=None
        bpy.data.actions.remove(bpy.data.actions['DRMUNDO_'+slot])
        clips[slot]=bake(rig,profile,slot)
    for name,data in preserved.items():
        if export_action(profile,rig,bpy.data.actions[name],loop=name=='DRMUNDO_IDLE')[0]!=data:
            raise ValueError('Unrelated Action changed: '+name)
    if snapshot(rig)!=before:raise ValueError('Source mesh, UV, weights or rest rig changed')
    metrics={}
    for slot in ('BONESAW_GROUND','BONESAW_AIR'):
        rig.animation_data.action=bpy.data.actions['DRMUNDO_'+slot]
        rest={side:rig.data.bones['hand.'+side].head_local.copy() for side in ('L','R')}
        samples=[]
        for frame in range(THROW_DURATION+1):
            bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
            samples.append({name:list(rig.pose.bones[name].head) for name in
                ('hand.R','forearm.R','hand.L','foot.R','foot.L')})
        left=max((Vector(s['hand.L'])-rest['L']).length for s in samples)
        right=max((Vector(s['hand.R'])-rest['R']).length for s in samples)
        if left>.10 or right<.75:raise ValueError('Throwing/free arm separation is insufficient')
        if samples[10]['hand.R'][1]<.10 or samples[RELEASE]['hand.R'][1]>-.40:
            raise ValueError('Hand must move from behind the shoulder into a forward release')
        metrics[slot]=dict(free_hand_max_displacement_m=left,throw_hand_max_displacement_m=right,
            samples=samples,release_tick=RELEASE,duration_ticks=THROW_DURATION)
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0)
    bpy.context.scene['mundo_bonesaw_refinement']='November 26: one-arm overhand throw with restrained free hand'
    bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    report=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),clips=clips,metrics=metrics,
        unrelated_action_sha256={name:hashlib.sha256(data).hexdigest() for name,data in preserved.items()},
        source_geometry_uv_weights_and_rest_rig_preserved=True)
    (args.evidence_dir/'throw-refinement.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
