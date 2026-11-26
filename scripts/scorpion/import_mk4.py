"""Replace only main-scene body meshes in a fresh source candidate; keep rig/Actions."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.scorpion.mk4_fit import import_fitted


def main():
    p=argparse.ArgumentParser();p.add_argument('--blend',type=Path,required=True);p.add_argument('--source',type=Path,required=True)
    p.add_argument('--textures',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    for field in ('blend','source','textures','output'):setattr(a,field,getattr(a,field).resolve())
    if a.output.exists():raise FileExistsError('Preserve existing authored source candidate')
    original_hash=hashlib.sha256(a.blend.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
    rig=bpy.data.objects['HumanoidRig'];rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    action_inventory={action.name:dict(range=list(action.frame_range),slots=len(action.slots)) for action in bpy.data.actions}
    for obj in list(bpy.context.scene.objects):
        if obj.type=='MESH':bpy.data.objects.remove(obj,do_unlink=True)
    profile=load_profile(ROOT/'extra_characters/Scorpion/profile.json')
    obj,report=import_fitted(profile,rig,a.source,a.textures,prefix='Scorpion')
    bpy.context.scene['scorpion_mk4_fit_report']=json.dumps(report)
    bpy.context.scene['scorpion_asset_origin']='Actual user-supplied MK4 N64 Scorpion mesh/diffuse, native rigid fit'
    if action_inventory!={action.name:dict(range=list(action.frame_range),slots=len(action.slots)) for action in bpy.data.actions}:
        raise ValueError('Body replacement changed saved Action inventory')
    a.output.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(a.output.resolve()))
    report.update(prior_source_sha256=original_hash,preserved_actions=action_inventory)
    (a.output.parent/'fit-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(a.blend.read_bytes()).hexdigest()!=original_hash:raise ValueError('Import changed canonical source before review')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
