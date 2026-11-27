"""Actual blue MK4 shoulder/forearm volumes, soles and independent native carry."""
import math
import struct
import numpy as np
from scripts.blitz_humanoid.profile import chain, target
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.subzero.native_specials import triangles, worlds, local, multiply
from scripts.subzero.dash_data import DASH, native_clip, split_body


def posed(points, matrix):
    matrix = np.asarray(matrix)
    return np.asarray(points) @ matrix[:3, :3].T + matrix[:3, 3]


def geometry(profile, main, model, baseline, body, native, author, evidence):
    reference = author['native_reference']; root = bytes.fromhex(author['original_root_script_hex'])
    if native_clip(body, root, reference) != native:
        raise ValueError('Fresh native dash lost exact original root/body correspondence')
    tracks, actual_root = split_body(native, body, reference)
    fields = set(chain(model, profile['donor']['character']['table_head'])); by_joint = {}
    for joint in profile['joints']:
        field = profile['descriptor']['high_offset']+joint['index']*profile['descriptor']['stride_bytes']+4
        if field in fields:
            by_joint[joint['index']] = triangles(model, target(model, field), profile['donor']['character']['table_head'])
        elif struct.unpack_from('>I', model, field)[0]:
            raise ValueError('Unrelocated actual dash body display')
    if sum(len(rows) for rows in by_joint.values()) != 741:
        raise ValueError('Actual741face body must remain exact')
    clouds = {i: np.asarray(sorted({p for tri in rows for p, color in tri}), float)
              for i, rows in by_joint.items() if rows}
    size = struct.unpack_from('>f', main, profile['engine']['attribute_offset'])[0]
    base = worlds(profile, baseline, 0)
    soles = {i: float(posed(clouds[i], base[i])[:, 1].min()) for i in (19, 24)}
    base_floor = min(float(posed(points, base[i])[:, 1].min()) for i, points in clouds.items())
    bounds = {}
    for name in ('upper_arm.R', 'forearm.R'):
        joint = next(j for j in profile['joints'] if j['name'] == name); i = joint['index']; points = clouds[i]
        center = np.rint((points.min(0)+points.max(0))/2)
        radius = math.ceil(float(np.linalg.norm(points-center, axis=1).max())*size)+4
        bounds[name] = dict(joint_index=i, engine_joint=joint['engine_id'], center_local_native=center.tolist(),
                            radius_native=radius, actual_native_faces=len(by_joint[i]),
                            default_actor_size_baked_once=size, same_native_hit_group=0)
    result = dict(default_actor_size=size, actual_native_faces=741, physical_bounds=bounds,
                  root_exact=True, native_flags=reference['owned_flags'], actual_native_tree=reference['joint_order'],
                  root_is_native_world_carrier_not_rendered_body_parent=True)
    floor = []; contacts = []; joins = []; intent = []
    evidence.update(geometry=result, actual_packed_triangles=by_joint, floor=floor, contacts=contacts, joins=joins, intent=intent)
    for tick in range(DASH['duration']+1):
        matrices = []
        for joint in profile['joints']:
            m = local(unpack_pose(tracks[joint['index']].sample(tick)))
            matrices.append(m if joint['parent'] is None else multiply(matrices[joint['parent']], m))
        support = max(abs(float(posed(clouds[i], matrices[i])[:, 1].min())-soles[i])*size for i in soles)
        body_floor = (min(float(posed(p, matrices[i])[:, 1].min()) for i, p in clouds.items())-base_floor)*size
        forward = abs(float(matrices[1][2][3]-base[1][2][3]))
        floor.append(dict(frame=tick, maximum_support_sole_delta_native=support, body_floor_delta_native=body_floor, body_pelvis_forward_change_native=forward))
        if tick in (0, DASH['duration']):
            joins.append(dict(frame=tick, rotation_error=max(float(np.abs(np.asarray(a)[:3, :3]-np.asarray(b)[:3, :3]).max()) for a, b in zip(matrices, base)),
                              translation_error=max(float(np.abs(np.asarray(a)[:3, 3]-np.asarray(b)[:3, 3]).max()) for a, b in zip(matrices, base))))
        if DASH['on'] <= tick < DASH['off']:
            for name, box in bounds.items():
                i = box['joint_index']; points = clouds[i]
                intent.append(dict(frame=tick, limb=name, maximum_forward_surface_from_pelvis_native=float(posed(points, matrices[i])[:, 2].max()-matrices[1][2][3])))
                for facing in (-1, 1):
                    for factor in (.5, 1., 2.):
                        m = multiply(local([0, facing*math.pi/2, 0, 0, 0, 0, size*factor, size*factor, size*factor]), matrices[i])
                        center = posed([box['center_local_native']], m)[0]
                        radius = math.trunc(2*box['radius_native']*factor)/2
                        contacts.append(dict(frame=tick, limb=name, facing=facing, optional_size=factor,
                                             maximum_vertex_outside_native=float((np.linalg.norm(posed(points, m)-center, axis=1)-radius).max())))
    result.update(maximum_contact_outside_native=max(row['maximum_vertex_outside_native'] for row in contacts),
                  maximum_support_sole_delta_native=max(row['maximum_support_sole_delta_native'] for row in floor),
                  minimum_body_floor_delta_native=min(row['body_floor_delta_native'] for row in floor),
                  maximum_body_pelvis_forward_change_native=max(row['body_pelvis_forward_change_native'] for row in floor),
                  maximum_rest_join_rotation=max(row['rotation_error'] for row in joins),
                  maximum_rest_join_translation=max(row['translation_error'] for row in joins))
    if result['maximum_contact_outside_native'] > 0 or result['maximum_support_sole_delta_native'] > 2 or result['minimum_body_floor_delta_native'] < -2:
        raise ValueError('Actual shoulder/forearm/support/floor bound failed')
    if result['maximum_body_pelvis_forward_change_native'] > .25 or result['maximum_rest_join_rotation'] > .004 or result['maximum_rest_join_translation'] > .25:
        raise ValueError('Body baked native carry or lost exact stance join')
    return result
