"""One SAME donor-frame hypothesis with both native-implied consequences.

The original XZ-only study remains immutable. This private adapter changes only
the target-root consequence: native EDA0C rotation plus native X/Z, followed by
the already-observed t18 last writer. No source, actor, or native result changes.
"""
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import study_owned_grab_step58_hold_frame_v1 as BASE

BASE_SHA = '53638640620f26f7146c762d50c3b96d19193224e6153f0cf4d474a918809e75'
REPLAY = ROOT / 'artifacts/bomberman/owned-grab-step58-native-frame-rotation-20261208-v1/native-frame-rotation.json'
REPLAY_SHA = '97fbdb54340342edc7d4084510600ab7ef6cdcfa1269d33de0e1df1603cfa6ed'
REPLAY_PLAN = ROOT / 'scripts/bomberman/grab_step58_native_frame_rotation_plan_v1.json'
REPLAY_PLAN_SHA = 'd191cc86de54964e6e4265a02ea8c84c2c33e71f61ca9219de8fffb9e2cf9470'
POSITION = ROOT / 'artifacts/bomberman/owned-grab-step58-hold-frame-host-study-20261208-v1/hold-frame-study.json'
POSITION_SHA = 'dff2a7dd24cfd378132d1d8c13d67766b8f8c05d9ebb0da51f3df3224e390269'
RESET_PC, RESET_WORD = 0x800E7198, 0xE5CA0034
OWN, D, S = BASE.OWN, BASE.D, BASE.S


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def dump(tree):
    return ast.dump(tree, include_attributes=False)


def transport_pose(pose, old_root, new_root):
    """Root-only affine transport; every body local and physical scale retained."""
    old_root, new_root = np.asarray(old_root), np.asarray(new_root)
    OWN.need(old_root.shape == new_root.shape == (4, 4) and
             np.isfinite(old_root).all() and np.isfinite(new_root).all(), 'Finite complete root affines required')
    delta = new_root @ np.linalg.inv(old_root)
    OWN.need(np.max(abs(delta[:3, :3].T @ delta[:3, :3] - np.eye(3))) < 2e-12,
             'Derived root transport changed physical scale/shear')
    world, scales = pose
    changed = np.array([delta @ matrix for matrix in world])
    relative_error = max(float(np.max(abs(np.linalg.inv(new_root) @ after -
                                            np.linalg.inv(old_root) @ before)))
                         for before, after in zip(world, changed))
    OWN.need(relative_error < 1e-9 and np.isfinite(changed).all(), 'Non-root local pose changed in transport')
    return (changed, scales.copy()), dict(root_relative_F64_matrix_error=relative_error,
                                         all_physical_scale_channels_exact=True,
                                         only_TopN_XZ_and_derived_rotation_changed=True)


def evidence():
    watched = {Path(BASE.__file__): BASE_SHA, REPLAY: REPLAY_SHA,
               REPLAY_PLAN: REPLAY_PLAN_SHA, POSITION: POSITION_SHA,
               Path(__file__): sha(Path(__file__).read_bytes())}
    OWN.need(all(sha(p.read_bytes()) == h for p, h in watched.items()), 'Exact original/replay evidence required')
    replay, original, plan = (json.loads(p.read_bytes()) for p in (REPLAY, POSITION, REPLAY_PLAN))
    OWN.need(replay['passed'] is True and replay['final_protection']['all_exact'] is True and
             len(replay['baseline_rows']) == 46 and len(replay['paired_output_joins']) == 15,
             'Complete actual native frame-to-Euler replay required')
    OWN.need(original['passed'] is True and original['victim_all_rotations_facing_and_Y_frozen'] is True,
             'Original position-only isolation study must remain distinct')
    for key in ('input_sha256', 'helper_sha256'):
        watched.update({ROOT / n: h for n, h in plan[key].items()})
    OWN.need(all(sha(p.read_bytes()) == h for p, h in watched.items()), 'Native replay readset changed')
    implied = {(r['case'], r['tick']): r for r in replay['donor_matrix_consequences']}
    positions = {(case, r['tick']): r for case, c in original['cases'].items() for r in c['rows']}
    joins = {(r['case'], r['tick']): r for r in replay['paired_output_joins']}
    OWN.need(len(implied) == len(positions) == len(joins) == 15, 'Exact three-case/five-carrier domain required')
    return watched, implied, positions, joins


