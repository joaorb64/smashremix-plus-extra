"""V4 exact default-hidden versus authored-full tongue route observer.

All three prior negative observers stay immutable. A documented +8 route is
decoded separately, never installed. Default movement geometry must equal the
full authored model minus exactly the declared54 tongue/cavity triangles.
"""
import ast
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).absolute().parents[2]
V3 = Path(__file__).with_name('audit_movement_transitions_v3.py')
V3_SHA = '5ec999a13fdf5b45b01382ea6200da614bd9913e89dddd26bcc1b2f9a8065a8e'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode_routes(MF, f, joints, mobjs, dls):
    from scripts.gengar_runtime_layout import CONTRACT
    expected = {int(k): v for k, v in CONTRACT['geometry']['expected_counts']['runtime_triangles_by_joint'].items()}
    if (CONTRACT['runtime_abi']['joints'][15]['default_visibility'] != 'hidden'
            or expected.get(15) != 54
            or CONTRACT['geometry']['expected_counts']['cap_triangles_by_joint']['15'] != 0
            or sum(expected.values()) != 1424):
        raise ValueError('Exact declared full1424/hidden54 tongue contract required')
    default_pair = MF.decode_model(f, joints, mobjs, dls)
    if type(default_pair) is not tuple or len(default_pair) != 2:
        raise ValueError('Exact decoder (Geometry, RSP cache) return required')
    default, default_cache = default_pair
    _geometry_api(MF, default, default_cache)
    default_expected = {j: n for j, n in expected.items() if j != 15}
    default_actual = dict(Counter(t.joint for t in default.tris))
    if default_actual != default_expected or len(default.tris) != 1370:
        raise ValueError('Actual default-hidden route must exactly match declared1370 non-tongue triangles')

    routes = {}
    for detail in ('hi', 'lo'):
        node = f.details[detail]['joints'][15]
        wrapper = node.dl
        if wrapper is None or wrapper not in f.char_int or wrapper + 4 not in f.char_int:
            raise ValueError('Exact existing two-pointer tongue wrapper required')
        hidden = f.char_int[wrapper + 4]
        if (f.char[hidden:hidden + 8] != bytes.fromhex('DF00000000000000')
                or f.char[hidden + 8:hidden + 16] != bytes.fromhex('E700000000000000')):
            raise ValueError('Actual tongue hidden terminator / documented+8 full route differs')
        routes[detail] = dict(descriptor_index=15, game_joint=19, wrapper=wrapper,
                              setup_DL=f.char_int[wrapper], hidden_Gfx=hidden,
                              hidden_RAW=f.char[hidden:hidden + 8].hex(),
                              authored_full_Gfx=hidden + 8,
                              authored_first_RAW=f.char[hidden + 8:hidden + 16].hex())
    if routes['hi']['hidden_Gfx'] != routes['lo']['hidden_Gfx']:
        raise ValueError('Both detail wrappers must share the exact original tongue stream')
    full_route = routes['hi']['authored_full_Gfx']
    if sum(j == 15 for j, _ in dls) != 1 or next(dl for j, dl in dls if j == 15) != routes['hi']['wrapper']:
        raise ValueError('Exact high-detail default drawing list domain differs')
    # Only the documented hidden tongue's Gfx route changes. No source bytes,
    # live node, descriptor, other part or display-list payload are modified.
    full_dls = [(j, full_route if j == 15 else dl) for j, dl in dls]
    full_pair = MF.decode_model(f, joints, mobjs, full_dls)
    if type(full_pair) is not tuple or len(full_pair) != 2:
        raise ValueError('Exact authored route decoder return required')
    full, full_cache = full_pair
    _geometry_api(MF, full, full_cache)
    full_actual = dict(Counter(t.joint for t in full.tris))
    if full_actual != expected or len(full.tris) != 1424:
        raise ValueError('Documented+8 route must reproduce all declared1424 triangles by joint')

    def records(tris):
        return [(t.joint, t.corners, t.material, t.tile_ul, t.link) for t in tris]
    movement = [t for t in full.tris if t.joint != 15]
    default_record = records(default.tris)
    if records(movement) != default_record:
        raise ValueError('Full authored model minus exact54 tongue/cavity faces differs from actual default geometry')
    digest = hashlib.sha256(json.dumps(default_record, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    proof = dict(default_hidden_triangles=len(default.tris), authored_full_triangles=len(full.tris),
                 default_draw_joint_histogram=default_actual, authored_draw_joint_histogram=full_actual,
                 default_and_full_minus54_ordered_triangle_corner_material_tile_link_records_exact=True,
                 default_movement_geometry_SHA256=digest, exact_removed_joint=15,
                 exact_removed_raw_source_triangles=54, both_detail_routes=routes,
                 only_documented_full_route_plus8_used=True, source_or_live_DL_changed=False,
                 actual_presentation_surface_filter=dict(cavity_source_faces=16, tongue_surface_faces=38,
                     movement_rule='Entire joint15 hidden; neither component participates in movement'),
                 default_geometry_not_mislabeled_as_full1424=True)
    return full, full_cache, proof


class Visibility(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(schema=0, routes=0, report=0)

    def visit_Constant(self, n):
        if n.value == 'gengar-current-ghost-movement-source-key-packed-transition-audit-v3':
            n.value = 'gengar-current-ghost-movement-source-key-packed-transition-audit-v4'
            self.hits['schema'] += 1
        return n

    def visit_Assign(self, n):
        expected = ast.parse("geo,vertex_cache=MF.decode_model(f,joints,detail['mobjs'],[(j.index,j.dl) for j in joints if j.dl is not None])").body[0]
        if ast.dump(n) == ast.dump(expected):
            self.hits['routes'] += 1
            return ast.parse("geo,vertex_cache,visibility_routes=_decode_routes(MF,f,joints,detail['mobjs'],[(j.index,j.dl) for j in joints if j.dl is not None])").body[0]
        return self.generic_visit(n)

    def visit_Call(self, n):
        if (isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                and n.func.value.id == 'report' and n.func.attr == 'update'
                and any(k.arg == 'clips' for k in n.keywords)):
            n.keywords.append(ast.keyword(arg='visibility_routes', value=ast.Name(id='visibility_routes', ctx=ast.Load())))
            self.hits['report'] += 1
        return self.generic_visit(n)


def adapted_tree():
    if sha(V3) != V3_SHA:
        raise ValueError('Frozen negative V3 API helper differs')
    spec = importlib.util.spec_from_file_location('_gengar_frozen_v3_API_observer', V3)
    v3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v3)
    tree, typed_domain, api_hits = v3.adapted_tree()
    adapter = Visibility()
    tree = adapter.visit(tree)
    if adapter.hits != dict(schema=1, routes=1, report=1):
        raise ValueError('Exact default-versus-authored route adapter shape differs')
    return ast.fix_missing_locations(tree), v3, typed_domain, adapter.hits


def main():
    tree, v3, typed_domain, hits = adapted_tree()
    global _geometry_api
    _geometry_api = v3.geometry_api
    pins = {**v3.PINS, V3: V3_SHA}
    ns = dict(__name__='_gengar_frozen_metrics_with_exact_default_full_visibility_routes',
              __file__=str(Path(__file__).absolute()), _typed_descriptor_domain=typed_domain,
              _geometry_api=_geometry_api, _decode_routes=decode_routes,
              _adapter_pins={str(p.relative_to(ROOT)): h for p, h in pins.items()})
    exec(compile(tree, str(v3.V1)+'::<exact-default-hidden-and-authored-full-routes>', 'exec'), ns)
    try:
        ns['main']()
    finally:
        if any(sha(p) != h for p, h in pins.items()):
            raise ValueError('Frozen V1/V2/V3 helpers changed during read-only observation')


if __name__ == '__main__':
    main()
