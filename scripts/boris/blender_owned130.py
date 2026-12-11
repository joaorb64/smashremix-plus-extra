"""Owned130 Blender worker: exact fresh history98/active98/active33 inputs.

Core math, typed evaluation checks and private namespace input routes are copied
unchanged from the actually executed V3 worker. No archived helper is imported.
The37 original assertion ASTs and6 routes remain exact; all82 real Actions/tags
are retained. Root qualification pins authorize this source-only export route.
"""
import argparse
import ast
import copy
import json
import math
from pathlib import Path
import runpy
import sys
import types

PREP = Path(__file__).resolve().parent
sys.path.insert(0,str(PREP))
import public_owned130 as C
ROOT=C.ROOT
sys.path[:0] = [str(ROOT),str(ROOT/'tests')]
sys.dont_write_bytecode = True
import bpy
from scripts.boris.source_snapshot import snapshot, compare
from scripts.boris.create_melee_actions import sample, apply
from scripts.humanoid.export_animation import _curves, validate_rig
from scripts.humanoid.profile import load_profile


class Active33ActionInput:
    """Explicit read-only input collection; all underlying82 remain untouched."""
    def __init__(self, real, names, auxiliary=()):
        self.real, self.names, self.auxiliary = real, tuple(names), tuple(auxiliary)

    def __iter__(self):
        return iter(tuple(self.real[name] for name in self.names))

    def __len__(self):
        return len(self.names)

    def __getitem__(self, name):
        C.need(name in self.names or name in self.auxiliary, 'Legacy assertion requested an undeclared Action input')
        return self.real[name]


class DataInput:
    def __init__(self, real, names, auxiliary=()):
        self.real = real
        self.actions = Active33ActionInput(real.actions, names, auxiliary)

    def __getattr__(self, key):
        return getattr(self.real, key)


class BpyInput:
    """Only this validator namespace sees the named selector; bpy is not patched."""
    def __init__(self, real, names, auxiliary=()):
        self.real, self.data = real, DataInput(real.data, names, auxiliary)

    def __getattr__(self, key):
        return getattr(self.real, key)


