"""Actual photo-study source/packed geometry, sole and shoulder-contact audit.

Reads the saved study and actual exported model/clips; never installs or saves
source. All twelve unchanged clips receive quarter-frame evaluated skin checks.
Native gameplay/world collision, GPU output and manual acceptance stay separate.
"""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import sys
import traceback
import numpy as np
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.rodman.author_visual_study import sha, inventory, rig_record
from scripts.rodman.author_kit import action_record, digest
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.rodman.visual_takes import check_source, metadata


def transformed(points, matrix):
    return points@matrix[:3, :3].T+matrix[:3, 3]


def contact_gap(left, right, left_faces, right_faces, diagnostics=None, context=None):
    """Closed-volume intersection, otherwise a genuine surface-distance bound."""
    left = [Vector(v) for v in left]; right = [Vector(v) for v in right]
    la = BVHTree.FromPolygons(left, left_faces, all_triangles=True)
    rb = BVHTree.FromPolygons(right, right_faces, all_triangles=True)

    def inside(point, bvh, origin):
        direction = Vector((1, .371231, .529173)).normalized(); cursor = point.copy(); hits = 0
        for _ in range(64):
            hit, _, _, _ = bvh.ray_cast(cursor, direction)
            if hit is None:
                return bool(hits%2)
            # Mathutils/BVH positions are float32. The old1e-5 step can
            # round back to the identical hit at actor-local Y~600, yielding
            # the same zero-distance intersection forever. Advance eight
            # actual coordinate ULPs; contact gap tolerances stay unchanged.
            old_cursor = hit+direction*1e-5
            step = max(1e-5, 8*max(float(np.spacing(np.float32(abs(v)))) for v in hit))
            cursor = hit+direction*step
            if cursor == hit or (cursor-hit).dot(direction) <= 0:
                raise ValueError('Finite Float32 ray advancement failed: '+str((list(hit), list(cursor), step)))
            if diagnostics is not None:
                diagnostics['maximum_actual_advance_native'] = max(diagnostics['maximum_actual_advance_native'], step)
                if old_cursor == hit:
                    diagnostics['old_1e5_step_float32_stalls'] += 1
                    if len(diagnostics['actual_stall_witnesses']) < 64:
                        diagnostics['actual_stall_witnesses'].append(dict(context=context, origin=origin,
                            ray_origin=list(point), hit=list(hit), old_advanced=list(old_cursor),
                            corrected_advanced=list(cursor), actual_float32_step_native=step))
            hits += 1
        raise ValueError('Closed-volume ray did not terminate')

    def edge_crosses(vertices, faces, target):
        edges = {tuple(sorted((face[i], face[(i+1)%3]))) for face in faces for i in range(3)}
        for a, b in edges:
            delta = vertices[b]-vertices[a]
            if delta.length < 1e-8:
                continue
            hit, _, _, _ = target.ray_cast(vertices[a], delta.normalized(), delta.length)
            if hit is not None:
                return True
        return False

    if inside(left[0], rb, 'left_vertex0_to_right_closed_volume') or inside(right[0], la, 'right_vertex0_to_left_closed_volume') or edge_crosses(left, left_faces, rb) or edge_crosses(right, right_faces, la):
        return 0.
    return min([rb.find_nearest(v)[3] for v in left]+[la.find_nearest(v)[3] for v in right])


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(); p.add_argument('--study', type=Path, required=True)
    p.add_argument('--export', dest='export_dir', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--measure-all', action='store_true', help='Retain every actual violation across the full bank, then fail under unchanged bounds')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    study, exported, output = a.study.resolve(), a.export_dir.resolve(), a.output.resolve()
    if output.exists():
        raise FileExistsError('Fresh geometry evidence required')
    output.mkdir(parents=True); result = dict(pass_all=False, installed=False, rows=[], shoulder_contacts=[], pose_violations=[], contact_violations=[],
        ray_diagnostics=dict(old_1e5_step_float32_stalls=0, maximum_actual_advance_native=0., actual_stall_witnesses=[]))
    def save():
        (output/'geometry.json').write_text(json.dumps(result, indent=2)+'\n')
    try:
        proof = json.loads((study/'visual-study.json').read_text()); export = json.loads((exported/'model-report.json').read_text())
        baseline = inventory(); source = Path(proof['candidate']); package = ROOT/'extra_characters/Rodman'
        if not proof['pass_all'] or not export['pass_all'] or sha(source) != proof['candidate_sha256'] or export['candidate_sha256'] != sha(source) or baseline != proof['canonical62_RAW']:
            raise ValueError('Exact saved source, actual export and untouched62 required')
        if any(sha(exported/n) != row['sha256'] for n, row in export['files'].items()):
            raise ValueError('Actual exported model/clip changed')
        profile = load_profile(package/'profile.json'); main = (exported/'main.bin').read_bytes()
        import struct
        size = struct.unpack_from('>f', main, profile['engine']['attribute_offset'])[0]
        fighter = MF.load(exported/'main.bin', exported/'character.bin',
            main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'],
            char_int_head=profile['donor']['character']['table_head'])
        hi = fighter.details['hi']; held = export['model_report']['held_football_display']
        geometry, _ = MF.decode_model(fighter, hi['joints'], hi['mobjs'], [(j.index, held if j.index == 12 else j.dl) for j in hi['joints']])
        native_faces = Counter((t.corners[0][0], tuple(sorted(tuple(c[1]) for c in t.corners))) for t in geometry.tris)
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        rig = bpy.data.objects['HumanoidRig']; scene = bpy.context.scene
        bindings, _, grounded_author = check_source(proof, study, package)
        if digest(rig_record(rig)) != proof['original_rig_sha256']:
            raise ValueError('Original26 rig/13 Actions changed')
        C = Matrix(profile['authoring_to_runtime']).to_4x4(); Ci = C.inverted()
        conv = np.asarray(C); bind32 = runtime_world_matrices(profile); bind = [np.asarray(m) for m in bind32]
        rest_inv = [rig.data.bones[j['name']].matrix_local.inverted() for j in profile['joints']]
        names = {j['name']: j['index'] for j in profile['joints']}; parts = {}; source_faces = Counter(); cursor = 0
        for obj in sorted((o for o in scene.objects if o.type == 'MESH'), key=lambda o: o.name):
            used = sorted({i for face in obj.data.polygons for i in face.vertices}); vertex_position = {v: i for i, v in enumerate(used)}
            qfloat, qnative, owners = [], [], []
            for i in used:
                vertex = obj.data.vertices[i]; weights = [g for g in vertex.groups if g.weight > 1e-6]
                if len(weights) != 1 or abs(weights[0].weight-1) > 1e-6:
                    raise ValueError('Actual rigid source ownership changed')
                owner = names[obj.vertex_groups[weights[0].group].name]; owners.append(owner)
                exact = bind32[owner].inverted()@C@obj.matrix_world@vertex.co
                qnative.append([round(x) for x in exact])
                independent = np.linalg.inv(bind[owner])@conv@np.asarray(obj.matrix_world)@np.asarray((*vertex.co, 1.))
                qfloat.append(independent[:3])
            faces = [[vertex_position[i] for i in face.vertices] for face in obj.data.polygons]
            for face in faces:
                if len(face) != 3 or len({owners[i] for i in face}) != 1:
                    raise ValueError('Actual source triangulation/owner changed')
                source_faces[owners[face[0]], tuple(sorted(tuple(qnative[i]) for i in face))] += 1
            parts[obj.name] = dict(obj=obj, used=np.asarray(used), owners=np.asarray(owners),
                qfloat=np.asarray(qfloat), qnative=np.asarray(qnative, float), faces=faces,
                ball=bool(obj.get('blitz_role')), start=cursor, end=cursor+len(used))
            cursor += len(used)
        if source_faces != native_faces or len(geometry.tris) != proof['total_triangles']:
            raise ValueError('Complete actual source/native face ownership differs')
        result['contact_volume_topology'] = {}
        for name in ['Rodman_photo_tank', *('Rodman_connected_deltoid_'+s for s in ('L','R')), *('Rodman_photo_upper_arm_'+s for s in ('L','R'))]:
            part = parts[name]; edges = Counter(tuple(sorted((face[i],face[(i+1)%3]))) for face in part['faces'] for i in range(3))
            if any(count != 2 for count in edges.values()):
                raise ValueError('Actual ray target volume is not a closed two-face edge mesh: '+name)
            result['contact_volume_topology'][name] = dict(vertices=len(part['used']), faces=len(part['faces']),
                undirected_edges=len(edges), every_edge_has_two_faces=True,
                packed_local_bounds=[part['qnative'].min(axis=0).tolist(),part['qnative'].max(axis=0).tolist()])
        if len(bindings) != 12:
            raise ValueError('All twelve current clips required')
        tracks = {s: decode_tracks((exported/'animations'/(s+'.bin')).read_bytes(), 26) for s in bindings}
        result.update(source_sha256=sha(source), author_sha256=sha(study/'visual-study.json'),
            export_sha256=sha(exported/'model-report.json'), helper_sha256=sha(__file__),
            all_actual_source_native_faces_exact=True, actual_source_native_faces=len(geometry.tris),
            default_size_applied_once=size, maximum_TOTAL=0., maximum_motion=0., maximum_rigid_skin=0.,
            maximum_grounded_sole_delta=0., maximum_grounded_absolute_sole=0., minimum_grounded_body_floor=math.inf,
            maximum_source_shoulder_gap=0., maximum_native_shoulder_gap=0.)

        def posed(slot, tick):
            rig.animation_data.action = None
            for bone in rig.pose.bones:
                bone.matrix_basis = Matrix.Identity(4)
            action = bpy.data.actions[bindings[slot]['action']]
            rig.animation_data.action = action; rig.animation_data.action_slot = action.slots[0]
            scene.frame_set(math.floor(tick), subframe=tick%1); graph = bpy.context.evaluated_depsgraph_get()
            source_world = []; native_world = []; evaluated_rig = rig.evaluated_get(graph)
            for j in profile['joints']:
                i = j['index']; source_world.append(np.asarray(C@evaluated_rig.pose.bones[j['name']].matrix@rest_inv[i]@Ci@bind32[i]))
                values = unpack_pose(tracks[slot][i].sample(tick)); local = np.eye(4)
                local[:3, :3] = MF.rot_zyx(*values[:3])@np.diag(values[6:]); local[:3, 3] = values[3:6]
                native_world.append(local if j['parent'] is None else native_world[j['parent']]@local)
            output_parts = {}
            for name, part in parts.items():
                obj = part['obj'].evaluated_get(graph); mesh = obj.to_mesh()
                xyz = np.empty(len(mesh.vertices)*3, np.float32); mesh.vertices.foreach_get('co', xyz)
                actual = transformed(xyz.reshape((-1, 3))[part['used']], conv)*size; obj.to_mesh_clear()
                native = np.empty_like(actual); rounded_source = np.empty_like(actual); float_source = np.empty_like(actual)
                for owner in set(part['owners'].tolist()):
                    ids = np.where(part['owners'] == owner)[0]
                    native[ids] = transformed(part['qnative'][ids], native_world[owner])*size
                    rounded_source[ids] = transformed(part['qnative'][ids], source_world[owner])*size
                    float_source[ids] = transformed(part['qfloat'][ids], source_world[owner])*size
                output_parts[name] = dict(source=actual, native=native, rounded_source=rounded_source, float_source=float_source)
            return output_parts

        idle = posed('IDLE', 0)
        foot_parts = {side: ['Rodman_photo_shoe_'+side, 'Rodman_photo_sock_'+side] for side in ('L', 'R')}
        def soles(posed_parts, mode, side):
            return min(float(posed_parts[n][mode][:, 1].min()) for n in foot_parts[side])
        expected_quarters = 0
        for slot, binding in bindings.items():
            action = bpy.data.actions[binding['action']]; duration = round(action.frame_range[1]-action.frame_range[0])
            expected_quarters += duration*4+1
            for quarter in range(duration*4+1):
                tick = quarter/4; actual = posed(slot, tick)
                selected = [v for n, v in actual.items() if not parts[n]['ball']]
                total = max(float(np.linalg.norm(v['source']-v['native'], axis=1).max()) for v in selected)
                motion = max(float(np.linalg.norm(v['rounded_source']-v['native'], axis=1).max()) for v in selected)
                rigid = max(float(np.linalg.norm(v['source']-v['float_source'], axis=1).max()) for v in selected)
                grounded = slot in ('IDLE', 'PASS_GROUND', 'LANDING_SPECIAL', 'BOXOUT_GROUND', 'JAB_1', 'JAB_2', 'JAB_3') or slot == 'DUNK_GROUND' and tick < 7
                source_floor = min(float(v['source'][:, 1].min()) for v in selected)
                native_floor = min(float(v['native'][:, 1].min()) for v in selected)
                sole_delta = max(abs(soles(actual, mode, side)-soles(idle, mode, side)) for mode in ('source', 'native') for side in ('L', 'R')) if grounded else 0.
                absolute_sole = max(abs(soles(actual, mode, side)) for mode in ('source', 'native') for side in ('L', 'R')) if grounded else 0.
                row = dict(slot=slot, tick=tick, TOTAL=total, motion=motion, rigid_skin=rigid,
                           grounded=grounded, source_floor=source_floor, native_floor=native_floor,
                           grounded_sole_delta=sole_delta, grounded_absolute_sole=absolute_sole)
                result['active_row'] = row; result['rows'].append(row)
                for key, value in [('maximum_TOTAL', total), ('maximum_motion', motion), ('maximum_rigid_skin', rigid), ('maximum_grounded_sole_delta', sole_delta)]:
                    result[key] = max(result[key], value)
                result['maximum_grounded_absolute_sole'] = max(result['maximum_grounded_absolute_sole'], absolute_sole)
                if grounded:
                    result['minimum_grounded_body_floor'] = min(result['minimum_grounded_body_floor'], source_floor, native_floor)
                if total > 2 or motion > 2 or rigid > .003 or grounded and (min(source_floor, native_floor) < -2 or sole_delta > 2 or absolute_sole > 2):
                    result['pose_violations'].append(row)
                    result.setdefault('first_failed_row', row)
                    if not a.measure_all:
                        raise ValueError('Unchanged source/native2, rigid or actual grounded sole2 bound failed: '+str(row))
                for side in ('L', 'R'):
                    bridge = 'Rodman_connected_deltoid_'+side; torso = 'Rodman_photo_tank'; arm = 'Rodman_photo_upper_arm_'+side
                    for mode in ('source', 'native'):
                        for other in (torso, arm):
                            gap = contact_gap(actual[bridge][mode], actual[other][mode], parts[bridge]['faces'], parts[other]['faces'],
                                result['ray_diagnostics'], dict(slot=slot, tick=tick, side=side, mode=mode, bridge=bridge, target=other))
                            result['maximum_'+mode+'_shoulder_gap'] = max(result['maximum_'+mode+'_shoulder_gap'], gap)
                            contact = dict(slot=slot, tick=tick, side=side, mode=mode, other=other, surface_gap_native=gap)
                            result['shoulder_contacts'].append(contact)
                            if gap > (.05 if mode == 'source' else 2):
                                result['active_contact'] = contact
                                result['contact_violations'].append(contact)
                                if not a.measure_all:
                                    raise ValueError('Actual shoulder volumes do not stay connected: '+str(contact))
            save()
        if len(result['rows']) != expected_quarters or inventory() != baseline or sha(source) != proof['candidate_sha256']:
            raise ValueError('Complete all-twelve quarter bank/read-only preservation failed')
        result.update(pass_all=not result['pose_violations'] and not result['contact_violations'], quarter_rows=len(result['rows']), clip_count=12,
                      all13_Actions_and_canonical62_exact=True, live_gameplay_verified=False)
        result.update(original13_reference_Actions_exact=True, actual_source_Action_count=len(bpy.data.actions),
                      active_bindings=bindings, declared_grounded_takes=grounded_author is not None,
                      grounding_author_sha256=sha(study/'grounding-author.json') if grounded_author else None)
        result.update(metadata(proof, study))
        save()
        if not result['pass_all']:
            raise ValueError('Complete unchanged-bound audit measured failures: '+str((len(result['pose_violations']), len(result['contact_violations']))))
        save(); print(json.dumps({k: result[k] for k in ('pass_all', 'quarter_rows', 'maximum_TOTAL', 'maximum_motion', 'maximum_grounded_sole_delta', 'maximum_source_shoulder_gap', 'maximum_native_shoulder_gap')}))
    except BaseException:
        result['exception'] = traceback.format_exc(); save(); (output/'exception.txt').write_text(result['exception']); raise


if __name__ == '__main__':
    main()
