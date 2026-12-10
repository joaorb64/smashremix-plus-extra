"""V3 exact decoder-return/API correction over frozen Gengar V1/V2.

All static33 descriptors and all decoded triangles remain in the model reader.
The only metric-side correction makes an argmax report index JSON-compatible.
No source/model, pose, triangle filter, serializer or tolerance changes.
"""
import ast
import hashlib
import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).absolute().parents[2]
V1 = Path(__file__).with_name('audit_movement_transitions_v1.py')
V2 = Path(__file__).with_name('audit_movement_transitions_v2.py')
PINS = {
    V1: '841b77bc4a554b00a4b9b6878167b79d769f1ac44453523fcb24ce72e495dffa',
    V2: '8f2514687701d5fe94ed3e6f976d6a0edaf04d11229c718f44b4912c57d79a76',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def geometry_api(MF, geo, cache):
    """Validate exactly the API constructed by model_files.decode_model.

    Geometry.tris contains Tri dataclasses. A corner is a VTX-load record:
    (owner, local xyz, normal xyz, scaled ST, RGBA). Its owner is independent
    of the drawing Tri.joint. The returned cache is retained, not geometry.
    """
    if type(geo) is not MF.Geometry or type(geo.tris) is not list or type(geo.materials) is not dict:
        raise ValueError('Exact native Geometry(tris, materials) return required')
    if type(cache) is not list or len(cache) != 32:
        raise ValueError('Exact returned32-slot RSP vertex cache required')

    def corner(c):
        if (type(c) is not tuple or len(c) != 5 or type(c[0]) is not int
                or not 0 <= c[0] < 32 or tuple(map(len, c[1:])) != (3, 3, 2, 4)
                or any(type(v) is not tuple for v in c[1:])
                or not all(math.isfinite(v) for values in c[1:] for v in values)):
            raise ValueError('Exact fixed32-owner/localXYZ/normalXYZ/ST/RGBA corner API required')

    for c in cache:
        if c is not None:
            corner(c)
    for t in geo.tris:
        if (type(t) is not MF.Tri or type(t.joint) is not int or not 0 <= t.joint < 32
                or type(t.corners) is not list or len(t.corners) != 3
                or t.material not in geo.materials or type(t.link) is not int
                or len(t.tile_ul) != 2):
            raise ValueError('Exact Tri(draw joint, three corners, material, tileUL, link) API required')
        for c in t.corners:
            corner(c)
    return dict(return_domain=['Geometry', '32-slot RSP vertex cache'],
                geometry_class=type(geo).__module__+'.'+type(geo).__name__,
                triangle_fields=['joint', 'corners', 'material', 'tile_ul', 'link'],
                corner_fields=['VTX-load owner', 'local XYZ', 'normal XYZ', 'scaled ST', 'RGBA'],
                triangle_count=len(geo.tris), corner_count=3 * len(geo.tris),
                cache_slots=len(cache), occupied_cache_slots=sum(c is not None for c in cache),
                all_triangle_and_corner_owners_inside_fixed32=True,
                all_static33_descriptors_passed_to_original_decoder=True,
                no_decoded_triangle_removed_by_API_adapter=True)


class API(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(schema=0, unpack=0, report_index=0, report=0)

    def visit_Constant(self, n):
        if n.value == 'gengar-current-ghost-movement-source-key-packed-transition-audit-v2':
            n.value = 'gengar-current-ghost-movement-source-key-packed-transition-audit-v3'
            self.hits['schema'] += 1
        return n

    def visit_Assign(self, n):
        expected = ast.parse("geo=MF.decode_model(f,joints,detail['mobjs'],[(j.index,j.dl) for j in joints if j.dl is not None])").body[0]
        if ast.dump(n) == ast.dump(expected):
            self.hits['unpack'] += 1
            return ast.parse("geo,vertex_cache=MF.decode_model(f,joints,detail['mobjs'],[(j.index,j.dl) for j in joints if j.dl is not None])\ngeometry_API=_geometry_api(MF,geo,vertex_cache)").body
        # Keep the identical argmax coordinate. Only its host scalar type changes.
        if (len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'at'
                and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute)
                and isinstance(n.value.func.value, ast.Name) and n.value.func.value.id == 'np'
                and n.value.func.attr == 'unravel_index'):
            expected_index = ast.parse('at=np.unravel_index(int(delta.argmax()),delta.shape)').body[0]
            if ast.dump(n) != ast.dump(expected_index):
                raise ValueError('Original metric argmax expression changed')
            self.hits['report_index'] += 1
            return ast.parse('at=tuple(int(i) for i in np.unravel_index(int(delta.argmax()),delta.shape))').body[0]
        return self.generic_visit(n)

    def visit_Call(self, n):
        if (isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                and n.func.value.id == 'report' and n.func.attr == 'update'
                and any(k.arg == 'clips' for k in n.keywords)):
            n.keywords.append(ast.keyword(arg='decoder_API', value=ast.Name(id='geometry_API', ctx=ast.Load())))
            n.keywords.append(ast.keyword(arg='frozen_adapter_inputs', value=ast.Name(id='_adapter_pins', ctx=ast.Load())))
            self.hits['report'] += 1
        return self.generic_visit(n)


def adapted_tree():
    if any(sha(p) != h for p, h in PINS.items()):
        raise ValueError('Frozen V1/V2 negative evidence helpers differ')
    spec = importlib.util.spec_from_file_location('_gengar_frozen_v2_typed_observer', V2)
    v2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v2)
    typed = v2.Typed()
    tree = typed.visit(ast.parse(V1.read_bytes()))
    if typed.hits != dict(schema=1, domain=1, report=1):
        raise ValueError('Frozen exact fixed32-plus-static-heavy adapter shape differs')
    api = API()
    tree = api.visit(tree)
    if api.hits != dict(schema=1, unpack=1, report_index=1, report=1):
        raise ValueError('Exact decoder/API-only adapter shape differs')
    return ast.fix_missing_locations(tree), v2.typed_domain, api.hits


def main():
    tree, typed_domain, hits = adapted_tree()
    ns = dict(__name__='_gengar_frozen_metrics_with_typed_decoder_API',
              __file__=str(Path(__file__).absolute()), _typed_descriptor_domain=typed_domain,
              _geometry_api=geometry_api, _adapter_pins={str(p.relative_to(ROOT)): h for p, h in PINS.items()})
    exec(compile(tree, str(V1)+'::<exact-tuple-return-and-report-scalar-only>', 'exec'), ns)
    try:
        ns['main']()
    finally:
        if any(sha(p) != h for p, h in PINS.items()):
            raise ValueError('Frozen negative V1/V2 helpers changed during read-only audit')


if __name__ == '__main__':
    main()
