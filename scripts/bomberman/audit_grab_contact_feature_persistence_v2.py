"""V2: derive the feature only from truly caught-owner rigid triangles.

The V1 negative is preserved. A DL draw joint is not its vertices' rigid owner.
Mixed-owner faces are enumerated, never treated as one bone's static surface.
Every target triangle remains in the separate overlap/clearance diagnostics.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import traceback
import types

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import audit_grab_contact_feature_persistence_v1 as BASE

BASE_SHA = '90d7a5d57c7bc24922bf52fe26eade2751b365eaee33986ad09efc645b2c41a9'
PLAN = Path(__file__).with_name('grab_contact_feature_persistence_plan_v2.json')
PLAN_SHA = '9890a2444569266de1b240cd41d417aec6b376b11567275a40b7a3d96e2623ff'
FAILURE = ROOT/'artifacts/bomberman/owned-grab-contact-feature-persistence-20261209-v1/contact-feature-persistence.json'
FAILURE_SHA = 'c35cbb9e19b2eaf5a8c53c9ca9dac880c509dfa0eec73bdbd19e847f6723e7bf'
SCHEMA = 'bomberman-actual-caught-rigid-feature-source59-workspace-audit-v2'
OWN = BASE.OWN


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def census(result, features, draw, tick):
    all_faces = [(i,f) for i,f in enumerate(features) if f['draw_joint'] == draw]
    rigid = [i for i,f in all_faces if f['corner_rigid_owners'] == [draw]]
    mixed = [dict(full_solid_triangle_index=i,feature=f) for i,f in all_faces
             if f['corner_rigid_owners'] != [draw]]
    value = dict(caught_draw_index=draw,all_caught_DL_faces=len(all_faces),
        truly_caught_owner_rigid_faces=len(rigid),rigid_full_triangle_indices=rigid,
        excluded_from_feature_selection_only=mixed,
        all_target_faces_retained_in_overlap_checks=True,
        no_other_bone_substituted=True,nearest_full_DL_surface_not_claimed=True)
    if 'caught_face_ownership' in result:
        OWN.need(result['caught_face_ownership'] == value,
                 'Actual caught face identities/corner ownership changed between observations')
    else:
        result['caught_face_ownership'] = value
    result.setdefault('caught_face_ownership_verified_ticks',[]).append(tick)


def feature_debt(feature, contact):
    point = np.array(feature['preCapture_world_point'])
    proxy_world = BASE.transform(contact['collision_world'],contact['proxy_local'])
    feature.update(genuinely_caught_owner_rigid_subset_only=True,
        native_query_to_nearest_rigid_feature_distance=feature['preCapture_distance_to_actual_query'],
        native_query_to_nearest_rigid_feature_excess_over_R30=max(0.,feature['preCapture_distance_to_actual_query']-30.),
        nearest_proxy_surface_world=proxy_world.tolist(),
        derived_proxy_to_rigid_feature_distance=float(np.linalg.norm(point-proxy_world)),
        distance_debt_does_not_reverse_native_boolean_or_establish_visible_grip=True,
        mixed_owner_full_DL_nearest_point_not_derived=True)


def canonical_subset(model, parts, draw, features, owned, derived, result, tick):
    """Identity comes from immutable primitive corners, not inverse(world)."""
    triangles, provenance, full_index = [], [], 0
    for primitive_index, primitive in enumerate(model.primitives):
        chosen = parts.get(primitive.draw_joint)
        if ((primitive.variant is None and chosen is not None)
                or (primitive.variant is not None and chosen != primitive.variant)):
            continue
        for face_index, face in enumerate(primitive.triangles):
            corner_owners = primitive.owners[face].astype(int)
            metadata = features[full_index]
            OWN.need(metadata['object'] == primitive.name
                     and metadata['draw_joint'] == primitive.draw_joint
                     and metadata['corner_rigid_owners'] == sorted(set(map(int,corner_owners))),
                     'Actual solid-order/corner provenance differs')
            if owned[full_index]:
                OWN.need(primitive.draw_joint == draw and np.all(corner_owners == draw),
                         'A selected persistent feature corner is not owned by the caught bone')
                corners = primitive.points[face].copy()
                triangles.append(corners)
                provenance.append(dict(full_solid_triangle_index=full_index,
                    primitive_index=primitive_index,object=primitive.name,primitive_face_index=face_index,
                    corner_vertex_indices=list(map(int,face)),corner_owner_indices=corner_owners.tolist(),
                    canonical_owner_local_corners=corners.tolist(),
                    canonical_owner_local_corners_F64_BE_RAW=corners.astype('>f8').tobytes().hex()))
            full_index += 1
    OWN.need(full_index == len(features) and len(triangles) == int(owned.sum()),
             'Exact selected primitive/corner count required')
    canonical = np.array(triangles)
    OWN.need(canonical.shape == derived.shape and np.isfinite(canonical).all(),
             'Finite canonical caught-owner coordinate domain required')
    raw = canonical.astype('>f8').tobytes()
    identity = dict(source='Frozen native model decode: immutable primitive.points after its one bind inverse; no posed world-matrix inverse is used as identity.',
        canonical_decoded_bind_local_not_claimed_raw_native_Vtx_words=True,
        canonical_F64_BE_SHA256=sha(raw),corner_provenance=provenance)
    if 'canonical_caught_rigid_coordinates' in result:
        OWN.need(result['canonical_caught_rigid_coordinates'] == identity,
                 'Immutable canonical corner identity changed')
    else:
        result['canonical_caught_rigid_coordinates'] = identity
    error = abs(derived-canonical)
    index = tuple(map(int,np.unravel_index(int(np.argmax(error)),error.shape)))
    witness = dict(tick=tick,maximum_absolute_error=float(error[index]),
        worst_triangle_in_subset=index[0],worst_corner=index[1],worst_component=index[2],
        derived=float(derived[index]),canonical=float(canonical[index]),
        derived_corner=derived[index[:2]].tolist(),canonical_corner=canonical[index[:2]].tolist(),
        existing_F64_reassociation_budget=1e-9,identity_is_canonical_not_inverse_roundtrip=True)
    result.setdefault('inverse_world_algebra_residuals',[]).append(witness)
    OWN.need(witness['maximum_absolute_error'] <= 1e-9,
             'Pure caught-owner inverse-world algebra exceeds existing F64 budget')
    return canonical


def adapted_tree(raw):
    tree = ast.parse(raw)
    dump = lambda n:ast.dump(n,include_attributes=False)
    selector = ast.parse("owned = np.array([f['draw_joint'] == draw for f in features])").body[0]
    local_finish = ast.parse('local_tri = local_tri[:,:3].reshape(-1,3,3)').body[0]
    feature_target = ast.parse("result['derived_visible_feature']",mode='eval').body
    # Assignment targets use Store context; compare only their source text.
    counts = dict(rigid_selector=0,face_census=0,feature_debt=0,canonical_identity=0,plan_name=0,plan_sha=0,
                  schema=0,selection_description=0,empty_subset_error=0,scope_description=0)
    class Rigid(ast.NodeTransformer):
        def visit_Assign(self,node):
            if dump(node) == dump(selector):
                counts['rigid_selector'] += 1; counts['face_census'] += 1
                return ast.parse("owned = np.array([f['draw_joint'] == draw and f['corner_rigid_owners'] == [draw] for f in features])\n_CENSUS(result,features,draw,row['tick'])").body
            if dump(node) == dump(local_finish):
                counts['canonical_identity'] += 1
                return [node,*ast.parse("local_tri = _CANONICAL(models['target'][0],details['target']['selected_model_parts'],draw,features,owned,local_tri,result,row['tick'])").body]
            node = self.generic_visit(node)
            if any(isinstance(t,ast.Subscript) and ast.unparse(t) == ast.unparse(feature_target) for t in node.targets):
                counts['feature_debt'] += 1
                return [node,*ast.parse("_DEBT(result['derived_visible_feature'],contact)").body]
            return node
        def visit_Constant(self,node):
            replacements = {
                'grab_contact_feature_persistence_plan_v1.json':('plan_name',PLAN.name),
                BASE.PLAN_SHA:('plan_sha',PLAN_SHA),
                'bomberman-actual-caught-feature-source59-workspace-audit-v1':('schema',SCHEMA),
                'One nearest point on actual caught-DObj rigid solid route, reconstructed at the recorded collision transform; no feature reselected later.':
                    ('selection_description','One nearest point among faces whose every native corner owner is the caught bone; reconstructed at the recorded collision transform and never reselected. Mixed faces are explicitly excluded from this feature definition only.'),
                'Caught observed draw route has no solid triangles':
                    ('empty_subset_error','Caught route has no genuinely caught-owner rigid triangles; no other bone or mixed surface is substituted'),
                'The closest visible point uses the actual caught rigid draw route and recorded inverse-local collision transform. It is not material-alpha/GPU proof.':
                    ('scope_description','The derived visible point is nearest only on the truly caught-owner rigid subset, not the whole drawn DL. Mixed-owner faces remain in every overlap test. No material-alpha/GPU proof is claimed.')}
            if isinstance(node.value,str) and node.value in replacements:
                key,value = replacements[node.value];counts[key] += 1
                return ast.copy_location(ast.Constant(value),node)
            return node
    changed = ast.fix_missing_locations(Rigid().visit(tree))
    OWN.need(counts == {k:1 for k in counts}, 'Exact rigid-selection/metadata adapter shape differs')
    return changed,counts


def main():
    p = argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    p.add_argument('--output',type=Path,required=True);a,_ = p.parse_known_args()
    raw = Path(BASE.__file__).read_bytes()
    OWN.need(sha(raw) == BASE_SHA and sha(FAILURE.read_bytes()) == FAILURE_SHA,
             'Immutable executed V1 helper and actual negative required')
    old = json.loads(FAILURE.read_bytes())
    OWN.need(old['passed'] is False and old['final_protection']['all_exact'] is True
             and 'Tracked rigid caught-solid coordinates changed' in old['exception'],
             'Exact V1 negative/protections required, not reinterpreted as a pass')
    plan_raw = PLAN.read_bytes();OWN.need(sha(plan_raw) == PLAN_SHA,'Exact rigid-subset plan required')
    plan = json.loads(plan_raw)
    watched = {ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({PLAN:PLAN_SHA,Path(__file__):sha(Path(__file__).read_bytes())})
    OWN.need(all(sha(f.read_bytes()) == h for f,h in watched.items()),'Frozen actual sources/failed evidence/math changed')
    tree,counts = adapted_tree(raw)
    module = types.ModuleType('_bomberman_caught_rigid_feature_audit_v2')
    module.__dict__.update(BASE.__dict__)
    module.__name__ = '_bomberman_caught_rigid_feature_audit_v2';module.__file__ = BASE.__file__
    module._CENSUS,module._DEBT,module._CANONICAL = census,feature_debt,canonical_subset
    sys.modules[module.__name__] = module
    preexisting,failure = a.output.exists(),None
    try:
        exec(compile(tree,str(BASE.__file__),'exec'),module.__dict__)
        module.main()
    except BaseException:
        failure = traceback.format_exc();raise
    finally:
        sys.modules.pop(module.__name__,None)
        checks,errors = {},{}
        for f,h in watched.items():
            try:checks[str(f)] = sha(f.read_bytes()) == h
            except BaseException:checks[str(f)] = False;errors[str(f)] = traceback.format_exc()
        path = a.output/'contact-feature-persistence.json'
        if not preexisting and path.is_file():
            report = json.loads(path.read_bytes())
            if report.get('schema') == SCHEMA:
                report['rigid_subset_adapter'] = dict(base_SHA256=BASE_SHA,V1_negative_SHA256=FAILURE_SHA,
                    AST_changes=counts,checks=checks,errors=errors,exception=failure,
                    full_geometry_overlap_checks_unchanged=True,original_1e_9_rigid_coordinate_guard_unchanged=True,
                    native_boolean_and_proxy_and_query_and_visible_definitions_separate=True)
                report['passed'] = report['passed'] and failure is None and all(checks.values()) and not errors
                path.write_bytes(OWN.encode(report))
        if failure is None:OWN.need(all(checks.values()) and not errors,'Rigid feature readset changed')


if __name__ == '__main__':
    main()
