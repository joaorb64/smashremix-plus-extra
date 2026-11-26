"""Direct saved combat-source/evaluated-mesh versus packed-native comparison.

Does not reconstruct the preview rig. Evaluates the real saved Actions and
compares every used actor vertex against decoded native coordinates. Local
quantization guards derive from the existing three Euler-channel 0.004-rad
and translation 0.1251-native export contracts; world bounds accumulate actual
local errors along the unchanged hierarchy rather than relaxing a global
matrix threshold. Active source fists/boots must also fit the packed sphere.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,assert_preserved,action_fingerprint
from scripts.scorpion.combat_data import COMBAT
from scripts.scorpion.audit_combat import active_limbs
from scripts.scorpion.audit_specials import matrix,worlds,transform
from scripts.scorpion.native_pose import NativeGeometry
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use the shared heavy lease')
    folder=a.output_dir.resolve();report=json.loads((folder/'authoring.json').read_text());audit=json.loads((folder/'packed-combat-audit.json').read_text());source=Path(report['candidate'])
    if not audit['pass_all'] or sha(source)!=report['candidate_sha256']:raise ValueError('Requires matched source and passed packed contact audit')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
    assert_preserved(report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in report['preserved_actions'].items()):raise ValueError('An original Action changed')
    A=np.eye(4);A[:3,:3]=profile['authoring_to_runtime'];Ai=np.linalg.inv(A);bind=[np.asarray(m) for m in runtime_world_matrices(profile)]
    rest=[np.asarray(rig.data.bones[j['name']].matrix_local) for j in profile['joints']];rest_inv=[np.linalg.inv(m) for m in rest]
    owners={j['name']:j['index'] for j in profile['joints']};mapping={}
    for obj in scene.objects:
        if obj.type!='MESH':continue
        groups={g.index:g.name for g in obj.vertex_groups};rows={}
        for i in {i for f in obj.data.polygons for i in f.vertices}:
            vertex=obj.data.vertices[i];weights=[(groups[g.group],g.weight) for g in vertex.groups if g.weight>0]
            if len(weights)!=1 or weights[0][1]!=1:raise ValueError('Actor source must retain rigid ownership')
            joint=owners[weights[0][0]];q=np.linalg.inv(bind[joint])@A@np.asarray(obj.matrix_world)@np.array((*vertex.co,1.));rows[i]=(joint,q[:3],np.rint(q[:3]))
        mapping[obj.name]=rows
    samples=[];max_vertex=0.;max_source_rigid=0.;max_local_angle=0.;max_local_translation=0.;min_sphere_margin=math.inf
    for slot,row in COMBAT.items():
        action=bpy.data.actions['SCORPION_'+slot];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        tracks=decode_tracks((folder/'animations'/f'{slot}.bin').read_bytes(),26)
        for tick in range(row['duration']+1):
            scene.frame_set(tick);bpy.context.view_layer.update();packed=worlds(tracks,tick,profile)
            source_world=[A@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ai@bind[j['index']] for j in profile['joints']]
            rotation_bound=[];translation_bound=[];max_frame=0.;max_rigid_frame=0.
            for joint in profile['joints']:
                i=joint['index'];parent=joint['parent'];src=source_world[i] if parent is None else np.linalg.inv(source_world[parent])@source_world[i]
                native=matrix(unpack_pose(tracks[i].sample(tick)));angle=math.acos(float(np.clip((np.trace(src[:3,:3].T@native[:3,:3])-1)/2,-1,1)))
                td=src[:3,3]-native[:3,3];max_local_angle=max(max_local_angle,angle);max_local_translation=max(max_local_translation,float(np.abs(td).max()))
                if angle>.01201 or float(np.abs(td).max())>.1252:raise ValueError('Saved source differs beyond existing local packing contract: '+str((slot,tick,joint['name'],angle,td.tolist())))
                rd=float(np.linalg.norm(src[:3,:3]-native[:3,:3],2));te=float(np.linalg.norm(td))
                rotation_bound.append(rd if parent is None else rotation_bound[parent]+rd)
                translation_bound.append(te if parent is None else translation_bound[parent]+rotation_bound[parent]*float(np.linalg.norm(src[:3,3]))+te)
            graph=bpy.context.evaluated_depsgraph_get();active={}
            for limb in active_limbs(slot,tick):
                bound=audit['physical_bounds'][limb];joint=owners[limb]
                center=transform(np.asarray([bound['center_local_native']]),packed[joint])[0]*audit['default_actor_size'];active[joint]=(bound,center)
            frame_margin=math.inf
            for name,rows in mapping.items():
                obj=bpy.data.objects[name];evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();obj_world=np.asarray(evaluated.matrix_world)
                for i,(joint,q_exact,q) in rows.items():
                    actual=(A@obj_world@np.array((*mesh.vertices[i].co,1.)))[:3]
                    encoded=transform(q[None,:],packed[joint])[0];source_rigid=transform(q_exact[None,:],source_world[joint])[0]
                    rigid_error=float(np.linalg.norm(actual-source_rigid));error=float(np.linalg.norm(actual-encoded))
                    derived_bound=translation_bound[joint]+rotation_bound[joint]*float(np.linalg.norm(q))+float(np.linalg.norm(q_exact-q))+.01
                    if rigid_error>.003 or error>derived_bound:raise ValueError('Direct evaluated source/native geometry parity failed: '+str((slot,tick,name,i,rigid_error,error,derived_bound)))
                    max_frame=max(max_frame,error);max_rigid_frame=max(max_rigid_frame,rigid_error)
                    if joint in active:
                        bound,center=active[joint]
                        margin=float(bound['radius_native']-np.linalg.norm(actual*audit['default_actor_size']-center));frame_margin=min(frame_margin,margin)
                        if margin<-.01:raise ValueError('Actual saved source striking limb lies outside matched native sphere')
                evaluated.to_mesh_clear()
            if frame_margin!=math.inf:min_sphere_margin=min(min_sphere_margin,frame_margin)
            max_vertex=max(max_vertex,max_frame);max_source_rigid=max(max_source_rigid,max_rigid_frame)
            samples.append(dict(slot=slot,frame=tick,maximum_source_native_vertex_error_native=max_frame,maximum_source_skinning_rigid_error_native=max_rigid_frame,
                active_source_sphere_margin_native=None if frame_margin==math.inf else frame_margin))
    # Independently account for every native display triangle, after evaluating
    # the original saved source; the helper only changes in-memory vertices.
    proof=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
    if proof.triangles!=741 or sha(source)!=report['candidate_sha256']:raise ValueError('Native face coverage or saved source changed')
    result=dict(schema='scorpion-combat-direct-source-native-v1',candidate_sha256=sha(source),body_sha256=sha(PACKAGE/'character.bin'),profile_sha256=sha(PACKAGE/'profile.json'),
        helper_sha256=sha(Path(__file__)),native_triangles_verified=proof.triangles,all_integer_frames=True,
        maximum_actual_source_native_vertex_error_native=max_vertex,maximum_source_rigid_skinning_error_native=max_source_rigid,
        maximum_local_rotation_geodesic_error_radians=max_local_angle,maximum_local_translation_component_error_native=max_local_translation,
        local_rotation_bound_three_Euler_channels=.01201,local_translation_bound_native=.1252,
        world_error_guard='Accumulated actual local operator/translation errors plus actual vertex quantization and0.01native roundoff',
        minimum_active_source_fist_boot_sphere_margin_native=min_sphere_margin,source_poses_evaluated_directly=True,preview_reconstruction_not_used=True,
        old_source_actions_readback=len(report['preserved_actions']),saved_asset_and_material_ID_contract_enforced=True,
        actual_main_scene_mesh_IDs=sorted(mapping),actual_material_IDs=sorted(m.name for m in bpy.data.materials),
        pass_all=True,samples=samples)
    (folder/'source-native-combat-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='samples'}))


if __name__=='__main__':main()
