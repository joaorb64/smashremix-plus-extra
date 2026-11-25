"""Read the saved Mises scene and export a matched native baseline package."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--donor-dir',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package=ROOT/'extra_characters/Mises'
    profile=load_profile(package/'profile.json')
    rig=bpy.data.objects['HumanoidRig']
    # This first pass is independently sculpted solid-color geometry. Reject
    # image-driven surfaces so the profile photograph cannot silently become
    # a front-face texture while provenance still claims otherwise.
    for obj in bpy.data.objects:
        if obj.type!='MESH':continue
        for material in obj.data.materials:
            if material and material.node_tree and any(node.type=='TEX_IMAGE' for node in material.node_tree.nodes):
                raise ValueError('Original Mises source must not map a photograph/image to its surfaces')
    visual_props={}
    for obj in bpy.data.objects:
        kind=obj.get('visual_prop')
        if kind is None:continue
        owner=obj['owner_joint']
        if kind in visual_props or obj.type!='MESH' or not obj.data.polygons:
            raise ValueError('Missing or duplicate original prop geometry')
        for vertex in obj.data.vertices:
            influences=[(obj.vertex_groups[item.group].name,item.weight) for item in vertex.groups if item.weight>0]
            if influences!=[(owner,1.0)]:raise ValueError('Visual prop is not rigidly bound to '+owner)
        visual_props[kind]=dict(object=obj.name,joint=owner,triangles=len(obj.data.polygons),
                                mechanics='pending; visual attachment only')
    if set(visual_props)!={'book'}:raise ValueError('Original visual book mesh is required')
    main_data,model_data,model=export_model(profile,rig,(args.donor_dir/'main.bin').read_bytes(),
                                           (args.donor_dir/'character.bin').read_bytes())
    binding=json.loads((package/'animation_sources.json').read_text())['IDLE']
    animation,animation_report=export_action(profile,rig,bpy.data.actions[binding['action']],loop=True)
    if len(model_data)>=0x3FFFC:raise ValueError('Mises model exceeds resource limit')
    files={'main.bin':main_data,'character.bin':model_data,'animations/IDLE.bin':animation}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        path=args.output_dir/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    report=dict(character='Mises',status='native_baseline_offline_export',
        model_source_kind='original portrait-referenced suited figure',custom_moves='pending',
        photograph_mapped_to_face=False,
        visual_props=visual_props,
        source_blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        model=model,animation=animation_report,files={name:dict(bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()})
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(character='Mises',model_bytes=len(model_data),
                         triangles=model['triangles'],idle_bytes=len(animation))))


if __name__=='__main__':main()
