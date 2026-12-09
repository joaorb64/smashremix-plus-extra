"""Actual58 adaptation of the frozen explicit-reference owned56 extractor.

Old56 sample order is preserved, the two new Actions are sampled afterwards from
the complete original control pose, and that pose is restored before the model.
No scene is saved and no Action is filtered out of the58-source subject.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
site = ROOT/'.venv/Lib/site-packages'
if str(site) not in sys.path: sys.path.append(str(site))
from scripts.bomberman import extract_owned_captured_source56_v1 as FROZEN
from scripts.bomberman import grab_step58_roles_v1 as STEP
from scripts.bomberman import study_captured_torso_tuck_v1 as H
from scripts.bomberman.author_combined_capture_source56_v3 import fractional_sample
from scripts.bomberman.jet_corner_normals_v1 import capture, restore

FROZEN_SHA = 'ef6938ce28a266d447aec8ce2c98fc07ca8bb4521c6beef04b19369a0e1068f2'
PROFILE = 'grab_step_source/profile.json'


def adapt_step58(tree):
    counts = dict(roles=0, count=0, expected=0, order=0, append=0, sample=0, mode=0, quarters=0, context=0)
    class Actual58(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            if node.module == 'scripts.bomberman.captured_tuck_source_contract_v1':
                counts['roles'] += 1; node.module = 'scripts.bomberman.grab_step58_roles_v1'
            return node

        def visit_FunctionDef(self, node):
            if node.name != 'main': return node
            body = []
            for item in node.body:
                text = ast.unparse(item)
                if isinstance(item, ast.If) and ast.unparse(item.test) == 'len(bpy.data.actions) != 56':
                    counts['count'] += 1
                    item.test.comparators[0] = ast.Constant(58)
                    item.body = ast.parse("raise ValueError('Actual complete58 source required')").body
                if isinstance(item, ast.If) and ast.unparse(item.test) == 'actual_actions != expected':
                    counts['expected'] += 1
                    body.extend(ast.parse("step_profile=json.loads((source/'grab_step_source/profile.json').read_bytes())\nexpected.update({v['action']:v['record_sha256'] for v in step_profile['authority']['variants'].values()})").body)
                if isinstance(item, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'order' for t in item.targets):
                    counts['order'] += 1
                    item.value = ast.parse('[x.name for x in bpy.data.actions if x.name != ACTION and x.name not in STEP.NEW_ACTIONS]', mode='eval').body
                body.append(item)
                if isinstance(item, ast.If) and ast.unparse(item.test) == "order != owned_profile['sampling_order']":
                    counts['append'] += 1
                    body.extend(ast.parse('order.extend(STEP.NEW_ACTIONS)').body)
                if isinstance(item, ast.For) and ast.unparse(item.target) == 'action_name':
                    counts['sample'] += 1
                    item.body = ast.parse('if action_name in STEP.NEW_ACTIONS: H.restore_control_pose(gs,original_control)').body + item.body
                if isinstance(item, ast.If) and ast.unparse(item.test) == "mode == 'captured_tuck56'":
                    counts['mode'] += 1; item.test.comparators[0] = ast.Constant('owned_step58')
                if isinstance(item, ast.Expr) and text == 'restore()':
                    counts['quarters'] += 1
                    body[-1:-1] = ast.parse('step_quarters(gs,original_control,a.work,profile,a.blend)').body
            node.body = body
            class Context(ast.NodeTransformer):
                def visit_Constant(self, n):
                    if n.value == 'source56-sampling-context.json':
                        counts['context'] += 1; return ast.copy_location(ast.Constant('source58-sampling-context.json'), n)
                    if n.value == 'bomberman-actual56-sampling-order-control-context-v1':
                        return ast.copy_location(ast.Constant('bomberman-actual58-historical56-then-step2-control-context-v1'), n)
                    if n.value == 'bomberman-fresh56-captured-quarter-readback-v1':
                        return ast.copy_location(ast.Constant('bomberman-fresh58-retained-captured-quarter-readback-v1'), n)
                    if n.value == 'after-all56-samples':
                        return ast.copy_location(ast.Constant('after-historical56-and-new2-samples'), n)
                    return n
                def visit_keyword(self, n):
                    if n.arg == 'retained55_order_exact': n.arg = 'historical56_order_exact'
                    if n.arg == 'captured_last': n.arg = 'captured_last_within_historical56'
                    return self.generic_visit(n)
            return Context().visit(node)
    tree = Actual58().visit(tree)
    if counts != dict(roles=1, count=1, expected=1, order=1, append=1, sample=1, mode=1, quarters=1, context=1):
        raise ValueError('Exact actual58 extraction sites differ: ' + repr(counts))
    return tree


def step_quarters(gs, control, work, profile, scene):
    import numpy as np
    from mathutils import Matrix
    sample = fractional_sample(); rows = []
    c0 = bpy.data.collections['Costume 0']
    meshes = [o for o in c0.all_objects if o.type == 'MESH' and o.get('bomberman_source_object')]
    sprites = [o for o in meshes if o.get('bomberman_sprite')]
    if len(meshes) != 16 or len(sprites) != 3:
        raise ValueError('Actual C0 source16 meshes/three sprite owners required')
    sprite_owner = {}
    for obj in sprites:
        owners = set()
        for vertex in obj.data.vertices:
            weights = [(obj.vertex_groups[g.group].name, g.weight) for g in vertex.groups if g.weight > 0]
            if len(weights) != 1 or weights[0][1] != 1.0:
                raise ValueError('Actual source sprite must have one full rigid owner')
            owners.add(weights[0][0])
        if len(owners) != 1: raise ValueError('Mixed source sprite owner')
        sprite_owner[obj.name] = int(next(iter(owners)).split('_')[-1])
    if set(sprite_owner.values()) != {6, 8, 12}: raise ValueError('Exact three source sprite joints required')
    for slot, (_parent, _marker, ticks, _status) in STEP.VARIANTS.items():
        H.restore_control_pose(gs, control); gs.use(bpy.data.actions['BOMBERMAN_' + slot])
        for quarter in range(ticks * 4 + 1):
            tick = quarter / 4; local = sample(gs, tick); body = []
            for joint in profile['joints']:
                i, parent = joint['index'], joint['parent']; m = local[f'joint_{i:02d}']
                body.append(m if parent is None else body[parent] @ m)
            sprite_rows = []; floor = float('inf')
            graph = bpy.context.evaluated_depsgraph_get()
            for obj in meshes:
                evaluated = obj.evaluated_get(graph); mesh = evaluated.to_mesh()
                try:
                    points = [list(gs.Ai @ evaluated.matrix_world @ v.co) for v in mesh.vertices]
                    if obj in sprites:
                        sprite_rows.append(dict(name=obj.name, owner=sprite_owner[obj.name], points=points))
                    else:
                        floor = min(floor, min(v[1] for v in points))
                finally: evaluated.to_mesh_clear()
            rows.append(dict(slot=slot, clock=tick, source_local={n:H.I.matrix(Matrix(m.tolist())) for n,m in local.items()},
                source_world=[np.asarray(m).tolist() for m in body], source_sprite_vertices=sprite_rows,
                actual_evaluated_solid_min_y=floor))
    H.restore_control_pose(gs, control)
    if len(rows) != 162 or H.capture_control_pose(gs) != control:
        raise ValueError('Exact162 fresh source quarters and full control restore required')
    (work/'step-quarter-local.json').write_text(json.dumps(dict(
        schema='bomberman-fresh58-step162-source-quarter-readback-v1',
        scene_sha256=hashlib.sha256(scene.read_bytes()).hexdigest(), rows=rows,
        source_pose_only_not_native_or_billboard_publication=True), allow_nan=False) + '\n')


def main():
    p = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('source-package', 'work', 'blend', 'reference'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--sprites', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    raw = Path(FROZEN.__file__).read_bytes()
    if hashlib.sha256(raw).hexdigest() != FROZEN_SHA: raise ValueError('Frozen owned56 explicit extractor differs')
    # Reuse its exact reference/image/Jet transport; insert only the explicit
    # actual58 transformation before its existing source AST adaptation.
    tree = ast.parse(raw)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'module_namespace')
    count = 0
    for i, node in enumerate(fn.body):
        if isinstance(node, ast.Assign) and ast.unparse(node) == 'tree = ast.parse(raw)':
            fn.body[i + 1:i + 1] = ast.parse('tree=adapt_step58(tree)').body; count += 1; break
    if count != 1: raise ValueError('Exact frozen extractor AST boundary differs')
    ns = dict(FROZEN.__dict__, adapt_step58=adapt_step58)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])), __file__, 'exec'), ns)
    namespace, transport = ns['module_namespace']()
    namespace.update(STEP=STEP, step_quarters=step_quarters)
    source_raw = a.blend.read_bytes(); a.work.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.absolute()), load_ui=False)
    records = capture()
    (a.work/'Jet-saved-corner-normals.json').write_text(json.dumps(dict(source_scene_sha256=hashlib.sha256(source_raw).hexdigest(), objects=records)) + '\n')
    namespace['main'](); restore(a.work, records, hashlib.sha256(source_raw).hexdigest())
    if a.blend.read_bytes() != source_raw: raise ValueError('Owned source58 scene changed')
    (a.work/'step58-extraction-context.json').write_text(json.dumps(dict(
        schema='bomberman-actual58-explicit-reference-extractor-v1',
        actual_Actions=58, all58_extracted=True, old56_order_preserved=True,
        new2_after_original_control_restore=True, model_after_original_control_restore=True,
        reference_image_transport=transport, scene_saved=False)) + '\n')


if __name__ == '__main__': main()