def native_consequence(case, row, models, states, poses, worlds, candidate_raw,
                       candidate_root, implied, positions, joins):
    key = (case, row['tick'])
    stored, native, join = positions[key], implied[key]['native_implied_rotation'], joins[key]
    OWN.need(candidate_raw.hex() == stored['proposed_C9_input_RAW'],
             'The one donor/reference/anchor hypothesis changed')
    OWN.need(native['original_native_math_executed'] is True and native['traps_used'] is False,
             'Rotation must come from the actual untrapped compiled consumer')
    target = states['target']; node = target['dobjs'][str(target['TopN'])]
    current_raw = node['rotate']; direct_raw = native['rotation_RAW']
    # This is the observed independent final writer, not a manually chosen yaw.
    later_reset = join['later_native_172_reset_separate']
    final_raw = current_raw if later_reset else direct_raw
    OWN.need(later_reset == (row['tick'] == 18 and case in ('DK', 'Kirby')),
             'Unexpected inherited status-reset/order domain')
    if row['tick'] == 18:
        OWN.need(join['actual_postGC_rotation_RAW'] == current_raw and
                 (later_reset or case == 'mirror' and join['operand_selection'][0]['nested_rotation_only_snapshots']),
                 'Actual reset or nested mirror realignment hook order is missing')
    old_root = worlds['target'][target['TopN']]
    t, r, scale = (D.vec(bytes.fromhex(node[n])) for n in ('translate', 'rotate', 'scale'))
    OWN.need(np.array_equal(old_root, D.local(t, r, scale)), 'Observed actual TopN affine differs from its raw TRS')
    new_root = D.local(candidate_root, D.vec(bytes.fromhex(final_raw)), scale)
    OWN.need(candidate_root[1] == t[1], 'Native ground Y must remain actual')
    changed_pose, proof = transport_pose(poses['target'], old_root, new_root)
    # Preserve the actual observed compiled model-part route at every sample.
    graph, _info = BASE.ROUTE.observed_graph()
    graph._owned_descriptor_counts = {models['target'][3]['model_id']: len(models['target'][2].details['hi']['joints'])}
    _old_pose, _world, details = BASE.ROUTE.observed_pose(graph, target, models['target'][2])
    geometry, triangles, _metadata = S.solid(models['target'][0], changed_pose, details['selected_model_parts'])
    return changed_pose, triangles, geometry, dict(
        native_direct_EDA0C_rotation_RAW=direct_raw, final_derived_rotation_RAW=final_raw,
        actual_baseline_rotation_RAW=current_raw, native_position_equation_input_RAW=candidate_raw.hex(),
        later_native_status_reset_is_final_writer=later_reset,
        mirror_t18_native_package_realigns_after_reset=row['tick'] == 18 and case == 'mirror',
        victim_ground_Y_and_all_nonTopN_local_TRS_retained=True,
        predicted_same_native_callback_order_not_fresh_actor_execution=True, transport=proof)


