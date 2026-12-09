"""Append-only private41 author from the actual whole-boot contact rule.

Private41/experimental LIN exports follow source319 guards. The original horizontal
foot trajectory/orientation/body is retained. Vertical support targets use the
original authored lift above ground0, never a partial foot-patch height bias.
"""
import argparse
from collections import Counter, defaultdict
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.zangief import ground_drive38_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S
from scripts.zangief import ground_clearance_restore_v6 as R
from scripts.zangief import drive38_cap_geometry_v1 as CAP
from scripts.zangief import whole_boot_contact_v1 as CONTACT
from scripts.zangief import drive41_whole_boot_source_v1 as WRITER
from scripts.zangief.audit_punches import native_worlds, transform, rotation_error
from scripts.blitz_humanoid.animation import decode_tracks, pack_pose, unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices

SOURCE_SHA = '1f7206f788443d1aef10eadaafe41895320ce37776b1c37b02ab6979180f6a9f'
AUTHOR_SHA = 'c1986d6f877acb9603fb8ae1368db11864f10d8b091d2a5cff3a53b27f7d6053'
AUDIT = ROOT / 'artifacts/zangief/ground-drive-source38-prefix18-v2/source-native-ground-audit.json'
AUDIT_SHA = '3cc9c7a51d47763a030ca2ec256f05e3e72a4212b50270829488c6e3ad559f49'
CLASSIFIED = ROOT / 'artifacts/zangief/drive38-boot-cap-provenance-20261209-v1/provenance.json'
CLASSIFIED_SHA = '6f3a29efc227d274bcabe70e7e51e76b19d8c4d3251fe32b6a898d09a2d2181c'
PREP = ROOT / 'artifacts/zangief/drive41-whole-boot-contact-author-preparation-20261209-v1'
MUTABLE = {'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R'}


def error(a, b):
    return float(max(abs(a[r][c] - b[r][c]) for r in range(4) for c in range(4)))


