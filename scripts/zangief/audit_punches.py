"""Actual six-punch522-quarter source/native geometry and status-join audit.

Uses the same acquired4093 faces, canonicalFloat32 face identities, independent
Float64 motion math, fixed native descriptors and original nine-clip regional
envelope as the accepted ground pass. No bound/profile/old proof is rebased.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.zangief import ground_kit_contract as contract
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.punch_data import PUNCHES,ARMS,join_reference,active_hand
from scripts.zangief.crouch_hurt import descriptors,derive_regions,outside,compare
from scripts.zangief.pose_coverage import local
from scripts.blitz_humanoid.animation import CHANNELS,decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices


def transform(points,matrix):return points@matrix[:3,:3].T+matrix[:3,3]


def native_worlds(profile,tracks,tick):
    result=[]
    for j in profile['joints']:
        matrix=np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))))
        result.append(matrix if j['parent'] is None else result[j['parent']]@matrix)
    return result


def rotation_error(a,b):
    # Normalize genuineFloat32 rigid matrices before trace angle evaluation.
    u,_,v=np.linalg.svd(a);ra=u@v;u,_,v=np.linalg.svd(b);rb=u@v
    return math.acos(float(np.clip((np.trace(ra.T@rb)-1)/2,-1,1)))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study',type=Path,required=True);p.add_argument('--ground-audit',type=Path,required=True)
    p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=a.study.resolve();out=a.output.resolve()
    if out.exists():raise FileExistsError('Fresh complete punch geometry output required')
    out.mkdir(parents=True);result=dict(pass_all=False,quarters=[],hurt_rows=[],joins=[],active_hand_surface_rows=[],violations=[])
    def save():(out/'source-native-punch-audit.json').write_bytes(contract.encode(result))
    try:
        package=ROOT/'extra_characters/Zangief';ground,_=contract.guard(package);before=contract.inventory(package)
        author=json.loads((study/'authoring.json').read_bytes());source=Path(author['candidate']);old_audit=json.loads(a.ground_audit.read_bytes())
        if not author['pass_all'] or contract.sha(study/'authoring.json')!=a.author_sha256 or contract.sha(source)!=a.source_sha256 or author['candidate_sha256']!=a.source_sha256 or not author['save_reload_all17_and_new6_reexports_passed'] or author['canonical43_RAW']!=before or (author['actual_old_Action_count'],author['actual_new_Action_count'])!=(17,23):raise ValueError('Exact saved/reloaded new23 source from qualified preserved ground43 required')
        if contract.sha(a.ground_audit)!=ground['strict_audit_sha256'] or not old_audit['pass_all'] or old_audit['source_sha256']!=ground['source_sha256'] or author['punch_data_sha256']!=contract.sha(ROOT/'scripts/zangief/punch_data.py'):raise ValueError('Original unchanged strict ground source/envelope and same punch data required')
        profile=json.loads((package/'profile.json').read_bytes());main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
        hi=fighter.details['hi'];geometry,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl) for j in hi['joints']])
        if len(geometry.tris)!=4093:raise ValueError('Actual selected4093 source faces required')
        native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1]) for c in t.corners))) for t in geometry.tris)
        clouds={}
        for t in geometry.tris:clouds.setdefault(t.corners[0][0],set()).update(tuple(c[1]) for c in t.corners)
        clouds={i:np.asarray(sorted(q),float) for i,q in clouds.items()}
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        expected_actions={**author['preserved17_actions'],**author['new6_actions']}
        if len(bpy.data.actions)!=23 or {x.name:inspect.digest(inspect.action_record(x)) for x in bpy.data.actions}!=expected_actions or inspect.digest(inspect.assets(rig))!=ground['source_asset_sha256']:raise ValueError('Actual old17/new6 Action records or selected source assets changed')
        for slot,row in ground['animations'].items():
            binary,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if binary!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('An original seventeen source/native clip changed: '+slot)
        # Keep the accepted649 Float64 profile conversion for independent
        # geometry/hurt math. Mathutils Float32 is ONLY the serializer's exact
        # six-half-cell identity convention, never an exposure baseline.
        C=Matrix(profile['authoring_to_runtime']).to_4x4();conv=np.eye(4);conv[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(conv);bind32=runtime_world_matrices(profile);bind=[np.asarray(m) for m in bind32]
        rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local)) for j in profile['joints']]
        names={j['name']:j['index'] for j in profile['joints']};groups={};q64={};qcanon={};qindependent={};objects=[];source_faces=Counter();cursor=0;half_cells=[]
        for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:o.name):
            if max(abs(obj.matrix_world[r][c]-(r==c)) for r in range(4) for c in range(4))>1e-6:raise ValueError('Actual canonical identity mesh transforms required')
            used=sorted({i for f in obj.data.polygons for i in f.vertices});positions={i:cursor+k for k,i in enumerate(used)};owners={};canonical={}
            for i in used:
                vertex=obj.data.vertices[i];weights=[g for g in vertex.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual source rigid single-owner skin changed')
                owner=names[obj.vertex_groups[weights[0].group].name];owners[i]=owner
                independent=(np.linalg.inv(bind[owner])@conv@np.asarray((*vertex.co,1.)))[:3]
                integer=tuple(round(v) for v in bind32[owner].inverted()@C@vertex.co);canonical[i]=integer
                if tuple(round(float(v)) for v in independent)!=integer:half_cells.append(dict(object=obj.name,vertex=i,owner=owner))
                groups.setdefault(owner,[]).append(positions[i]);q64.setdefault(owner,[]).append(independent);qcanon.setdefault(owner,[]).append(integer);qindependent.setdefault(owner,[]).append([round(float(v)) for v in independent])
            for face in obj.data.polygons:
                if len(face.vertices)!=3 or len({owners[i] for i in face.vertices})!=1:raise ValueError('Actual4093 same-owner source triangles required')
                source_faces[owners[face.vertices[0]],tuple(sorted(canonical[i] for i in face.vertices))]+=1
            objects.append((obj,used,positions));cursor+=len(used)
        if source_faces!=native_faces or len(half_cells)!=6:raise ValueError('Exact native face pairing or measured sixFloat32 half-cells changed')
        groups={i:np.asarray(v,int) for i,v in groups.items()};q64={i:np.asarray(v,float) for i,v in q64.items()};qcanon={i:np.asarray(v,float) for i,v in qcanon.items()};qindependent={i:np.asarray(v,float) for i,v in qindependent.items()}
        def source_pose(action,tick):
            inspect.sample(rig,bpy.data.actions[action],tick)
            return [conv@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ci@bind[j['index']] for j in profile['joints']]
        def skin():
            result=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Evaluated source topology changed')
                    matrix=conv@np.asarray(evaluated.matrix_world)
                    for i in used:result[positions[i]]=(matrix@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:evaluated.to_mesh_clear()
            return result
        def rigid(matrices,coordinates):
            result=np.empty((cursor,3))
            for i,ids in groups.items():result[ids]=transform(coordinates[i],matrices[i])
            return result
        idle_name=ground['animations']['IDLE']['action'];idle_basis=inspect.sample(rig,bpy.data.actions[idle_name],0)
        idle_source=source_pose(idle_name,0);idle_skin=skin();idle_tracks=decode_tracks((package/'animations/IDLE.bin').read_bytes(),26);idle_native=native_worlds(profile,idle_tracks,0);idle_packed=rigid(idle_native,qcanon)
        guard_name=PUNCHES['RAPID_LOOP']['action'];guard_source=source_pose(guard_name,0);guard_skin=skin();guard_native=native_worlds(profile,decode_tracks((study/'animations/RAPID_LOOP.bin').read_bytes(),26),0);guard_packed=rigid(guard_native,qcanon)
        raw,boxes=descriptors(main,profile);regions,region_proof=derive_regions(profile,boxes,clouds,idle_native)
        if {str(k):v for k,v in regions.items()}!=old_audit['own_tree_derived_hurt_regions'] or hashlib.sha256(raw).hexdigest()!=old_audit['hurt_descriptor_RAW_sha256']:raise ValueError('Original native descriptors or actual source-derived regions changed')
        envelope={int(k):v for k,v in old_audit['inherited_regional_exposure_native'].items()}
        source_pose(idle_name,0)
        previous_conversion=np.asarray(C);previous_inverse=np.linalg.inv(previous_conversion)
        previous_idle=[previous_conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@previous_inverse@bind[j['index']] for j in profile['joints']]
        idle_control=[]
        for box in boxes:
            engine=box['engine_joint'];entry=dict(engine_joint=engine,qualified9_envelope=envelope[engine],
                unchanged_old_Idle_previous_Float32_source_exposure=outside(box,previous_idle,clouds,regions),
                unchanged_old_Idle_accepted649_Float64_source_exposure=outside(box,idle_source,clouds,regions),
                unchanged_old_Idle_native_exposure=outside(box,idle_native,clouds,regions))
            try:entry.update(pass_all=True,accepted649_control=compare(box,idle_source,idle_native,clouds,regions,envelope[engine]))
            except ValueError as error:entry.update(pass_all=False,exception=str(error))
            idle_control.append(entry)
        result.update(source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,default_size_applied_once=size,
            canonical43_RAW=before,source_faces_exact=4093,original_hurt_descriptor_sha256=hashlib.sha256(raw).hexdigest(),
            original_ground_audit_sha256=contract.sha(a.ground_audit),original9_envelope_reused_unchanged=envelope,
            derived_hurt_regions=regions,region_derivation=region_proof,actual_half_cell_identities=half_cells,
            qualified_old_Idle_arithmetic_control=idle_control,independent_geometry_conversion_Float64_profile_exact=conv.tolist(),
            canonical_Float32_conversion_used_only_for_native_serializer_face_identity=True,
            maximum_TOTAL=0.,maximum_motion=0.,maximum_rigid_skin=0.,maximum_normalized_local_rotation=0.,minimum_body_floor=math.inf,
            maximum_grounded_sole=0.,maximum_foot_plant_delta=0.)
        expected_quarters=0;expected_joins=0
        for slot,row in PUNCHES.items():
            action=bpy.data.actions[row['action']];binary=(study/'animations'/(slot+'.bin')).read_bytes();again,report=export_action(profile,rig,action,loop=row['loop'])
            if binary!=again or contract.sha(study/'animations'/(slot+'.bin'))!=author['new_animation_reports'][slot]['sha256'] or (report['duration_ticks'],report['loop'])!=(row['duration'],row['loop']):raise ValueError('Actual new source/native clip identity/clock changed')
            decoded=FT.load(fighter,binary,0,1);tracks=decode_tracks(binary,26)
            if decoded['frames']!=row['duration']+1 or decoded['loop']!=row['loop'] or decoded['entries']!=26 or FT.joint_order(fighter,1)!=list(range(4,29)):raise ValueError('Actual ordinary25-body FigaTree format changed')
            for tick in range(row['duration']+1):
                for i in range(25):
                    native=decoded['values'][SP.joint_name(i+4)];owned=unpack_pose(tracks[i].sample(tick))
                    if max(abs(native[k][tick]-v) for k,v in zip(CHANNELS,owned))>1e-9:raise ValueError('Independent native integer parser differs from owned decoder')
            previous=None;expected_quarters+=row['duration']*4+1
            for quarter in range(row['duration']*4+1):
                tick=quarter/4;s=source_pose(row['action'],tick);n=native_worlds(profile,tracks,tick);actual=skin();packed=rigid(n,qcanon)
                total=float(np.linalg.norm(actual-packed,axis=1).max())*size;motion=float(np.linalg.norm(rigid(s,qindependent)-packed,axis=1).max())*size;rigid_error=float(np.linalg.norm(actual-rigid(s,q64),axis=1).max())*size
                fixed=local_r=local_t=0.
                for j in profile['joints']:
                    i=j['index'];v=unpack_pose(tracks[i].sample(tick));parent=j['parent'];sl=s[i] if parent is None else np.linalg.inv(s[parent])@s[i];nl=np.asarray(local(v))
                    local_r=max(local_r,rotation_error(sl[:3,:3],nl[:3,:3]));local_t=max(local_t,float(np.abs(sl[:3,3]-nl[:3,3]).max()))
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                    if max(abs(x-1) for x in v[6:])>1e-6:raise ValueError('New native body scale changed')
                    if j['name'] not in ARMS and max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle_basis[j['name']][r][c]) for r in range(4) for c in range(4))>2e-5:raise ValueError('New punch moved unchanged own Idle body/feet/hand basis')
                if tracks[25].sample(tick)!=idle_tracks[25].sample(0):raise ValueError('Unused compatibility29 differs from old Idle')
                soles={side:dict(source=float(actual[groups[names['foot.'+side]],1].min())*size,native=float(packed[groups[names['foot.'+side]],1].min())*size) for side in ('L','R')}
                foot=max(abs(float(points[groups[names['foot.'+side]],1].min()-reference[groups[names['foot.'+side]],1].min()))*size for points,reference in ((actual,idle_skin),(packed,idle_packed)) for side in ('L','R'))
                floor=min(float(actual[:,1].min()),float(packed[:,1].min()))*size;absolute=max(abs(value) for values in soles.values() for value in values.values())
                carrier=max(float(np.abs(n[i][[0,2],3]-idle_native[i][[0,2],3]).max()) for i in (0,1));angle=0. if previous is None else max(rotation_error(previous[i][:3,:3],s[i][:3,:3]) for i in range(26));previous=s
                current=dict(slot=slot,tick=tick,TOTAL=total,motion=motion,rigid_skin=rigid_error,normalized_local_rotation=local_r,local_translation=local_t,fixed_links=fixed,absolute_floor=floor,soles=soles,foot_plant_delta=foot,carrier=carrier,quarter_angle=angle)
                result['quarters'].append(current);result['active_row']=current
                for key,value in [('maximum_TOTAL',total),('maximum_motion',motion),('maximum_rigid_skin',rigid_error),('maximum_normalized_local_rotation',local_r),('maximum_grounded_sole',absolute),('maximum_foot_plant_delta',foot)]:result[key]=max(result[key],value)
                result['minimum_body_floor']=min(result['minimum_body_floor'],floor)
                if total>2 or motion>2 or rigid_error>.003 or local_r>.01 or local_t>.1251 or fixed>.1251 or floor<-2 or absolute>2 or foot>2 or carrier>.25 or angle>=.5:result['violations'].append(current)
                for box in boxes:
                    try:
                        h=compare(box,s,n,clouds,regions,envelope[box['engine_joint']]);result['hurt_rows'].append(dict(slot=slot,tick=tick,pass_all=True,**h))
                    except ValueError as error:
                        failed=dict(slot=slot,tick=tick,pass_all=False,hurt_engine_joint=box['engine_joint'],exception=str(error))
                        result['hurt_rows'].append(failed);result['violations'].append(failed)
                side=active_hand(slot,tick)
                if side:
                    j=names['hand.'+side];cloud=clouds[j];center=(cloud.min(axis=0)+cloud.max(axis=0))/2
                    result['active_hand_surface_rows'].append(dict(slot=slot,tick=tick,side=side,actual_engine_joint=profile['joints'][j]['engine_id'],native_local_center=center.tolist(),native_local_radius=float(np.linalg.norm(cloud-center,axis=1).max())))
                label=join_reference(slot,tick)
                if label:
                    expected_joins+=1;sp=idle_skin if label=='IDLE' else guard_skin;np_=idle_packed if label=='IDLE' else guard_packed
                    se=float(np.linalg.norm(actual-sp,axis=1).max())*size;ne=float(np.linalg.norm(packed-np_,axis=1).max())*size
                    result['joins'].append(dict(slot=slot,tick=tick,reference=label,source_vertex_error=se,native_vertex_error=ne))
                    if se>.003 or ne>2:result['violations'].append(dict(slot=slot,tick=tick,failed_join=label,source=se,native=ne))
            save()
        if expected_quarters!=522 or len(result['quarters'])!=522 or len(result['hurt_rows'])!=5742 or len(result['active_hand_surface_rows'])!=92 or len(result['joins'])!=expected_joins:raise ValueError('Complete actual522/5742/92 and all native ready/status joins required')
        if contract.inventory(package)!=before or contract.sha(source)!=a.source_sha256 or inspect.digest(inspect.assets(rig))!=ground['source_asset_sha256']:raise ValueError('Read-only new punch audit changed source/ground43/assets')
        result.update(pass_all=not result['violations'] and all(r['pass_all']for r in idle_control),quarter_rows=522,hurt_rows_count=len(result['hurt_rows']),join_rows=len(result['joins']),
            preserved17_source_Actions_and_native_clips_exact=True,new_source_Action_count=23,helper_sha256=contract.sha(__file__),live_gameplay_verified=False)
        save()
        if not result['pass_all']:raise ValueError('Complete unchanged-bound punch audit measured violations: '+str(len(result['violations'])))
        print(json.dumps(dict(pass_all=True,quarter_rows=522,hurt_rows=5742,active_hand_rows=92,joins=len(result['joins']))))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception']);raise


if __name__=='__main__':main()
