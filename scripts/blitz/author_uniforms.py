"""Pack team material variants while preserving Blitz's complete authored set."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.create_source import action_fingerprint


def protected_state():
    meshes={}
    for obj in bpy.context.scene.objects:
        if obj.type=='MESH':
            mesh=obj.data
            value=dict(vertices=[(list(v.co),[(g.group,g.weight) for g in v.groups]) for v in mesh.vertices],
                faces=[(list(p.vertices),p.material_index) for p in mesh.polygons],
                uvs=[[list(item.uv) for item in layer.data] for layer in mesh.uv_layers],
                transform=[list(row) for row in obj.matrix_world],materials=[m.name for m in mesh.materials])
            meshes[obj.name]=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
    rig=bpy.data.objects['HumanoidRig']
    return dict(meshes=meshes,rig={bone.name:[list(row) for row in bone.matrix_local] for bone in rig.data.bones},
                actions={action.name:action_fingerprint(action) for action in bpy.data.actions})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tiles',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    manifest=json.loads((args.tiles/'uniform-tiles.json').read_text())
    before=protected_state();source=Path(bpy.data.filepath);before_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    originals=[]
    for material in bpy.data.materials:
        if material.name.startswith('UNIFORM_') or not material.node_tree:continue
        texture=next((node for node in material.node_tree.nodes if node.type=='TEX_IMAGE'),None)
        match=re.fullmatch(r'Blitz_2_(\d+)_(\d+)',texture.image.name if texture and texture.image else '')
        if match:originals.append((material,int(match[1]),int(match[2])))
    if not originals:raise ValueError('Saved source has no original uniform material tiles')
    costumes=[]
    for team in manifest['teams']:
        mapping={}
        for original,column,row in originals:
            if team['slot']==0:
                mapping[original.name]=original.name;continue
            tile=next(item for item in team['tiles'] if (item['column'],item['row'])==(column,row))
            path=args.tiles/tile['file']
            if hashlib.sha256(path.read_bytes()).hexdigest()!=tile['sha256']:
                raise ValueError('Prepared team tile hash differs')
            name=f"UNIFORM_{team['code']}_{column}_{row}"
            image=bpy.data.images.get(name)
            if image is None:
                image=bpy.data.images.load(str(path.resolve()),check_existing=False);image.name=name
                image.colorspace_settings.name='sRGB';image.alpha_mode='STRAIGHT';image.pack()
            material_name=f"UNIFORM_{team['code']}_{original.name}"
            material=bpy.data.materials.get(material_name) or original.copy();material.name=material_name
            material.use_fake_user=True
            texture=next(node for node in material.node_tree.nodes if node.type=='TEX_IMAGE');texture.image=image
            mapping[original.name]=material.name
        costumes.append(dict(slot=team['slot'],code=team['code'],team=team['team'],materials=mapping,source=team['source']))
    bpy.context.scene['blitz_uniform_sets']=json.dumps(costumes,sort_keys=True)
    if protected_state()!=before:raise ValueError('Uniform authoring changed protected model/rig/Actions')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(source))
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    evidence=dict(before_sha256=before_hash,after_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        protected_state=before,geometry_rig_actions_unchanged=True,costumes=costumes)
    (args.evidence_dir/'saved-uniforms.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print('Saved four packed team material sets; original geometry/rig/Actions preserved')


if __name__=='__main__':main()
