"""Fresh actual-MK4/SubZero candidate preserving the owned native rig/Actions.

The user explicitly chose the N64 Scorpion mesh as the shared ninja basis.
The mobile Klassic archive supplies visual guidance, not geometry.
"""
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
from scripts.blitz_humanoid.export_animation import export_action
from scripts.scorpion.mk4_fit import import_fitted


def actions(rig,profile,bindings):
    result={}
    for slot in ('IDLE','ICE_SHOT_GROUND','ICE_SHOT_AIR'):
        binding=bindings[slot];data,report=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        result[slot]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
            action=binding['action'],duration=report['duration_ticks'])
    return result


def rest(rig):return [(bone.name,tuple(tuple(row) for row in bone.matrix_local)) for bone in rig.data.bones]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--blend',type=Path,required=True)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--textures',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    # Blender can change its cwd when opening a scene. Resolve every caller
    # path first, including fresh output paths used after that operation.
    for name in ('blend','source','textures','output'):setattr(args,name,getattr(args,name).resolve())
    if args.output.exists() or args.output.resolve()==args.blend.resolve():raise FileExistsError('Preserve canonical scene and existing candidates')
    original_hash=hashlib.sha256(args.blend.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False)
    profile=load_profile(ROOT/'extra_characters/SubZero/profile.json');rig=bpy.data.objects['HumanoidRig']
    bindings=json.loads((ROOT/'extra_characters/SubZero/animation_sources.json').read_text())
    before=actions(rig,profile,bindings);original_rest=rest(rig)
    saved=rig.animation_data.action;saved_frame=bpy.context.scene.frame_current
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    for obj in list(bpy.context.scene.objects):
        if obj.type=='MESH':bpy.data.objects.remove(obj,do_unlink=True)
    obj,report=import_fitted(profile,rig,args.source,args.textures,prefix='SubZero')
    obj['source']='Actual MK4 N64 Scorpion mesh adapted as SubZero; mobile Klassic visual guide only'
    obj['model_source_kind']='MK4 N64 ninja mesh adapted to SubZero using supplied MKX Klassic visual guide'
    after=actions(rig,profile,bindings)
    if before!=after or original_rest!=rest(rig):raise ValueError('Imported body changed native rest rig or saved animation bytes')
    rig.animation_data.action=saved;bpy.context.scene.frame_set(saved_frame)
    report.update(model_source_kind=obj['model_source_kind'],preserved_actions=after,
        prior_source_sha256=original_hash,native_rest_rig_preserved=True,
        fitter_path='scripts/scorpion/mk4_fit.py',
        fitter_sha256=hashlib.sha256((ROOT/'scripts/scorpion/mk4_fit.py').read_bytes()).hexdigest(),
        texture_derivatives=json.loads((args.textures/'textures.json').read_text()))
    scene=bpy.context.scene;scene['source_status']=obj['model_source_kind'];scene['subzero_mk4_fit_report']=json.dumps(report)
    scene['subzero_source_provenance']=json.dumps(json.loads((ROOT/'scripts/subzero/mk4-base-lock.json').read_text()))
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report['candidate_sha256']=hashlib.sha256(args.output.read_bytes()).hexdigest()
    (args.output.parent/'fit-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(args.blend.read_bytes()).hexdigest()!=original_hash:raise ValueError('Canonical source changed before visual review')
    print(json.dumps(dict(candidate=str(args.output),native_triangles=report['native_triangles'],
        missing_original_faces=report['missing_original_faces'],preserved_actions=after)))


if __name__=='__main__':main()
