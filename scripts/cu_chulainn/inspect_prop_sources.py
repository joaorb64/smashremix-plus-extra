"""Read-only source inventory/front-side review of acquired horse/cart props.

Invoke in Blender with --disable-autoexec under the shared resource lease.
Original downloaded scenes are never saved or executed as scripts.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]


def object_center(obj):
    return sum((obj.matrix_world@Vector(v) for v in obj.bound_box),Vector())/8


def image_info(image,index):
    result=dict(audit_index=index,packed=bool(image.packed_file),size=list(image.size),has_data=image.has_data,users=image.users,source=image.source)
    try:result['name']=image.name
    except UnicodeDecodeError as error:result['name_decode_error']=str(error);result['name']='legacy-image-'+str(index)
    try:result['path']=image.filepath
    except UnicodeDecodeError as error:result['path_decode_error']=str(error)
    try:
        count=len(image.pixels);result['decoded_channel_values']=count
        result['packed_pixels_valid']=bool(image.packed_file) and all(image.size) and count>=image.size[0]*image.size[1]*4
        if count:result['pixel_samples']=[float(image.pixels[i]) for i in sorted({0,count//2,count-1})]
    except Exception as error:result['pixel_decode_error']=str(error);result['packed_pixels_valid']=False
    referenced=[]
    for material in bpy.data.materials:
        if not material.use_nodes:continue
        for node in material.node_tree.nodes:
            if node.type=='TEX_IMAGE' and node.image==image:referenced.append(dict(material=material.name,node=node.name,linked=any(output.is_linked for output in node.outputs)))
    result['material_node_references']=referenced
    legacy=[]
    for texture in bpy.data.textures:
        if texture.type=='IMAGE' and getattr(texture,'image',None)==image:
            legacy.append(dict(name=texture.name,users=texture.users,fake_user=texture.use_fake_user,type=texture.type))
    result['legacy_texture_references']=legacy;result['fake_user']=image.use_fake_user
    result['missing_used_external_texture']=(image.source=='FILE' and not result['packed'] and not result.get('decoded_channel_values',0)
                                             and (any(row['linked'] for row in referenced) or any(t['users']>int(t['fake_user']) for t in legacy)))
    result['unresolved_legacy_usage']=(image.source=='FILE' and image.users>int(image.use_fake_user) and not referenced)
    result['missing_potentially_used_legacy_texture']=(result['unresolved_legacy_usage'] and not result['packed'] and not result.get('decoded_channel_values',0))
    return result


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use the existing shared heavy resource lease')
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir.mkdir(parents=True,exist_ok=True)
    sources={'horse':ROOT/'artifacts/cu_chulainn/source_props/farm/Farm Animals by @Quaternius/Blends/Horse.blend',
             'carriage':ROOT/'artifacts/cu_chulainn/source_props/lotnik-carriage.blend'}
    report={}
    for name,path in sources.items():
        before=hashlib.sha256(path.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False)
        scene=bpy.context.scene;scene.frame_set(1)
        meshes=[obj for obj in scene.objects if obj.type=='MESH' and not obj.hide_render]
        if not meshes:raise ValueError('Downloaded source has no visible mesh: '+name)
        entry=dict(path=str(path),sha256=before,objects=[dict(name=o.name,type=o.type,vertices=len(o.data.vertices),
            triangles=sum(len(p.vertices)-2 for p in o.data.polygons),bounds=[list(v) for v in o.bound_box],
            groups=[g.name for g in o.vertex_groups],modifiers=[dict(name=m.name,type=m.type) for m in o.modifiers]) for o in meshes],
            armatures=[dict(name=o.name,bones=[b.name for b in o.data.bones]) for o in scene.objects if o.type=='ARMATURE'],
            actions=[dict(name=a.name,range=list(a.frame_range),slots=[s.identifier for s in a.slots]) for a in bpy.data.actions],
            fps=scene.render.fps/scene.render.fps_base,images=[image_info(i,index) for index,i in enumerate(bpy.data.images)],
            source_saved=False,source_game_motion_claimed=False)
        for obj,row in zip(meshes,entry['objects']):
            points=[obj.matrix_world@Vector(v) for v in obj.bound_box]
            row.update(world_bounds=[[min(p[i] for p in points),max(p[i] for p in points)] for i in range(3)],
                matrix_world=[list(row) for row in obj.matrix_world],collections=[c.name for c in obj.users_collection])
        entry['preview_excluded_environment']=[]
        if name=='carriage':
            for obj in list(meshes):
                if obj.name=='Plane' and len(obj.data.vertices)==4:
                    dimensions=[max((obj.matrix_world@Vector(v))[i] for v in obj.bound_box)-min((obj.matrix_world@Vector(v))[i] for v in obj.bound_box) for i in range(3)]
                    if min(dimensions)<1e-6:
                        entry['preview_excluded_environment'].append(dict(name=obj.name,world_bounds=next(r['world_bounds'] for r in entry['objects'] if r['name']==obj.name),
                            reason='Four-vertex planar environment floor excluded from preview framing only; original object preserved'))
                        obj.hide_render=True;meshes.remove(obj)
        # Establish only source diffuse colors in memory for a legible mesh
        # preview; no source pixels/material files are written or substituted.
        entry['materials']=[]
        mtl_colors={}
        if name=='horse':
            mtl=ROOT/'artifacts/cu_chulainn/source_props/farm/Farm Animals by @Quaternius/OBJ/Horse.mtl';current=None
            for line in mtl.read_text().splitlines():
                words=line.split()
                if words and words[0]=='newmtl':current=words[1]
                elif words and words[0]=='Kd':mtl_colors[current]=(*map(float,words[1:4]),1.)
            entry['same_source_mtl_sha256']=hashlib.sha256(mtl.read_bytes()).hexdigest()
        for mat in {m for o in meshes for m in o.data.materials if m}:
            color=tuple(mat.diffuse_color);detail=dict(name=mat.name,diffuse=color,use_nodes=mat.use_nodes)
            entry['materials'].append(detail)
            if mat.name in mtl_colors:
                mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear();out=nodes.new('ShaderNodeOutputMaterial');shader=nodes.new('ShaderNodeEmission')
                shader.inputs['Color'].default_value=mtl_colors[mat.name];mat.node_tree.links.new(shader.outputs[0],out.inputs['Surface'])
                detail['preview_color_source']='verified identical-source OBJ/MTL Kd';detail['mtl_kd']=mtl_colors[mat.name]
            elif not mat.use_nodes:
                mat.use_nodes=True
                nodes=mat.node_tree.nodes;nodes.clear();out=nodes.new('ShaderNodeOutputMaterial');shader=nodes.new('ShaderNodeEmission')
                shader.inputs['Color'].default_value=color;mat.node_tree.links.new(shader.outputs[0],out.inputs['Surface'])
                detail['preview_color_source']='actual legacy diffuse in memory'
            else:
                nodes=mat.node_tree.nodes;links=mat.node_tree.links
                surfaces=[n for n in nodes if n.type in ('BSDF_PRINCIPLED','BSDF_DIFFUSE')];outputs=[n for n in nodes if n.type=='OUTPUT_MATERIAL']
                if len(surfaces)==1 and len(outputs)==1:
                    base=surfaces[0].inputs['Base Color' if surfaces[0].type=='BSDF_PRINCIPLED' else 'Color'];shader=nodes.new('ShaderNodeEmission')
                    if base.is_linked:links.new(base.links[0].from_socket,shader.inputs['Color']);detail['preview_color_source']='actual linked BaseColor texture/nodes in memory'
                    else:shader.inputs['Color'].default_value=base.default_value;detail['preview_color_source']='actual Principled BaseColor in memory';detail['base_color']=list(base.default_value)
                    for link in list(outputs[0].inputs['Surface'].links):links.remove(link)
                    links.new(shader.outputs[0],outputs[0].inputs['Surface'])
                else:
                    detail['preview_color_source']='original complex source shading with studio illumination; no substitute material'
        for obj in list(scene.objects):
            if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
        scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False
        scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.render.film_transparent=False
        if scene.world is None:scene.world=bpy.data.worlds.new('SourcePreviewWorld')
        scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.05,1)
        points=[obj.matrix_world@Vector(corner) for obj in meshes for corner in obj.bound_box]
        low=Vector(tuple(min(p[i] for p in points) for i in range(3)));high=Vector(tuple(max(p[i] for p in points) for i in range(3)));center=(low+high)/2;span=(high-low).length
        # Complex source shader graphs retain their real surface. Scale studio
        # illumination with source units instead of leaving an unlit BSDF.
        for direction,energy in ((Vector((2,-4,3)),80),(Vector((-3,-2,2)),50),(Vector((0,4,3)),60)):
            bpy.ops.object.light_add(type='AREA',location=center+direction.normalized()*span)
            light=bpy.context.object;light.data.energy=energy*span*span;light.data.size=span
            light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
        sets=[('all',meshes)]
        if name=='carriage':
            wheels=[o for o in meshes if o.name.startswith('Circle.')]
            families=[[o for o in wheels if int(o.name.split('.')[-1])<4],[o for o in wheels if int(o.name.split('.')[-1])>=4]]
            if all(families):
                centers=[sum((object_center(o) for o in family),Vector())/len(family) for family in families]
                entry['source_wheel_families']=[dict(names=[o.name for o in f],center=list(c)) for f,c in zip(families,centers)]
                if (centers[0]-centers[1]).length>1:
                    sets.extend((label,[o for o in meshes if (object_center(o)-c).length<=(object_center(o)-centers[1-index]).length])
                                for index,(label,c) in enumerate(zip(('variant-A','variant-B'),centers)))
        entry['preview_sets']=[dict(label=label,objects=[o.name for o in objects]) for label,objects in sets]
        images=[]
        for set_name,visible in sets:
          for obj in meshes:obj.hide_render=obj not in visible
          points=[o.matrix_world@Vector(corner) for o in visible for corner in o.bound_box]
          low=Vector(tuple(min(p[i] for p in points) for i in range(3)));high=Vector(tuple(max(p[i] for p in points) for i in range(3)));center=(low+high)/2
          for label,direction in (('front',Vector((0,-1,.08))),('side',Vector((1,0,.08)))):
            direction.normalize();bpy.ops.object.camera_add(location=center+direction*max(span*3,6));camera=bpy.context.object
            camera.data.type='ORTHO';camera.data.ortho_scale=max(high.z-low.z,high.x-low.x,high.y-low.y)*1.2
            camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();scene.camera=camera
            output=(args.output_dir/(name+('-'+set_name if set_name!='all' else '')+'-'+label+'.png')).resolve();scene.render.filepath=str(output);bpy.ops.render.render(write_still=True);images.append(str(output))
            bpy.data.objects.remove(camera,do_unlink=True)
        entry['previews']=images
        if hashlib.sha256(path.read_bytes()).hexdigest()!=before:raise ValueError('Read-only source audit changed downloaded source')
        report[name]=entry;(args.output_dir/'source-props.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({name:dict(triangles=sum(o['triangles'] for o in e['objects']),actions=[a['name'] for a in e['actions']]) for name,e in report.items()}))


if __name__=='__main__':main()