def frozen(ready):
    for path, digest in ready['consumed_RAW'].items():
        D.need(D.sha(ROOT / path) == digest, 'Frozen computational readset changed: ' + path)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing sole heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    ready = D.read(args.readiness)
    frozen(ready)
    out = args.output.resolve()
    D.need(out == PREP / 'candidate' and not out.exists(), 'Fresh fixed owned scratch output required')
    for path in (*reversed(out.parents), out):
        if os.path.lexists(path):
            stat = path.lstat()
            D.need(not path.is_symlink() and not getattr(stat, 'st_file_attributes', 0) & 0x400, 'Reparse scratch output rejected')
    out.mkdir()
    result = dict(schema='zangief-source41-whole-boot-author-source319-v1', diagnostic_completed=False, rows=[],
                  source_Action_scene_packet_model_or_weights_saved=False, source_repair_chosen=False,
                  full_decoded319_or1347_temporal_native_visual_or_adoption_accepted=False)
    arrays = {}
    source_goals = {slot: [] for slot in D.MOTIONS}
    def save():
        (out / 'authoring.json').write_bytes(D.encode(result))
    try:
        root_media = ROOT / 'artifacts/zangief/drive38-whole-boot-contact-materials-20261209-v2/root-review.json'
        worker_media = ROOT / 'artifacts/zangief/source38-reduced-dip-handoff-20261209-v1/whole-boot-contact-material-worker-review-v2.json'
        D.need(D.sha(root_media) == 'b9d3fb2ccf1bce27e0dd9a658d8a266ba24ca6f17d102ec124b8342633e938e2' and
               D.sha(worker_media) == 'eed5a18c52e4e6d15e06f7842d7582637b5de6bdb8600eaec9ef26fc973cd177',
               'Actual scoped root and independent material reviews required')
        author = D.require_study(D.STUDY, AUTHOR_SHA)
        _, _, proof = S.D.base()
        D.need(author['candidate_sha256'] == SOURCE_SHA and D.sha(AUDIT) == AUDIT_SHA and
               D.sha(CLASSIFIED) == CLASSIFIED_SHA, 'Exact saved38, negative18 and actual complete cap classification required')
        audit, classified = D.read(AUDIT), D.read(CLASSIFIED)
        D.need(not audit['pass_all'] and len(audit['violations']) == 8 and classified['passed'] and
               (classified['boot_faces'], classified['generated_boot_closure_faces'],
                classified['acquired_cut_boot_exterior_faces']) == (821, 485, 336), 'Actual negative and complete original boot domains required')
        before, source_before = D.inventory(D.PACKAGE), D.inventory(D.STUDY)
        profile = D.read(D.PACKAGE / 'profile.json')
        S.D.require_mapping(profile)
        size = struct.unpack_from('>f', (D.PACKAGE / 'main.bin').read_bytes(), profile['engine']['attribute_offset'])[0]
        fighter = MF.load(D.PACKAGE / 'main.bin', D.PACKAGE / 'character.bin', profile['donor']['main']['table_head'],
                          profile['donor']['main']['resource_head'], profile['donor']['character']['table_head'])
        hi = fighter.details['hi']
        geometry, _ = MF.decode_model(fighter, hi['joints'], hi['mobjs'], [(j.index, j.dl) for j in hi['joints']])
        def key(owner, positions, uv):
            return owner, tuple(sorted((tuple(p), tuple(round(float(v) * 32) for v in st)) for p, st in zip(positions, uv)))
        native_faces = Counter(key(t.corners[0][0], [c[1] for c in t.corners], [c[3] for c in t.corners]) for t in geometry.tris)
        native_face_indices = defaultdict(list)
        for index, t in enumerate(geometry.tris):
            native_face_indices[key(t.corners[0][0], [c[1] for c in t.corners], [c[3] for c in t.corners])].append(index)
        closures, removed = CAP.closure_faces(profile, D.read(CAP.REFINEMENT))
        cap_faces = Counter(r['key'] for r in closures)
        D.need(all(native_faces[k] == count for k, count in cap_faces.items()), 'Actual generated closure full XYZ/UV identity must remain exact')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
        rig = bpy.data.objects['HumanoidRig']
        action_before, assets = S.actions(), S.I.digest(S.I.assets(rig))
        D.need(action_before == author['all38_actions'] and assets == author['source_asset_sha256'] and
               (bpy.context.scene.render.fps, bpy.context.scene.render.fps_base) == (60, 1.), 'Exact38 Actions/assets/rig/60Hz required')
        S.protected23(rig, profile, proof, model=True)
        conv = np.eye(4)
        conv[:3, :3] = profile['authoring_to_runtime']
        ci, C = np.linalg.inv(conv), Matrix(profile['authoring_to_runtime']).to_4x4()
        bind32 = runtime_world_matrices(profile)
        bind = [np.asarray(m) for m in bind32]
        rest = [np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local)) for j in profile['joints']]
        names = {j['name']: j['index'] for j in profile['joints']}
        boot_owners = {names[n] for n in CAP.BOOT_NAMES}
        objects, ids, owner_ids, q64, qcanon, source_faces, halves = [], [], [], [], [], Counter(), []
        cap_indices, exterior_indices, face_map = set(), set(), []
        for obj in sorted((o for o in bpy.context.scene.objects if o.type == 'MESH'), key=lambda o: o.name):
            D.need(error(obj.matrix_world, Matrix.Identity(4)) <= 1e-6, 'Original identity object transform required')
            used = sorted({v for face in obj.data.polygons for v in face.vertices})
            start = len(ids)
            positions = {v: start + i for i, v in enumerate(used)}
            local_owners, qs = {}, {}
            for vi in used:
                v = obj.data.vertices[vi]
                weights = [g for g in v.groups if g.weight > 1e-6]
                D.need(len(weights) == 1 and abs(weights[0].weight - 1) <= 1e-6, 'Original one-hot rigid ownership required')
                owner = names[obj.vertex_groups[weights[0].group].name]
                local_owners[vi] = owner
                point = (np.linalg.inv(bind[owner]) @ conv @ np.asarray((*v.co, 1.)))[:3]
                q = tuple(round(x) for x in bind32[owner].inverted() @ C @ v.co)
                qs[vi] = q
                if tuple(round(float(x)) for x in point) != q:
                    halves.append(dict(object=obj.name, vertex=vi, owner=owner))
                ids.append(dict(object=obj.name, vertex=vi, owner=owner, bone=profile['joints'][owner]['name']))
                owner_ids.append(owner)
                q64.append(point)
                qcanon.append(q)
            for face in obj.data.polygons:
                D.need(len(face.vertices) == 3 and len({local_owners[v] for v in face.vertices}) == 1, 'Actual same-owner source triangle required')
                owner = local_owners[face.vertices[0]]
                uv = [tuple(obj.data.uv_layers.active.data[i].uv) for i in face.loop_indices]
                face_key = key(owner, [qs[v] for v in face.vertices], [(u * 64, (1 - v) * 32) for u, v in uv])
                source_faces[face_key] += 1
                if owner in boot_owners:
                    is_cap = face_key in cap_faces
                    (cap_indices if is_cap else exterior_indices).update(positions[v] for v in face.vertices)
                    face_map.append(dict(object=obj.name, polygon=face.index, owner=owner,
                                         point_indices=[positions[v] for v in face.vertices], generated_closure=is_cap,
                                         compiled_native_triangle_indices=native_face_indices[face_key]))
            objects.append((obj, used, start))
        D.need(len(ids) == 12279 and len(geometry.tris) == 4093 and source_faces == native_faces and
               halves == audit['actual_half_cell_identities'] and len(face_map) == 821 and
               sum(r['generated_closure'] for r in face_map) == 485, 'Complete source polygon XYZ/UV attribution, native4093 and original six half-cells required')
        owner_ids, q64, qcanon = np.asarray(owner_ids, int), np.asarray(q64), np.asarray(qcanon)
        groups = {o: np.where(owner_ids == o)[0] for o in sorted(set(owner_ids.tolist()))}
        side_indices = {s: np.where(np.isin(owner_ids, [names[n + '.' + s] for n in ('shin', 'ankle', 'foot')]))[0] for s in 'LR'}
        def world():
            return [conv @ np.asarray(rig.matrix_world) @ np.asarray(rig.pose.bones[j['name']].matrix) @ rest[j['index']] @ ci @ bind[j['index']] for j in profile['joints']]
        def rigid(frames, points):
            values = np.empty((len(ids), 3))
            for owner, index in groups.items():
                values[index] = transform(points[index], frames[owner])
            return values * size
        def skin():
            values = np.empty((len(ids), 3))
            graph = bpy.context.evaluated_depsgraph_get()
            for obj, used, start in objects:
                evaluated = obj.evaluated_get(graph)
                mesh = evaluated.to_mesh()
                try:
                    D.need(len(mesh.vertices) == len(obj.data.vertices), 'Original evaluated topology required')
                    matrix = conv @ np.asarray(evaluated.matrix_world)
                    values[start:start + len(used)] = [(matrix @ np.asarray((*mesh.vertices[v].co, 1.)))[:3] * size for v in used]
                finally:
                    evaluated.to_mesh_clear()
            return values
        def minimum(points, index=None):
            index = range(len(ids)) if index is None else index
            i = min(index, key=lambda k: float(points[k, 1]))
            return dict(**ids[i], point=points[i].tolist(), minimum_world_y=float(points[i, 1]), point_index=int(i))
        def regions(points):
            return dict(whole=minimum(points), generated_closures=minimum(points, cap_indices),
                        authentic_cut_exterior=minimum(points, exterior_indices))
        S.I.sample(rig, bpy.data.actions[proof['animations']['IDLE']['action']], 0)
        idle_feet = {s: rig.pose.bones['foot.' + s].matrix.copy() for s in 'LR'}
        idle_source = skin()
        idle = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        guides = S.guide(rig, idle)
        length = min(g['leg_length_m'] for g in guides.values())
        D.need(conv[1, 2] > 0 and np.array_equal(conv[1, :2], np.zeros(2)), 'Actual source-Z/native-Y height convention required')
        result.update(source_sha256=SOURCE_SHA, author_sha256=AUTHOR_SHA, negative18_sha256=AUDIT_SHA,
                      cap_classification_sha256=CLASSIFIED_SHA, owner_groups={str(o): profile['joints'][o]['name'] for o in boot_owners},
                      complete_boot_source_polygon_faces=len(face_map), shared_source_vertices_in_both_classes=len(cap_indices & exterior_indices),
                      classification_uses_actual_source_polygon_XYZ_UV_not_quantized_point_mask=True,
                      support_rule='Ground0 plus original authored step.lift * measured leg length; minimum of all authentic and generated assembled boot surfaces',
                      preserved_original_foot_horizontal_targets_and_world_orientation=True,
                      body_pelvis_dip_no_extra_lowering_and_physical_links_unchanged=True,
                      units=dict(Size_applied_once=size, source_metres_to_native_height=float(conv[1, 2]), floor_bound_world=-2.),
                      Idle_original_boot_minima={s: minimum(idle_source, side_indices[s]) for s in 'LR'},
                      Idle_foot_head_source_m={s: list(idle_feet[s].translation) for s in 'LR'})
        D.need(all(abs(minimum(idle_source, side_indices[s])['minimum_world_y']) <= 2. for s in 'LR'), 'Actual original Idle boot support must establish ground0 within the existing absolute support2 bound')
        samples = [(slot, q / 4) for slot, r in D.MOTIONS.items() for q in range(4 * r['duration'] + 1)]
        D.need(len(samples) == 319 and sum(float(t).is_integer() for _, t in samples) == 82, 'Exactly319 original quarter clocks, one unchanged rule per pose')
        negative = {(r['slot'], r['tick']): r for r in audit['violations']}
        result.update(poses=319, integer_poses=82, fractional_quarter_rows=237, acting_rules_per_pose=1,
                      root_evaluations_are_numerical_contact_solves_not_pose_candidates=True)
        for index, (slot, tick) in enumerate(samples):
            S.I.sample(rig, bpy.data.actions[D.MOTIONS[slot]['action']], tick)
            baseline = R.capture(rig)
            old_world, actual = world(), skin()
            old_packet = (D.STUDY / 'animations' / (slot + '.bin')).read_bytes()
            old_packed = rigid(native_worlds(profile, decode_tracks(old_packet, 26), tick), qcanon)
            if (slot, tick) in negative:
                old = negative[slot, tick]
                D.need(abs(float(np.linalg.norm(actual - old_packed, axis=1).max()) - old['TOTAL']) <= 2e-5 and
                       abs(float(old_packed[:, 1].min()) - old['absolute_floor']) <= 2e-5, 'Original eight source/packet negatives must reproduce')
            row = dict(slot=slot, tick=tick, original_source=regions(actual), original_packed=regions(old_packed), contacts={})
            result['rows'].append(row)
            save()
            feet = {s: rig.pose.bones['foot.' + s].matrix.copy() for s in 'LR'}
            pelvis = rig.pose.bones['pelvis'].matrix.copy()
            trial = dict(solver_pass=False)
            row['candidate'] = trial
            try:
                if tick in (0, D.MOTIONS[slot]['duration']):
                    row['contacts'] = {s: dict(intended_lift_source_m=0., support_target_world_y=0., correction_source_m=0., exact_Idle=True) for s in 'LR'}
                    D.need(R.compare(R.capture(rig), baseline)['all26_exact'], 'All six Idle endpoints must remain exact without solving')
                else:
                    for side in 'LR':
                        upper, lower, ankle, foot = [rig.pose.bones[n + '.' + side] for n in ('thigh', 'shin', 'ankle', 'foot')]
                        head, target = upper.head.copy(), foot.head.copy()
                        axis = (target - head).normalized()
                        pole = lower.head - head - axis * (lower.head - head).dot(axis)
                        D.need(pole.length > 1e-6, 'Actual saved knee must define its original finite branch')
                        g = dict(guides[side])
                        g.update(foot_target=target, foot_q=foot.matrix.to_quaternion(), axis=axis, pole=pole.normalized(),
                                 goal_pole=pole.normalized(), upper_direction=(lower.head - head).normalized(),
                                 lower_direction=(target - lower.head).normalized(), upper_q=upper.matrix.to_quaternion(), lower_q=lower.matrix.to_quaternion())
                        ankle_relative = lower.matrix.inverted() @ ankle.matrix
                        step = D.step(slot, tick, side)
                        # The original stance predicate includes sin(pi)'s tiny
                        # positive residue. Its intended ground target is exact0.
                        intended_lift = 0. if step['stance'] else length * step['lift']
                        target_world = intended_lift * float(conv[1, 2]) * size
                        if step['stance']:
                            D.need(intended_lift == 0. and target_world == 0., 'Stance support must be original ground0')
                        observation = dict(intended_lift_source_m=intended_lift, support_target_world_y=target_world,
                                           original_authored_step_lift=step['lift'], original_authored_stance=step['stance'],
                                           original_foot_target_source_m=list(target), original_head_source_m=list(head))
                        row['contacts'][side] = observation
                        def height(u):
                            predicted = CONTACT.frames(head, g, u, ankle_relative)
                            frames = dict(shin=predicted['lower'], ankle=predicted['ankle'], foot=predicted['foot'])
                            lowest = float('inf')
                            for name, pose in frames.items():
                                owner = names[name + '.' + side]
                                m = conv @ np.asarray(pose) @ rest[owner] @ ci @ bind[owner]
                                if len(groups.get(owner, [])):
                                    lowest = min(lowest, float(transform(q64[groups[owner]], m)[:, 1].min()) * size)
                            return lowest
                        limit = CONTACT.physical_upper_raise(head, g)
                        observation['original_physical_upper_raise_source_m'] = limit
                        correction = CONTACT.solve_contact(height, target_world, limit, observation)
                        observation['predicted_final_whole_boot_world_y'] = float(height(correction))
                        g['foot_target'] = target + Vector((0, 0, correction))
                        observation['actual_original_solver'] = S.solve_leg(rig, side, g, 0.)
                other = float(max(error(b.matrix_basis, Matrix(baseline[b.name]['basis'])) for b in rig.pose.bones if b.name not in MUTABLE))
                foot_controls = {}
                for side in 'LR':
                    m = rig.pose.bones['foot.' + side].matrix
                    orientation = float(max(abs(m[r][c] - feet[side][r][c]) for r in range(3) for c in range(3)))
                    horizontal = float(max(abs(m[r][3] - feet[side][r][3]) for r in (0, 1)))
                    foot_controls[side] = dict(horizontal_source_m=horizontal, world_orientation_matrix=orientation,
                                               vertical_change_source_m=float(m[2][3] - feet[side][2][3]))
                D.need(other == 0. and error(rig.pose.bones['pelvis'].matrix, pelvis) == 0. and
                       all(r['horizontal_source_m'] <= 2e-5 and r['world_orientation_matrix'] <= 2e-5 for r in foot_controls.values()), 'Original body0/pelvis0/horizontal/foot-orientation guards required')
                posed, candidate_world = skin(), world()
                floating, rounded = rigid(candidate_world, q64), rigid(candidate_world, qcanon)
                rigid_error = float(np.linalg.norm(posed - floating, axis=1).max())
                D.need(rigid_error <= .003, 'Original source-to-rigid .003 correspondence required')
                actual_support = {}
                for side in 'LR':
                    target_world = row['contacts'][side]['support_target_world_y']
                    actual_support[side] = dict(target_world_y=target_world,
                                               evaluated_whole_boot_world_y=minimum(posed, side_indices[side])['minimum_world_y'])
                    if 'predicted_final_whole_boot_world_y' in row['contacts'][side]:
                        actual_support[side]['pure_FK_to_actual_evaluated_support_world_error'] = abs(
                            actual_support[side]['evaluated_whole_boot_world_y'] - row['contacts'][side]['predicted_final_whole_boot_world_y'])
                        D.need(actual_support[side]['pure_FK_to_actual_evaluated_support_world_error'] <= .003,
                               'Contact equation must match actual evaluated full-boot support within original rigid .003')
                class ConstantTrack:
                    def __init__(self, values): self.values = values
                    def sample(self, tick): return self.values
                constants, max_rotation, max_translation = {}, 0., 0.
                for joint in profile['joints']:
                    j, parent = joint['index'], joint['parent']
                    local = Matrix(candidate_world[j].tolist()) if parent is None else Matrix(candidate_world[parent].tolist()).inverted() @ Matrix(candidate_world[j].tolist())
                    translation, rotation, scale = local.decompose()
                    D.need(max(abs(float(scale[k]) - joint['bind_local']['scale'][k]) for k in range(3)) <= 2e-5, 'No scaling/stretching allowed')
                    if j not in profile['authoring']['translation_joints']:
                        D.need(max(abs(float(translation[k]) - joint['bind_local']['translation'][k]) for k in range(3)) <= .002,
                               'Original nontranslation-joint physical .002 bound required')
                    values = pack_pose((*local.to_euler('XYZ'), *translation, *scale))
                    unpacked = unpack_pose(values)
                    max_rotation = max(max_rotation, rotation_error(np.asarray(local)[:3, :3], np.asarray(Euler(unpacked[:3], 'XYZ').to_matrix())))
                    max_translation = max(max_translation, max(abs(float(translation[k]) - unpacked[k + 3]) for k in range(3)))
                    constants[j] = ConstantTrack(values)
                D.need(max_rotation <= .004 and max_translation <= .1251, 'Original native16 local storage bounds required')
                quantized = rigid(native_worlds(profile, constants, 0), qcanon)
                total = float(np.linalg.norm(posed - quantized, axis=1).max())
                for side in 'LR':
                    control = actual_support[side]
                    control['instantaneous_native16_whole_boot_world_y'] = minimum(quantized, side_indices[side])['minimum_world_y']
                    control['maximum_support_residual_world'] = float(max(abs(control[k] - control['target_world_y']) for k in
                                                                          ('evaluated_whole_boot_world_y', 'instantaneous_native16_whole_boot_world_y')))
                trial.update(solver_pass=True, source=regions(posed), same_pose_roundedVTX=regions(rounded),
                             instantaneous_native16_pose_and_roundedVTX=regions(quantized), instantaneous_geometry_error_world=total,
                             instantaneous_local_rotation_error_radians=max_rotation, instantaneous_local_translation_error=max_translation,
                             other_local_basis_error=other, pelvis_world_matrix_error=error(rig.pose.bones['pelvis'].matrix, pelvis),
                             foot_controls=foot_controls, source_rigid_world=rigid_error,
                             intended_whole_boot_support=actual_support,
                             intended_whole_boot_support2=all(r['maximum_support_residual_world'] <= 2. for r in actual_support.values()),
                             source_floor_minus2=bool(posed[:, 1].min() >= -2.),
                             roundedVTX_same_pose_floor_minus2=bool(rounded[:, 1].min() >= -2.),
                             instantaneous_native16_floor_minus2=bool(quantized[:, 1].min() >= -2.),
                             instantaneous_geometry2=bool(total <= 2.), candidate_world_matrices=[m.tolist() for m in candidate_world],
                             actual_foot_world_matrices={s: [list(v) for v in rig.pose.bones['foot.' + s].matrix] for s in 'LR'})
                source_goals[slot].append((tick, R.capture(rig)))
                if (slot, tick) in negative or tick in (0, D.MOTIONS[slot]['duration']):
                    arrays[f'row{index}_original_source'] = actual
                    arrays[f'row{index}_contact_source'] = posed
                    arrays[f'row{index}_contact_instantaneous_native16'] = quantized
            except (CONTACT.ContactRefusal, ValueError) as failure:
                trial['refusal'] = str(failure)
            R.restore(rig, baseline, str((slot, tick, 'whole-boot-contact-finish')))
            save()
        D.need(len(result['rows']) == 319 and S.actions() == action_before and S.I.digest(S.I.assets(rig)) == assets and
               D.inventory(D.PACKAGE) == before and D.inventory(D.STUDY) == source_before, 'Original38/all assets/current43/packets unchanged after all319 actual contact poses')
        frozen(ready)
        arrays.update(owner_ids=owner_ids, canonical_int16=qcanon.astype(np.int16))
        np.savez_compressed(out / 'contact-clouds.npz', **arrays)
        (out / 'point-identity.json').write_bytes(D.encode(ids))
        (out / 'boot-source-face-map.json').write_bytes(D.encode(face_map))
        summaries = []
        for slot in D.MOTIONS:
            rows = [r for r in result['rows'] if r['slot'] == slot]
            valid = [r for r in rows if r['candidate']['solver_pass']]
            summaries.append(dict(slot=slot, poses=len(rows), solver_refusals=[dict(tick=r['tick'], reason=r['candidate']['refusal']) for r in rows if not r['candidate']['solver_pass']],
                                  all_source_rounding_instantaneous_codec_guards=len(valid) == len(rows) and all(all(r['candidate'][k] for k in ('source_floor_minus2', 'roundedVTX_same_pose_floor_minus2', 'instantaneous_native16_floor_minus2', 'instantaneous_geometry2', 'intended_whole_boot_support2')) for r in valid)))
        result.update(diagnostic_completed=True, per_clip_rule_summaries=summaries,
                      all319_source_contact_and_instantaneous_storage_guards=all(r['all_source_rounding_instantaneous_codec_guards'] for r in summaries),
                      old38_source_current43_assets_and_all_historical_actions_exact=True,
                      cloud_sha256=D.sha(out / 'contact-clouds.npz'), point_identity_sha256=D.sha(out / 'point-identity.json'),
                      boot_source_face_map_sha256=D.sha(out / 'boot-source-face-map.json'), helper_sha256=D.sha(__file__),
                      rule_sha256=D.sha(ROOT / 'scripts/zangief/whole_boot_contact_v1.py'),
                      temporal_Euler_curve_or_new_packet_or_global_root_uniqueness_accepted=False)
        save()
        D.need(result['all319_source_contact_and_instantaneous_storage_guards'],
               'Retain first319 refusal; never save a failing contact source or widen a bound')
        object_roles = [(obj.name, used, start) for obj, used, start in objects]
        def source_readback(label, current_rig):
            nonlocal rig, objects
            rig = current_rig
            objects = [(bpy.data.objects[name], used, start) for name, used, start in object_roles]
            checked = []
            for slot, values in source_goals.items():
                for tick, goal in values:
                    S.I.sample(rig, bpy.data.actions[WRITER.NAMES[slot]], tick)
                    current = R.capture(rig)
                    basis_error = float(max(error(Matrix(current[n]['basis']), Matrix(goal[n]['basis'])) for n in goal))
                    D.need(basis_error <= 2e-5, 'Actual quarter-keyed source differs from solved contact basis')
                    for n in goal:
                        D.need(all(current[n]['channel_words'][i] == goal[n]['channel_words'][i] for i in (0, 1, 2, 6, 7, 8)),
                               'Every source translation/scale word must remain exact')
                        if n not in MUTABLE:
                            D.need(current[n]['channel_words'] == goal[n]['channel_words'] and current[n]['basis_words'] == goal[n]['basis_words'],
                                   'Every other20 local source channel/basis must remain exact')
                    posed = skin()
                    target_frames = [conv @ np.asarray(rig.matrix_world) @ np.asarray(goal[j['name']]['world']) @
                                     rest[j['index']] @ ci @ bind[j['index']] for j in profile['joints']]
                    correspondence = float(np.linalg.norm(posed - rigid(target_frames, q64), axis=1).max())
                    D.need(correspondence <= .003 and float(posed[:, 1].min()) >= -2.,
                           'Keyed/readback source requires original full-mesh rigid.003 and floor-2')
                    controls = {}
                    for side in 'LR':
                        foot = rig.pose.bones['foot.' + side]
                        expected = Matrix(goal[foot.name]['world'])
                        xy = float(max(abs(foot.matrix[k][3] - expected[k][3]) for k in (0, 1)))
                        orientation = float(max(abs(foot.matrix[r][c] - expected[r][c]) for r in range(3) for c in range(3)))
                        upper, lower = [rig.pose.bones[n + '.' + side] for n in ('thigh', 'shin')]
                        links = [abs((lower.head - upper.head).length - guides[side]['upper_length_m']),
                                 abs((foot.head - lower.head).length - guides[side]['lower_length_m'])]
                        step = D.step(slot, tick, side)
                        intended = 0. if step['stance'] else length * step['lift'] * float(conv[1, 2]) * size
                        support = float(posed[side_indices[side], 1].min())
                        D.need(xy <= 2e-5 and orientation <= 2e-5 and max(links) <= 2e-5 and abs(support - intended) <= 2.,
                               'Keyed/readback fixed links/horizontal/orientation and whole-boot support2 required')
                        controls[side] = dict(horizontal_source_m=xy, orientation_matrix=orientation,
                                              link_errors_m=links, intended_support_world=intended, actual_support_world=support)
                    checked.append(dict(slot=slot, tick=tick, basis_error=basis_error,
                                        solved_to_actual_rigid_world=correspondence,
                                        actual_source_floor_world=float(posed[:, 1].min()), foot_controls=controls))
            D.need(len(checked) == 319, 'Complete319 source quarter readback required')
            return dict(label=label, rows=checked, source_quarters=319)
        def progress(fields):
            result.update(fields)
            save()
        result.update(WRITER.materialize(rig, profile, proof, source_goals, action_before, assets, out, source_readback, progress))
        D.need(D.inventory(D.PACKAGE) == before and D.inventory(D.STUDY) == source_before,
               'Parent source38/current43 must remain exact after private author')
        frozen(ready)
        result['all38_original_Actions_assets_current43_and_parent_source38_exact'] = True
        save()
        print(D.encode(dict(source41_author_source319_only_pass=True, report_sha256=D.sha(out / 'authoring.json'),
                            source_sha256=result['candidate_sha256'], decoded319_and_full1347_pending=True)).decode())
    except Exception:
        result['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
