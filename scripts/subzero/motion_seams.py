"""Source-equal pose seams: local codec bounds plus composed operator bounds.

Equivalent XYZ charts quantize to slightly different rotation matrices. A local
translation step is not a bound on descendant world origins. No world tolerance
is enlarged: composed bounds are derived from the measured local operators,
and the real visible vertex seam independently keeps the existing2-unit guard.
"""
import math
import numpy as np


def compare(profile,left,right,clouds,size):
    rows=[];rbound=[];tbound=[];maximum_vertex=0.
    for j in profile['joints']:
        i=j['index'];parent=j['parent'];a=np.asarray(left[i],float);b=np.asarray(right[i],float)
        pa=np.eye(4)if parent is None else np.asarray(left[parent],float)
        pb=np.eye(4)if parent is None else np.asarray(right[parent],float)
        la=np.linalg.inv(pa)@a;lb=np.linalg.inv(pb)@b
        rotation=float(np.linalg.norm(la[:3,:3]-lb[:3,:3],2));translation=float(np.linalg.norm(la[:3,3]-lb[:3,3]))
        local_translation=float(np.abs(la[:3,3]-lb[:3,3]).max())
        local_angle=math.acos(float(np.clip((np.trace(la[:3,:3].T@lb[:3,:3])-1)/2,-1,1)))
        pr=0. if parent is None else rbound[parent];pt=0. if parent is None else tbound[parent]
        rbound.append(pr*float(np.linalg.norm(lb[:3,:3],2))+float(np.linalg.norm(pa[:3,:3],2))*rotation)
        tbound.append(pt+pr*float(np.linalg.norm(lb[:3,3]))+float(np.linalg.norm(pa[:3,:3],2))*translation)
        origin=float(np.linalg.norm(a[:3,3]-b[:3,3]));global_rotation=float(np.abs(a[:3,:3]-b[:3,:3]).max());vertex=bound=0.
        if i in clouds:
            points=clouds[i];first=points@a[:3,:3].T+a[:3,3];second=points@b[:3,:3].T+b[:3,3]
            vertex=float(np.linalg.norm(first-second,axis=1).max())*size
            bound=(tbound[-1]+rbound[-1]*float(np.linalg.norm(points,axis=1).max()))*size
            maximum_vertex=max(maximum_vertex,vertex)
        row=dict(joint=i,bone=j['name'],local_translation_delta_native=local_translation,local_rotation_delta_radians=local_angle,
            actual_world_origin_delta_native=origin,derived_world_origin_bound_native=tbound[-1],global_rotation_matrix_delta=global_rotation,
            actual_visible_vertex_seam_default_native=vertex,derived_vertex_operator_bound_default_native=bound)
        rows.append(row)
        if local_translation>.25 or local_angle>.004 or global_rotation>.004:raise ValueError('Actual local codec/rotation seam exceeds unchanged bounds: '+str(row))
        if origin>tbound[-1]+1e-6 or vertex>bound+1e-5:raise ValueError('Native seam exceeds independently composed operator bound: '+str(row))
        if vertex>2:raise ValueError('Actual visible source-equal seam exceeds unchanged2default-native guard: '+str(row))
    return dict(per_joint=rows,maximum_visible_vertex_seam_default_native=maximum_vertex,
        maximum_world_origin_delta_native=max(r['actual_world_origin_delta_native']for r in rows),
        maximum_world_origin_derived_bound_native=max(r['derived_world_origin_bound_native']for r in rows),
        local_translation_quantization_guard_native=.25,local_and_global_rotation_guard=.004,visible_vertex_guard_default_native=2.)
