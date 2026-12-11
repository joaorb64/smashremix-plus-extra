"""Disabled owned512 full161 repeat for the unit-scale Gengar startup study.

The saved185-Action library and native-control recipe are separate authorities.
No generator main(), canonical fallback, source save, packet splice or install.
Only the model-contract input path and validator's owned moveset read are
adapted; all generator/validator/test assertions and packing remain unchanged.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import time
import unittest

import bpy

ROOT = Path(__file__).absolute().parents[2]
ORIGINAL_SYS_PATH = list(sys.path)
sys.path.insert(0, str(ROOT))
SCHEMA = 'gengar-unit-scale512-closed-repeat-v1'
SOURCE_SCHEMA = 'gengar-private-unit-scale-KneeBend5-jump-startup-Action-v2'
ACTION = 'GENGAR_GHOST_HOVER_JUMP_STARTUP_V2'
MARKER = 'jump_startup_source.json'
# Root enables only after independent integer/quarter/source review.
EXPECTED_PROFILE_SHA = '9c9dc0bcf1a333aab2f22177e9c8cd9e794a8858cd244d59559adf6d578d8d23'
QUALIFIED_VISUAL_ID = 'integer464b88a0652934a5875b5e2113446259e1494bb245e0bac5ced0db1b68cbaf67-quarterd4b002836d927aba599fe300070e411fd7a9271cc69db18f94b1c26571d965ca'
AUTHOR_SHA = '9481ac1639690c7e7a65360ae296fefdbec9e417384c47122147f1089739fd5a'
GENERATOR_SHA = 'eb2dc2a5adc6ce9a25bd409d1a8466b740470634402a7c76e3aa5a64aafd334f'


def need(ok, text):
    if not ok:
        raise ValueError(text)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def chain(path):
    path = path.absolute()
    for p in [*reversed(path.parents), path]:
        if p.exists():
            need(not p.is_symlink() and not getattr(p.lstat(), 'st_file_attributes', 0) & 0x400,
                 'Reparse source/output path refused')
    return path


def inventory(root):
    result = {}
    for p in sorted(root.rglob('*')):
        chain(p)
        if p.is_file():
            result[p.relative_to(root).as_posix()] = sha(p)
        need(len(result) <= 1024, 'Exact bounded owned Gengar domain exceeded')
    return result


def helper_inventory():
    # Bounded source closure, before imports. Root freezes these exact files
    # for execution; no after-the-fact hash is used as a protection baseline.
    paths = {Path(__file__).absolute(), ROOT/'tests/test_gengar_fluid_legs.py',
        ROOT/'scripts/build_gengar_ghost_animations.py',
        ROOT/'scripts/validate_gengar_ghost_animations.py',
        ROOT/'scripts/repair_gengar_special_attachments.py'}
    paths.update((ROOT/'scripts').glob('gengar*.py'))
    paths.update((ROOT/'scripts/gengar').glob('*.py'))
    paths.update((ROOT/'scripts/ssb64_model').glob('*.py'))
    paths.update((ROOT/'smashremix_extra').rglob('*.py'))
    need(len(paths) <= 256, 'Bounded Gengar source/helper closure exceeded')
    return {str(p): sha(p) for p in sorted(paths)}


def load_code(name, path, tree=None, extra=None):
    need(name not in sys.modules, 'Fresh isolated Blender module context required: ' + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    if extra:
        module.__dict__.update(extra)
    sys.modules[name] = module
    if tree is None:
        spec.loader.exec_module(module)
    else:
        exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), module.__dict__)
    return module


def bind_owned_modules(package, report):
    """Route actual inputs before any model/layout reader can open a package."""
    path = ROOT/'scripts/gengar_model_contract.py'
    expected = ast.parse('CONTRACT_PATH=ROOT/"extra_characters/Gengar/model-abi-v1.json"').body[0]
    class ContractInput(ast.NodeTransformer):
        hits = 0
        def visit_Assign(self, n):
            if ast.dump(n) == ast.dump(expected):
                self.hits += 1
                n.value = ast.Name(id='_owned_contract', ctx=ast.Load())
                return n
            return self.generic_visit(n)
    adapter = ContractInput()
    tree = adapter.visit(ast.parse(path.read_bytes()))
    need(adapter.hits == 1, 'Exactly one documented model ABI input path required')
    import scripts
    model = load_code('scripts.gengar_model_contract', path, tree,
                      dict(_owned_contract=package/'model-abi-v1.json'))
    scripts.gengar_model_contract = model
    from scripts import gengar_runtime_layout as L
    L.PACKAGE = package
    L.CHARACTER = package/'character.bin'
    L.ANIMATIONS = package/'animations'
    L.RUNTIME_BLEND = package/'Gengar_Stadium2_Assets/gengar_runtime.blend'
    # Values remain the actual ABI paths, with only their Gengar-owned prefix
    # transported. No read may fall back to another package or artifact.
    def owned_path(value):
        p = Path(value)
        prefix = Path('extra_characters/Gengar')
        need(p.is_relative_to(prefix), 'ABI input is not Gengar-owned')
        return package/p.relative_to(prefix)
    L.SMD = owned_path(L.GEOMETRY['source']['path'])
    L.RUNTIME_BLEND = owned_path(L.CONTRACT['outputs']['blender']['path'])
    L.RUNTIME_TEXTURES = package/'assets/runtime_textures'
    from scripts import gengar_action_contract as AC
    AC.PACKAGE = package
    AC.fighter.cache_clear()
    from scripts import build_gengar_ghost_animations as G
    need(sha(Path(G.__file__)) == GENERATOR_SHA, 'Locked normal full-clip generator differs')
    for name, value in dict(PACKAGE=package, ANIMATIONS=package/'animations',
            SOURCES=package/'assets/animation_sources', LEDGER=package/'animation-coverage.json',
            POSE_BOOK=package/'ghost-pose-book.json').items():
        setattr(G, name, value)
    report['input_route_AST'] = dict(model_contract_input=adapter.hits,
        native_model= str(L.CHARACTER), source_only_no_canonical_fallback=True)
    return G, AC, L


def action_identity(A, package, metadata, profile):
    need(Path(bpy.data.filepath).absolute() == package/metadata['derivative_scene'],
         'Actual owned185 saved scene must be opened directly')
    need(len(bpy.data.actions) == profile['actual_saved_Action_count'] == 185
         and len(profile['original_Action_digests']) == 184
         and set(bpy.data.actions.keys()) == set(profile['original_Action_digests']) | {ACTION},
         'Exact184 historical Actions plus one named trial required')
    rig = bpy.data.objects.get('GengarRuntimeRig')
    need(rig is not None and len(rig.pose.bones) == 32 and 'GengarArticulated' in bpy.data.objects,
         'Actual selected source mesh/native32 rig required')
    # Exact sorted-key canonical aggregate, streamed one full Action at a time.
    # This is byte-equivalent to canonical({name: fullrecord,...}); no field
    # projection or record-memory shortcut changes the identity.
    aggregate = hashlib.sha256()
    aggregate.update(b'{')
    actual = {}
    for index, name in enumerate(sorted(profile['original_Action_digests'])):
        record = A.action_record(bpy.data.actions[name])
        raw = canonical(record)
        actual[name] = hashlib.sha256(raw).hexdigest()
        need(actual[name] == profile['original_Action_digests'][name],
             'Historical full Action record differs: ' + name)
        if index:
            aggregate.update(b',')
        aggregate.update(canonical(name))
        aggregate.update(b':')
        aggregate.update(raw)
    aggregate.update(b'}')
    need(aggregate.hexdigest() == profile['original_Action_aggregate_SHA256'],
         'Exact canonical complete184 history aggregate differs')
    trial = bpy.data.actions[ACTION]
    need(canonical(A.action_record(trial)) == canonical(profile['trial_Action_record'])
         and metadata['blender_actions']['HOVER_JUMP'] == ACTION
         and len(metadata['blender_actions']) == 161,
         'Actual named trial and161 active clip bindings differ')
    old_jump = bpy.data.actions['GENGAR_GHOST_HOVER_JUMP']
    need(canonical(A.tail_record(old_jump)) == canonical(A.tail_record(trial)),
         'Saved curve metadata4..36 differs from retained original Action')
    return dict(actual_saved_Actions=185, historical_Actions=184, named_authored_Actions=162,
        active_native_clips=161, per_Action_SHA256=actual,
        original_Action_aggregate_SHA256=aggregate.hexdigest(), trial_record_exact=True,
        trial_record_SHA256=digest(A.action_record(trial)), saved_curve_tail4_to36_exact=True)


def normal_generation(G, package, stage, book, profile):
    rows = G.installed_bindings()
    grouped = {}
    for row in rows:
        if row['animation']:
            grouped.setdefault(row['animation'], []).append(row)
    need(len(rows) == 229 and len(grouped) == 161 and set(grouped) == set(book['clips'])
         and 'ARTICULATION_TEST' not in grouped, 'Exact161 active clips/229 bindings required')
    source_manifest = json.loads((G.SOURCES/'manifest.json').read_bytes())
    for stem, entry in source_manifest['files'].items():
        need(sha(G.SOURCES/f'{stem}.bin') == entry['sha256'], 'Preserved native source differs: ' + stem)
    need((package/'moveset/LICK.bin').read_bytes() == G.lick_moveset(),
         'Current owned Lick event bytes differ from existing recipe')
    art = json.loads((package/'assets/animation-direction-sources.json').read_bytes())
    recipe = profile['native_control_recipe']
    need(recipe['base_generator_sha256'] == GENERATOR_SHA and recipe['rejoin_clock'] == 4
         and recipe['first_pose']['scale'] == 1.0
         and canonical(recipe['first_pose']) == canonical(book['clips']['HOVER_JUMP']['key_poses'][0]['pose']),
         'Explicit unit-scale source-native recipe and owned pose book differ')
    original = G.choreography
    hits = []
    def selected(stem, duration, **kwargs):
        keys = original(stem, duration, **kwargs)
        if stem == 'HOVER_JUMP':
            need(keys[0][0] == 0 and keys[1][0] == 4, 'Only declared Jump first control is replaceable')
            hits.append(stem)
            return [(0.0, recipe['first_pose']), *keys[1:]]
        return keys
    G.choreography = selected
    entries, fresh, transports = {}, [], []
    try:
        for stem, uses in sorted(grouped.items()):
            source_stem = 'HOVER_JUMP' if stem.startswith('FLIGHT_LIFT_') else stem
            encoded, entry = G.build_clip(stem, uses, (G.SOURCES/f'{source_stem}.bin').read_bytes(), art)
            target = stage/'animations'/f'{stem}.bin'
            need(encoded == (package/'animations'/f'{stem}.bin').read_bytes()
                 and hashlib.sha256(encoded).hexdigest() == book['clips'][stem]['sha256'],
                 'Fresh whole normal clip does not reproduce current owned RAW: ' + stem)
            # Preserve CURRENT actual generation metadata. Compare its sole
            # source-path transport separately, without retaining a stale map.
            comparison = json.loads(canonical(entry))
            movesets = {}
            for text, value in comparison['moveset_source_sha256'].items():
                p = Path(text)
                actual = ROOT/p
                if actual.is_relative_to(package):
                    logical = str(Path('extra_characters/Gengar')/actual.relative_to(package))
                    transports.append(dict(clip=stem, actual=text, logical=logical, SHA256=value))
                    movesets[logical] = value
                else:
                    movesets[text] = value
            comparison['moveset_source_sha256'] = movesets
            # The original V2 HOVER_JUMP entry was generated from another
            # private copy too. Normalize that exact owned moveset path only.
            expected = json.loads(canonical(book['clips'][stem]))
            expected_movesets = {}
            for text, value in expected['moveset_source_sha256'].items():
                if Path(text).as_posix().endswith('/Gengar/moveset/LICK.bin'):
                    expected_movesets[str(Path('extra_characters/Gengar/moveset/LICK.bin'))] = value
                else:
                    expected_movesets[text] = value
            expected['moveset_source_sha256'] = expected_movesets
            need(canonical(comparison) == canonical(expected),
                 'Full fresh clip metadata differs beyond explicit owned path transport: ' + stem)
            target.write_bytes(encoded)
            entries[stem] = entry
            fresh.append(dict(clip=stem, file=f'animations/{stem}.bin', SHA256=sha(target), bytes=len(encoded)))
            print(f'Fresh {stem}: {len(encoded)} bytes', flush=True)
    finally:
        G.choreography = original
    need(hits == ['HOVER_JUMP'] and len(fresh) == 161, 'Exactly one declared first-control substitution required')
    return entries, fresh, transports


def existing_validation(stage, report):
    path = ROOT/'scripts/validate_gengar_ghost_animations.py'
    expected = ast.parse('ROOT/source_path', mode='eval').body
    def source_path(text):
        p = Path(text)
        prefix = Path('extra_characters/Gengar')
        if p.is_relative_to(prefix):
            return stage/p.relative_to(prefix)
        return ROOT/p
    class OwnedMoveset(ast.NodeTransformer):
        hits = 0
        def visit_BinOp(self, node):
            if ast.dump(node) == ast.dump(expected):
                self.hits += 1
                return ast.parse('_owned_moveset_path(source_path)', mode='eval').body
            return self.generic_visit(node)
    route = OwnedMoveset()
    tree = route.visit(ast.parse(path.read_bytes()))
    need(route.hits == 1, 'Exactly one existing validator moveset input route required')
    V = load_code('scripts.validate_gengar_ghost_animations', path, tree,
                  dict(_owned_moveset_path=source_path))
    # Keep the owned pose book/ledger immutable. Only the actual fresh bank is
    # supplied to the unchanged audit; its main() writes metadata and is unused.
    V.PACKAGE, V.SOURCES, V.CHARACTER = stage, stage/'assets/animation_sources', stage/'character.bin'
    report['validator_result'] = V.audit(stage/'animations')
    need(report['validator_result']['status'] == 'passed'
         and report['validator_result']['clip_count'] == 161
         and report['validator_result']['binding_count'] == 229,
         'Every unchanged existing offline animation assertion must pass')
    from scripts import gengar_runtime_layout as L
    L.PACKAGE, L.CHARACTER = stage, stage/'character.bin'
    test = ROOT/'tests/test_gengar_fluid_legs.py'
    T = load_code('_gengar_unchanged_fluid_legs_on_owned_repeat512', test)
    need(T.PACKAGE == stage and T.CHARACTER == stage/'character.bin',
         'Unchanged fluid-leg tests must consume actual fresh512')
    suite = unittest.defaultTestLoader.loadTestsFromModule(T)
    output = io.StringIO()
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    report['unchanged_fluid_leg_tests'] = dict(source=str(test), SHA256=sha(test),
        tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        skipped=len(result.skipped), successful=result.wasSuccessful(), output=output.getvalue())
    need(result.testsRun == 4 and result.wasSuccessful() and not result.skipped,
         'All four original fluid-leg tests must pass unchanged')
    report['validator_moveset_input_AST_matches'] = route.hits


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--source-package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    need(EXPECTED_PROFILE_SHA is not None and QUALIFIED_VISUAL_ID is not None,
         'Actual source/complete visual review pins pending; repeat disabled')
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    package, out = chain(args.source_package), chain(args.output)
    need(package.is_relative_to(ROOT) and out.is_relative_to(ROOT/'artifacts') and not out.exists()
         and not out.is_relative_to(package) and not package.is_relative_to(out),
         'Exact owned input and fresh disjoint ignored output required')
    profile_path = package/MARKER
    need(sha(profile_path) == EXPECTED_PROFILE_SHA, 'Actual reviewed owned512 profile differs')
    profile = json.loads(profile_path.read_bytes())
    before = inventory(package)
    need(profile['schema'] == SOURCE_SCHEMA and len(before) == 512
         and set(before) == set(profile['candidate511_RAW']) | {MARKER}
         and {n: h for n, h in before.items() if n != MARKER} == profile['candidate511_RAW'],
         'Complete honest owned512 package required')
    need(profile['actual_saved_Action_count'] == 185 and profile['named_authored_Action_count'] == 162
         and profile['authored_native_clips'] == 161 and profile['bindings'] == 229
         and profile['native_tail4_to36_quarters_exact'] and profile['saved_tail4_to36_quarters_exact']
         and profile['other160_authored_clips_and_retained_ARTICULATION_TEST_RAW_exact']
         and profile['runtime_or_physics_or_model_changed'] is False,
         'Exact unit-scale V2 source/native role required')
    metadata = json.loads((package/'animation-actions.json').read_bytes())
    book = json.loads((package/'ghost-pose-book.json').read_bytes())
    need(metadata['blender_library_sha256'] == sha(package/metadata['derivative_scene'])
         and book['clips']['HOVER_JUMP']['sha256'] == before['animations/HOVER_JUMP.bin'],
         'Actual saved source and current packet identities differ')
    protected = {ROOT/'src/InputDelay.asm': sha(ROOT/'src/InputDelay.asm'),
                 ROOT/'smashremix/src/InputDelay.asm': sha(ROOT/'smashremix/src/InputDelay.asm')}
    canonical_package = ROOT/'extra_characters/Gengar'
    canonical_before = inventory(canonical_package) if canonical_package.exists() else None
    out.mkdir(parents=True)
    started = time.monotonic()
    report = dict(schema=SCHEMA, passed=False, source_profile_SHA256=EXPECTED_PROFILE_SHA,
        qualified_visual_identity=QUALIFIED_VISUAL_ID, source_inputs_RAW=before,
        source_package=str(package), output=str(out/'Gengar'), native_or_public_accepted=False,
        source_saved=False, diagnostic_ARTICULATION_TEST_preserved_not_regenerated=True)
    helpers = helper_inventory()
    try:
        import numpy
        need(sys.version_info[:2] == (3, 13) and numpy.__version__ == '2.3.4'
             and Path(numpy.__file__).absolute().is_relative_to(Path(bpy.app.binary_path).absolute().parent),
             'Exact locked Blender Python3.13/NumPy2.3.4 bundle required')
        author_path = ROOT/'scripts/gengar/author_jump_startup_v1.py'
        need(sha(author_path) == AUTHOR_SHA, 'Exact original source-record/dependency utility required')
        A = load_code('_gengar_source_record_utilities_only', author_path)
        report['dependencies'] = dict(Python=list(sys.version_info[:3]),
            numpy_version=numpy.__version__, numpy_file=numpy.__file__, yaml=A.locked_pure_yaml())
        need(all(p in sys.path for p in ORIGINAL_SYS_PATH)
             and str(ROOT/'.venv/Lib/site-packages') not in sys.path,
             'Original Blender paths retained; whole venv site-packages must not be exposed')
        report['Action_identity'] = action_identity(A, package, metadata, profile)
        G, AC, L = bind_owned_modules(package, report)
        stage = out/'Gengar'
        shutil.copytree(package, stage)
        entries, fresh, transports = normal_generation(G, package, stage, book, profile)
        report.update(generation_report=entries, fresh_authored_clips=fresh,
            fresh_moveset_source_path_transports=transports, all161_fresh_RAW_exact=True)
        existing_validation(stage, report)
        report['output_inputs_RAW'] = inventory(stage)
        report['whole512_RAW_exact'] = report['output_inputs_RAW'] == before
        need(report['whole512_RAW_exact'], 'Whole fresh512 output differs')
        report['passed'] = True
    except BaseException as error:
        report['error'] = dict(type=type(error).__name__, message=str(error))
        raise
    finally:
        # Capture all actually imported repository Python helpers; imported
        # modules are read-only. Their import-time and execution RAW pins are
        # supplied independently by Root's frozen readiness closure.
        report['consumed_helpers_RAW'] = {str(Path(m.__file__).absolute()): sha(Path(m.__file__).absolute())
            for m in list(sys.modules.values()) if getattr(m, '__file__', None)
            and Path(m.__file__).absolute().is_relative_to(ROOT)
            and Path(m.__file__).suffix == '.py' and Path(m.__file__).is_file()}
        checks = dict(source512_RAW_exact=inventory(package) == before,
            canonical_untouched=(canonical_before is None or inventory(canonical_package) == canonical_before),
            both_InputDelay_exact=all(sha(p) == h for p, h in protected.items()),
            consumed_source_helper_closure_exact=all(sha(Path(p)) == h for p, h in helpers.items()))
        report['protected_helpers_RAW'] = helpers
        report.update(protections=checks, passed=report['passed'] and all(checks.values()),
                      elapsed_seconds=time.monotonic() - started)
        (out/'repeat-export.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        if 'error' not in report:
            need(all(checks.values()), 'Protected source/helper/InputDelay changed')


if __name__ == '__main__':
    main()