def projected_main_ast(text, projection):
    tree = ast.parse(text)
    main = copy.deepcopy(next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main'))
    before = [ast.dump(n, include_attributes=False) for n in ast.walk(main) if isinstance(n, ast.Assert)]
    counts = {}
    files = {'load_melee':'melee.json', 'load_bindings':'animation_sources.json',
             'load_profile':'profile.json', 'load_weapons':'weapons.json'}
    class Inputs(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id in files:
                C.need(not node.keywords and len(node.args) <= 1, 'Unknown legacy input-call shape')
                name = node.func.id
                counts[name] = counts.get(name, 0)+1
                node.args = [ast.Call(func=ast.Name(id='Path', ctx=ast.Load()),
                    args=[ast.Constant(str(projection/files[name]))], keywords=[])]
            return node
    main = Inputs().visit(main)
    ast.fix_missing_locations(main)
    after = [ast.dump(n, include_attributes=False) for n in ast.walk(main) if isinstance(n, ast.Assert)]
    C.need(before == after, 'Original numeric/contact/marker/assert AST changed')
    return main, counts, C.digest(before), len(before)


def owned_stock_model_ast(text):
    """One explicit input route; all other original function AST is exact."""
    original = next(n for n in ast.parse(text).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'export_model')
    result = copy.deepcopy(original)
    rows = [n for n in ast.walk(result) if isinstance(n, ast.Assign) and
            len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and
            n.targets[0].id == 'stock_path']
    expected = ast.parse("ROOT / 'extra_characters/Boris/stock_icon.png'", mode='eval').body
    C.need(len(rows) == 1 and ast.dump(rows[0].value) == ast.dump(expected),
           'Frozen stock-path assignment changed')
    rows[0].value = ast.Name(id='OWNED_STOCK_PATH', ctx=ast.Load())
    restored = copy.deepcopy(result)
    target = next(n for n in ast.walk(restored) if isinstance(n, ast.Assign) and
                  len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and
                  n.targets[0].id == 'stock_path')
    target.value = copy.deepcopy(expected)
    C.need(ast.dump(restored) == ast.dump(original), 'Non-input model AST changed')
    ast.fix_missing_locations(result)
    return result, dict(stock_path_assignments_routed=1, other_function_AST_exact=True,
                        original_function_AST_SHA256=C.digest(ast.dump(original)))


def export_with_owned_stock(stock_path):
    """Private namespaces only: no module/global/default exporter mutation."""
    from scripts.humanoid import export_model as model_module
    model_path = ROOT/'scripts/humanoid/export_model.py'
    stock_ast, proof = owned_stock_model_ast(model_path.read_text())
    model_namespace = dict(model_module.__dict__, OWNED_STOCK_PATH=stock_path)
    original_model = model_module.export_model
    exec(compile(ast.Module(body=[stock_ast], type_ignores=[]), str(model_path), 'exec'), model_namespace)
    exporter = ROOT/'scripts/humanoid/export_package.py'
    namespace = runpy.run_path(str(exporter), run_name='boris_owned_export_library')
    original_main = namespace['main']
    owned_namespace = dict(original_main.__globals__, export_model=model_namespace['export_model'])
    owned_main = types.FunctionType(original_main.__code__, owned_namespace,
                                    original_main.__name__, original_main.__defaults__, original_main.__closure__)
    C.need(owned_main.__code__ is original_main.__code__ and
           model_module.export_model is original_model,
           'Original package main code/default model function changed')
    owned_main()
    C.need(model_module.export_model is original_model, 'Shared model exporter mutated')
    return dict(proof, original_package_main_code_exact=True,
                stock_path=str(stock_path), stock_RAW_SHA256=C.sha(stock_path),
                shared_module_and_legacy_defaults_unmodified=True)


def evaluation_preflight(rig, profile, active):
    """Explicit typed admissibility checks; no claim of exhaustive RNA identity."""
    rows = {}
    data = rig.animation_data
    C.need(data is not None and not data.drivers and rig.data.animation_data is None,
           'Rig or armature-data drivers/animation unsupported')
    C.need(all(track.mute for track in data.nla_tracks), 'Active NLA would affect owned Action evaluation')
    C.need(data.action_blend_type == 'REPLACE' and data.action_influence == 1.,
           'Direct Action blend/influence must be explicit default')
    nla = [dict(name=t.name, mute=t.mute, strips=[dict(type=s.type, mute=s.mute,
            action=s.action.name if s.action else None, start=s.frame_start, end=s.frame_end,
            influence=s.influence, animated_influence=s.use_animated_influence,
            animated_time=s.use_animated_time) for s in t.strips]) for t in data.nla_tracks]
    saved = (data.action, data.action_slot, bpy.context.scene.frame_current,
             bpy.context.scene.frame_subframe, {b.name:b.matrix_basis.copy() for b in rig.pose.bones})
    try:
        for name in active:
            action = bpy.data.actions[name]
            sample(rig, action, action.frame_range[0])
            validate_rig(profile, rig, action)
            if not action.is_action_legacy:
                C.need(len(action.layers) == 1 and len(action.layers[0].strips) == 1,
                       'Multiple hidden Action layers/strips unsupported')
                layer, strip = action.layers[0], action.layers[0].strips[0]
                C.need(strip.type == 'KEYFRAME' and len(strip.channelbags) == 1 and
                       strip.channelbag(action.slots[0]) == strip.channelbags[0],
                       'Exact one-slot channelbag ownership required')
                C.need(not getattr(layer, 'mute', False) and getattr(layer, 'influence', 1.) == 1.,
                       'Hidden layer mute/influence unsupported')
            curves = []
            for curve in _curves(action):
                state = dict(path=curve.data_path, index=curve.array_index, mute=curve.mute,
                    valid=curve.is_valid, extrapolation=curve.extrapolation,auto_smoothing=curve.auto_smoothing,lock=curve.lock,
                    hide=curve.hide, modifiers=[m.type for m in curve.modifiers],
                    sampled_points=len(curve.sampled_points), driver=curve.driver is not None,
                    group=curve.group.name if curve.group else None,
                    group_mute=getattr(curve.group, 'mute', False) if curve.group else False,
                    key_evaluation=[dict(interpolation=k.interpolation, easing=k.easing,
                        amplitude=k.amplitude, back=k.back, period=k.period) for k in curve.keyframe_points])
                C.need(not state['mute'] and state['valid'] and not state['modifiers'] and
                       not state['sampled_points'] and not state['driver'] and not state['group_mute']and len(curve.keyframe_points)>0,
                       'Hidden FCurve evaluation state refused: '+repr(state))
                C.need(state['extrapolation'] in ('CONSTANT','LINEAR') and all(
                    math.isfinite(x) for k in curve.keyframe_points
                    for x in (*k.co, *k.handle_left, *k.handle_right, k.amplitude, k.back, k.period)),
                    'Nonfinite/unknown curve evaluation data')
                curves.append(state)
            rows[name] = dict(legacy=action.is_action_legacy, slots=len(action.slots),curves=curves,
                manual_frame_range=action.use_frame_range,manual_frame_start=action.frame_start,
                manual_frame_end=action.frame_end,use_cyclic=action.use_cyclic)
    finally:
        data.action = saved[0]
        if saved[0]:
            data.action_slot = saved[1]
        bpy.context.scene.frame_set(saved[2], subframe=saved[3])
        apply(rig, saved[4])
    return dict(scope='Typed active33 evaluation-state checks only, not all Blender RNA',
                active_Action_count=len(active), direct_blend=data.action_blend_type,use_nla=data.use_nla,
                direct_influence=data.action_influence, nla_tracks=nla, actions=rows,
                recorded_old80_preservation_separate=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('package','profile-projection','output','readiness'):
        ap.add_argument('--'+name, type=Path, required=True)
    ap.add_argument('--mode', choices=('export','validate'), required=True)
    ap.add_argument('--donor', type=Path)
    ap.add_argument('--role', choices=('history','active'),default='active')
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    C.need(__debug__ and sys.flags.optimize==0,'Original37 assertions require non-optimized Python')
    ready,_ = C.authorize(args.readiness)
    package = C.safe(args.package)
    projection = C.safe(args.profile_projection).parent
    args.output = C.child_output(args, ready, package, projection)
    marker, before_files = C.guard130(package)
    C.need(Path(bpy.data.filepath).resolve() == package/'boris.blend', 'Load actual owned82 source')
    seed = marker['source_contract']
    for name in ('profile.json','weapons.json','up_special.json','sounds/i_am_invincible.wav','stock_icon.png'):
        C.need(C.sha(projection/name)==C.sha(package/name),'Projected immutable input differs: '+name)
    expected_bindings=seed['original_bindings']if args.mode=='export'and args.role=='history'else seed['selected_bindings']
    C.need(json.loads((projection/'animation_sources.json').read_bytes())==expected_bindings,'Projected binding role differs')
    expected_config=json.loads((package/'melee.json').read_bytes())
    if args.mode=='validate':
        for move in expected_config['moves']:
            if move['slot']in seed['aliases']:move['action']=seed['aliases'][move['slot']]['active']
    C.need(json.loads((projection/'melee.json').read_bytes())==expected_config,
           'Projection changed more than declared two Action-name references')
    # The model exporter consumes every scene mesh/material. Prove its image
    # inputs are embedded, not a lazy read from historical incoming paths.
    embedded_images=set()
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        for material in obj.data.materials:
            if material is None or material.node_tree is None:continue
            for node in material.node_tree.nodes:
                if node.type!='TEX_IMAGE':continue
                image=node.image
                C.need(image is not None and image.packed_file is not None and
                       image.name in seed['original80_recorded_snapshot']['images'],
                       'Export material reaches missing/unpacked/unowned image: '+obj.name+'/'+material.name)
                embedded_images.add(image.name)
    original = snapshot()
    compare(seed['original80_recorded_snapshot'], original)
    C.need(len(original['actions']) == 82 and len(seed['original80_recorded_snapshot']['actions']) == 80,
           'Full actual82 and recorded old80 required')
    moves = json.loads((package/'melee.json').read_bytes())['moves']
    active = [seed['selected_bindings'][m['slot']]['action'] for m in moves]
    tagged = [a.name for a in bpy.data.actions if a.get('boris_melee')]
    C.need(len(active) == len(set(active)) == 33 and len(tagged) == 35 and
           set(tagged) == {m['action'] for m in moves}|{v['active'] for v in seed['aliases'].values()},
           'Honest active33/historical35 domain differs')
    profile = load_profile(package/'profile.json')
    result = dict(embedded_export_image_names=sorted(embedded_images),no_archived_image_IO_required=True,actual_Actions=82, recorded_original_Actions=80, historical_melee_tags=35,
                  owned_active33=active, selector_scope='Named read-only active33 input; real Actions/tags unchanged',
                  evaluation_preflight=evaluation_preflight(bpy.data.objects['HumanoidRig'], profile, active))
    if args.mode == 'export':
        C.need(args.donor is not None and ready['donor_RAW']is not None and
               C.inventory(args.donor)==ready['donor_RAW'],'Explicit qualified donor required')
        sys.argv = ['export_package.py','--','--profile',str(args.profile_projection),
                    '--donor-dir',str(args.donor),'--output-dir',str(args.output)]
        result['owned_model_stock_input'] = export_with_owned_stock(projection/'stock_icon.png')
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        result['validators'] = []
        for name, expected, auxiliary in [
                ('blender_boris_melee.py', {'load_melee':1,'load_bindings':1,'load_profile':1}, ()),
                ('blender_boris_polish.py', {'load_melee':1,'load_profile':1,'load_weapons':1},
                 ('BORIS_NSP_GROUND','BORIS_NSP_AIR','USER_IDLE'))]:
            C.need(all(a in seed['original80_recorded_snapshot']['actions'] and a in bpy.data.actions
                       for a in auxiliary), 'Unchanged auxiliary Action lookup is not authenticated old80')
            path = ROOT/'tests'/name
            main_ast, counts, assertions, count = projected_main_ast(path.read_text(), args.profile_projection.parent)
            C.need(counts == expected and (count,assertions)==C.EXPECTED_ASSERTS[name],
                   'Original37 assertion bodies/counts or six input routes changed: '+name)
            namespace = runpy.run_path(str(path), run_name='boris_frozen_validator_library')
            namespace['bpy'] = BpyInput(bpy, active, auxiliary)
            exec(compile(ast.Module(body=[main_ast], type_ignores=[]), str(path), 'exec'), namespace)
            report_path = args.output/(name+'.json')
            sys.argv = [name,'--','--package-dir',str(package),'--report',str(report_path)]
            namespace['main']()
            result['validators'].append(dict(file=name, RAW_SHA256=C.sha(path), original_assert_AST_digest=assertions,
                original_assert_count=count, input_call_routes=counts, active_selector_routes=1, immutable_auxiliary_Action_lookups=list(auxiliary),
                no_assertion_rewrite=True, report_SHA256=C.sha(report_path)))
    after_evaluation=evaluation_preflight(bpy.data.objects['HumanoidRig'],profile,active)
    C.need(after_evaluation==result['evaluation_preflight'],'Typed evaluation state changed during exporter/validators')
    result['typed_evaluation_state_before_after_exact']=True
    compare(original, snapshot())
    compare(snapshot(), original)
    C.need(C.inventory(package) == before_files, 'Owned source files changed')
    import numpy
    result['runtime']=dict(Blender=bpy.app.version_string,Python=sys.version,NumPy=numpy.__version__,NumPy_module=numpy.__file__)
    result.update(passed=True, all82_recorded_identities_restored=True, source_saved=False,
                  legacy_selector_unmodified_pass_claimed=False, all_RNA_identity_claimed=False)
    (args.output/'owned-validation-context.json').write_bytes(C.encoded(result))


if __name__ == '__main__':
    main()
