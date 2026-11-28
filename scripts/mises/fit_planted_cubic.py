"""Fit the appended measured-foot takes with native16 CUBIC; audit all879.

Every original packed integer pose is fixed. Original source14, installed7,
physical27, old linear packets and shared codecs remain unchanged. Reports
codec geometry separately from the still-required original physical guards.
"""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Euler

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import model_files as MF
import gamedata as GD
from scripts.mises.source_contract import PACKAGE,sha
from scripts.mises.author_attacks import scene_fingerprint,action_fingerprint
from scripts.mises.attack_data import ATTACKS
from scripts.mises.audit_attack_source_v2 import hurtbox_distance
from scripts.mises.cubic_interval import fit_rates,encode_interval,BITS
from scripts.mises.witness_cubic_interval import world
from scripts.mises.audit_packed_motion import worlds as linear_worlds
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,serialize_tracks
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.godzilla.motion_samples import sample16

ORIGINAL17_SOURCE='cab5be59a18f7df678cddbb1787a1029b02a69f9e621b0ac041c79a2906302c2'


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study-dir',type=Path,required=True)
    p.add_argument('--native-witness',type=Path,required=True)
    p.add_argument('--native-witness-sha256',required=True)
    p.add_argument('--source-sha256',required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    study,output=a.study_dir.resolve(),a.output_dir.resolve()
    output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-planted-source7-CUBIC-full879-study-v1',
        fitting_completed=False,pass_codec_geometry=False,pass_all_original_physical_guards=False,
        installed=False,DTILT_native_binding_withheld=True,clips={},quarter_poses=[],violations=[])
    def save():
        (output/'source-packed-quarter.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        witness=json.loads(a.native_witness.read_text())
        if not witness['pass_codec_playback'] or len(witness['rows'])!=879:
            raise ValueError('Actual own-ROM ordinary25 full879 CUBIC format witness required')
        if sha(a.native_witness)!=a.native_witness_sha256:
            raise ValueError('Exact actual accepted native879 witness required')
        author=json.loads((study/'authoring.json').read_text());source=Path(author['candidate'])
        source_sha=a.source_sha256
        if (sha(source)!=source_sha or author['candidate_sha256']!=source_sha or
                author['schema']!='mises-appended7-measured-planted-source-study-v1' or
                author['original17_source_sha256']!=ORIGINAL17_SOURCE or not author['saved_readback_passed'] or
                author['total_editable_Actions']!=24 or set(author['animation_reports'])!=set(ATTACKS)):
            raise ValueError('Exact actual appended24 measured-foot source required')
        before=author['complete_package_RAW_before']
        if len(before)!=27 or any(sha(PACKAGE/n)!=h for n,h in before.items()):
            raise ValueError('Protected physical27 changed')
        profile=load_profile(PACKAGE/'profile.json')
        if sha(PACKAGE/'profile.json')!=author['profile_sha256']:
            raise ValueError('Protected own native profile changed')
        donor=profile['donor'];fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',
            donor['main']['table_head'],donor['main']['resource_head'],donor['character']['table_head'])
        detail=fighter.details['hi']
        geometry,_=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        actual=Counter(tuple(sorted((int(owner),*map(int,point),*map(int,rgba))for owner,point,normal,st,rgba in tri.corners))for tri in geometry.tris)
        boxes=GD.read_hurtboxes(fighter.main,fighter.attr)
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
        if scene_fingerprint()!=author['preserved_assets'] or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in author['preserved_actions'].items()):
            raise ValueError('Actual old17 source body/book/rig/Actions changed')
        conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inverse=conversion.inverted()
        bind=runtime_world_matrices(profile)
        rest_inverse=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
        owners={j['name']:j['index']for j in profile['joints']}
        book=author['actual_book'];size=book['actual_default_size']
        if struct.unpack_from('>f',fighter.main,fighter.attr)[0]!=size:
            raise ValueError('Actual native Size changed')
        mapping=[];by_object={};expected=Counter()
        for obj in scene.objects:
            if obj.type!='MESH':continue
            records=[]
            for v in obj.data.vertices:
                weights=[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or weights[0][1]!=1.:
                    raise ValueError('Actual source rigidity changed')
                owner=owners[weights[0][0]]
                point=np.asarray(bind[owner].inverted()@conversion@obj.matrix_world@v.co)
                records.append((owner,np.rint(point).astype(int)))
                by_object.setdefault(obj.name,[]).append(len(mapping))
                mapping.append((obj.name,v.index,owner,point))
            for polygon in obj.data.polygons:
                color=obj.data.materials[polygon.material_index].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
                rgba=tuple(round(v*255)for v in color)
                expected[tuple(sorted((records[i][0],*map(int,records[i][1]),*rgba)for i in polygon.vertices))]+=1
        if actual!=expected or len(geometry.tris)!=1249 or len(mapping)!=723:
            raise ValueError('Actual complete1249 native faces and723 source vertices must match')
        owner_ids=np.array([r[2]for r in mapping]);points=np.array([r[3]for r in mapping]);rounded=np.rint(points)
        body_ids=np.array([i for i,r in enumerate(mapping)if r[0]!=book['source_object']])
        book_ids=np.array(by_object[book['source_object']])
        feet_ids=np.array([i for i,r in enumerate(mapping)if profile['joints'][r[2]]['name']in('foot.L','foot.R')])
        if not len(feet_ids) or not len(book_ids) or book['native_actual_faces_matched']!=48:
            raise ValueError('Actual complete own boot/book vertices required')
        def clear_action(name):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
            action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        def source_sample(frame,old=None):
            scene.frame_set(math.floor(frame),subframe=frame%1)
            graph=bpy.context.evaluated_depsgraph_get();er=rig.evaluated_get(graph)
            true=[conversion@er.pose.bones[j['name']].matrix@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
            values=[]
            for j in profile['joints']:
                i,parent=j['index'],j['parent'];local=true[i]if parent is None else true[parent].inverted()@true[i]
                ref=unpack_pose(old[i].sample(frame))if old is not None else None
                r=local.to_euler('XYZ',Euler(ref[:3],'XYZ'))if ref is not None else local.to_euler('XYZ')
                values.append([*r,*local.translation,*local.to_scale()])
            evaluated={}
            for name in by_object:
                obj=bpy.data.objects[name].evaluated_get(graph);mesh=obj.to_mesh()
                try:evaluated[name]=np.array([tuple(size*(conversion@obj.matrix_world@v.co))for v in mesh.vertices])
                finally:obj.to_mesh_clear()
            cloud=np.array([evaluated[n][i]for n,i,owner,point in mapping])
            return np.asarray(values),cloud,np.asarray(true)
        def transform(local,pose):
            m=np.asarray(pose)[owner_ids]
            return size*(np.einsum('nij,nj->ni',m[:,:3,:3],local)+m[:,:3,3])
        clear_action('MISES_IDLE');_,idle_source,_=source_sample(0)
        idle_pose=linear_worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile)
        idle_gaps=hurtbox_distance(idle_source[body_ids],idle_pose,boxes,size)
        idle_floor=float(idle_source[:,1].min())
        result.update(candidate_sha256=source_sha,actual_native_hurtboxes=boxes,
            actual_evaluated_vertices=723,all_actual_source_faces_in_packed_cache=1249,
            registered_installed_resources=9,physical_package_files=27,
            original_idle_body_outside_hurtbox_max_native=float(idle_gaps.max()),
            canonical27_RAW=before,canonical_profile_sha256=sha(PACKAGE/'profile.json'),actual_Size=size,
            accepted_native_five_pose_witness_sha256=sha(a.native_witness),
            maximum=dict(source_packed=0.,codec=0.,rigid_skin=0.,vertex_rounding=0.,foot_drift=0.,body_outside_hurtboxes=0.,same_vertex_gap_increase_over_Idle=0.),
            minimum=dict(body_floor_delta=0.,active_book_sphere_margin=float('inf')))
        (output/'animations').mkdir()
        for slot,spec in ATTACKS.items():
            old_path=study/'animations-linear-reference'/(slot+'.bin')
            if sha(old_path)!=author['animation_reports'][slot]['sha256']:
                raise ValueError('Frozen original linear study packet changed')
            old=decode_tracks(old_path.read_bytes(),26);count=spec['duration']*4+1
            clear_action(author['animation_reports'][slot]['action'])
            source_rows=[source_sample(q/4,old)for q in range(count)]
            desired=np.array([r[0]for r in source_rows]);skin=np.array([r[1]for r in source_rows]);true=np.array([r[2]for r in source_rows])
            fixed=np.array([[old[j].sample(t)for j in range(26)]for t in range(spec['duration']+1)])
            if not np.equal(fixed,np.rint(fixed)).all():
                raise ValueError('Actual integer poses are not exact packed endpoints')
            scripts={};all_rates=[]
            for j in range(26):
                segments=[];rates=[]
                for t in range(spec['duration']):
                    rate=fit_rates(desired[t*4:t*4+5,j],fixed[t:t+2,j])
                    segment=encode_interval(fixed[t:t+2,j],rate)
                    if len(segment)!=84:raise ValueError('Frozen native interval grammar changed')
                    if not segments:segments.append(segment[:20])
                    segments.append(segment[20:80]);rates.append(rate.tolist())
                script=b''.join(segments)+b'\0\0';script+=bytes(-len(script)%4)
                scripts[j]=script;all_rates.append(rates)
            binary=serialize_tracks(scripts,26);path=output/'animations'/(slot+'.bin');path.write_bytes(binary)
            values=np.empty((count,26,9))
            for j in range(26):
                pointer=(struct.unpack_from('>I',binary,j*4)[0]&65535)*4
                integers,end=FT.simulate16(binary,pointer,spec['duration']+1)
                quarters,qend=sample16(binary,pointer,count,step=.25)
                if end!=spec['duration']or qend!=count-1:
                    raise ValueError('Finite full native END clock changed')
                for t,pose in enumerate(integers):
                    if not np.array_equal([pose[b]for b in BITS],unpack_pose(fixed[t,j])):
                        raise ValueError('Existing reader changed an original integer packed pose')
                values[:,j]=[[pose[b]for b in BITS]for pose in quarters]
            packed_clouds=[];clip_rows=[]
            for q in range(count):
                frame=q/4;pose=world(values[q],profile);codec=transform(points,pose);packed=transform(rounded,pose)
                packed_clouds.append(packed)
                components=dict(rigid_skin=skin[q]-transform(points,true[q]),codec=transform(points,true[q])-codec,
                    vertex_rounding=codec-packed,source_packed=skin[q]-packed)
                errors={n:float(np.linalg.norm(v,axis=1).max())for n,v in components.items()}
                drift=float(np.linalg.norm(skin[q,feet_ids]-idle_source[feet_ids],axis=1).max())
                floor=float(skin[q,:,1].min()-idle_floor)
                gaps=hurtbox_distance(skin[q,body_ids],pose,boxes,size)
                increase=float((gaps-idle_gaps).max());outside=float(gaps.max());margin=None
                if spec['on']<=frame<spec['off']:
                    hand=pose[book['joint_index']];center=size*(hand[:3,:3]@np.array(book['hitbox_center'])+hand[:3,3])
                    margin=float(book['hitbox_radius']-np.linalg.norm(skin[q,book_ids]-center,axis=1).max())
                    result['minimum']['active_book_sphere_margin']=min(result['minimum']['active_book_sphere_margin'],margin)
                row=dict(slot=slot,frame=frame,**errors,source_foot_drift=drift,body_floor_delta=floor,
                    source_body_outside_actual_hurtboxes=outside,same_vertex_gap_increase_over_Idle=increase,active_book_sphere_margin=margin)
                clip_rows.append(row);result['quarter_poses'].append(row)
                for n,v in {**errors,'foot_drift':drift,'body_outside_hurtboxes':outside,'same_vertex_gap_increase_over_Idle':increase}.items():
                    result['maximum'][n]=max(result['maximum'][n],v)
                result['minimum']['body_floor_delta']=min(result['minimum']['body_floor_delta'],floor)
                reasons=[]
                if errors['source_packed']>2:reasons.append('source_packed>2')
                if errors['codec']>2:reasons.append('codec>2')
                if drift>2:reasons.append('foot_drift>2')
                if floor< -2:reasons.append('floor<-2')
                if outside>2:reasons.append('body_hurtbox_absolute_gap>2')
                if margin is not None and margin<0:reasons.append('book_margin<0')
                if reasons:result['violations'].append(dict(slot=slot,frame=frame,reasons=reasons))
            sample_path=output/(slot+'-actual-quarter-surfaces.npz')
            np.savez_compressed(sample_path,source_points=skin,local_native_values=values,packed_clouds=np.array(packed_clouds),
                owners=owner_ids,packed_local_points=rounded,source_frames=np.arange(count)/4,actual_Size=np.array(size),
                body_indices=body_ids,book_indices=book_ids,foot_indices=feet_ids,
                source_vertex_objects=np.array([r[0]for r in mapping]),source_vertex_indices=np.array([r[1]for r in mapping]))
            result['clips'][slot]=dict(duration=spec['duration'],loop=False,markers=author['animation_reports'][slot]['markers'],
                sha256=sha(path),bytes=len(binary),original_linear_sha256=sha(old_path),quarter_poses=count,
                fixed_all_original_integer_channels=True,surface_npz_sha256=sha(sample_path),
                maximum_source_packed=max(r['source_packed']for r in clip_rows),
                maximum_codec=max(r['codec']for r in clip_rows),packed_native_rates=all_rates)
            save()
        if len(result['quarter_poses'])!=879 or scene_fingerprint()!=author['preserved_assets'] or \
                any(action_fingerprint(bpy.data.actions[n])!=h for n,h in author['preserved_actions'].items())or \
                sha(source)!=source_sha or any(sha(PACKAGE/n)!=h for n,h in before.items()):
            raise ValueError('Full879/source14/protected canonical27 preservation failed')
        result.update(fitting_completed=True,pass_codec_geometry=result['maximum']['source_packed']<=2 and result['maximum']['codec']<=2,
            pass_all_original_physical_guards=not result['violations'],native_CPU_full879_pending=True,
            helper_sha256=sha(__file__),boundaries=['Appended new-source leg correction only; old17 references/body/book/rig/canonical27 remain unchanged; volumes not changed by this fitter',
                'Absolute hurtbox2 and foot2/floor-2/book0 guards retained; preexisting head gap and same-vertex increases are separate',
                'Native CPU new-source whole7 quarter playback, source-derived physical-volume refinement and full views remain pending; separate DTilt crouch take follows'])
        save()
        print(json.dumps({k:result[k]for k in('fitting_completed','pass_codec_geometry','pass_all_original_physical_guards','maximum','minimum')}))
        if not result['pass_all_original_physical_guards']:
            raise SystemExit(1)
    except BaseException:
        result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':
    main()
