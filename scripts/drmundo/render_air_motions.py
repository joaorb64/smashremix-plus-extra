"""Actual classic source skin with native hidden-root prefix applied once.

Actor-only study: native world travel/terrain and the event scheduler are not
composed. RunTurn keeps its detached TransN external and uses pre-callback
TopN, including resource tick28; the next RUN setter is a separate witness.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.air_data import SLOTS
from scripts.drmundo.native_recovery import local
from scripts.drmundo.source_contract import snapshot,compare
from scripts.render_action_preview import use_native_unlit_surfaces

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--native-phase',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--sequence',choices=('contacts','all',*SLOTS),required=True);p.add_argument('--view',choices=('front','side','three-quarter'),default='side');p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--slots',nargs='+',choices=SLOTS);p.add_argument('--reuse-manifest',type=Path)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.study_dir.resolve();output=args.output_dir.resolve()
    if output.exists():raise FileExistsError('Keep prior renders and raw manifests')
    if args.slots and(args.sequence not in('contacts','all')or len(args.slots)!=len(set(args.slots))):raise ValueError('Unique --slots may filter contacts/all only')
    if args.reuse_manifest and(args.sequence!='all'or args.slots):raise ValueError('Reuse accepted Fall frames only within a complete family movie')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);source_hash=sha(source);audit=json.loads(args.audit.read_text(encoding='utf-8'));phase=json.loads(args.native_phase.read_text(encoding='utf-8'))
    if source_hash!=author['candidate_sha256']or not audit['pass_all']or audit['source_sha256']!=source_hash or not phase['pass_all']or sha(args.native_phase)!=author['native_phase_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline239_files'].items()):raise ValueError('Exact saved source, full strict audit, native phase and qualified239 required')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];obj=bpy.data.objects['DrMundo_Riot_import'];contract=json.loads(scene['drmundo_air_original_source_contract'])
    if compare(contract,snapshot())or len(bpy.data.actions)!=54 or len(obj.data.polygons)!=5295:raise ValueError('Actual5295/104 held source and all44 prior plus10 source Actions required')
    weapon=obj.data.attributes['ClassicSourceWeapon']
    if sum(bool(v.value)for v in weapon.data)!=104:raise ValueError('Selected source held-cleaver104 identity differs')
    if obj.hide_render or any(o!=obj and o.type=='MESH'and not o.hide_render for o in scene.objects):raise ValueError('Preview requires exactly the selected visible acquired classic body with integrated held cleaver')
    used=sorted({i for f in obj.data.polygons for i in f.vertices});profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();size=phase['actual_attribute_size']if 'actual_attribute_size'in phase else json.loads((folder.parent/'reference-v1/reference.json').read_text(encoding='utf-8'))['actual_attribute_size']
    if abs(size-1.05)>1e-6:raise ValueError('New size requires a new reviewed framing/default contract')
    roots={(r['slot'],r['tick']):r for r in phase['root_rows']if r['initial_facing']==1};rig_world=rig.matrix_world.copy();mesh_world=obj.matrix_world.copy();specs=author['motion_tuning'];native_hashes={slot:sha(folder/'animations'/f'{slot}.bin')for slot in SLOTS}
    contacts={'RUN_TURN':[0,7,14,19,24,28],'JUMP_SQUAT':[0,3,4,11],'JUMP_F':[0,8,18,27,35],'JUMP_B':[0,8,20,31,40],'AIR_JUMP_F':[0,12,25,38,50],'AIR_JUMP_B':[0,8,17,27,35],'FALL':[0,4,8],'FALL_AERIAL':[0,4,8],'LANDING_LIGHT':[0,3,7,11],'LANDING_HEAVY':[0,3,7,11]}
    whole=[(slot,t)for slot in SLOTS for t in range(specs[slot]['duration_ticks']+1)]
    timeline=[(slot,t)for slot in SLOTS for t in contacts[slot]]if args.sequence=='contacts'else whole if args.sequence=='all'else[(args.sequence,t)for t in range(specs[args.sequence]['duration_ticks']+1)]
    if args.slots:timeline=[(s,t)for s,t in timeline if s in args.slots]
    def pose(slot,tick):
        rig.animation_data.action=None;rig.matrix_world=rig_world.copy();obj.matrix_world=mesh_world.copy()
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();action=bpy.data.actions[specs[slot]['action_name']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update()
        unprefixed=cloud();root=roots.get((slot,tick));yaw=root['actual_top_yaw']if root else math.pi/2;top=Matrix(local((0,yaw,0,0,0,0,1,1,1)));h=Matrix(local(root['actual_root_trs']))if root is not None and slot!='RUN_TURN'else Matrix.Identity(4);scale=Matrix.Diagonal((size,size,size,1));prefix=Ci@top@scale@h@C
        # Both original world matrices receive the same prefix. Their relative
        # armature binding remains exact, even if the mesh is rig-parented.
        rig.matrix_world=prefix@rig_world;obj.matrix_world=prefix@mesh_world;bpy.context.view_layer.update();actual=cloud();p=np.asarray(prefix);expected=unprefixed@p[:3,:3].T+p[:3,3];error=float(np.linalg.norm((actual-expected)@np.asarray(C)[:3,:3].T,axis=1).max())
        if error>.003:raise ValueError('Actual evaluated mesh did not receive exactly one TopN/size/Root2 prefix: '+str(dict(slot=slot,tick=tick,error_native=error,mesh_parent=obj.parent.name if obj.parent else None)))
        return dict(slot=slot,source_frame=tick,pre_callback_top_yaw=yaw,hidden_root_trs=root['actual_root_trs']if root else None,hidden_root_composed_once=root is not None and slot!='RUN_TURN',transn_detached=slot=='RUN_TURN',default_actor_size_once=size,resource_only_terminal=bool(root and root.get('terminal_resource_sample_only')),unused_squat_tail=slot=='JUMP_SQUAT'and tick>=5,actual_evaluated_prefix_once_error_native=error,actual_evaluated_prefix_once_limit_native=.003,mesh_parent=obj.parent.name if obj.parent else None)
    def cloud():
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
        try:
            if len(data.polygons)!=5295 or len(data.vertices)!=len(obj.data.vertices):raise ValueError('Actual evaluated source topology differs')
            m=np.asarray(evaluated.matrix_world);q=np.asarray([data.vertices[i].co for i in used],float);return q@m[:3,:3].T+m[:3,3]
        finally:evaluated.to_mesh_clear()
    use_native_unlit_surfaces([obj])
    for item in list(scene.objects):
        if item.type in('CAMERA','LIGHT'):bpy.data.objects.remove(item,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    # Native front is +X after the actual initial TopN +pi/2. Convert view
    # directions through the same source/runtime axes without a second yaw.
    native_direction=Vector({'front':(6,0,0),'side':(0,0,6),'three-quarter':(6,.7,4)}[args.view]);direction=(Ci.to_3x3()@native_direction).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=np.asarray(rotation@Vector((1,0,0)));up=np.asarray(rotation@Vector((0,1,0)));minimum=np.full(3,np.inf);maximum=np.full(3,-np.inf);xmin=ymin=math.inf;xmax=ymax=-math.inf;fingerprints={};repeat=0.
    for slot,tick in whole:
        pose(slot,tick);points=cloud();fingerprints[slot,tick]=points.copy();minimum=np.minimum(minimum,points.min(axis=0));maximum=np.maximum(maximum,points.max(axis=0));xs=points@right;ys=points@up;xmin=min(xmin,float(xs.min()));xmax=max(xmax,float(xs.max()));ymin=min(ymin,float(ys.min()));ymax=max(ymax,float(ys.max()))
    for order in(timeline,list(reversed(timeline))):
        for slot,tick in order:
            pose(slot,tick);repeat=max(repeat,float(np.abs(cloud()-fingerprints[slot,tick]).max()))
    if repeat>1e-6:raise ValueError('Repeated pose order changed actual evaluated source vertices: '+str(repeat))
    center=Vector((minimum+maximum)/2);center+=Vector(right)*((xmin+xmax)/2-center.dot(Vector(right)))+Vector(up)*((ymin+ymax)/2-center.dot(Vector(up)));span=max(xmax-xmin,ymax-ymin);margin=40.;scale=span/(1-2*(margin+1)/512)
    bpy.ops.object.camera_add(location=center+direction*max(6.,float(np.linalg.norm(maximum-minimum))*2));camera=bpy.context.object;camera.rotation_euler=rotation.to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=scale;scene.camera=camera;bpy.context.view_layer.update()
    reused={};reuse_hash=None
    if args.reuse_manifest:
        reuse_hash=sha(args.reuse_manifest);prior=json.loads(args.reuse_manifest.read_text(encoding='utf-8'))
        if not prior['pass_all']or prior['mode']!='source'or prior['view']!=args.view or prior['source_sha256']!=source_hash or prior['audit_sha256']!=sha(args.audit)or prior['native_phase_sha256']!=sha(args.native_phase)or prior['native_clip_hashes']!=native_hashes or prior['full_family_camera_pose_count']!=len(whole)or prior['camera_scale']!=scale or prior['camera_matrix']!=[list(r)for r in camera.matrix_world]or not prior['native_world_travel_omitted']:raise ValueError('Accepted same-source/native/framing/render contract is required for reuse')
        for entry in prior['records']:
            key=(entry['slot'],entry['source_frame'])
            if key in reused or sha(entry['image'])!=entry['sha256']or entry['actual_evaluated_prefix_once_error_native']>.003:raise ValueError('Accepted source frame identity/prefix differs')
            reused[key]=entry
        if set(reused)!={(s,t)for s in('FALL','FALL_AERIAL')for t in range(9)}:raise ValueError('Only the18 accepted Fall-family source frames may be reused')
    def projection(points):
        projected=[world_to_camera_view(scene,camera,Vector(q))for q in points];bounds=[min(p.x for p in projected),min(p.y for p in projected),max(p.x for p in projected),max(p.y for p in projected)]
        return dict(bounds=bounds,minimum_margin_pixels=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*512,all_in_front=all(p.z>0 for p in projected))
    output.mkdir(parents=True);records=[];receipt=dict(mode='source',selected_slots=args.slots or list(SLOTS),placeholder_Fall_holds=author['placeholder_Fall_holds'],source=str(source),source_sha256=source_hash,audit_sha256=sha(args.audit),native_phase_sha256=sha(args.native_phase),source_fps=60,view=args.view,sequence=args.sequence,actual_source_faces=5295,actual_held_cleaver_faces=104,full_family_camera_pose_count=len(whole),camera_scale=scale,camera_matrix=[list(r)for r in camera.matrix_world],repeat_order_max_vertex_delta_source_m=repeat,source_saved=False,native_world_travel_omitted=True,terrain_and_scheduler_omitted=True,ground_plane_not_added=True,original_native_rates={s:specs[s]['native_animation_rates']for s in SLOTS},native_clip_hashes=native_hashes,records=records)
    def save(): (output/'preview-manifest.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    save()
    for index,(slot,tick)in enumerate(timeline):
        entry=pose(slot,tick);points=cloud();before=projection(points);path=output/f'frame-{index:03}.png';prior=reused.get((slot,tick))
        if prior:
            projection_delta=max(abs(x-y)for x,y in zip(before['bounds'],prior['projection_after']['bounds']))
            if projection_delta>1e-7 or not before['all_in_front']:raise ValueError('Accepted source frame pose/framing differs at reuse')
            shutil.copyfile(prior['image'],path)
            if sha(path)!=prior['sha256']:raise ValueError('Reused PNG must remain RAW exact')
            entry.update(render_executed=False,reused_from_manifest=str(args.reuse_manifest.resolve()),reused_manifest_sha256=reuse_hash,reused_image=prior['image'],reused_image_sha256=prior['sha256'],reuse_projection_error=projection_delta)
        else:scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);entry['render_executed']=True
        after_points=cloud();after=projection(after_points);delta=float(np.abs(after_points-points).max());entry.update(frame=index,sequence_tick=index,action=slot,slot=slot,source_frame=tick,image=str(path),sha256=sha(path),projection_before=before,projection_after=after,render_pose_delta_source_m=delta);records.append(entry);save()
        if min(before['minimum_margin_pixels'],after['minimum_margin_pixels'])<margin or not before['all_in_front']or not after['all_in_front']or delta>1e-6:raise ValueError('Actual source framing/render determinism failed: '+str(entry))
    if sha(source)!=source_hash or any(sha(PACKAGE/n)!=h for n,h in author['baseline239_files'].items())or any(sha(folder/'animations'/f'{s}.bin')!=h for s,h in native_hashes.items()):raise ValueError('Read-only preview changed selected source/canonical/native clips')
    if args.reuse_manifest and(sha(args.reuse_manifest)!=reuse_hash or any(sha(e['image'])!=e['sha256']for e in reused.values())):raise ValueError('Reuse changed accepted original manifest or PNGs')
    receipt.update(pass_all=True,reused_accepted_PNGs=sum(not r['render_executed']for r in records),newly_rendered_PNGs=sum(r['render_executed']for r in records),minimum_margin_pixels=min(r['projection_after']['minimum_margin_pixels']for r in records),meaning='Original actor-only chunky Mundo air acting; actual copied Root2 once, detached RunTurn TransN external/pre-callback TopN. Native travel/terrain/events omitted. Full squat resource5..11 is unused tail; heavy landing uses native .5 animation rate when encoded. '+('Fall holds remain labeled first-study placeholders.'if author['placeholder_Fall_holds']else'Fall and FallAerial are restrained original acting; repeated8-tick loop reviewed separately, no slow-breath claim.'));save();print(json.dumps(dict(images=len(records),source_sha256=source_hash,minimum_margin_pixels=receipt['minimum_margin_pixels'])))


if __name__=='__main__':main()
