"""Own source regional11-box study over planted7/crouch3/Idle all1267 poses.

Uses actual source vertices and decoded matched packets. Each new local box
unions its original descriptor with the measured own-body region plus2 native
model units. Original joints/placement/grabbable/Size and every other Main byte
remain unchanged. Held book geometry is excluded from body hurtboxes.
"""
import argparse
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

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import gamedata as GD
from scripts.mises.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint
from scripts.mises.attack_data import ATTACKS
from scripts.mises.audit_attack_source_v2 import hurtbox_distance
from scripts.mises.witness_cubic_interval import world
from scripts.mises.audit_packed_motion import worlds as linear_worlds
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices


def outward_box(lower,upper):
    center=np.asarray((lower+upper)/2,dtype=np.float32)
    size=np.asarray(upper-lower,dtype=np.float32)
    for _ in range(32):
        lo=center.astype(float)-size.astype(float)/2;hi=center.astype(float)+size.astype(float)/2
        bad=(lo>lower)|(hi<upper)
        if not bad.any():return center.astype(float),size.astype(float)
        size[bad]=np.nextafter(size[bad],np.float32(np.inf))
    raise ValueError('Cannot outward-round own source envelope without changing descriptor format')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-study',type=Path,required=True)
    p.add_argument('--source-sha256',required=True);p.add_argument('--cubic-study',type=Path,required=True)
    p.add_argument('--cubic-report-sha256',required=True);p.add_argument('--crouch-study',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);output=a.output_dir.resolve();output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-own-source1267-regional11-hurtbox-refinement-v1',pass_all=False,
        installed=False,DTilt_native_binding_withheld=True,source_rows=[],new_boxes=[])
    def save():(output/'body-hurtboxes.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        author=json.loads((a.source_study/'authoring.json').read_text());source=Path(author['candidate'])
        if (sha(source)!=a.source_sha256 or author['candidate_sha256']!=a.source_sha256 or
                author['schema']!='mises-appended7-measured-planted-source-study-v1'or not author['saved_readback_passed']):
            raise ValueError('Exact actual appended24 measured-foot source required')
        proof_path=a.cubic_study/'source-packed-quarter.json';proof=json.loads(proof_path.read_text())
        if (sha(proof_path)!=a.cubic_report_sha256 or proof['candidate_sha256']!=a.source_sha256 or
                not proof['fitting_completed']or not proof['pass_codec_geometry']or len(proof['quarter_poses'])!=879 or
                proof['maximum']['foot_drift']>2 or proof['minimum']['body_floor_delta']< -2 or proof['minimum']['active_book_sphere_margin']<0):
            raise ValueError('Actual complete879 planted geometry/support/book gates must pass before body volumes')
        old_crouch=json.loads((a.crouch_study/'authoring.json').read_text())
        if old_crouch['candidate_sha256']!='cab5be59a18f7df678cddbb1787a1029b02a69f9e621b0ac041c79a2906302c2':
            raise ValueError('Actual owned17 crouch reference required')
        before=author['complete_package_RAW_before']
        if len(before)!=27 or any(sha(PACKAGE/n)!=h for n,h in before.items()):raise ValueError('Protected physical27 changed')
        main_path=PACKAGE/'main.bin';old_main=main_path.read_bytes();profile=load_profile(PACKAGE/'profile.json')
        attr=profile['engine']['attribute_offset'];size=struct.unpack_from('>f',old_main,attr)[0]
        old_boxes=GD.read_hurtboxes(old_main,attr)
        if len(old_boxes)!=11 or len({b['joint']for b in old_boxes})!=11:raise ValueError('Exact11 distinct existing own native anchors required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
        if (len(bpy.data.actions)!=24 or scene_fingerprint()!=author['preserved_assets']or
                any(action_fingerprint(bpy.data.actions[n])!=h for n,h in author['preserved_actions'].items())):
            raise ValueError('Actual old17/full24/body/book/rig preservation failed')
        conversion=Matrix(profile['authoring_to_runtime']).to_4x4();bind=runtime_world_matrices(profile)
        owner_map={j['name']:j['index']for j in profile['joints']};mapping=[];objects={}
        book=author['actual_book'];body=[]
        for obj in scene.objects:
            if obj.type!='MESH':continue
            objects[obj.name]=obj
            for v in obj.data.vertices:
                weights=[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or weights[0][1]!=1.:raise ValueError('Actual own rigid source ownership changed')
                owner=owner_map[weights[0][0]];local=np.asarray(bind[owner].inverted()@conversion@obj.matrix_world@v.co)
                if obj.name!=book['source_object']:body.append(len(mapping))
                mapping.append((obj.name,v.index,owner,np.rint(local)))
        if len(mapping)!=723:raise ValueError('Complete actual723 source vertices required')
        owners=np.array([r[2]for r in mapping]);points=np.array([r[3]for r in mapping]);body=np.asarray(body)
        foot=np.array([i for i,r in enumerate(mapping)if profile['joints'][r[2]]['name']in('foot.L','foot.R')])
        book_ids=np.array([i for i,r in enumerate(mapping)if r[0]==book['source_object']])
        anchors={box['joint']:i for i,box in enumerate(old_boxes)};regions={i:[]for i in range(11)}
        for index in body:
            joint=int(owners[index]);seen=[]
            while joint not in anchors:
                seen.append(joint);joint=profile['joints'][joint]['parent']
                if joint is None:raise ValueError('Own body vertex has no actual native ancestor region: '+str((index,seen)))
            regions[anchors[joint]].append(int(index))
        if any(not ids for ids in regions.values()):raise ValueError('Every native descriptor must have an actual own body region')
        lower=[np.array(b['offset'])-np.array(b['size'])/2 for b in old_boxes]
        upper=[np.array(b['offset'])+np.array(b['size'])/2 for b in old_boxes]
        original_lower=[x.copy()for x in lower];original_upper=[x.copy()for x in upper]
        raw_header=[struct.unpack_from('>iii',old_main,attr+GD.HURTBOX_OFF+i*GD.HURTBOX_SIZE)for i in range(11)]
        def cloud(frame):
            scene.frame_set(math.floor(frame),subframe=frame%1);graph=bpy.context.evaluated_depsgraph_get();data={}
            for name,obj in objects.items():
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:data[name]=np.array([tuple(size*(conversion@evaluated.matrix_world@v.co))for v in mesh.vertices])
                finally:evaluated.to_mesh_clear()
            return np.array([data[n][i]for n,i,owner,point in mapping])
        def action(name):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
            act=bpy.data.actions[name];rig.animation_data.action=act;rig.animation_data.action_slot=act.slots[0]
        action('MISES_IDLE');idle=cloud(0);idle_floor=float(idle[:,1].min())
        idle_pose=np.asarray(linear_worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile))
        samples=[('IDLE',0.,idle,idle_pose,None)]
        for slot,spec in ATTACKS.items():
            record=proof['clips'][slot];npz=a.cubic_study/(slot+'-actual-quarter-surfaces.npz')
            if sha(npz)!=record['surface_npz_sha256']:raise ValueError('Actual new-source quarter archive changed')
            data=np.load(npz,allow_pickle=False)
            if data['source_points'].shape!=(spec['duration']*4+1,723,3)or not np.array_equal(data['owners'],owners)or not np.array_equal(data['packed_local_points'],points):
                raise ValueError('Actual fitted full723 source ownership/packed geometry changed')
            for q,skin in enumerate(data['source_points']):samples.append((slot,q/4,skin,world(data['local_native_values'][q],profile),spec))
        for slot,entry in old_crouch['animation_reports'].items():
            path=a.crouch_study/'animations'/(slot+'.bin')
            if sha(path)!=entry['sha256']:raise ValueError('Actual original own crouch packet changed')
            tracks=decode_tracks(path.read_bytes(),26);action(entry['action'])
            for q in range(entry['duration_ticks']*4+1):samples.append((slot,q/4,cloud(q/4),np.asarray(linear_worlds(tracks,q/4,profile)),None))
        if len(samples)!=1267:raise ValueError('Full879 normals+387 crouch+Idle0 required')
        for slot,time,skin,pose,spec in samples:
            m=pose[owners];packed=size*(np.einsum('nij,nj->ni',m[:,:3,:3],points)+m[:,:3,3])
            error=float(np.linalg.norm(skin-packed,axis=1).max());drift=float(np.linalg.norm(skin[foot]-idle[foot],axis=1).max())
            floor=float(skin[:,1].min()-idle_floor);margin=None
            if spec and spec['on']<=time<spec['off']:
                hand=pose[book['joint_index']];center=size*(hand[:3,:3]@np.asarray(book['hitbox_center'])+hand[:3,3])
                margin=float(book['hitbox_radius']-np.linalg.norm(skin[book_ids]-center,axis=1).max())
            if error>2 or drift>2 or floor< -2 or(margin is not None and margin<0):raise ValueError('Own source/native geometry/support/book guard failed before box refinement: '+str((slot,time,error,drift,floor,margin)))
            old_gap=float(hurtbox_distance(skin[body],pose,old_boxes,size).max())
            for region,indices in regions.items():
                inv=np.linalg.inv(pose[old_boxes[region]['joint']]);local=(skin[indices]/size)@inv[:3,:3].T+inv[:3,3]
                native=(packed[indices]/size)@inv[:3,:3].T+inv[:3,3]
                values=np.concatenate((local,native));lower[region]=np.minimum(lower[region],values.min(axis=0)-2.)
                upper[region]=np.maximum(upper[region],values.max(axis=0)+2.)
            result['source_rows'].append(dict(slot=slot,frame=time,source_packed_error=error,foot_drift=drift,floor_delta=floor,active_book_margin=margin,old_body_maximum_gap=old_gap))
        main=bytearray(old_main);allowed=set()
        for i,box in enumerate(old_boxes):
            center,extent=outward_box(lower[i],upper[i]);field=attr+GD.HURTBOX_OFF+i*GD.HURTBOX_SIZE
            struct.pack_into('>6f',main,field+12,*center,*extent);allowed.update(range(field+12,field+36))
            result['new_boxes'].append(dict(order=i,joint=box['joint'],joint_name=profile['joints'][box['joint']]['name'],
                source_region_vertices=len(regions[i]),source_region_owners=sorted(set(int(owners[x])for x in regions[i])),
                original_offset=box['offset'],original_size=box['size'],new_offset=center.tolist(),new_size=extent.tolist(),
                lower_extension=(original_lower[i]-(center-extent/2)).tolist(),upper_extension=((center+extent/2)-original_upper[i]).tolist(),
                own_measured_padding_each_side_native=2.,original_box_is_subset=True))
        changed={i for i,(x,y)in enumerate(zip(old_main,main))if x!=y}
        if len(main)!=len(old_main)or not changed<=allowed or any(struct.unpack_from('>iii',main,attr+GD.HURTBOX_OFF+i*GD.HURTBOX_SIZE)!=header for i,header in enumerate(raw_header)):
            raise ValueError('Only own11 native offset/size fields may change')
        boxes=GD.read_hurtboxes(main,attr)
        for row,(slot,time,skin,pose,spec)in zip(result['source_rows'],samples):
            gap=float(hurtbox_distance(skin[body],pose,boxes,size).max());row['new_actual_source_body_maximum_gap']=gap
            if gap>2:raise ValueError('Actual source body remains outside derived native boxes beyond unchanged2')
        if (sha(source)!=a.source_sha256 or scene_fingerprint()!=author['preserved_assets']or
                any(action_fingerprint(bpy.data.actions[n])!=h for n,h in author['preserved_actions'].items())or
                any(sha(PACKAGE/n)!=h for n,h in before.items())):raise ValueError('Read-only box study changed source/old17/canonical27')
        (output/'main.bin').write_bytes(main);(output/'original-main.bin').write_bytes(old_main)
        result.update(pass_all=True,candidate_source_sha256=a.source_sha256,full879_report_sha256=a.cubic_report_sha256,
            actual_pose_rows=1267,actual_source_vertices=723,body_vertices=len(body),held_book_vertices_excluded=len(book_ids),
            actual_default_Size_unchanged=size,canonical27_RAW=before,original_main_sha256=sha(main_path),
            candidate_main_sha256=sha(output/'main.bin'),actual_changed_byte_count=len(changed),only264_permitted_offset_size_bytes=True,
            old_native_joints_placement_grabbable_words_exact=True,all_original_boxes_are_local_subsets=True,
            maximum_new_source_body_gap=max(r['new_actual_source_body_maximum_gap']for r in result['source_rows']),
            helper_sha256=sha(__file__),boundaries=['All source/packed geometry/support/book bounds remain2/2/-2/0; no head-gap waiver',
                'Existing raw engine joints are mapped through own profile, defaultSize applied once; body excludes original held book',
                'Volumes extend to actual own source regional surfaces and preserve original box coverage in all old poses',
                'Uninstalled body/Main candidate; native full allocation/heap/physical-contact/GPU/build/manual gameplay and new views remain pending',
                'Append a separately reviewed ownCrouchWait DTilt take after this source pass; current DTilt binding remains withheld'])
        save();print(json.dumps(dict(pass_all=True,poses=1267,body_vertices=len(body),boxes=11,
            maximum_new_gap=result['maximum_new_source_body_gap'],changed_bytes=len(changed))))
    except BaseException:
        result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
