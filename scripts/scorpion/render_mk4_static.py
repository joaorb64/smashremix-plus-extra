"""Front/side inspection of original or fitted source; never save scene edits."""
import argparse
from pathlib import Path
import sys
import hashlib
import json
import bpy
from mathutils import Vector,Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.scorpion.mk4_source import read_source


def material(name,path):
    image=bpy.data.images.load(str(path),check_existing=False);image.colorspace_settings.name='sRGB'
    image.alpha_mode='STRAIGHT';image.pack()
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest';tex.extension='EXTEND'
    bsdf=mat.node_tree.nodes['Principled BSDF'];bsdf.inputs['Roughness'].default_value=1
    mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
    mat.node_tree.links.new(tex.outputs['Alpha'],bsdf.inputs['Alpha'])
    return mat


def original_scene(folder):
    source=read_source(folder)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    materials={name:material('Original_'+name,path) for name,path in source['maps'].items()}
    mesh=bpy.data.meshes.new('Original_selected_MK4_Scorpion')
    mesh.from_pydata([((x-2.244)*.019,-z*.019,(y+1.114013)*.019) for x,y,z in source['vertices']],[],
        [[vi for vi,uv in face['corners']] for face in source['faces']]);mesh.update()
    lookup={name:i for i,name in enumerate(materials)}
    for mat in materials.values():mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name='OriginalUV')
    for poly,face in zip(mesh.polygons,source['faces']):
        poly.material_index=lookup[face['material']]
        for loop,(vi,uv) in zip(poly.loop_indices,face['corners']):layer.data[loop].uv=source['uvs'][uv]
    obj=bpy.data.objects.new('Original_selected_MK4_Scorpion',mesh);bpy.context.collection.objects.link(obj)


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path);p.add_argument('--blend',type=Path)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    before=None
    if a.source:original_scene(a.source)
    elif a.blend:
        before=hashlib.sha256(a.blend.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    else:raise ValueError('Supply original source or fitted blend')
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8
    scene.render.resolution_x=384;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    for position,energy in (((2,-4,5),650),((-3,-1,2),300),((0,3,4),400)):
        bpy.ops.object.light_add(type='AREA',location=position);light=bpy.context.object
        light.data.energy=energy;light.data.size=4;light.rotation_euler=(Vector((0,0,1))-light.location).to_track_quat('-Z','Y').to_euler()
    a.output.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2.35;scene.camera=camera
    for name,location in (('front',(0,-6,1)),('side',(6,0,1))):
        camera.location=location;camera.rotation_euler=(Vector((0,0,1))-camera.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str((a.output/f'{name}.png').resolve());bpy.ops.render.render(write_still=True)
    if before and hashlib.sha256(a.blend.read_bytes()).hexdigest()!=before:raise ValueError('Preview changed fitted source')
    (a.output/'render.json').write_text(json.dumps(dict(source=str(a.source or a.blend),source_saved=False,
        front_authoring_axis='-Y',side_authoring_axis='+X',gameplay_evidence=False),indent=2)+'\n')


if __name__=='__main__':main()