def prepare():
    watched, implied, positions, joins = evidence()
    raw = Path(BASE.__file__).read_bytes(); tree = ast.parse(raw)
    # Exact statement-level replacements leave donor/reference/frame generation,
    # source protection, compiled graph routing and all surface math unchanged.
    replacements = {
        "changed_target=triangles['target']+delta":
            "cf_pose,changed_target,candidate_target_geometry,cf_detail=_CONSEQUENCE(case,row,models,states,poses,worlds,candidate_raw,candidate_root)",
        "glyphs[view]=(owner_glyphs,target_glyphs)":
            "glyphs[view]=(owner_glyphs,target_glyphs,models['target'][1].geometry(cf_pose,yaw) if models['target'][1] else [])",
        "candidate_geo=geometry['owner']+shift_geometry(geometry['target'],delta)":
            "candidate_geo=geometry['owner']+candidate_target_geometry",
        "own_glyph,target_glyph=glyphs[view]":
            "own_glyph,target_glyph,cf_target_glyph=glyphs[view]",
        "geometries.extend((actual+own_glyph+target_glyph,changed+own_glyph+shift_geometry(target_glyph,delta)))":
            "geometries.extend((actual+own_glyph+target_glyph,changed+own_glyph+cf_target_glyph))",
    }
    patterns = {dump(ast.parse(old).body[0]): (old, ast.parse(new).body[0]) for old, new in replacements.items()}
    counts = {old: 0 for old in replacements}
    counts.update(main_guard=0, watched=0, record=0, initial_report=0, limit=0, schema=0, label=0, metric=0)

    class Adapt(ast.NodeTransformer):
        def visit(self, node):
            found = patterns.get(dump(node))
            if found:
                old, replacement = found; counts[old] += 1
                return ast.copy_location(ast.parse(ast.unparse(replacement)).body[0], node)
            return super().visit(node)

        def visit_If(self, node):
            if dump(node.test) == dump(ast.parse("__name__=='__main__'", mode='eval').body):
                counts['main_guard'] += 1; return None
            return self.generic_visit(node)

        def visit_Assign(self, node):
            self.generic_visit(node)
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'watched':
                counts['watched'] += 1
                return [node, ast.parse('watched.update(_EXTRA_WATCHED)').body[0]]
            return node

        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id == 'dict':
                names = {k.arg for k in node.keywords}
                if 'candidate_full_capture_frame' in names:
                    counts['record'] += 1
                    node.keywords.append(ast.keyword(arg='native_Euler_and_last_writer', value=ast.Name(id='cf_detail', ctx=ast.Load())))
                    for k in node.keywords:
                        if k.arg == 'candidate_rotation_used_in_position_equation_only': k.value = ast.Constant(False)
                        if k.arg == 'actual_victim_rotation_RAW_unchanged': k.arg = 'actual_baseline_victim_rotation_RAW'
                        if k.arg == 't18_orientation_and_hook_not_simulated': k.arg = 't18_native_last_writer_order_explicit'
                        if k.arg == 'actual_helmet_vs_XZ_only_target':
                            counts['metric'] += 1; k.arg = 'actual_helmet_vs_native_consequence_target'
                if 'victim_all_rotations_facing_and_Y_frozen' in names:
                    counts['initial_report'] += 1
                    for k in node.keywords:
                        if k.arg == 'victim_all_rotations_facing_and_Y_frozen': k.arg = 'victim_ground_Y_frozen'
                    node.keywords.append(ast.keyword(arg='native_rotation_replay_SHA256', value=ast.Constant(REPLAY_SHA)))
            return node

        def visit_Constant(self, node):
            if node.value == 'bomberman-one-weighted-donor-hold-frame-XZ-only-host-study-v1':
                counts['schema'] += 1
                return ast.copy_location(ast.Constant('bomberman-one-same-donor-frame-native-XZ-Euler-host-study-v2'), node)
            if node.value == 'HOST_FRAME_XZ_ONLY':
                counts['label'] += 1; return ast.copy_location(ast.Constant('HOST_NATIVE_FRAME_XZ_EULER'), node)
            if node.value == 'Full donor frame changes only exact hypothetical native position-equation inputs. Victim local rotations/facing, Y, all poses andt18 remain actual/frozen; any facing requirement is separate.':
                counts['limit'] += 1
                return ast.copy_location(ast.Constant('The SAME donor frame feeds exact position math and the actual native Euler replay. Ground Y and all non-TopN local poses stay actual. DK/Kirby t18 uses the observed later native reset; mirror uses its observed later native realignment hook. This is an unencoded host consequence prediction, not fresh native execution.'), node)
            return node

    changed = ast.fix_missing_locations(Adapt().visit(tree))
    OWN.need(all(n == 1 for n in counts.values()), 'Exact bounded full-consequence adaptation differs: ' + repr(counts))
    name = '_bomberman_native_frame_host_v2_' + sha(dump(changed).encode())[:16]
    module = types.ModuleType(name); module.__dict__.update(BASE.__dict__)
    module.__name__ = name; module.__file__ = BASE.__file__
    module._EXTRA_WATCHED = watched
    module._CONSEQUENCE = lambda *args: native_consequence(*args, implied, positions, joins)
    sys.modules[name] = module
    exec(compile(changed, str(BASE.__file__), 'exec'), module.__dict__)
    return module, dict(original_XZ_only_helper_SHA256=BASE_SHA, native_replay_SHA256=REPLAY_SHA,
                        exact_adapted_sites=counts, adapted_AST_SHA256=sha(dump(changed).encode()),
                        same_one_donor_frame_anchor_and_reference_math=True,
                        no_angle_offset_or_per_victim_design_sweep=True)


def main():
    module, adaptation = prepare()
    # The current compiled reset word is checked independently of the replay,
    # whose t18 comparisons deliberately distinguish later native ordering.
    import argparse
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--capture', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    with (a.capture / 'ssb64asm_extra.z64').open('rb') as stream:
        stream.seek(RESET_PC - 0x80084800)
        OWN.need(int.from_bytes(stream.read(4), 'big') == RESET_WORD, 'Current native SetStatus yaw-reset word differs')
    module.main()
    path = a.output / 'hold-frame-study.json'
    report = json.loads(path.read_bytes())
    report['full_native_consequence_adapter'] = adaptation
    report['same_frame_prediction_must_receive_fresh_native_controls_before_source_adoption'] = True
    report['source_or_native_facing_or_contact_or_adoption_accepted'] = False
    path.write_bytes(OWN.encode(report))


if __name__ == '__main__':
    main()
