"""Read-only all-frame source/native sweep and bounded same-cell hand proposals."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import struct
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix,Euler

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,pack_pose
from scripts.drmundo.native_recovery import local


def transform(points,m):return np.asarray(points)@m[:3,:3].T+m[:3,3]

def worlds(tracks,tick,profile):
    result=[]
    for joint in profile["joints"]:
        m=np.asarray(local(unpack_pose(tracks[joint["index"]].sample(tick))),float)
        result.append(m if joint["parent"]is None else result[joint["parent"]]@m)
    return result
import model_files as MF

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing coordinator lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();output=a.output.resolve()
    if output.exists():raise FileExistsError('Preserve earlier source-cell diagnostics')
    author=json.loads((folder/'authoring.json').read_text());source=Path(author['candidate']);profile=json.loads((PACKAGE/'profile.json').read_text())
    if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline231_files'].items()):raise ValueError('Exact uninstalled source/231baseline required')
    main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    f=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    d=f.details['hi'];geo,unused=MF.decode_model(f,d['joints'],d['mobjs'],[(j.index,j.dl)for j in d['joints']])
    if len(geo.tris)!=5295:raise ValueError('Actual classic5295body required')
    clouds={}
    for triangle in geo.tris:
        for c in triangle.corners:clouds.setdefault(c[0],set()).add(tuple(c[1]))
    clouds={i:np.asarray(sorted(points),float)for i,points in clouds.items()}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();bind=runtime_world_matrices(profile)
    def world(i):
        bone=rig.pose.bones[profile['joints'][i]['name']]
        return C@rig.matrix_world@bone.matrix@bone.bone.matrix_local.inverted()@Ci@bind[i]
    def pose(slot,tick):
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();action=bpy.data.actions['DRMUNDO_'+slot];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update()
    result=dict(source_sha256=sha(source),source_saved=False,actual_native_faces=5295,default_actor_size=size,
        all_integer_samples=[],outliers=[],rows=[])
    try:
        decoded={slot:decode_tracks((folder/'animations'/f'{slot}.bin').read_bytes(),26)for slot in author['motion_tuning']}
        for slot,row in author['motion_tuning'].items():
            for tick in range(row['duration_ticks']+1):
                pose(slot,tick);native=worlds(decoded[slot],tick,profile);errors={}
                for i,points in clouds.items():errors[i]=float(np.linalg.norm(transform(points,np.asarray(world(i)))-transform(points,native[i]),axis=1).max())*size
                result['all_integer_samples'].append(dict(slot=slot,frame=tick,maximum_default_vertex_delta_native=max(errors.values()),joint_errors_native={str(i):v for i,v in errors.items()}))
                for i,error in errors.items():
                    if error>2:result['outliers'].append(dict(slot=slot,tick=tick,joint=i,bone=profile['joints'][i]['name'],maximum_default_vertex_delta_native=error))
        for outlier in result['outliers']:
            slot,tick,index=outlier['slot'],outlier['tick'],outlier['joint']
            if index not in(6,12):
                result['rows'].append(dict(**outlier,handled=False,reason='Not a diagnosed hand leaf; no automatic source change proposed'));continue
            pose(slot,tick);basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones};rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=basis[b.name]
            bpy.context.view_layer.update();parent_index=profile['joints'][index]['parent'];parent=world(parent_index);initial=world(index);local=parent.inverted()@initial
            translation,rotation,scale=local.decompose();bone=rig.pose.bones[profile['joints'][index]['name']]
            packed=tuple(round(v)for v in decoded[slot][index].sample(tick));values=unpack_pose(packed);reference=Euler(values[:3],'XYZ')
            native=worlds(decoded[slot],tick,profile)[index];points=clouds[index];native_points=transform(points,native)
            def difference(m):return float(np.linalg.norm(transform(points,np.asarray(m))-native_points,axis=1).max())*size
            candidates=[]
            for delta in itertools.product((-.49/512,0,.49/512),repeat=3):
                angles=Euler(tuple(v+d for v,d in zip(values[:3],delta)),'XYZ');desired=parent@Matrix.LocRotScale(translation,angles.to_quaternion(),scale)
                bone.matrix=rig.matrix_world.inverted()@Ci@desired@bind[index].inverted()@C@bone.bone.matrix_local;bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
                actual=world(index);actual_local=parent.inverted()@actual;t,q,s=actual_local.decompose();angles=actual_local.to_euler('XYZ',reference)
                if tuple(pack_pose((*angles,*t,*s)))!=packed:continue
                change=math_degrees(basis[bone.name].to_quaternion().rotation_difference(bone.matrix_basis.to_quaternion()).angle)
                if change>.2:continue
                candidates.append(dict(native_cell_offsets=list(delta),maximum_actual_packed_vertex_delta_native=difference(actual),source_bone_basis=[list(r)for r in bone.matrix_basis],
                    source_bone_euler=list(bone.matrix_basis.to_euler('XYZ')),source_rotation_delta_degrees=change,same_native_local_pose=True))
            best=min(candidates,key=lambda c:c['maximum_actual_packed_vertex_delta_native'])if candidates else None
            result['rows'].append(dict(**outlier,handled=True,actual_points=len(points),native_local_packed=list(packed),original_source_bone_basis=[list(r)for r in basis[bone.name]],best=best,candidates=candidates))
        result.update(pass_all=True,all_best_below_2_native=all(r.get('handled')and r.get('best')and r['best']['maximum_actual_packed_vertex_delta_native']<=2 for r in result['rows']),
            outlier_count=len(result['outliers']),maximum_original_default_vertex_delta_native=max(r['maximum_default_vertex_delta_native']for r in result['all_integer_samples']),
            native_payloads_unchanged=True,meaning='Read-only proposals; full source/native/quarter/sole/hurt audit still required after any saved refinement')
        if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline231_files'].items()):raise ValueError('Read-only diagnostic changed inputs')
    except Exception:
        result['exception']=traceback.format_exc();raise
    finally:
        output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(outliers=result['outliers'],all_best_below_2_native=result['all_best_below_2_native'],best=[r.get('best',{}).get('maximum_actual_packed_vertex_delta_native')for r in result['rows']])))


def math_degrees(value):return float(value*180/np.pi)


if __name__=='__main__':main()
