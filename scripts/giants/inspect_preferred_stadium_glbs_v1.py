"""Four acquired Stadium GLBs: original Idle0 views and saved import readback.

No fitting, source switch, animation editing or native/export/package work.
Only the four separately staged inputs in the frozen acquisition are accepted.
"""
import argparse
from array import array
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

import bpy
from mathutils import Vector

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file())
sys.path.insert(0,str(ROOT))
from scripts.giants import render_supplied_source as VIEWS


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def encode(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
def need(ok,message):
    if not ok:raise ValueError(message)


def curves(action):
    if action.is_action_legacy:return list(action.fcurves)
    return [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def value(v):
    if v is None or isinstance(v,(str,bool,int,float)):return v
    if isinstance(v,bpy.types.ID):return dict(ID=v.name,type=v.bl_rna.identifier)
    try:return [value(x)for x in v]
    except TypeError:return str(type(v))


def nla(obj):
    data=obj.animation_data
    if data is None:return None
    return dict(active=None if data.action is None else data.action.name,
        slot=None if data.action_slot is None else data.action_slot.identifier,
        tracks=[dict(name=t.name,mute=t.mute,lock=t.lock,strips=[dict(name=s.name,
            action=None if s.action is None else s.action.name,frame_start=s.frame_start,frame_end=s.frame_end,
            action_frame_start=s.action_frame_start,action_frame_end=s.action_frame_end,scale=s.scale,repeat=s.repeat)
            for s in t.strips])for t in data.nla_tracks])


def snapshot(names):
    meshes={}
    for obj in (bpy.data.objects[n]for n in names if bpy.data.objects[n].type=='MESH'):
        m=obj.data;m.calc_loop_triangles()
        meshes[obj.name]=dict(vertices=[list(v.co)for v in m.vertices],
            polygons=[dict(vertices=list(p.vertices),material=p.material_index,smooth=p.use_smooth)for p in m.polygons],
            loop_normals=[list(n.vector)for n in m.corner_normals],custom_normals=m.has_custom_normals,
            UV={l.name:[list(v.uv)for v in l.data]for l in m.uv_layers},
            groups=[g.name for g in obj.vertex_groups],
            weights=[[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in m.vertices],
            materials=[None if mat is None else mat.name for mat in m.materials],
            modifiers=[dict(name=x.name,type=x.type,object=getattr(getattr(x,'object',None),'name',None))for x in obj.modifiers])
    materials={}
    for m in bpy.data.materials:
        t=m.node_tree
        materials[m.name]=dict(diffuse=list(m.diffuse_color),use_nodes=m.use_nodes,
            nodes=[]if t is None else[dict(name=n.name,type=n.bl_idname,image=getattr(getattr(n,'image',None),'name',None),
                interpolation=getattr(n,'interpolation',None),extension=getattr(n,'extension',None),
                inputs={s.identifier:value(s.default_value)for s in n.inputs if hasattr(s,'default_value')})for n in t.nodes],
            links=[]if t is None else sorted((x.from_node.name,x.from_socket.identifier,x.to_node.name,x.to_socket.identifier)for x in t.links))
    images={i.name:dict(size=list(i.size),channels=i.channels,colorspace=i.colorspace_settings.name,alpha=i.alpha_mode,
        packed_sha256=None if i.packed_file is None else hashlib.sha256(i.packed_file.data).hexdigest(),
        actual_float_pixels_sha256=hashlib.sha256(array('f',i.pixels).tobytes()).hexdigest())
        for i in bpy.data.images if i.type not in('RENDER_RESULT','COMPOSITING')}
    actions={a.name:dict(frame_range=list(a.frame_range),fake_user=a.use_fake_user,
        markers=[(m.name,m.frame)for m in a.pose_markers],slots=[dict(name=s.identifier,type=s.target_id_type)for s in a.slots],
        curves=[dict(path=c.data_path,index=c.array_index,extrapolation=c.extrapolation,
            keys=[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation)for k in c.keyframe_points])for c in curves(a)])for a in bpy.data.actions}
    objects={n:dict(type=bpy.data.objects[n].type,parent=getattr(bpy.data.objects[n].parent,'name',None),
        world=[list(r)for r in bpy.data.objects[n].matrix_world],nla=nla(bpy.data.objects[n]))for n in names}
    armatures={obj.name:dict(bones=[dict(name=b.name,parent=None if b.parent is None else b.parent.name,
        matrix=[list(r)for r in b.matrix_local],head=list(b.head_local),tail=list(b.tail_local),deform=b.use_deform)for b in obj.data.bones])
        for obj in (bpy.data.objects[n]for n in names)if obj.type=='ARMATURE'}
    return json.loads(json.dumps(dict(meshes=meshes,materials=materials,images=images,actions=actions,objects=objects,armatures=armatures),allow_nan=False))


def evaluated_cloud(names):
    graph=bpy.context.evaluated_depsgraph_get();points=[]
    for name in names:
        obj=bpy.data.objects[name]
        if obj.type!='MESH' or obj.hide_render:continue
        evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
        try:points.extend(list(evaluated.matrix_world@v.co)for v in mesh.vertices)
        finally:evaluated.to_mesh_clear()
    need(points,'Actual evaluated imported source cloud is empty')
    return points


def import_one(row,output):
    path=Path(row['path']).resolve();raw=path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==row['sha256'],'One original staged GLB changed')
    magic,version,length=struct.unpack_from('<4sII',raw)
    need((magic,version,length)==(b'glTF',2,len(raw)),'Actual GLB2 envelope required')
    jlength,jkind=struct.unpack_from('<I4s',raw,12);need(jkind==b'JSON','Actual GLB JSON required')
    model=json.loads(raw[20:20+jlength]);start=20+jlength
    bin_length,bin_kind=struct.unpack_from('<I4s',raw,start);need(bin_kind==b'BIN\0','Embedded BIN required')
    bin_start=start+8
    clips=[a.get('name')for a in model.get('animations',[])]
    need(clips and clips[0]=='idle' and len(clips)==len(set(clips)),'Explicit first imported animation must be uniquely named idle')
    need(all('bufferView'in image and 'uri'not in image for image in model.get('images',[])),
         'All supplied images must remain actual embedded bytes; no network/external fallback')
    output.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=30;scene.render.fps_base=1;scene.frame_start=0
    kwargs=dict(filepath=str(path),import_pack_images=True,merge_vertices=False,import_unused_materials=True)
    bpy.ops.import_scene.gltf(**kwargs)
    names=sorted(o.name for o in scene.objects)
    need(names and not any(o.type in('CAMERA','LIGHT')for o in scene.objects),'Original GLB unexpectedly supplies view/light nodes; review separate source view policy')
    scene.frame_set(0);bpy.context.view_layer.update()
    need(set(clips)<={a.name for a in bpy.data.actions},'A source clip was not preserved as an imported Action')
    active=[o.name for o in scene.objects if o.animation_data and o.animation_data.action and o.animation_data.action.name=='idle']
    need(active,'Installed glTF importer did not restore its documented first idle clip; do not silently select another pose')
    embedded=[];images_dir=output/'original-embedded-images';images_dir.mkdir()
    for index,image in enumerate(model['images']):
        view=model['bufferViews'][image['bufferView']];at=bin_start+view.get('byteOffset',0)
        data=raw[at:at+view['byteLength']]
        need(len(data)==view['byteLength'],'Embedded image exceeds source BIN')
        mime=image.get('mimeType');suffix={ 'image/png':'.png','image/jpeg':'.jpg'}.get(mime)
        need(suffix is not None,'Unknown embedded image encoding; refuse substitute pixels')
        file=images_dir/(str(index).zfill(3)+suffix);file.write_bytes(data)
        # Keep an independent exact source-image datablock even if the importer
        # omits unused texture-animation frames. It is never rebound to a material.
        ref=bpy.data.images.new('SOURCE_EMBEDDED_'+str(index).zfill(3),8,8)
        ref.pack(data=data,data_len=len(data));ref.source='FILE';ref.use_fake_user=True
        need(bytes(ref.packed_file.data)==data,'Original encoded image bytes changed')
        embedded.append(dict(index=index,source_name=image.get('name'),mime=mime,path=str(file),sha256=sha(file),
            reference_datablock=ref.name,reference_is_not_display_material_substitute=True))
    retained=[]
    for collection in(bpy.data.actions,bpy.data.images,bpy.data.materials,bpy.data.meshes,bpy.data.armatures):
        for item in collection:
            if item.users==0 and not item.use_fake_user:item.use_fake_user=True;retained.append([item.bl_rna.identifier,item.name])
    before=snapshot(names);points_before=evaluated_cloud(names)
    triangles=sum(len(bpy.data.objects[n].data.loop_triangles)for n in names if bpy.data.objects[n].type=='MESH')
    expected=row['metadata_inventory']['indexed_triangles']
    need(triangles==expected,'Actual original imported triangle count differs; no topology reduction allowed')
    pose=dict(choice='importer-restored first idle at time0',source_first_clip='idle',source_clock_fps=30,
        inspection_scene_fps=scene.render.fps,fps_base=scene.render.fps_base,source_frame=0,active_idle_objects=active,
        other_clips_all_retained_no_key_edit=True)
    scene['stadium_source_provider']=json.dumps(model.get('asset'),sort_keys=True)
    scene['stadium_source_extras']=json.dumps(model.get('extras'),sort_keys=True)
    scene['stadium_source_sha256']=row['sha256']
    # Reuse the existing four-view rendering body. Only its bounds input is
    # locally replaced by evaluated Idle0 bounds and restored immediately.
    original_bounds=VIEWS.bounds
    def bounds(unused):
        pts=evaluated_cloud(names)
        return [Vector([function(p[i]for p in pts)for i in range(3)])for function in(min,max)]
    VIEWS.bounds=bounds
    try:views=VIEWS.render_views(output,[bpy.data.objects[n]for n in names if bpy.data.objects[n].type=='MESH'])
    finally:VIEWS.bounds=original_bounds
    need(snapshot(names)==before and evaluated_cloud(names)==points_before,'Original source data or Idle0 surface changed during rendering')
    blend=output/'original-source-inspection.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    need((bpy.context.scene.render.fps,bpy.context.scene.render.fps_base,bpy.context.scene.frame_current)==(30,1,0),
         'Saved inspection changed the explicit 30Hz Idle0 source clock')
    need(snapshot(names)==before and evaluated_cloud(names)==points_before,'Saved/reloaded original import changed source data or Idle0 surface')
    need(sha(path)==row['sha256'] and all(sha(r['path'])==r['sha256']for r in embedded),'Read-only inspection changed original GLB/image bytes')
    (output/'source-records.json').write_bytes(encode(before))
    report=dict(source=str(path),source_sha256=row['sha256'],provider_game=row['declared_game'],species=row['species'],
        imported_triangles=triangles,imported_vertices=sum(len(m['vertices'])for m in before['meshes'].values()),
        source_GLTF_skin_joint_counts=row['metadata_inventory']['skin_joint_counts'],
        imported_bones={n:len(a['bones'])for n,a in before['armatures'].items()},
        imported_actions={n:dict(frame_range=a['frame_range'],curves=len(a['curves']))for n,a in before['actions'].items()},
        materials=list(before['materials']),image_pixel_inventory=before['images'],source_image_refs=embedded,
        all_declared_source_clips=clips,all_source_clips_preserved=True,pose=pose,
        view_axes=dict(negative_Y='candidate front; root appearance review required',positive_X='candidate profile',
            two_quarter_views='directions retained from existing original-source renderer'),
        provider_asset=model['asset'],provider_extras=model.get('extras'),ripper_unverified=True,
        importer_kwargs=kwargs,shader_or_texture_bindings_modified=False,
        zero_user_ID_retention_only=retained,evaluated_Idle0_surface_save_readback_exact=True,
        complete_import_records_save_readback_exact=True,source_records_sha256=sha(output/'source-records.json'),
        views=views,saved_inspection=str(blend),saved_inspection_sha256=sha(blend),original_inputs_unchanged=True,
        fit_source_switch_native_export_File_GPU_gameplay_accepted=False)
    (output/'inspection.json').write_bytes(encode(report))
    return report


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole shared lease required')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);output=args.output.resolve()
    need(output.is_relative_to((ROOT/'artifacts/giants').resolve()),'Original-view outputs must remain separate ignored giant-source evidence')
    output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='preferred-stadium-four-GLB-original-inspection-v1',pass_all=False,assets=[],
        source_switch_or_fit_or_native_or_package_change=False,worker_executed=False)
    def save():(output/'four-source-inspection.json').write_bytes(encode(result))
    try:
        ready=json.loads(args.readiness.read_text());
        def frozen():
            need(all(sha(ROOT/p)==h for p,h in ready['helper_sha256'].items()) and
                 all(sha(ROOT/p)==h for p,h in ready['actual_input_RAW_sha256'].items()),'Actual four-source import helper/input closure changed')
        frozen()
        acquisition=json.loads(Path(ready['acquisition_path']).read_text())
        need(len(acquisition['assets'])==4 and all('acquisition_error'not in row for row in acquisition['assets']),
             'Exactly four original acquired source files required')
        for row in acquisition['assets']:
            result['assets'].append(import_one(row,output/row['declared_game']/row['species']));save()
        frozen()
        result.update(pass_all=True,source_assets=4,actual_views=16,all_inputs_and_saved_import_readbacks_exact=True,
            helper_sha256=sha(__file__),original_front_side_root_review_pending=True,
            provider_conversion_limitations_not_hidden=True,no_current_XY_WiiU_source_or_candidate_changed=True)
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc()
        try:(output/'exception.txt').write_text(result['exception'],encoding='utf-8');save()
        except BaseException:error.add_note('Original-view exception logging failed: '+traceback.format_exc())
        raise


if __name__=='__main__':main()
