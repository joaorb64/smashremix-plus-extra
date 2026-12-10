"""Private94 V5: measured vertical pelvis support outside unchanged tackle9..25.

Regenerates the V4 acting from canonical92 in a private module, then derives
nonnegative runtime-Y pelvis lifts from actual source boot geometry. No old
Action, rig, asset, serializer, Root/TopN, physics or native result is changed.
"""
from __future__ import annotations
import ast
import base64
import hashlib
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz.boot_envelope_v5 import solve

BASE = ROOT / 'scripts/blitz/author_tackle_joins_v4.py'
BASE_SHA = 'd9a46f6f04eb28a7d8ac12f7dbafaf8307096ff5dac54d7de7f56dc4b816db1c'
SCHEMA = 'blitz-private-owned92-plus-two-supported-tackle-join-Actions-study-v6'
SOURCE_MAPPING_EPS = .01  # The existing source endpoint geometry budget.
REFERENCE_PACKET_SHA = {
    'DSP_GROUND': '3c81b84fce5091f23dfe53dee1f641ed136bd0beeaadee7238e8db6e39905377',
    'DSP_AIR': 'af75000183624535d1af5120342f100300359df039ff70a6e4a19209b35d4bf4',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pelvis_axis(profile, rig, name):
    """Inverse of the actual local-location → armature → runtime translation."""
    pb = rig.pose.bones[name]; bone = pb.bone
    need(bone.use_local_location and bone.use_inherit_rotation
         and bone.inherit_scale == 'FULL' and not pb.constraints,
         'The measured local-location/full-inheritance pelvis contract differs')
    conversion = Matrix(profile['authoring_to_runtime']).to_3x3()
    ev = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    if pb.parent:
        parent = ev.pose.bones[pb.parent.name]
        local_to_armature = (parent.matrix.to_3x3()
            @ rig.data.bones[pb.parent.name].matrix_local.to_3x3().inverted()
            @ bone.matrix_local.to_3x3())
    else:
        local_to_armature = bone.matrix_local.to_3x3()
    native_from_location = conversion @ local_to_armature
    axis = native_from_location.inverted() @ Vector((0., 1., 0.))
    need((native_from_location @ axis - Vector((0., 1., 0.))).length <= 1e-6,
         'Actual pelvis location basis cannot represent pure runtime vertical translation')
    return axis, native_from_location


def support_lift(profile, rig, action, slot, H, O, plans):
    need(1 in profile['authoring']['translation_joints'] and profile['joints'][1]['name'] == 'pelvis',
         'Actual permitted pelvis1 translation required')
    pelvis = profile['joints'][1]['name']
    triangles = [tr for tr in H.collect_triangles(profile, rig) if not tr.get('role')]
    boots = {j['index'] for j in profile['joints']
             if j['name'] in ('ankle.L', 'foot.L', 'ankle.R', 'foot.R')}
    need(len(boots) == 4 and triangles, 'Complete actual boot/body geometry required')
    for tr in triangles:
        ancestors = []; at = tr['joint']
        while at is not None:
            ancestors.append(at); at = profile['joints'][at]['parent']
        need(1 in ancestors, 'Body geometry does not inherit the selected pelvis translation')

    def measure(t):
        channels = H.sample(rig, action, t); worlds = H.worlds(profile, rig)
        points = []; sole = []
        for tr in triangles:
            for p in tr['vertices']:
                v = worlds[tr['joint']] @ Vector(p); points.append(v.copy())
                if tr['joint'] in boots:
                    sole.append(v.y)
        return channels, worlds, points, min(sole)

    original = {}; first_axis = first_basis = None
    for n in range(185):
        t = n / 4
        original[t] = measure(t)
        axis, basis = pelvis_axis(profile, rig, pelvis)
        if first_axis is None:
            first_axis, first_basis = axis.copy(), basis.copy()
        need(max(abs(basis[r][c] - first_basis[r][c]) for r in range(3) for c in range(3)) <= 1e-6,
             'Pelvis parent basis changes across this take; constant vertical channel map is unsupported')
    # Regenerate the unchanged pre-lift V4 pose through the REAL locked writer.
    # No temporary Action, packet splice, ignored artifact, or serializer change.
    from scripts.blitz_humanoid.export_animation import export_action
    control = H.context(rig); action_record = H.action_record(action)
    try:
        reference_raw, reference_export = export_action(profile, rig, action, loop=False, start=0, end=46)
    finally:
        H.restore(rig, control)
    need(O.sha(reference_raw) == REFERENCE_PACKET_SHA[slot]
         and H.canonical(H.action_record(action)) == H.canonical(action_record),
         'Fresh pre-lift native reference does not reproduce the retained V4 packet')
    lifts = {t: 0. for t in range(47)}; desired = {}; windows = []
    for first, last in ((0, 9), (25, 45)):
        rows = {n / 4: original[n / 4][3] for n in range(first * 4, last * 4 + 1)}
        keys, predictions = solve(rows, first, last); lifts.update(keys)
        desired.update({r['tick']: r for r in predictions})
        windows.append(dict(first=first, last=last, endpoint_boot_minima=[rows[first], rows[last]],
                            integer_lifts=keys, analytically_predicted_quarters=predictions))
    need(all(lifts[t] == 0 for t in (0, 9, *range(10, 26), 45, 46)),
         'Active or endpoint pelvis lift is nonzero')
    plan = dict(policy='Smooth endpoint-minimum envelope; nonnegative quarter-constrained integer linear pelvis-Y lift',
        source_mapping_budget_model_units=SOURCE_MAPPING_EPS, windows=windows,
        pelvis=pelvis, pelvis_index=1, actual_parent_basis=[list(r) for r in first_basis],
        source_location_axis_per_runtime_Y=list(first_axis),
        maximum_runtime_model_lift=max(lifts.values()), corrected_quarters=[],
        reference_packet_RAW_base64=base64.b64encode(reference_raw).decode('ascii'),
        reference_packet_sha256=O.sha(reference_raw), reference_export=reference_export,
        other_channels_RAW_exact=True, root_world_matrix_exact=True,
        native_physics_or_TopN_changed=False)
    plans[slot] = plan
    for t, amount in lifts.items():
        if amount == 0:
            continue
        H.sample(rig, action, t)
        b = rig.pose.bones[pelvis]
        b.location = b.location + first_axis * amount
        b.keyframe_insert('location', frame=t, group=pelvis)
    # Only source pelvis translation outside the active span is re-keyed.
    for curve in H._curves(action):
        if curve.data_path == 'pose.bones["' + pelvis + '"].location':
            for key in curve.keyframe_points:
                if key.co.x < 9 or key.co.x >= 25:
                    key.interpolation = 'LINEAR'
    for n in range(185):
        t = n / 4; channels, worlds, points, bottom = measure(t)
        before, before_worlds, before_points, _ = original[t]
        for name in before:
            for component in range(3):
                if name == pelvis and component == 0:
                    continue
                need(tuple(channels[name][component]) == tuple(before[name][component]),
                     'A non-pelvis-location source channel changed')
        need(list(worlds[0]) == list(before_worlds[0]), 'Immutable Root matrix changed')
        if 9 <= t <= 25 or t in (0, 45, 46):
            need(tuple(channels[pelvis][0]) == tuple(before[pelvis][0]),
                 'Pinned active/endpoint source translation changed')
        i = min(45, math.floor(t)); u = t - i
        expected_lift = (1 - u) * lifts[i] + u * lifts[i + 1]
        expected_delta = Vector((0., expected_lift, 0.))
        residual = max((q - p - expected_delta).length for p, q in zip(before_points, points))
        need(residual <= SOURCE_MAPPING_EPS, 'Actual whole-body transport differs from measured vertical pelvis lift')
        if t in desired:
            row = desired[t]
            observed = dict(tick=t, original_boot_Y=original[t][3], envelope_Y=row['envelope_Y'],
                actual_source_boot_Y=bottom, analytic_lift_Y=expected_lift,
                whole_body_vertical_transport_residual=residual)
            plan['corrected_quarters'].append(observed)
            need(bottom + SOURCE_MAPPING_EPS >= row['envelope_Y'],
                 'Source boot minimum falls below its measured smooth envelope')
    return plan


def check_samples(samples, plans, report, output, H, O, active_geometry):
    checks = {}; report['source_and_decoded_boot_envelope_checks'] = checks
    report['whole_clip_body_error_is_separate_diagnostic_debt'] = True
    profile = samples['profile']
    geometry = [tr for tr in samples['geometry'] if not tr.get('role')]
    for slot, plan in plans.items():
        expected = {r['tick']: r['envelope_Y'] for r in plan['corrected_quarters']}
        lifts = {r['tick']: r['analytic_lift_Y'] for r in plan['corrected_quarters']}
        reference_raw = base64.b64decode(plan['reference_packet_RAW_base64'], validate=True)
        O.need(O.sha(reference_raw) == REFERENCE_PACKET_SHA[slot], 'Pre-lift native reference differs')
        reference = H.decode_tracks(reference_raw, 26)
        rows = []; scale = active_geometry[slot]['native_uniform_scale']
        candidate_rows = samples['candidate'][slot]['rows']
        # Each old/new absolute translation quantizer has <=1/8 unit error per
        # local axis. Their ADDED-displacement difference is <=1/4 per axis.
        # With the checked identity parent linear map, its Euclidean bound is
        # sqrt(3)/4, plus the existing .01 source/FK transport budget.
        quantization_bound = math.sqrt(3) / 4
        added_budget_model = quantization_bound + SOURCE_MAPPING_EPS
        before_worlds = {}; after_worlds = {}
        for row in candidate_rows:
            t = row['tick']; before = H.decoded_worlds(profile, reference, t)
            after = [Matrix(m) for m in row['decoded_worlds']]
            O.need(max(abs(before[0][r][c] - float(r == c)) for r in range(3) for c in range(3)) <= 1e-6
                   and max(abs(after[0][r][c] - float(r == c)) for r in range(3) for c in range(3)) <= 1e-6,
                   'Native parent linear map is not the measured identity domain')
            before_worlds[t], after_worlds[t] = before, after
        # Full-body source/decoded error is measured and reported, not forced
        # below an all-clip two-unit requirement that V4 never earned.
        outside = [r for r in candidate_rows if r['tick'] < 9 or r['tick'] > 25]
        worst_row = max(outside, key=lambda r: r['source_to_decoded_packed_vertex_error'])
        worst = None; worst_error = -1.
        source_worlds = [Matrix(m) for m in worst_row['source_worlds']]
        for ti, tr in enumerate(samples['geometry']):
            if tr.get('role'):
                continue
            j = tr['joint']
            for corner, (source_vertex, native_vertex) in enumerate(zip(tr['vertices'], tr['native_vertices'])):
                p = source_worlds[j] @ Vector(source_vertex)
                q = after_worlds[worst_row['tick']][j] @ Vector(native_vertex)
                error = (q - p).length
                if error > worst_error:
                    worst_error = error
                    worst = dict(tick=worst_row['tick'], triangle=ti, joint=profile['joints'][j]['name'],
                        joint_index=j, corner=corner, source=list(p), decoded=list(q), vector=list(q-p))
        for row in samples['candidate'][slot]['rows']:
            t = row['tick']
            if t not in expected:
                continue
            want_delta = Vector((0., lifts[t], 0.)); added_error = 0.
            for tr in geometry:
                j = tr['joint']
                for v in tr['native_vertices']:
                    v = Vector(v)
                    actual_delta = after_worlds[t][j] @ v - before_worlds[t][j] @ v
                    added_error = max(added_error, (actual_delta - want_delta).length)
            rows.append(dict(tick=t, envelope_model_Y=expected[t],
                source_boot_model_Y=row['lowest_boot_source'], decoded_boot_model_Y=row['lowest_boot_decoded'],
                source_envelope_deficit=max(0., expected[t] - row['lowest_boot_source']),
                decoded_envelope_deficit_derived_world=max(0., expected[t] - row['lowest_boot_decoded']) * scale,
                source_to_packed_geometry_derived_world=row['source_to_decoded_packed_vertex_error'] * scale,
                added_vertical_transport_error_derived_world=added_error*scale))
        checks[slot] = dict(rows=rows, native_uniform_scale=scale,
            maximum_source_deficit=max(r['source_envelope_deficit'] for r in rows),
            maximum_decoded_envelope_deficit_derived_world=max(r['decoded_envelope_deficit_derived_world'] for r in rows),
            maximum_source_to_packed_geometry_derived_world=max(r['source_to_packed_geometry_derived_world'] for r in rows),
            maximum_added_vertical_transport_error_derived_world=max(r['added_vertical_transport_error_derived_world'] for r in rows),
            added_transport_budget_derived_world=added_budget_model*scale,
            added_transport_budget_derivation=dict(two_absolute_translation_quantizers_per_axis=.25,
                Euclidean_model_bound=quantization_bound, existing_source_FK_budget=SOURCE_MAPPING_EPS,
                actual_parent_linear_identity=True),
            outside_active_full_body_debt=dict(maximum_model_error=worst_error,
                maximum_derived_world_magnitude=worst_error*scale,worst=worst,
                diagnostic_only=True,all_clip_two_unit_acceptance_claim=False),
            source_budget_model=SOURCE_MAPPING_EPS, decoded_boot_envelope_budget_derived_world=2.)
    (output / 'boot-envelope.json').write_bytes(H.canonical(dict(authoring=plans, saved_source_and_decoded=checks)) + b'\n')
    for check in checks.values():
        O.need(check['maximum_source_deficit'] <= SOURCE_MAPPING_EPS,
               'Saved/reloaded source violates the measured boot envelope')
        O.need(check['maximum_decoded_envelope_deficit_derived_world'] <= 2,
               'Decoded boot support exceeds the requested two-unit world envelope budget')
        O.need(check['maximum_added_vertical_transport_error_derived_world']
               <= check['added_transport_budget_derived_world'],
               'Added vertical transport exceeds the derived quantization/source-FK bound')
    samples['boot_envelope'] = checks


class Supported(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(schema=0, prefix=0, support_call=0, samples_check=0, report=0)

    def visit_Constant(self, node):
        mapping = {'blitz-private-owned92-plus-two-tackle-join-Actions-study-v4': (SCHEMA, 'schema'),
                   'BLITZ_TACKLE_JOIN_V4_': ('BLITZ_TACKLE_JOIN_V6_', 'prefix')}
        if isinstance(node.value, str) and node.value in mapping:
            node.value, key = mapping[node.value]; self.hits[key] += 1
        return node

    def visit_Call(self, node):
        node = self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id == 'dict':
            keys = {k.arg for k in node.keywords}
            if {'schema', 'passed', 'source_saved', 'native_new_candidate_accepted', 'parent_owned_profile_sha256'} <= keys:
                node.keywords.append(ast.keyword(arg='boot_envelope_authoring', value=ast.Name(id='_plans', ctx=ast.Load())))
                self.hits['report'] += 1
        return node

    def visit_Expr(self, node):
        node = self.generic_visit(node)
        target = ast.parse('H.validate_rig(profile, rig, new)').body[0]
        if ast.dump(node) == ast.dump(target):
            self.hits['support_call'] += 1
            return ast.parse('_support_lift(profile, rig, new, slot, H, O, _plans)').body + [node]
        call = node.value
        if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == 'write_bytes'
                and ast.dump(call.func.value) == ast.dump(ast.parse("a.output/'pose-samples.json'", mode='eval').body)):
            self.hits['samples_check'] += 1
            return ast.parse('_check_samples(samples, _plans, report, a.output, H, O, active_geometry)').body + [node]
        return node


def main():
    raw = BASE.read_bytes(); need(hashlib.sha256(raw).hexdigest() == BASE_SHA, 'Frozen V4 author differs')
    adapter = Supported(); tree = adapter.visit(ast.parse(raw))
    need(adapter.hits == dict(schema=1, prefix=1, support_call=1, samples_check=1, report=1),
         'Frozen V4 author source shape differs: ' + repr(adapter.hits))
    ns = dict(__name__='_blitz_tackle_support_author_v5', __file__=str(Path(__file__).absolute()),
              _plans={}, _support_lift=support_lift, _check_samples=check_samples)
    exec(compile(ast.fix_missing_locations(tree), str(BASE) + '::<source-pelvis-envelope-only>', 'exec'), ns)
    try:
        ns['main']()
    finally:
        need(BASE.read_bytes() == raw, 'Frozen V4 author changed')


if __name__ == '__main__':
    main()
