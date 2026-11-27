"""Measure actual v5 packed forward feet, clockwise curl and inward/down intake."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base
from scripts.skellington import forward_entrance as motion
from scripts.skellington.audit_entry_contacts import matrix
from scripts.skellington_humanoid.animation import decode_tracks,unpack_pose
from scripts.skellington_humanoid.profile import load_profile


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);a=p.parse_args();folder=a.study_dir.resolve()
    manifest=json.loads((folder/'study.json').read_text());base.verify(manifest)
    global motion
    if manifest.get('refinement_revision')=='fuller-forward-material-roll-v7-option':
        from scripts.skellington import fuller_roll_option as motion
    elif manifest.get('refinement_revision')=='forward-material-roll-v6':
        from scripts.skellington import forward_roll_entrance as motion
    elif manifest.get('refinement_revision')!=motion.REVISION:raise ValueError('Requires the explicit forward/down/inward study')
    profile=load_profile();A=np.eye(4);A[:3,:3]=profile['authoring_to_runtime'];Ai=np.linalg.inv(A)
    tracks=decode_tracks((folder/'ENTRY_STUDY.bin').read_bytes(),26);names={j['name']:j['index'] for j in profile['joints']}
    raw=(folder/'hill-native-feasibility.bin').read_bytes();report=manifest['native_prop']
    lookup={base.runtime_xyz(v):i for i,v in enumerate(motion.hill_vertices(0))}
    mapping=[lookup[struct.unpack_from('>hhh',raw,o)] for o in range(64,64+report['vertex_buffer_bytes'],16)]
    start=(struct.unpack_from('>I',raw,12)[0]&65535)*4;records=[];max_step_error=0.;maximum_clockwise_cross=-math.inf
    radial_angles={i:[] for i in range(1,11)};maximum_fit_error=0.;maximum_connector_cross=-math.inf
    for tick in range(61):
        native=[]
        for joint in profile['joints']:
            m=matrix(unpack_pose(tracks[joint['index']].sample(tick)));parent=joint['parent'];native.append(m if parent is None else native[parent]@m)
        c,s=math.cos(motion.yaw(tick)),math.sin(motion.yaw(tick));inverse_yaw=np.array(((c,s,0,0),(-s,c,0,0),(0,0,1,0),(0,0,0,1)))
        def actor_point(name):return (inverse_yaw@Ai@native[names[name]])[:3,3]
        feet={side:actor_point('foot.'+side) for side in 'LR'}
        if tick<48:
            for side,point in feet.items():max_step_error=max(max_step_error,abs(float(point[1])-motion.step(side,tick)[0])*1000/3)
        vertices={}
        for cache,index in enumerate(mapping):
            q=struct.unpack_from('>hhh',raw,start+(tick*len(mapping)+cache)*6)
            vertices[index]=(inverse_yaw@Ai@np.array((*q,1)))[:3]
        centerline=np.array([(vertices[i*4]+vertices[i*4+1])/2 for i in range(17)])
        crosses=[]
        if tick<=46:
            coil=centerline[6:,[1,2]]
            for index,(x,y,z) in enumerate(zip(coil,coil[1:],coil[2:])):
                u,v=y-x,z-y;value=float(u[0]*v[1]-u[1]*v[0])
                # Row6 is the walking crest, not a radial material row. Its
                # bridge to a larger background coil may turn the other way.
                # Keep that data explicit; apply the unchanged curvature bound
                # to the actual coil rows7..16, exactly those phase-tracked below.
                if index==0:maximum_connector_cross=max(maximum_connector_cross,value)
                else:crosses.append(value)
            maximum_clockwise_cross=max(maximum_clockwise_cross,max(crosses))
            # Fit the real quantized material rows to their declared tapered
            # spiral template. Center/rotation/scale come from actual vertices,
            # not the generator's intended center. Track each persistent row's
            # radial angle about that measured center through native poses.
            turn=motion.coil_turn(tick) if hasattr(motion,'coil_turn') else motion.shape(tick)[3]
            template=np.array([((1-.55*i/10)*math.sin(turn*i/10),(1-.55*i/10)*math.cos(turn*i/10),1) for i in range(1,11)])
            coefficients=np.linalg.lstsq(template,coil[1:],rcond=None)[0]
            residual=float(np.linalg.norm(template@coefficients-coil[1:],axis=1).max())*1000/3
            maximum_fit_error=max(maximum_fit_error,residual)
            center=coefficients[2]
            for i,point in enumerate(coil[1:],1):
                vector=point-center;radial_angles[i].append(math.atan2(vector[1],vector[0]))
        records.append(dict(frame=tick,pelvis_y=float(actor_point('pelvis')[1]),actual_foot_y={side:float(v[1]) for side,v in feet.items()},
            actual_crest_y=float(centerline[6,1]),actual_crest_z=float(centerline[6,2]),
            actual_prop_maximum_distance_from_anchor_xy=float(max(np.linalg.norm(v[:2]) for v in vertices.values())),
            maximum_coil_cross_source_plane=max(crosses) if crosses else None))
    step_R=records[2]['actual_foot_y']['R']-records[20]['actual_foot_y']['R']
    step_L=records[22]['actual_foot_y']['L']-records[40]['actual_foot_y']['L']
    body=records[0]['pelvis_y']-records[46]['pelvis_y'];crest=records[0]['actual_crest_y']-records[46]['actual_crest_y']
    if min(step_R,step_L,body)<.50 or crest<.50 or max_step_error>2:raise ValueError('Actual packed actor/steps do not advance in source-facing−Y as intended')
    if maximum_clockwise_cross>=0 or records[54]['actual_crest_z']>-.17 or records[54]['actual_prop_maximum_distance_from_anchor_xy']>.004:
        raise ValueError('Actual packed hill does not retain a spiral and disappear down/inward')
    deltas={str(i):float(np.unwrap(angles)[-1]-np.unwrap(angles)[0]) for i,angles in radial_angles.items()}
    # A forward roll travelling -Y must rotate CCW in the Y/Z plane. Merely
    # translating a clockwise-wound curve forward (v5) is not sufficient.
    actual_roll_forward=min(deltas.values())>0
    if maximum_fit_error>1.75:raise ValueError('Actual material-center fit exceeds double quantization-error bound')
    result=dict(schema='skellington-v5-actual-packed-direction-v1',entry_sha256=base.sha(folder/'ENTRY_STUDY.bin'),prop_sha256=base.sha(folder/'hill-native-feasibility.bin'),
        helper_sha256=base.sha(Path(__file__)),source_facing_forward_axis='-Y before matched presentation yaw',
        actual_forward_body_displacement_m=body,actual_forward_right_step_m=step_R,actual_forward_left_step_m=step_L,
        maximum_actual_step_target_error_native=max_step_error,unchanged_step_error_guard_native=2,
        actual_crest_forward_displacement_by46_m=crest,maximum_actual_coil_cross_source_plane=maximum_clockwise_cross,
        maximum_walking_crest_connector_cross_source_plane=maximum_connector_cross,
        actual_spiral_curvature_rows=[7,16],walking_row6_connector_reported_separately=True,
        actual_radial_material_point_CCW_changes_radians=deltas,all_material_points_roll_forward_CCW=actual_roll_forward,
        maximum_actual_material_template_fit_error_native=maximum_fit_error,fit_error_guard_native=1.75,
        static_winding_is_not_motion_direction=True,
        actual_crest_z_at54_m=records[54]['actual_crest_z'],actual_prop_maximum_distance_from_anchor_xy_at54_m=records[54]['actual_prop_maximum_distance_from_anchor_xy'],
        actual_native_body_and_prop_both_measured=True,installed=False,pass_all=actual_roll_forward,samples=records)
    (folder/'packed-direction-audit.json').write_text(json.dumps(result,indent=2)+'\n');base.verify(manifest)
    print(json.dumps({k:v for k,v in result.items() if k!='samples'}))
    if not actual_roll_forward:raise ValueError('Actual packed material phase rolls backward despite forward center/body travel; preserve this counterexample')


if __name__=='__main__':main()
