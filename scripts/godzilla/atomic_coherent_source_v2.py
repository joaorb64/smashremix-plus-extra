"""Root-only original DS32 atomic-breath author/source audit/complete source renders.

No packet writer, native mapping, beam/effect/attack callback or gameplay bind.
Native28/profile/Main/156 and the separate native constructor/draw scopes stay
unchanged. Ground/air are distinct unbound acting proposals, not status changes.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.godzilla.atomic_coherent_data_v1 import *


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def action_fingerprint(action):
    # Same character's existing source-preservation recipe; no inherited
    # Action materializer or its future full156 acceptance is invoked.
    curves=list(action.fcurves) if action.is_action_legacy else [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
    return digest(dict(curves=[(c.data_path,c.array_index,c.extrapolation,
        [(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type)for k in c.keyframe_points])for c in curves],
        markers=[(m.name,m.frame)for m in action.pose_markers],frame_range=tuple(action.frame_range),fake_user=action.use_fake_user))


def reference(actor, rig):
    return dict(vertices=[tuple(v.co)for v in actor.data.vertices],faces=[tuple(p.vertices)for p in actor.data.polygons],
        uv=[tuple(v.uv)for v in actor.data.uv_layers['OriginalDiffuseUV'].data],
        weights=[[(actor.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in actor.data.vertices],
        bones={b.name:dict(parent=b.parent.name if b.parent else None,matrix=[list(r)for r in b.matrix_local])for b in rig.data.bones},
        materials=[m.name for m in actor.data.materials])


def asset_state(actor, rig):
    return dict(reference=reference(actor, rig),
                normals=[list(n.vector) for n in actor.data.corner_normals],
                mesh_matrix=[list(r) for r in actor.matrix_world],
                rig_matrix=[list(r) for r in rig.matrix_world],
                UV_layers={layer.name:[list(x.uv) for x in layer.data] for layer in actor.data.uv_layers},
                modifiers=[(x.type, x.object.name if x.type == 'ARMATURE' and x.object else None,
                            x.show_viewport, x.show_render) for x in actor.modifiers],
                rotation_modes={b.name:b.rotation_mode for b in rig.pose.bones},
                packed_images={i.name:sha_bytes(i.packed_file.data) for i in bpy.data.images if i.packed_file},
                object_visibility={o.name:[o.hide_render,o.hide_viewport] for o in bpy.data.objects},
                material_nodes={m.name:dict(nodes=[(n.name,n.type,
                    [(s.name,str(getattr(s,'default_value',None)))for s in n.inputs],
                    getattr(getattr(n,'image',None),'name',None),getattr(n,'interpolation',None),getattr(n,'extension',None))for n in m.node_tree.nodes],
                    links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name)for l in m.node_tree.links])if m.node_tree else None for m in bpy.data.materials})


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def actions():
    return {a.name:action_fingerprint(a) for a in bpy.data.actions}


def pose_channels(rig):
    return {b.name:dict(location=list(b.location), rotation=list(b.rotation_quaternion), scale=list(b.scale)) for b in rig.pose.bones}


def apply(rig, channels):
    for name, p in channels.items():
        bone = rig.pose.bones[name]
        bone.location, bone.rotation_quaternion, bone.scale = p['location'], p['rotation'], p['scale']


def actor_rig():
    actor, rig = bpy.data.objects['GodzillaOriginalDS'], bpy.data.objects['GodzillaSourceRig']
    need(len(actor.data.vertices) == 1094 and len(actor.data.polygons) == 600 and len(rig.data.bones) == 32,
         'Actual selected complete600/1094/source32 required')
    need(all(b.rotation_mode == 'QUATERNION' for b in rig.pose.bones), 'Preserve original quaternion source mode; do not silently normalize it')
    need(all(abs(obj.matrix_world[r][c] - (r == c)) < 1e-7 for obj in (actor, rig) for r in range(4) for c in range(4)),
         'Original source object transforms must remain identity')
    return actor, rig


def source_cloud(actor):
    evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        need(len(mesh.vertices) == 1094 and len(mesh.polygons) == 600, 'Source evaluation must preserve every original vertex/face')
        return np.array([list(evaluated.matrix_world @ v.co) for v in mesh.vertices])
    finally:
        evaluated.to_mesh_clear()


def world(points):
    return (C[:3, :3] @ points.T).T * PROPOSED_SIZE


def set_time(scene, tick):
    scene.frame_set(math.floor(tick), subframe=tick % 1)
    bpy.context.view_layer.update()


def load_author(folder, expected):
    path = folder / 'authoring.json'; r = read(path)
    need(sha(path) == expected and r['schema'] == 'godzilla-original32-coherent-source4-author-v2' and r['pass_author_readback'] and
         r['helper_sha256'] == sha(__file__) and
         sha(r['candidate']) == r['candidate_sha256'] and r['source_only'] and not r['native_packet_or_binding'], 'Exact actual saved source author required')
    anatomy()
    bpy.ops.wm.open_mainfile(filepath=r['candidate'], load_ui=False)
    actor, rig = actor_rig()
    need(digest(asset_state(actor, rig)) == digest(r['protected_assets']) and
         all(actions()[n] == h for n, h in r['preserved_old_Actions'].items()) and
         {n:actions()[n] for n in STUDY.values()} == r['new_Actions'], 'Saved source assets/old and new Action fingerprints required')
    return r, actor, rig


def author(output):
    source = anatomy()
    parent=read(PARENT)
    need(sha(PARENT)==PARENT_SHA and sha(SCENE)==PARENT_SCENE_SHA,'Actual preserved source2 parent')
    bpy.ops.wm.open_mainfile(filepath=str(SCENE), load_ui=False)
    actor, rig = actor_rig(); old_assets, old_actions = asset_state(actor, rig), actions()
    need(old_actions==parent['new_Actions'] and len(old_actions)==2 and digest(old_assets)==digest(parent['protected_assets']),'Preserve actual original two Actions and selected assets before append')
    need(not set(STUDY.values()) & set(old_actions), 'Append only fresh named takes')
    rig.animation_data_create()
    need(not rig.animation_data.nla_tracks, 'Source study cannot silently mute existing NLA')
    old_action, old_slot = rig.animation_data.action, rig.animation_data.action_slot
    state = pose_channels(rig); initial = {n:[list(r) for r in b.matrix_basis] for n,b in rig.pose.bones.items()}
    need(all(abs(v[r][c] - (r == c)) < 1e-7 for v in initial.values() for r in range(4) for c in range(4)),
         'Use actual neutral source, not an unreviewed inherited pose')
    old_time = (bpy.context.scene.frame_current, bpy.context.scene.frame_subframe)
    scene = bpy.context.scene; scene.render.fps, scene.render.fps_base = 60, 1.
    axes = {n:(rig.data.bones[n].matrix_local.to_3x3().inverted() @ Vector((1,0,0))).normalized() for n in ALLOWED}
    clips = {}
    for slot, name in STUDY.items():
        action = bpy.data.actions.new(name); action.use_fake_user = True
        action['original_unbound_atomic_breath_source_study'] = True
        action['gameplay_timing_or_slot_bound'] = False
        rig.animation_data.action = action
        for tick in range(DURATION + 1):
            scene.frame_set(tick); apply(rig, state)
            for joint, angle in angles(slot, tick).items():
                rig.pose.bones[joint].rotation_quaternion = Quaternion(axes[joint], angle)
            for bone in rig.pose.bones:
                for channel in ('location', 'rotation_quaternion', 'scale'):
                    bone.keyframe_insert(channel, frame=tick, group=bone.name)
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = 'LINEAR'
        for name_marker, tick in (('SOURCE_START',0), ('ANTICIPATION',12), ('PROPOSED_BREATH_BEGIN',24),
                                  ('PROPOSED_BREATH_END',48), ('RECOVERY',60), ('NEUTRAL_HOLD',66), ('FINITE_END',72)):
            action.pose_markers.new(name_marker).frame = tick
        action.update_tag()
        clips[slot] = dict(action=name, duration=DURATION, loop=False, finite_neutral_terminal=True,
                           gameplay_window_selected=False, Action_fingerprint=action_fingerprint(action))
    rig.animation_data.action = old_action
    if old_action is not None:
        rig.animation_data.action_slot = old_slot
    need(rig.animation_data.action == old_action and rig.animation_data.action_slot == old_slot,
         "Original Action and slot must be restored exactly; no slot setter when Action is None")
    apply(rig, state); scene.frame_set(old_time[0], subframe=old_time[1]); bpy.context.view_layer.update()
    need(asset_state(actor, rig) == old_assets and all(actions()[n] == h for n,h in old_actions.items()), 'Source asset/old Action integrity required before save')
    output.mkdir(parents=True, exist_ok=False)
    candidate = output / 'godzilla-atomic-original32.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    actor, rig = actor_rig()
    need(asset_state(actor, rig) == old_assets and len(actions()) == len(old_actions) + 2 and
         all(actions()[n] == h for n,h in old_actions.items()) and
         all(actions()[d['action']] == d['Action_fingerprint'] for d in clips.values()), 'Saved/reopened complete source and all Action fingerprints exact')
    anatomy()
    head = rig.data.bones['Bip01_Head'].matrix_local
    socket = head.inverted() @ Vector(source['socket_source'])
    direction = (head.to_3x3().inverted() @ Vector(source['forward_source'])).normalized()
    result = dict(schema='godzilla-original32-coherent-source4-author-v2', pass_author_readback=True,
        source_only=True, native_packet_or_binding=False, candidate=str(candidate), candidate_sha256=sha(candidate),
        original_scene_sha256=sha(SCENE), protected_assets=old_assets, preserved_old_Actions=old_actions,
        source_Actions=4,actual_source2_author_sha256=PARENT_SHA,actual_rigid_owner_negative_sha256=NEGATIVE_SHA,
        coherent_group_roots={str(k):v[0] for k,v in GROUPS.items()},internal_bind_relative_members=sorted(INTERNAL),
        source4_authoring_choice_no_mapping_geometry_or_scale_change=True,
        new_Actions={n:actions()[n] for n in STUDY.values()}, clips=clips, source_fps=60,
        neutral_basis=initial, neutral_channels=state, source_pitch_axes={n:list(v) for n,v in axes.items()},
        actual_source_muzzle=dict(parent='Bip01_Head', upper_lip_vertex=source['upper_lip'], lower_lip_vertex=source['lower_lip'],
            measured_source_point=source['socket_source'].tolist(), actual_saved_head_local=list(socket),
            actual_saved_head_forward=list(direction), attached_socket_is_proposal_not_native_effect=True),
        fixed_root_pelvis_legs_transforms=True, allowed_body_pose_channels=sorted(ALLOWED),
        native28_codec_model_File_root_physics_effects_and_contact_pending=True,
        actual_source_input_RAW={str(p):h for p,h in PINS.items()}, helper_sha256=sha(__file__))
    (output / 'authoring.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def audit(folder, expected, output):
    record, actor, rig = load_author(folder, expected); data = anatomy(); scene = bpy.context.scene
    rig.animation_data.action = None; apply(rig, record['neutral_channels']); set_time(scene,0)
    neutral = world(source_cloud(actor)); rest = {n:np.linalg.inv(np.array(rig.data.bones[n].matrix_local)) for n in data['names']}
    points = np.array([list(v.co) for v in actor.data.vertices]); homogeneous = np.column_stack((points,np.ones(len(points))))
    rows, joins, holds = [], [], []
    for slot, name in STUDY.items():
        rig.animation_data.action = bpy.data.actions[name]
        for q in range(DURATION*4+1):
            tick=q/4; set_time(scene,tick); cloud = world(source_cloud(actor))
            frames={n:np.array(rig.pose.bones[n].matrix) for n in data['names']}
            predicted=np.array([(frames[data['names'][owner]] @ rest[data['names'][owner]] @ p)[:3] for owner,p in zip(data['owners'],homogeneous)])
            rigid=float(np.linalg.norm(cloud-world(predicted),axis=1).max())
            feet=float(np.linalg.norm(cloud[data['foot_indices']]-neutral[data['foot_indices']],axis=1).max())
            fixed=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in record['neutral_basis'].items()if n not in ALLOWED for r in range(4)for c in range(4))
            floor=float(cloud[:,1].min())
            muzzle=record['actual_source_muzzle']; head=frames['Bip01_Head']
            origin=(head @ [*muzzle['actual_saved_head_local'],1.])[:3]
            direction=head[:3,:3] @ muzzle['actual_saved_head_forward']; direction/=np.linalg.norm(direction)
            lip_gap=float(np.linalg.norm(cloud[data['upper_lip']]-cloud[data['lower_lip']]))
            need(rigid<=.003 and feet<=2 and floor>=-2 and fixed<=2e-5, 'Unchanged source rigidity/support/floor/fixed root gate failed '+str((slot,tick,rigid,feet,floor,fixed)))
            row=dict(slot=slot,tick=tick,source_rigid_world_error=rigid,source_feet_world_error=feet,
                     source_floor_world=floor,unapproved_basis_error=fixed,
                     muzzle_world=world(origin[None,:])[0].tolist(),muzzle_direction_native=(C[:3,:3]@direction/4.).tolist(),lip_gap_world=lip_gap)
            rows.append(row)
            if tick in(0,DURATION) or tick>=DURATION-6:
                delta=float(np.linalg.norm(cloud-neutral,axis=1).max())
                basis=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in record['neutral_basis'].items()for r in range(4)for c in range(4))
                need(delta<=.003 and basis<=2e-5,'Finite source must join actual neutral and hold it, not an assumed Wait/Fall pose')
                edge=dict(slot=slot,tick=tick,neutral_surface_world_error=delta,neutral_basis_error=basis)
                if tick in(0,DURATION):joins.append(edge)
                if tick>=DURATION-6:holds.append(edge)
    need(len(rows)==578 and len(joins)==4 and len(holds)==50, 'Both complete289-quarter source takes/4joins/50 held samples required')
    need(digest(asset_state(actor,rig))==digest(record['protected_assets']) and all(actions()[n]==h for n,h in record['preserved_old_Actions'].items()),'Read-only source audit changed assets/old Actions')
    anatomy(); output.mkdir(parents=True,exist_ok=False)
    (output/'source-audit.json').write_text(json.dumps(dict(schema='godzilla-original32-atomic-source-only-audit-v1',pass_source_only=True,
        author_sha256=expected,candidate_sha256=record['candidate_sha256'],rows=rows,joins=joins,holds=holds,
        actual1094_vertices_600_faces_32_joints=True,actor_Size_applied_once=PROPOSED_SIZE,
        actual_native28_codec_source_packed2_nativeCPU_hurtbox_contact_and_firing_qualified=False,
        helper_sha256=sha(__file__)),indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def render(folder, expected, audit_path, audit_sha, slot, view, output):
    record, actor, rig = load_author(folder,expected); checked=read(audit_path)
    need(sha(audit_path)==audit_sha and checked['pass_source_only'] and checked['author_sha256']==expected and
         len(checked['rows'])==578 and checked['candidate_sha256']==record['candidate_sha256'],'Actual full source-only audit required')
    scene=bpy.context.scene; rig.animation_data.action=bpy.data.actions[STUDY[slot]]
    clouds=[]
    for tick in range(DURATION+1):set_time(scene,tick);clouds.append(source_cloud(actor))
    lo=np.min(np.concatenate(clouds),axis=0);hi=np.max(np.concatenate(clouds),axis=0)
    center=Vector((lo+hi)/2);extent=float((hi-lo).max())
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=False;scene.cycles.max_bounces=2
    scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=640;scene.render.resolution_y=560;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.render.film_transparent=False
    if scene.world is None:scene.world=bpy.data.worlds.new('AtomicStudyWorld')
    scene.world.color=(.15,.15,.15)
    camera=bpy.data.objects.new('AtomicStudyCamera',bpy.data.cameras.new('AtomicStudyCamera'));scene.collection.objects.link(camera);scene.camera=camera
    camera.data.type='ORTHO';camera.data.clip_end=extent*40
    direction=Vector((0,-1,0)if view=='front'else(1,0,0));camera.location=center+direction*extent*5;camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
    rot=camera.rotation_euler.to_quaternion();right,up=rot@Vector((1,0,0)),rot@Vector((0,1,0))
    corners=[Vector((x,y,z))for x in(lo[0],hi[0])for y in(lo[1],hi[1])for z in(lo[2],hi[2])]
    width=max(p.dot(right)for p in corners)-min(p.dot(right)for p in corners);height=max(p.dot(up)for p in corners)-min(p.dot(up)for p in corners)
    camera.data.ortho_scale=max(width,height*640/560)*1.12
    light=bpy.data.objects.new('AtomicStudyLight',bpy.data.lights.new('AtomicStudyLight','AREA'));scene.collection.objects.link(light)
    light.location=center+Vector((2,-3,4))*extent;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=1500*extent**2;light.data.shape='DISK';light.data.size=extent*4
    output.mkdir(parents=True,exist_ok=False);records=[]
    for tick in range(DURATION+1):
        set_time(scene,tick);image=output/('frame-%03d.png'%tick);scene.render.filepath=str(image);bpy.ops.render.render(write_still=True)
        records.append(dict(tick=tick,image=image.name,sha256=sha(image)))
    need(sha(record['candidate'])==record['candidate_sha256'],'Renderer must not save source')
    (output/'preview.json').write_text(json.dumps(dict(schema='godzilla-original32-atomic-source-preview-v1',pass_all=True,
        source_sha256=record['candidate_sha256'],author_sha256=expected,audit_sha256=audit_sha,
        slot=slot,view=view,source_fps=60,duration=DURATION,loop=False,source_only=True,
        native_or_packed_renderer=False,camera_bounds=[lo.tolist(),hi.tolist()],records=records),indent=2)+'\n',encoding='utf-8',newline='\n')


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('author','audit','render'));p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--readiness',type=Path,required=True)
    p.add_argument('--transport',type=Path);p.add_argument('--transport-sha256')
    p.add_argument('--study-dir',type=Path);p.add_argument('--author-sha256');p.add_argument('--audit',type=Path);p.add_argument('--audit-sha256');p.add_argument('--slot',choices=tuple(STUDY));p.add_argument('--view',choices=('front','side'))
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);authority(read(a.readiness));need(not a.output_dir.exists(),'Preserve all attempts')
    if a.mode=='author':author(a.output_dir)
    elif a.mode=='audit':
        ready=read(a.readiness)
        need(ready['actual_source4_author_sha256']is not None and ready['actual_source4_author_sha256']==a.author_sha256,
             'Held: named actual source4-author readiness before full578 audit')
        audit(a.study_dir,a.author_sha256,a.output_dir)
    else:
        ready=read(a.readiness)
        need(ready['actual_source4_transport_sha256']is not None and ready['actual_source4_transport_sha256']==a.transport_sha256 and
             a.transport is not None and sha(a.transport)==a.transport_sha256,'Held: actual whole-owner source4 transport before full movies')
        transport=read(a.transport)
        need(transport['measurements_completed']and transport['actual_author_sha256']==a.author_sha256 and
             transport['actual_source578_sha256']==a.audit_sha256 and transport['source_rows']==578 and
             transport['source_to_existing28_continuous_anchor_transport_meets_world2']and
             not transport['rigorous_existing_rigid_owner_counterexamples'],'Whole coherent source4 owner/anchor controls, not old source2 visual authority')
        render(a.study_dir,a.author_sha256,a.audit,a.audit_sha256,a.slot,a.view,a.output_dir)
    authority(read(a.readiness))


if __name__=='__main__':
    try:main()
    except BaseException:
        traceback.print_exc();raise
