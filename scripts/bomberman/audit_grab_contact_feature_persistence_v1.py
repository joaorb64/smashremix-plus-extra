"""Track one caught visible feature through recorded CapturePulled/held poses.

No new CPU, pose, cache, source or runtime execution. A native boolean hit, the
query centre, a nearest hurt-box point and a nearest visible-solid point are
different records. Only the last is selected once for a diagnostic rigid-point
track; none is claimed to be a native/authored contact point.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import study_owned_grab_raised_hold59_frame_v1 as FIT
from scripts.bomberman import audit_owned_grab46_rejections_v1 as QUERY

OWN, S, D, M, ROUTE = FIT.OWN, FIT.S, FIT.D, FIT.M, FIT.ROUTE
PLAN = Path(__file__).with_name('grab_contact_feature_persistence_plan_v1.json')
PLAN_SHA = '182f602c86313c2bbfbb9ce20327c59c21aaf3ee32dd26c3a3c71910fbafb140'
TICKS = (6, 7, 17, 18, 20)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def transform(matrix, point):
    return (matrix @ np.r_[point, 1.])[:3]


def selected_collision(actor):
    accepted = [e for e in actor['events'] if e['kind'] == 'geometry' and e.get('result') == 1]
    OWN.need(len(accepted) == 1 and accepted[0]['returned'] is True,
             'Unique closed actual accepted geometry token required')
    geometry = accepted[0]
    rectangles = [e for e in actor['events'] if e['kind'] == 'rectangle'
                  and geometry['id'] in e['ancestry'] and e.get('result') == 1]
    OWN.need(len(rectangles) == 1 and rectangles[0]['returned'] is True,
             'Unique closed descendant accepted rectangle required')
    rectangle = rectangles[0]
    h = bytes.fromhex(geometry['hurt_bytes'])
    OWN.need(len(h) == 0x2C and rectangle['operation'] == 2
             and rectangle['radius_word'].lower() == '0x41f00000'
             and h[0x14:0x20].hex() == rectangle['offset']
             and h[0x20:0x2C].hex() == rectangle['extent'],
             'Actual R30 op2/header-to-rectangle parameter binding differs')
    pointer = int.from_bytes(h[8:12], 'big')
    matrix = np.array(struct.unpack('>16f', bytes.fromhex(rectangle['matrix'])), dtype=np.float32).reshape(4, 4)
    offset, extent, scale = (QUERY.vector(rectangle[n]) for n in ('offset', 'extent', 'scale'))
    relative = QUERY.point(rectangle['current_position'], matrix, offset)
    local = QUERY.point(rectangle['current_position'], matrix, np.zeros(3, dtype=np.float32))
    radius = np.float32(30.)
    bounds = np.array([np.float32(extent[i] + np.float32(radius/scale[i])) for i in range(3)])
    OWN.need(np.isfinite(matrix).all() and np.all(scale > 0) and np.all(extent > 0)
             and np.all(abs(relative) <= bounds), 'Exact accepted native point/expanded-box replay differs')
    # The rectangle has no closest-point output. This is only a separately named
    # diagnostic projection onto its unexpanded proxy surface.
    proxy = np.clip(relative.astype(float), -extent.astype(float), extent.astype(float))
    inside = bool(np.all(abs(relative) <= extent))
    face = None
    if inside:
        face = int(np.argmin(extent.astype(float)-abs(relative.astype(float))))
        proxy[face] = float(extent[face]) * (1. if relative[face] >= 0 else -1.)
    proxy += offset
    inverse = D.affine(bytes.fromhex(rectangle['matrix']))
    collision_world = np.linalg.inv(inverse)
    OWN.need(np.isfinite(collision_world).all()
             and np.max(abs(collision_world @ inverse - np.eye(4))) <= 1e-9,
             'Finite invertible observed collision transform required')
    query_world = D.vec(bytes.fromhex(rectangle['current_position']))
    return dict(geometry=geometry, rectangle=rectangle, pointer=pointer,
        hurt_header=h, query_world=query_world, query_local=local.astype(float),
        proxy_local=proxy, collision_world=collision_world,
        metadata=dict(geometry_event=geometry['id'], rectangle_event=rectangle['id'], tick=geometry['tick'],
            attack=geometry['attack'], hurt=geometry['hurt'], hurt_DObj=pointer,
            hurt_header_joint_word=int.from_bytes(h[4:8], 'big'), hurt_header_RAW=h.hex(),
            native_result=1, native_operation=2, native_radius=30., native_point_output=False,
            actual_query_world=query_world.tolist(), actual_query_local_F32=local.astype(float).tolist(),
            actual_query_relative_offset_F32=relative.astype(float).tolist(),
            actual_offset=offset.astype(float).tolist(), actual_extent=extent.astype(float).tolist(),
            actual_scale=scale.astype(float).tolist(), expanded_bounds_F32=bounds.astype(float).tolist(),
            expanded_box_axis_margins=(bounds-abs(relative)).astype(float).tolist(),
            query_inside_unexpanded_proxy=inside,
            derived_nearest_proxy_surface_local=proxy.tolist(), derived_proxy_tie_face=face,
            proxy_selection='Euclidean local AABB projection; if inside, nearest face, first-axis tie. Not a native contact output.',
            collision_inverse_RAW=rectangle['matrix'], inverse_reassociation_budget=1e-9,
            query_F32_local_then_F64_inverse_roundtrip_error=float(np.linalg.norm(transform(collision_world, local)-query_world))))


def arm_workspace(pose, sprites, point):
    result = {}
    centres = {j:np.r_[c, 1.] for j,c,_pieces in sprites.parts}
    for name, shoulder, elbow, wrist in (('right_dominant',10,11,12), ('left_support',4,5,6)):
        world = pose[0]
        a, b, c = (world[j][:3,3] for j in (shoulder,elbow,wrist))
        palm = (world[wrist] @ centres[wrist])[:3]
        lengths = [float(np.linalg.norm(b-a)), float(np.linalg.norm(c-b))]
        wrist_offset = float(np.linalg.norm(palm-c))
        bound = sum(lengths)+wrist_offset
        distance = float(np.linalg.norm(point-a))
        result[name] = dict(shoulder=a.tolist(), elbow=b.tolist(), wrist=c.tolist(),
            visible_sprite_control=palm.tolist(), physical_link_lengths=lengths,
            wrist_to_visible_control_length=wrist_offset, absolute_free_reach_bound=bound,
            tracked_point_distance_from_frozen_shoulder=distance,
            frozen_shoulder_reach_shortfall=max(0.,distance-bound),
            tracked_point_minus_visible_control=(point-palm).tolist(),
            vertical_point_minus_control=float(point[1]-palm[1]),
            necessary_vertical_interval=[float(a[1]-bound),float(a[1]+bound)],
            vertical_only_reach_shortfall=max(0.,abs(float(point[1]-a[1]))-bound),
            not_a_full_IK_or_helmet_clearance_solution=True)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('capture','output'): p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root sole existing lease required')
    cap, out = OWN.chain(a.capture), OWN.chain(a.output, missing=True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own artifact output required')
    plan_raw = PLAN.read_bytes()
    OWN.need(sha(plan_raw) == PLAN_SHA, 'Exact caught-feature persistence plan required')
    plan = json.loads(plan_raw)
    watched = {ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({PLAN:PLAN_SHA, Path(__file__):sha(Path(__file__).read_bytes())})
    OWN.need(all(sha(f.read_bytes()) == h for f,h in watched.items()), 'Frozen native/source/cache/math readset differs')
    for folder in (cap, ROOT/'extra_characters/Bomberman', *(f.parent for f in watched)):
        OWN.need(not(out == folder or out.is_relative_to(folder) or folder.is_relative_to(out)), 'Output overlaps protected inputs')
    primary = (ROOT/plan['primary_collision']).read_text()
    for statement in ('dobj = damage_coll->joint;', 'parts->unk_dobjtrans_0x9C,',
                      'gmCollisionSetInvertMatrix(parts->unk_dobjtrans_0x9C, parts->mtx_translate);'):
        OWN.need(statement in primary, 'Pinned primary hurt-joint/inverse-local-coordinate contract differs')
    subject = S.BASE.SUBJECT.read_subject(cap, expected_rom_sha256=plan['ROM_sha256'], expected_symbols_sha256=plan['symbols_sha256'])
    watched.update({subject.rom_path:plan['ROM_sha256'], subject.symbols_path:plan['symbols_sha256']})
    protected = {}
    for name in ('inputs','parent-inputs','package','generated-src'):
        bound = 12000 if name == 'generated-src' else 2048
        protected[name] = dict(path=cap/name,bound=bound,sha256={n:sha(v) for n,v in OWN.SAFE.snapshot(cap/name,bound).items()})
    author = json.loads(FIT.AUTHOR.read_bytes())
    OWN.need(author['passed'] is True and author['source_saved'] is True and author['candidate_Actions'] == 59
             and author['source_Actions'] == 58 and author['source_RAW'] == protected['inputs']['sha256']
             and author['candidate_SHA256'] == FIT.SCENE_SHA and author['final_protection']['all_exact'] is True,
             'Actual accepted source59 authority required')
    raised = {float(r['tick']):r for r in author['quarter_rows']}
    old_source = json.loads(M.SOURCE.read_bytes())
    old_rows = {(r['slot'],float(r['tick'])):r for r in old_source['quarter_rows']}
    profile = json.loads((cap/'inputs/profile.json').read_bytes())
    baseline = json.loads((M.BASE.BASELINE/'grasp-pivot-design.json').read_bytes())
    out.mkdir()
    report = dict(schema='bomberman-actual-caught-feature-source59-workspace-audit-v1', passed=False,
        native_or_source_or_runtime_changed=False, new_native_CPU_calls=0, new_renders=0,
        native_boolean_is_not_contact_point=True, cases={}, baseline_full_C9_proofs=[],
        proposed_adaptive_attachment_or_source_pose_accepted=False)
    try:
        for case,kind in plan['cases'].items():
            folder = ROOT/f'artifacts/bomberman/owned-grab-step58-native-{case}-20261208-v1'
            control, actor = (json.loads((folder/n).read_bytes()) for n in ('lower-grab-control.json','actor.json'))
            OWN.need(control['passed'] is True and actor['passed'] is True
                     and OWN.encode(control['subject']) == OWN.encode(dict(subject.report)), 'Exact complete native subject required')
            contact = selected_collision(actor)
            pointer = contact['pointer']
            models = {role:M.STOCK.CACHE.meshes(M.BASE.BASELINE/case, subject, role,
                      baseline['cases'][case]['model_metadata'][role]) for role in ('owner','target')}
            counts, domain = S.domain(models, control['paired_pose_snapshots'])
            graph, graph_info = ROUTE.observed_graph(); graph._owned_descriptor_counts = counts
            records = [r for r in control['paired_pose_snapshots'] if r['tick'] in TICKS]
            OWN.need([r['tick'] for r in records] == list(TICKS), 'Exact five postGC captured/held observations required')
            slots = [[i for i,pointer_ in enumerate(r['actors']['target']['joint_slots32']) if pointer_ == pointer] for r in records]
            OWN.need(all(x == slots[0] for x in slots) and len(slots[0]) == 1 and slots[0][0] >= 4,
                     'Caught DObj must persist in one actual body slot without pointer reuse')
            game, draw = slots[0][0], slots[0][0]-4
            routes = [r['actors']['target']['dobjs'][str(pointer)] for r in control['paired_pose_snapshots']]
            OWN.need(all(n['address'] == pointer and n['directDL50'] == routes[0]['directDL50'] for n in routes)
                     and routes[0]['directDL50'] != 0, 'Caught rigid DObj observed DL route changed or is absent')
            result = dict(actual_kind=kind, actual_caught_game_slot=game, caught_draw_index=draw,
                native_collision=contact['metadata'], caught_route_directDL50=routes[0]['directDL50'],
                same_pointer_and_route_all_seven_snapshots=True, domain=domain, graph=graph_info, rows=[])
            report['cases'][case] = result
            hand = contact['geometry']['actual_hand16']
            hand_world = D.affine(bytes.fromhex(hand['parts_transform'])[0x50:0x90])
            centres = {j:c for j,c,_pieces in models['owner'][1].parts}
            OWN.need(12 in centres and int(hand['DObj'],16) == records[0]['actors']['owner']['joint_slots32'][16],
                     'Actual original R30 hand16 and visible-control descriptor12 identity differ')
            result['preCapture_query_vs_visible_control'] = dict(actual_hand16=int(hand['DObj'],16),
                actual_native_query=contact['query_world'].tolist(),
                derived_visible_sprite_control=transform(hand_world,centres[12]).tolist(),
                distance=float(np.linalg.norm(transform(hand_world,centres[12])-contact['query_world'])),
                glyph_alpha_or_closed_palm_proof=False)
            selected_local = None
            for row in records:
                states = row['actors']; poses, worlds, details = {}, {}, {}
                for role, (_body,_sprites,fighter,_meta) in models.items():
                    poses[role],worlds[role],details[role] = ROUTE.observed_pose(graph,states[role],fighter)
                target_geo, target_tri, features = S.solid(models['target'][0],poses['target'],details['target']['selected_model_parts'])
                owned = np.array([f['draw_joint'] == draw for f in features])
                OWN.need(owned.any() and pointer in worlds['target'], 'Caught observed draw route has no solid triangles')
                joint_world = worlds['target'][pointer]
                local_tri = np.c_[target_tri[owned].reshape(-1,3),np.ones(int(owned.sum())*3)] @ np.linalg.inv(joint_world).T
                local_tri = local_tri[:,:3].reshape(-1,3,3)
                if selected_local is None:
                    collision_tri = (np.c_[local_tri.reshape(-1,3),np.ones(local_tri.size//3)] @ contact['collision_world'].T)[:,:3].reshape(-1,3,3)
                    distances = S.SURFACE.point_triangles(contact['query_world'],collision_tri)
                    at = int(np.argmin(distances))
                    closest = S.closest_point(contact['query_world'],collision_tri[at])
                    selected_local = transform(np.linalg.inv(contact['collision_world']),closest)
                    original_local_tri = local_tri.copy()
                    result['derived_visible_feature'] = dict(selection='One nearest point on actual caught-DObj rigid solid route, reconstructed at the recorded collision transform; no feature reselected later.',
                        native_or_authored_contact_point=False, selected_once_before_capture=True,
                        caught_solid_triangles=int(owned.sum()), caught_triangle_index=at,
                        local_point=selected_local.tolist(), preCapture_world_point=closest.tolist(),
                        preCapture_distance_to_actual_query=float(math.sqrt(max(0.,distances[at]))),
                        observed_collision_inverse_to_F64_world_reconstruction=True,
                        material_alpha_or_GPU_contact_proof=False)
                OWN.need(local_tri.shape == original_local_tri.shape and np.max(abs(local_tri-original_local_tri)) <= 1e-9,
                         'Tracked rigid caught-solid coordinates changed')
                points = {name:transform(joint_world,local) for name,local in
                          (('actual_query_centre_local_track',contact['query_local']),
                           ('derived_proxy_surface_track',contact['proxy_local']),
                           ('derived_visible_solid_feature_track',selected_local))}
                slot,clock = S.BASE.source_role(states['owner']); old = old_rows[slot,float(clock)]
                source_row = raised[float(clock)]
                prefix = poses['owner'][0][0] @ np.linalg.inv(np.array(old['world'])[0])
                OWN.need(np.array_equal(np.array(old['world'])[0],np.array(source_row['world'])[0]), 'Source59 root context changed')
                source_pose = FIT.POSE.pose(source_row,profile,prefix)
                workspaces = {name:arm_workspace(source_pose,models['owner'][1],point) for name,point in points.items()}
                point = points['derived_visible_solid_feature_track']
                palm = np.array(workspaces['derived_visible_solid_feature_track']['right_dominant']['visible_sprite_control'])
                delta = palm-point; delta[1] = 0.
                host_target = target_tri+delta
                source_head = FIT.source_owned(source_row,prefix,8)
                source_torso = FIT.source_owned(source_row,prefix,2)
                OWN.need(source_head.shape == (88,3,3) and len(source_torso) > 0, 'Full actual source59 helmet/torso required')
                major = np.array([f['draw_joint'] in plan['distinct_body_draw_joints'][case] for f in features])
                snapshots = M.BASE.SELECT.select_direct(control['capture_alignment_snapshots'],row['tick'],
                    {e['id']:e for e in actor['events']},[])
                snap = snapshots[0]
                report['baseline_full_C9_proofs'].append(D.validate_frame(snap))
                current_frame = bytes.fromhex(snap['matrix_after_actual_C9A38_RAW'])
                baseline_equation = S.alignment_from_actual_matrix(current_frame,bytes.fromhex(snap['victim_neighbor_RAW']),bytes.fromhex(snap['victim_TopN_RAW']))
                predicted_frame = M.raw_frame(current_frame,D.affine(current_frame)[:3,3]+delta)
                native_equation = S.alignment_from_actual_matrix(predicted_frame,bytes.fromhex(snap['victim_neighbor_RAW']),bytes.fromhex(snap['victim_TopN_RAW']))
                root = worlds['target'][states['target']['TopN']][:3,3]
                wanted = root+delta
                result['rows'].append(dict(tick=row['tick'],source_clock=clock, owner_status=states['owner']['status'],
                    target_status=states['target']['status'],target_motion=states['target']['motion'],
                    actual_target_TopN_rotation_RAW=states['target']['dobjs'][str(states['target']['TopN'])]['rotate'],
                    inherited_t18_order_kept_actual=row['tick']==18, caught_DObj=pointer,
                    caught_joint_world=joint_world.tolist(), points={n:p.tolist() for n,p in points.items()},
                    source59_arm_workspace=workspaces,
                    derived_dominant_only_XZ_coincidence=dict(not_a_selected_runtime_rule_or_source_pose=True,
                        rule='Translate target X/Z only so this once-selected caught visible feature coincides with source59 dominant sprite control in X/Z; actual Y/rotations untouched.',
                        root_delta=delta.tolist(), vertical_contact_residual=float(point[1]-palm[1]),
                        support_control_to_shifted_feature=(np.array(workspaces['derived_visible_solid_feature_track']['left_support']['visible_sprite_control'])-(point+delta)).tolist(),
                        same_native_C9_linear_words=True, proposed_C9_RAW=predicted_frame.hex(),
                        baseline_exact_existing_F32_position_equation=baseline_equation,
                        baseline_F32_XZ_to_postGC_root_difference=(np.array(baseline_equation['transformed_point'])[[0,2]]-root[[0,2]]).tolist(),
                        exact_existing_F32_position_equation=native_equation,
                        F32_XZ_rounding_error=(np.array(native_equation['transformed_point'])[[0,2]]-wanted[[0,2]]).tolist(),
                        source_helmet88_vs_shifted_target=S.SURFACE.surfaces(source_head,host_target),
                        source_torso_vs_shifted_target_major=S.SURFACE.surfaces(source_torso,host_target[major])),
                    target_local_point_was_not_reselected=True, no_actual_pose_or_RDRAM_change=True))
            result['visible_feature_world_height_range']=[min(r['points']['derived_visible_solid_feature_track'][1] for r in result['rows']),max(r['points']['derived_visible_solid_feature_track'][1] for r in result['rows'])]
        OWN.need(len(report['baseline_full_C9_proofs']) == 15, 'Exactly fifteen selected native carrier/frame proofs required')
        report.update(passed=True, limits=[
            'This is a cached-operand/CPU-geometry audit. It runs no CPU, native capture, source authoring, render, cache update or actor write.',
            'Actual native rectangle acceptance is boolean and uses an axis-expanded box. It provides no unique contact point or mesh-surface output.',
            'Nearest proxy and visible-solid feature points are explicitly derived diagnostics; their identity is not stored by the native capture ABI or claimed authored.',
            'The closest visible point uses the actual caught rigid draw route and recorded inverse-local collision transform. It is not material-alpha/GPU proof.',
            'The point is selected once, then transported with its same observed DObj. No per-kind offset or later closest-point reselection is used.',
            'Arm limits are necessary frozen-shoulder/free-reach and vertical bounds, not solved IK or a visually approved source hold.',
            'Hypothetical dominant-only X/Z coincidence is only a derived diagnostic. It retains native Y/Euler, labels t18 separately, and does not authorize an adaptive rule or new source pose.',
            'Support-hand contact, full Pull trajectory, native callback persistence/ordering, throw entries, actual encoded/native geometry and adoption remain unqualified.'])
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        primary_failure=sys.exc_info()[0] is not None;checks,errors={},{}
        for f,h in watched.items():
            try:checks[str(f)]=sha(f.read_bytes())==h
            except BaseException:checks[str(f)]=False;errors[str(f)]=traceback.format_exc()
        for name,g in protected.items():
            try:checks[str(g['path'])]={n:sha(v) for n,v in OWN.SAFE.snapshot(g['path'],g['bound']).items()}==g['sha256']
            except BaseException:checks[str(g['path'])]=False;errors[str(g['path'])]=traceback.format_exc()
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values()) and not errors)
        report['passed']=report['passed'] and report['final_protection']['all_exact']
        (out/'contact-feature-persistence.json').write_bytes(OWN.encode(M.json_safe(report)))
        if not primary_failure:OWN.need(report['passed'],'Protected contact persistence audit failed')
    print(json.dumps(dict(passed=report['passed'],cases=len(report['cases']),actual_native_rerun=False,source_or_runtime_accepted=False)))


if __name__ == '__main__':
    main()
