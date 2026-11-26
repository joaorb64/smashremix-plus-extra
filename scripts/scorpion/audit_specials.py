"""Independent actual packed sole, joins, mouth and visible flame measurements."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,display_triangles
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def matrix(values):
    rx,ry,rz,tx,ty,tz,sx,sy,sz=values;a,b,c=math.sin(rx),math.sin(ry),math.sin(rz);x,y,z=math.cos(rx),math.cos(ry),math.cos(rz)
    out=np.array([[y*z,a*b*z-x*c,x*b*z+a*c,tx],[y*c,a*b*c+x*z,x*b*c-a*z,ty],[-b,a*y,x*y,tz],[0,0,0,1]],float)
    out[:3,:3]*=np.asarray((sx,sy,sz))[None,:];return out


def worlds(tracks,frame,profile):
    out=[]
    for joint in profile['joints']:
        local=matrix(unpack_pose(tracks[joint['index']].sample(frame)));out.append(local if joint['parent'] is None else out[joint['parent']]@local)
    return out


def transform(points,world):return np.asarray(points)@world[:3,:3].T+world[:3,3]


def joint_cloud(model,profile,joint):
    display=(struct.unpack_from('>I',model,profile['descriptor']['high_offset']+joint*44+4)[0]&65535)*4
    return np.array(sorted(set(v[:3] for tri in display_triangles(model,display) for v in tri)),float)


def audit(folder):
    report=json.loads((folder/'authoring.json').read_text());profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes()
    if any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('A canonical source/package file changed')
    joints={j['name']:j['index'] for j in profile['joints']};reference=worlds(decode_tracks((PACKAGE/'animations/NSP_GROUND.bin').read_bytes(),26),0,profile)
    default=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    points={s:joint_cloud(model,profile,joints['foot.'+s]) for s in 'LR'}
    baseline={s:float(transform(points[s],reference[joints['foot.'+s]])[:,1].min()*default) for s in 'LR'}
    ground={};tracks={};joins={}
    for slot,entry in report['animation_reports'].items():
        tracks[slot]=decode_tracks((folder/'animations'/f'{slot}.bin').read_bytes(),26);rows=[]
        if slot.startswith('DSP_') or slot=='LANDING_SPECIAL' or slot=='USP_GROUND':
            frames=range(12 if slot=='USP_GROUND' else entry['duration_ticks']+1)
            for frame in frames:
                pose=worlds(tracks[slot],frame,profile);sole={s:float(transform(points[s],pose[joints['foot.'+s]])[:,1].min()*default) for s in 'LR'}
                rows.append(dict(frame=frame,sole_y=sole,difference={s:sole[s]-baseline[s] for s in 'LR'}))
            maximum=max(abs(v) for row in rows for v in row['difference'].values());ground[slot]=dict(maximum_native_difference=maximum,records=rows)
    def difference(a,b):
        return dict(rotation_matrix_component_error=max(float(np.abs(x[:3,:3]-y[:3,:3]).max()) for x,y in zip(a,b)),
                    native_translation_error=max(float(np.abs(x[:3,3]-y[:3,3]).max()) for x,y in zip(a,b)))
    for slot in ('USP_GROUND','USP_AIR','DSP_GROUND','DSP_AIR'):
        joins[slot+'_start']=difference(worlds(tracks[slot],0,profile),reference)
    for slot in ('DSP_GROUND','DSP_AIR','LANDING_SPECIAL'):
        joins[slot+'_end']=difference(worlds(tracks[slot],report['animation_reports'][slot]['duration_ticks'],profile),reference)
    for slot in ('USP_GROUND','USP_AIR'):
        joins[slot+'_to_fall']=difference(worlds(tracks[slot],44,profile),worlds(tracks['FALL_SPECIAL'],0,profile))
    joins['fall_loop']=difference(worlds(tracks['FALL_SPECIAL'],0,profile),worlds(tracks['FALL_SPECIAL'],40,profile))
    flame=report['flame_geometry'];vertices=np.array([v for part in flame.values() for v in part['vertices']],float)
    radius=math.ceil(float(np.linalg.norm(vertices,axis=1).max()))+2
    head=joints['head'];mouth=np.array(report['mouth']['local_native'],float);muzzle=[]
    for slot in ('DSP_GROUND','DSP_AIR'):
        for frame in (12,18,24):
            w=worlds(tracks[slot],frame,profile)[head]
            muzzle.append(dict(slot=slot,frame=frame,native_model_point=transform(mouth[None,:],w)[0].tolist(),default_world_point=(transform(mouth[None,:],w)[0]*default).tolist()))
    face_count=0
    for j in profile['joints']:
        pointer=struct.unpack_from('>I',model,profile['descriptor']['high_offset']+j['index']*44+4)[0]
        if pointer:face_count+=len(display_triangles(model,(pointer&65535)*4))
    hand=joints['hand.R'];hand_points=joint_cloud(model,profile,hand);center=np.rint((hand_points.min(0)+hand_points.max(0))/2)
    fist_radius=math.ceil(float(np.linalg.norm(hand_points-center,axis=1).max())*default)+4;reach=[]
    torso={name:joint_cloud(model,profile,joints[name]) for name in ('pelvis','spine','neck')}
    for slot in ('USP_GROUND','USP_AIR'):
        for frame in range(28,32):
            pose=worlds(tracks[slot],frame,profile);punch=transform(hand_points,pose[hand]);chest=np.concatenate([transform(p,pose[joints[n]]) for n,p in torso.items()])
            reach.append(dict(slot=slot,frame=frame,fist_forward_max_native=float(punch[:,2].max()*default),
                torso_forward_max_native=float(chest[:,2].max()*default),fist_clearance_native=float((punch[:,2].max()-chest[:,2].max())*default)))
    result=dict(schema='scorpion-specials-packed-audit-v1',canonical_package_unchanged=True,actual_native_body_triangles=face_count,
        actor_default_size=default,baseline_existing_spear_frame0_sole_y=baseline,ground_contacts=ground,ground_bound_native=2,
        ground_pass=all(v['maximum_native_difference']<=2 for v in ground.values()),join_maximum_matrix_component_errors=joins,
        native_joins_pass=all(v['rotation_matrix_component_error']<=.004 and v['native_translation_error']<=.25 for v in joins.values()),
        join_contract=dict(original_spear_joins_are_exact=all(v['rotation_matrix_component_error']==0 and v['native_translation_error']==0 for k,v in joins.items() if '_to_fall' not in k),
            translation_bound_native=.25,rotation_component_bound=.004,
            reason='Independent JA tracks of the same authored fall pose may use different adaptive quantization; exporter permits local translation error0.1251 and rotation0.004rad per clip. Bounds are unit-specific, not a global matrix tolerance.'),
        mouth_local=mouth.tolist(),mouth_samples=muzzle,
        physical_punch=dict(engine_joint=next(j['engine_id'] for j in profile['joints'] if j['index']==hand),local_center=center.tolist(),radius=fist_radius,
            actual_native_hand_vertex_count=len(hand_points),actual_default_baked_once=True,reach_samples=reach,
            minimum_forward_torso_clearance_native=min(v['fist_clearance_native'] for v in reach)),
        flame=dict(actual_source_faces=sum(len(p['faces']) for p in flame.values()),actual_source_vertices=len(vertices),native_maximum_radius=float(np.linalg.norm(vertices,axis=1).max()),
            proposed_physical_radius=radius,minimum_coverage_margin=float(radius-np.linalg.norm(vertices,axis=1).max()),
            actor_default_baked_once=True,wp_render_scale_must_be_one_before_optional_size=True,compiled_constructor_and_cloud_proof_pending=True),
        source_bone_and_actual_vertex_parity_requires_blender_preview=True,source_flame_native_word_parity_requires_export=True,live_gameplay_observed=False)
    (folder/'packed-specials-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['ground_pass'] or not result['native_joins_pass'] or face_count!=741:raise ValueError('Packed contact/join/body audit failed: '+json.dumps({k:v['maximum_native_difference'] for k,v in ground.items()}))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();r=audit(a.output_dir.resolve())
    print(json.dumps(dict(ground={k:v['maximum_native_difference'] for k,v in r['ground_contacts'].items()},joins=r['join_maximum_matrix_component_errors'],flame=r['flame'],body_faces=r['actual_native_body_triangles'])))
