"""Fresh source62 low-ready contact/full comparison; no native entry adoption."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.subzero.entrance_low_ready_visual_v1 import ENTRY as MENU, CONTACTS, verify, unchanged, output_guard
from scripts.subzero.entrance_low_ready_contract_v1 import CONTRACT_KEY
SLOTS=tuple(MENU)
from scripts.subzero.native_specials import local
from scripts.subzero.source_contract import snapshot,compare
from scripts.render_action_preview import use_native_unlit_surfaces


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease only')
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True)
    p.add_argument('--sequence',choices=('contacts','all',*SLOTS),required=True);p.add_argument('--view',choices=('front','side','three-quarter'),default='side');p.add_argument('--slots',nargs='+',choices=SLOTS);p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.study_dir.resolve();output=args.output_dir.resolve()
    if output.exists():raise FileExistsError('Preserve all prior previews')
    if args.slots and(args.sequence not in('all','contacts')or len(set(args.slots))!=len(args.slots)):raise ValueError('Unique --slots can filter contacts/all only')
    context=verify(args.package,folder,args.audit);PACKAGE=context['package'];author=context['author'];audit=context['audit'];source=context['source'];source_hash=sha(source)
    output_guard(output,context)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];contract=json.loads(scene[CONTRACT_KEY])
    if compare(contract,snapshot())or len(contract['actions'])!=60 or len(bpy.data.actions)!=62:raise ValueError('Keep all60 previous source Actions and exact selected art/rig')
    meshes=sorted((o for o in scene.objects if o.type=='MESH'and not o.hide_render),key=lambda o:o.name)
    if sum(len(o.data.polygons)for o in meshes)!=741:raise ValueError('Preview must contain exactly the selected blue741 source faces')
    used={o.name:sorted({i for f in o.data.polygons for i in f.vertices})for o in meshes}
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted()
    import struct
    size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    specs={s:dict(action_name=author['actions'][s]['action'],native_animation_rates=[1.],duration_ticks=MENU[s]['duration'])for s in SLOTS};native_hashes={s:sha(folder/'animations'/f'{s}.bin')for s in SLOTS}
    manifest=context['model_manifest']
    if len(manifest['model']['textures'])!=32 or sha(PACKAGE/'character.bin')!=audit['model_sha256']:raise ValueError('Actual selected741/current32 native tiles required')
    if any(native_hashes[s]!=author['actions'][s]['sha256']for s in SLOTS):raise ValueError('Saved entrance native inputs differ')
    objects=[rig,*meshes];original={o.name:o.matrix_world.copy()for o in objects}
    def depth(obj):
        result=0;parent=obj.parent
        while parent is not None:result+=1;parent=parent.parent
        return result
    objects=sorted(objects,key=depth)
    def cloud():
        graph=bpy.context.evaluated_depsgraph_get();groups=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);data=evaluated.to_mesh()
            try:
                if len(data.polygons)!=len(obj.data.polygons)or len(data.vertices)!=len(obj.data.vertices):raise ValueError('Evaluated selected source topology differs')
                m=np.asarray(evaluated.matrix_world);points=np.asarray([data.vertices[i].co for i in used[obj.name]],float);groups.append(points@m[:3,:3].T+m[:3,3])
            finally:evaluated.to_mesh_clear()
        return np.concatenate(groups)
    def pose(slot,tick):
        rig.animation_data.action=None
        for obj in objects:obj.matrix_world=original[obj.name].copy()
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();action=bpy.data.actions[specs[slot]['action_name']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update()
        unprefixed=cloud();yaw=math.pi/2
        prefix=Ci@Matrix(local((0,yaw,0,0,0,0,size,size,size)))@C
        # Set each original world matrix once, parents before children. This
        # preserves relative bindings for rig-parented and independent meshes.
        for obj in objects:obj.matrix_world=prefix@original[obj.name]
        bpy.context.view_layer.update();actual=cloud();m=np.asarray(prefix);expected=unprefixed@m[:3,:3].T+m[:3,3]
        error=float(np.linalg.norm((actual-expected)@np.asarray(C)[:3,:3].T,axis=1).max())
        if error>.003:raise ValueError('Actual source mesh prefix was not applied exactly once: '+str((slot,tick,error)))
        return dict(slot=slot,source_frame=tick,comparison_TopN_yaw=yaw,no_hidden_root=True,default_actor_size_once=size,held_terminal_interval=not MENU[slot]['loop']and tick>=MENU[slot]['duration']-6,loop_endpoint=MENU[slot]['loop']and tick in(0,MENU[slot]['duration']),actual_evaluated_prefix_once_error_native=error,actual_evaluated_prefix_once_limit_native=.003)
    contacts=CONTACTS
    whole=[(s,t)for s in SLOTS for t in range(specs[s]['duration_ticks']+1)]
    timeline=[(s,t)for s in SLOTS for t in contacts[s]]if args.sequence=='contacts'else whole if args.sequence=='all'else[(args.sequence,t)for t in range(specs[args.sequence]['duration_ticks']+1)]
    if args.slots:timeline=[(s,t)for s,t in timeline if s in args.slots]
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    native_direction=Vector({'front':(6,0,0),'side':(0,0,6),'three-quarter':(6,.7,4)}[args.view]);direction=(Ci.to_3x3()@native_direction).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=np.asarray(rotation@Vector((1,0,0)));up=np.asarray(rotation@Vector((0,1,0)))
    low=np.full(3,np.inf);high=np.full(3,-np.inf);xmin=ymin=math.inf;xmax=ymax=-math.inf;fingerprints={};repeat=0.
    for slot,tick in whole:
        pose(slot,tick);points=cloud();fingerprints[slot,tick]=points.copy();low=np.minimum(low,points.min(axis=0));high=np.maximum(high,points.max(axis=0));xs=points@right;ys=points@up;xmin=min(xmin,float(xs.min()));xmax=max(xmax,float(xs.max()));ymin=min(ymin,float(ys.min()));ymax=max(ymax,float(ys.max()))
    for order in(timeline,list(reversed(timeline))):
        for slot,tick in order:pose(slot,tick);repeat=max(repeat,float(np.abs(cloud()-fingerprints[slot,tick]).max()))
    if repeat>1e-6:raise ValueError('Repeat pose order changed evaluated source vertices')
    center=Vector((low+high)/2);center+=Vector(right)*((xmin+xmax)/2-center.dot(Vector(right)))+Vector(up)*((ymin+ymax)/2-center.dot(Vector(up)));margin=40.;scale=max(xmax-xmin,ymax-ymin)/(1-2*(margin+1)/512)
    bpy.ops.object.camera_add(location=center+direction*max(6.,float(np.linalg.norm(high-low))*2));camera=bpy.context.object;camera.rotation_euler=rotation.to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=scale;scene.camera=camera;bpy.context.view_layer.update()
    def projection(points):
        values=[world_to_camera_view(scene,camera,Vector(q))for q in points];bounds=[min(p.x for p in values),min(p.y for p in values),max(p.x for p in values),max(p.y for p in values)]
        return dict(bounds=bounds,minimum_margin_pixels=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*512,all_in_front=all(p.z>0 for p in values))
    output.mkdir(parents=True);records=[];receipt=dict(pass_all=False,mode='source',source=str(source),source_sha256=source_hash,audit_sha256=sha(args.audit),source_fps=60,view=args.view,sequence=args.sequence,selected_slots=args.slots or list(SLOTS),actual_source_faces=741,actual_source_meshes=[o.name for o in meshes],actual_mesh_parenting={o.name:o.parent.name if o.parent else None for o in meshes},full_family_camera_pose_count=len(whole),camera_scale=scale,camera_matrix=[list(r)for r in camera.matrix_world],repeat_order_max_vertex_delta_source_m=repeat,source_saved=False,source_game_motion_supplied=False,native_world_motion_omitted=True,terrain_and_scheduler_omitted=True,ground_plane_not_added=True,original_native_rates={s:specs[s]['native_animation_rates']for s in SLOTS},native_clip_hashes=native_hashes,selected32_native_diffuse=manifest['model']['textures'],native_entrance_screen_staging_claimed=False,comparison_staging='fixed TopN+pi/2 and default Size once for source/packed comparison; actual screen scheduler/camera omitted',proposed_resource_roles=MENU,records=records)
    receipt.update(visual_context=context['summary'],current97_RAW=context['view']['RAW'],source_readset_RAW=context['readset_RAW'],helper_sha256=sha(__file__))
    def save():(output/'preview-manifest.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    save()
    for index,(slot,tick)in enumerate(timeline):
        entry=pose(slot,tick);points=cloud();before=projection(points);path=output/f'frame-{index:03}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);after_points=cloud();after=projection(after_points);delta=float(np.abs(after_points-points).max())
        entry.update(frame=index,sequence_tick=index,action=slot,image=str(path),sha256=sha(path),projection_before=before,projection_after=after,render_pose_delta_source_m=delta);records.append(entry);save()
        if min(before['minimum_margin_pixels'],after['minimum_margin_pixels'])<margin or not before['all_in_front']or not after['all_in_front']or delta>1e-6:raise ValueError('Actual evaluated source framing/render determinism failed: '+str(entry))
    unchanged(context)
    receipt.update(pass_all=True,current97_source62_and_prior_negative_inputs_unchanged=True,minimum_margin_pixels=min(r['projection_after']['minimum_margin_pixels']for r in records),meaning='Newsource62 low-ready two-resource acting on actual blue741 source/current32 pixels. Comparison TopN/defaultSize once on evaluated mesh; native entrance carrier/camera not reproduced. Fixed lower/closed-hand channels; Start90/End0 and Idle joins with finite final holds are distinct, no automatic Idle. Events, sound, native scheduler/GPU omitted; owned-entrance File/callback qualification pending.');save();print(json.dumps(dict(images=len(records),source_sha256=source_hash,minimum_margin_pixels=receipt['minimum_margin_pixels'])),flush=True)


if __name__=='__main__':main()
