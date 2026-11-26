"""Audit actual packed native arm vertices against decoded active move volumes."""
import math
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.zangief.signature_data import LARIAT_HITBOXES,GRAB_HITBOX


def multiply(a,b):return [[sum(a[r][k]*b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def transform(matrix,point):return tuple(sum(matrix[r][i]*point[i] for i in range(3))+matrix[r][3] for r in range(3))


def local(values):
    rx,ry,rz,tx,ty,tz,sx,sy,sz=values
    x,y,z=[(math.sin(a),math.cos(a)) for a in (rx,ry,rz)];sinx,cosx=x;siny,cosy=y;sinz,cosz=z
    return [[cosz*cosy*sx,(cosz*siny*sinx-sinz*cosx)*sy,(cosz*siny*cosx+sinz*sinx)*sz,tx],
            [sinz*cosy*sx,(sinz*siny*sinx+cosz*cosx)*sy,(sinz*siny*cosx-cosz*sinx)*sz,ty],
            [-siny*sx,cosy*sinx*sy,cosy*cosx*sz,tz],[0,0,0,1]]


def worlds(profile,tracks,tick):
    result=[]
    for joint in profile['joints']:
        matrix=local(unpack_pose(tracks[joint['index']].sample(tick)))
        result.append(matrix if joint['parent'] is None else multiply(result[joint['parent']],matrix))
    return result


def audit(profile,packed_triangles,animations):
    report={};joint_by_engine={j['engine_id']:j['index'] for j in profile['joints']}
    side_points={side:set() for side in ('L','R')}
    for triangle in packed_triangles:
        joint=profile['joints'][triangle['joint']];name=joint['name']
        if name.startswith(('upper_arm.','forearm.','hand.')):
            for point in triangle['vertices']:side_points[name[-1]].add((joint['index'],tuple(point)))
    if any(len(points)<20 for points in side_points.values()):raise ValueError('Actual acquired arm/fist geometry missing from coverage audit')
    for slot in ('LARIAT_GROUND','LARIAT_AIR'):
        tracks=decode_tracks(animations[slot],len(profile['joints']));worst=-math.inf;rows=[]
        for frame in (*range(8,16),*range(22,30)):
            matrices=worlds(profile,tracks,frame)
            spheres=[(transform(matrices[joint_by_engine[joint]],offset),radius) for joint,index,offset,radius in LARIAT_HITBOXES]
            for side,points in side_points.items():
                maximum=-math.inf;worst_point=None
                for joint,point in points:
                    native=transform(matrices[joint],point)
                    outside=min(math.dist(native,center)-radius for center,radius in spheres)
                    if outside>maximum:
                        maximum=outside;worst_point=dict(joint=profile['joints'][joint]['name'],local_vertex=point,native_vertex=native,
                            spheres=[dict(center=center,radius=radius,outside=math.dist(native,center)-radius) for center,radius in spheres])
                worst=max(worst,maximum);rows.append(dict(frame=frame,side=side,vertices=len(points),maximum_outside_native=maximum,worst_point=worst_point))
        report[slot]=dict(native_group=0,maximum_outside_native=worst,pose_checks=rows)
    tracks=decode_tracks(animations['SPD_START'],len(profile['joints']));grab=[]
    for frame in range(6,10):
        matrices=worlds(profile,tracks,frame);center=transform(matrices[joint_by_engine[GRAB_HITBOX[0]]],GRAB_HITBOX[1])
        for hand in (10,16):grab.append(dict(frame=frame,hand=hand,native_hand=transform(matrices[joint_by_engine[hand]],(0,0,0)),
            native_capture_center=center,distance_to_capture_center=math.dist(transform(matrices[joint_by_engine[hand]],(0,0,0)),center),radius=GRAB_HITBOX[2]))
    report['SPD_START']=dict(actual_grip_inside_native_capture_volume=all(v['distance_to_capture_center']<=v['radius']+2 for v in grab),poses=grab)
    report['passed']=all(report[s]['maximum_outside_native']<=2 for s in ('LARIAT_GROUND','LARIAT_AIR')) and report['SPD_START']['actual_grip_inside_native_capture_volume']
    return report
