"""Closed Gengar owned506/optional512 saved-source/native full161 exporter.

Run in the locked Blender bundle with the owned185 scene already open. The
original generator keeps every recipe function; its terminal only refuses
legacy main() when an owned marker exists. No historical artifact is opened.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time
import bpy

ROOT = Path(__file__).absolute().parents[2]
ORIGINAL_SYS_PATH = list(sys.path)
sys.path.insert(0, str(ROOT))
from scripts.gengar import owned_jump_startup_v1 as O

# Root enables only the actual new materialized compact manifest after review.
EXPECTED_MANIFEST_SHA = '40000f504b0ed4922115ea0ae65705efb2fb4d5605806e4799d56073f67a1437'
UTIL = Path(__file__).with_name('repeat_jump_startup_v2.py')
UTIL_SHA = 'e1e0dc11521de52e1e07a332332ae6f46f6f019506285eb1d70e311e2652669b'
AUTHOR = Path(__file__).with_name('author_jump_startup_v1.py')
AUTHOR_SHA = '9481ac1639690c7e7a65360ae296fefdbec9e417384c47122147f1089739fd5a'


def bind_owned_recipe(T, package):
    """Input routing only; new role never calls private512/legacy511 guards."""
    recipe = O.recipe_identity(ROOT/'scripts/build_gengar_ghost_animations.py')
    path = ROOT/'scripts/gengar_model_contract.py'
    expected = ast.parse('CONTRACT_PATH=ROOT/"extra_characters/Gengar/model-abi-v1.json"').body[0]
    class Input(ast.NodeTransformer):
        hits = 0
        def visit_Assign(self, n):
            if ast.dump(n) == ast.dump(expected):
                self.hits += 1
                n.value = ast.Name(id='_owned_contract', ctx=ast.Load())
                return n
            return self.generic_visit(n)
    a = Input()
    tree = a.visit(ast.parse(path.read_bytes()))
    O.need(a.hits == 1, 'Exact single model ABI source input route required')
    import scripts
    M = T.load_code('scripts.gengar_model_contract', path, tree,
                    dict(_owned_contract=package/'model-abi-v1.json'))
    scripts.gengar_model_contract = M
    from scripts import gengar_runtime_layout as L
    L.PACKAGE, L.CHARACTER, L.ANIMATIONS = package, package/'character.bin', package/'animations'
    prefix = Path('extra_characters/Gengar')
    def owned(text):
        path = Path(text)
        O.need(path.is_relative_to(prefix), 'Model ABI input must be owned')
        return package/path.relative_to(prefix)
    L.SMD = owned(L.GEOMETRY['source']['path'])
    L.RUNTIME_BLEND = owned(L.CONTRACT['outputs']['blender']['path'])
    L.RUNTIME_TEXTURES = package/'assets/runtime_textures'
    from scripts import gengar_action_contract as AC
    AC.PACKAGE = package
    AC.fighter.cache_clear()
    from scripts import build_gengar_ghost_animations as G
    for name, value in dict(PACKAGE=package, ANIMATIONS=package/'animations',
        SOURCES=package/'assets/animation_sources', LEDGER=package/'animation-coverage.json',
        POSE_BOOK=package/'ghost-pose-book.json').items():
        setattr(G, name, value)
    return G, AC, L, recipe


def scalar_contract(G, AC, package, book, profile, report):
    """Recompute original baseline; preserve all32 T/S and exact quarter tail."""
    from scripts import gengar_figatree_runtime as FR
    from scripts.godzilla.motion_samples import sample16
    uses = [r for r in G.installed_bindings() if r['animation'] == 'HOVER_JUMP']
    art = json.loads((package/'assets/animation-direction-sources.json').read_bytes())
    baseline, _ = G.build_clip('HOVER_JUMP', uses, (G.SOURCES/'HOVER_JUMP.bin').read_bytes(), art)
    O.need(hashlib.sha256(baseline).hexdigest() == profile['baseline_native_HOVER_JUMP_SHA256'],
           'Fresh original native whole-clip baseline differs; no artifact fallback')
    candidate = (package/'animations/HOVER_JUMP.bin').read_bytes()
    character = (package/'character.bin').read_bytes()
    ints = 0
    for frame in range(37):
        before = FR.simulate(baseline, character, frame, 1)['values']
        after = FR.simulate(candidate, character, frame, 1)['values']
        for j, (a, b) in enumerate(zip(before, after)):
            O.need(a[6:] == b[6:] and all(a[k] == b[k] for k in range(3)
                if not (j == 1 and k == 1 and frame < 4)),
                'Actual32 integer T/S changed outside qualified visual-bodyY startup')
            ints += 1
    old, _ = AC.directory(baseline)
    new, _ = AC.directory(candidate)
    O.need(len(old) == len(new) == 33 and old[32] is None and new[32] is None,
           'Exact32 native scripts plus unbuilt auxiliary pointer required')
    quarters, tails = 0, 0
    for j in range(32):
        slot = AC.model_slots(1)[j]
        a, _ = sample16(baseline, old[slot], 145, step=.25)
        b, _ = sample16(candidate, new[slot], 145, step=.25)
        O.need(a[16:145] == b[16:145], 'Exact old4..36 native quarter tail differs')
        for index, (x, y) in enumerate(zip(a, b)):
            for track in (4, 5, 6, 7, 8, 9):
                if j == 1 and track == 5 and index < 16:
                    continue
                O.need(x.get(track) == y.get(track), 'Actual32 quarter T/S channel changed outside bodyY prefix')
            quarters += 1
        tails += 129
    O.need((ints, quarters, tails) == (1184, 4640, 4128), 'Complete declared scalar domains required')
    report['scalar_guards'] = dict(actual32_integer_TS_rows=ints, actual32_quarter_TS_rows=quarters,
        exact_native_tail4_to36_quarter_rows=tails, baseline_whole_RAW_exact=True,
        no_scale_physics_or_serializer_change=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--source-package', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    O.need(EXPECTED_MANIFEST_SHA is not None, 'Actual compact public-role review pending; exporter disabled')
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    package, out = O.chain(a.source_package), O.chain(a.output)
    O.need(not out.exists() and out.is_relative_to(ROOT/'artifacts')
           and not out.is_relative_to(package) and not package.is_relative_to(out), 'Fresh disjoint output required')
    role = O.guard(package, EXPECTED_MANIFEST_SHA)
    profile = role['profile']
    metadata = json.loads((package/'animation-actions.json').read_bytes())
    book = json.loads((package/'ghost-pose-book.json').read_bytes())
    O.need(Path(bpy.data.filepath).absolute() == package/metadata['derivative_scene'],
           'Actual owned185 saved scene must already be open')
    rig = bpy.data.objects.get('GengarRuntimeRig')
    O.need(rig is not None and len(rig.pose.bones) == 32 and 'GengarArticulated' in bpy.data.objects,
           'Actual chosen source mesh and native32 rig required')
    O.need(O.sha(UTIL) == UTIL_SHA and O.sha(AUTHOR) == AUTHOR_SHA,
           'Exact proven normal-generation/validator and complete Action utilities required')
    spec = importlib.util.spec_from_file_location('_gengar_closed_normal_functions_only', UTIL)
    T = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = T
    spec.loader.exec_module(T)
    helpers = T.helper_inventory()
    canonical = ROOT/'extra_characters/Gengar'
    canonical_before = O.inventory(canonical) if canonical.exists() else None
    protected = {p: O.sha(p) for p in (ROOT/'src/InputDelay.asm', ROOT/'smashremix/src/InputDelay.asm')}
    out.mkdir(parents=True)
    started = time.monotonic()
    report = dict(schema='gengar-owned506-full161-export-v1', passed=False, installed=False,
        source_role=O.SCHEMA, source_manifest_SHA256=EXPECTED_MANIFEST_SHA,
        source_inputs_RAW=role['all_RAW'], required_source_RAW=role['required_RAW'],
        optional_source_RAW=role['optional_RAW'], required_files=506,
        physical_source_files=role['physical_count'], current_exporter_report=True,
        native_or_GPU_gameplay_accepted=False, qualification_identity=O.QUALIFICATION_SHA,
        historical_artifact_input_required=False)
    try:
        import numpy
        O.need(sys.version_info[:2] == (3, 13) and numpy.__version__ == '2.3.4'
               and Path(numpy.__file__).absolute().is_relative_to(Path(bpy.app.binary_path).absolute().parent),
               'Exact existing Blender Python3.13/NumPy2.3.4 bundle required')
        A = T.load_code('_gengar_exact_full_Action_record_utils', AUTHOR)
        report['dependencies'] = dict(Python=list(sys.version_info[:3]), numpy=numpy.__version__,
            numpy_file=numpy.__file__, yaml=A.locked_pure_yaml())
        O.need(all(x in sys.path for x in ORIGINAL_SYS_PATH)
               and str(ROOT/'.venv/Lib/site-packages') not in sys.path,
               'Retain Blender paths; whole venv site-packages must stay unexposed')
        historical = set(profile['Action_identity']['per_Action_SHA256']) - {O.ACTION}
        identity = O.action_identity(bpy.data.actions, A.action_record, historical)
        O.need(O.canonical(identity) == O.canonical(profile['Action_identity']),
               'Every complete185 Action record/184+185 aggregate must recompute exactly')
        O.need(O.canonical(A.tail_record(bpy.data.actions['GENGAR_GHOST_HOVER_JUMP']))
               == O.canonical(A.tail_record(bpy.data.actions[O.ACTION])), 'Exact saved Action tail metadata4..36 required')
        report['Action_identity'] = identity
        G, AC, L, recipe = bind_owned_recipe(T, package)
        report['recipe_identity'] = recipe
        scalar_contract(G, AC, package, book, profile, report)
        stage = out/'Gengar'
        shutil.copytree(package, stage)
        # These functions have no private/legacy role guard: they consume the
        # actual passed package/stage/book/recipe and unchanged normal writer.
        entries, fresh, transports = T.normal_generation(G, package, stage, book, profile)
        report.update(exporter_report=entries, generation_report=entries, fresh_authored_clips=fresh,
            fresh_moveset_source_path_transports=transports, all161_fresh_RAW_exact=True)
        T.existing_validation(stage, report)
        current = O.guard(stage, EXPECTED_MANIFEST_SHA)
        report.update(output_inputs_RAW=current['all_RAW'], required_output_RAW=current['required_RAW'],
            optional_output_RAW=current['optional_RAW'], required506_RAW_exact=current['required_RAW'] == role['required_RAW'],
            whole_physical_RAW_exact=current['all_RAW'] == role['all_RAW'])
        O.need(report['required506_RAW_exact'] and report['whole_physical_RAW_exact'],
               'Complete current required/physical output differs')
        report['passed'] = True
    except BaseException as e:
        report['error'] = dict(type=type(e).__name__, message=str(e))
        raise
    finally:
        checks = dict(owned_source_untouched=O.inventory(package) == role['all_RAW'],
            canonical_untouched=(canonical_before is None or O.inventory(canonical) == canonical_before),
            all_protected_helpers_untouched=all(O.sha(Path(p)) == h for p, h in helpers.items()),
            both_InputDelay_untouched=all(O.sha(p) == h for p, h in protected.items()))
        report.update(protections=checks, passed=report['passed'] and all(checks.values()),
            protected_helpers_RAW=helpers, elapsed_seconds=time.monotonic()-started)
        (out/'export.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        if 'error' not in report:
            O.need(all(checks.values()), 'Protected source/helper/InputDelay changed')


if __name__ == '__main__':
    main()
