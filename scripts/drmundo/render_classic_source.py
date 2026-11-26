"""Inspect the actual classic mesh front/side before native rig fitting."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.drmundo.skn import read_skn
from scripts.drmundo.classic import syringe_triangle


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir=args.output_dir.resolve()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    source=args.source/'drmundo.skn';digest=hashlib.sha256(source.read_bytes()).hexdigest()
    ranges,vertices,indices=read_skn(source)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    image=bpy.data.images.load(str((args.source/'drmundo_base_tx_cm.png').resolve()),check_existing=False)
    image.colorspace_settings.name='sRGB';image.alpha_mode='STRAIGHT'
    material=bpy.data.materials.new('Classic original diffuse');material.use_nodes=True
    nodes=material.node_tree.nodes;nodes.clear();output=nodes.new('ShaderNodeOutputMaterial')
    emission=nodes.new('ShaderNodeEmission');texture=nodes.new('ShaderNodeTexImage');texture.image=image;texture.interpolation='Closest'
    material.node_tree.links.new(texture.outputs['Color'],emission.inputs['Color'])
    material.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
    all_faces=[];omitted=[]
    for part in ranges:
        for cursor in range(part.first_index,part.first_index+part.index_count,3):
            triangle=indices[cursor:cursor+3]
            if syringe_triangle([vertices[index] for index in triangle]):omitted.append(cursor//3)
            all_faces.append((cursor//3,triangle))
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
    scene.render.threads_mode='FIXED';scene.render.threads=2
    # Square framing covers the complete2.37m source width and forward blade.
    # Keep the same camera across both variants so removal is directly visible.
    scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.05,1)
    bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2.8;scene.camera=camera
    records=[]
    for variant,without in (('original',False),('without-syringe',True)):
        mesh=bpy.data.meshes.new('Unfitted actual classic mesh')
        positions=[(v.position[0]*.01,-v.position[2]*.01,v.position[1]*.01) for v in vertices]
        selected=[(index,face) for index,face in all_faces if not without or index not in omitted]
        mesh.from_pydata(positions,[],[face for index,face in selected]);mesh.materials.append(material)
        uv=mesh.uv_layers.new(name='Original Riot UV')
        for polygon,(_,face) in zip(mesh.polygons,selected):
            for loop,index in zip(polygon.loop_indices,face):uv.data[loop].uv=(vertices[index].uv[0],1-vertices[index].uv[1])
        obj=bpy.data.objects.new('Classic original source',mesh);scene.collection.objects.link(obj)
        for view,position in (('front',(0,-8,1.1)),('side',(8,0,1.1))):
            camera.location=position;camera.rotation_euler=(Vector((0,-.1,1.1))-camera.location).to_track_quat('-Z','Y').to_euler()
            path=args.output_dir/f'{variant}-{view}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
            records.append(dict(variant=variant,view=view,path=str(path),source_triangles=len(selected)))
        bpy.data.objects.remove(obj,do_unlink=True)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError('Raw-source preview changed mesh')
    (args.output_dir/'source-preview.json').write_text(json.dumps(dict(source_sha256=digest,source_vertices=len(vertices),
        total_triangles=len(all_faces),syringe_triangles_omitted=omitted,source_diffuse_unmodified=True,
        fitted=False,gameplay_evidence=False,records=records),indent=2)+'\n')
    print(f'Rendered raw classic source; omitted only{len(omitted)} syringe triangles in requested variant')


if __name__=='__main__':main()
