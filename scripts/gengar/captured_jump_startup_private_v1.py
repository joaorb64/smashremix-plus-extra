"""Disabled honest private512 Gengar compiled readback/constructor metadata.

The scoped capture has its own build schema and actual derived fighter ID.
It is never projected into historical511/R3 authority. Native engine845 and
the existing32+static auxiliary domain remain unchanged. Root alone enables
readback after pinning the actual capture; native observers are a later gate.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).absolute().parents[2]
BASE = Path(__file__).with_name('captured_native_context_v1.py')
BASE_SHA = '46d7259370f9e397394c8bf94b34fbfb72e6755518a6bad430988a61aa1b1bae'
ENGINE = ROOT/'scripts/blitz/probe_native_movement_battle_v1.py'
ENGINE_SHA = '8458381c54e82f866e300e308fc049609f699f8d3563a2596e698dd5147a6308'
BUILD_SCHEMA = 'gengar-unit-scale512-private-scoped-capture-v1'
SCHEMA = 'gengar-unit-scale512-private-compiled-readback-v1'
SOURCE_SCHEMA = 'gengar-private-unit-scale-KneeBend5-jump-startup-Action-v2'
EXPECTED_BUILD_SHA = '9e688d99c350e62e7a4753511b4f412629a25a58aaab80689eb24b570dadd7c3'
EXPECTED_ROM_SHA = '411b50f45be8c42edb1eeb472dc092c12b21280df0103c0d05f6bb67a734283c'
EXPECTED_SYMBOLS_SHA = 'd9859a5f690f6d328835f85bb655d118da1a1cd942de1d1eeb7981b1fad74c98'
EXPECTED_PROFILE_SHA = '9c9dc0bcf1a333aab2f22177e9c8cd9e794a8858cd244d59559adf6d578d8d23'
EXPECTED_READBACK_SHA = None
BACKUPS = tuple('Gengar_Stadium2_Assets/'+name+'.blend1' for name in (
    'gengar_ghost_polish', 'gengar_model_v1', 'gengar_model_v1_animation',
    'gengar_runtime', 'gengar_runtime_candidate', 'gengar_runtime_custom_idle'))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def base():
    need(sha(BASE) == BASE_SHA and sha(ENGINE) == ENGINE_SHA,
         'Frozen original metadata/native engine differs')
    return module(BASE, '_gengar_preserved_readback_and_engine845_metadata_utilities')


def check_boot(rom):
    actual = rom.offset(0x80400000)
    expected = {0x2C00000: 0x3C0402C0, 0x3C00000: 0x3C0403C0}
    need(actual in expected and struct.unpack_from('>I', rom.data, 0x1040)[0] == expected[actual],
         'Actual scoped BootDMA word and native mapper disagree')
    return dict(custom_source=actual, boot_word=expected[actual],
                schema='actual-compiled-BootDMA-derived-2C-or-3C-v1')


def private_prefix(cap, rom_sha, symbols_sha):
    need(all(x is not None for x in (EXPECTED_BUILD_SHA, EXPECTED_ROM_SHA,
                                    EXPECTED_SYMBOLS_SHA, EXPECTED_PROFILE_SHA)),
         'Actual private compiled identities pending; reader disabled')
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    B = base()
    need(sha(cap/'build.json') == EXPECTED_BUILD_SHA, 'Exact actual private build record required')
    build = json.loads((cap/'build.json').read_bytes())
    need(build['schema'] == BUILD_SCHEMA and build['passed'] and not build['installed']
         and not build['native_or_public_accepted'] and all(build['protections'].values())
         and [s['name'] for s in build['steps']] == ['append', 'assemble']
         and all(s['exit_code'] == 0 for s in build['steps']),
         'Honest successful isolated scoped capture required')
    need(sha(cap/'Gengar-private.z64') == EXPECTED_ROM_SHA == rom_sha == build['rom_sha256']
         and sha(cap/'symbols.log') == EXPECTED_SYMBOLS_SHA == symbols_sha == build['symbols_sha256'],
         'Actual new ROM/symbol identities required')
    source, processed = B.inventory(cap/'inputs'), B.inventory(cap/'processed')
    need(len(source) == 512 and source == build['source_inputs_RAW']
         and processed == build['processed_inputs_RAW'], 'Complete current private source/processed ledgers required')
    need(sha(cap/'inputs/jump_startup_source.json') == EXPECTED_PROFILE_SHA,
         'Exact reviewed current owned512 profile required')
    profile = json.loads((cap/'inputs/jump_startup_source.json').read_bytes())
    need(profile['schema'] == SOURCE_SCHEMA and profile['actual_saved_Action_count'] == 185
         and profile['named_authored_Action_count'] == 162 and profile['authored_native_clips'] == 161
         and profile['bindings'] == 229 and len(profile['original_Action_digests']) == 184
         and set(source) == set(profile['candidate511_RAW']) | {'jump_startup_source.json'}
         and {n: h for n, h in source.items() if n != 'jump_startup_source.json'} == profile['candidate511_RAW'],
         'Honest185 saved/184 history/162 named/161 native/512 role required')
    need(set(BACKUPS) <= set(source) and len(set(source)-set(BACKUPS)) == 506,
         'Exact six retained historical backup paths required; no arbitrary source filtering')
    # Fresh six selected generated copies must equal the complete captured
    # assembler source map, before consuming any compiled table information.
    generated = build['generated_src_RAW']
    need(0 < len(generated) <= 8192, 'Explicit bounded full generated-src ledger required')
    actual = {}
    for p in sorted((cap/'generated-src').rglob('*')):
        B.chain(p)
        if p.is_file():
            actual[p.relative_to(cap/'generated-src').as_posix()] = sha(p)
        need(len(actual) <= 8192, 'Generated-src physical domain exceeds its own bound')
    need(actual == generated, 'Complete actual generated source inventory differs')
    selected = {}
    for name in ('File', 'Character', 'CharacterSelect', 'TagTeam', 'FGM', 'SRAM'):
        selected[name+'.asm'] = sha(cap/(name+'.asm'))
        need(selected[name+'.asm'] == generated[name+'.asm'], 'Selected generated source copy differs: '+name)
    need(selected['File.asm'] == build['File_sha256'], 'Actual File definitions identity differs')
    contract = json.loads((cap/'inputs/model-abi-v1.json').read_bytes())
    coverage = json.loads((cap/'inputs/animation-coverage.json').read_bytes())
    book = json.loads((cap/'inputs/ghost-pose-book.json').read_bytes())
    metadata = json.loads((cap/'inputs/animation-actions.json').read_bytes())
    need(contract['runtime_abi']['joint_count'] == 32 and len(contract['runtime_abi']['joints']) == 32
         and coverage['clip_count'] == 161 and coverage['binding_count'] == 229
         and len(coverage['bindings']) == 229 and len(book['clips']) == 161
         and metadata['blender_actions']['HOVER_JUMP'] == 'GENGAR_GHOST_HOVER_JUMP_STARTUP_V2'
         and metadata['blender_library_sha256'] == source[metadata['derivative_scene']],
         'Actual private saved source/native binding/typed32 role differs')
    # Existing typed static-domain code uses the frozen Model ABI constants;
    # establish identity without treating this actual512 source as511.
    need(sha(ROOT/'extra_characters/Gengar/model-abi-v1.json') == source['model-abi-v1.json'],
         'Current immutable typed Model ABI differs from actual capture')
    protected = {str(cap/name): sha(cap/name) for name in (
        'build.json', 'Gengar-private.z64', 'symbols.log', *selected)}
    protected[str(ENGINE)] = ENGINE_SHA
    protected[str(BASE)] = BASE_SHA
    return dict(build=build, source=source, processed=processed, contract=contract,
        coverage=coverage, book=book, tracked={n: h for n, h in source.items() if n not in BACKUPS},
        rom_name='Gengar-private.z64', _private_protected=protected,
        _private_selected=selected)


class ScopedReadback(ast.NodeTransformer):
    """Keep native table/model/File checks; replace only captured-role metadata."""
    def __init__(self):
        self.hits = dict(prefix=0, boot=0, fighter=0, report=0, protected=0, metadata=0)

    def visit_FunctionDef(self, n):
        if n.name != 'load_subject':
            return self.generic_visit(n)
        start = next(i for i, x in enumerate(n.body) if ast.dump(x) == ast.dump(ast.parse(
            'sys.path[:0]=[str(ROOT),str(ROOT/"tests")]').body[0]))
        # This is the exact metadata-only prefix before any existing heavy
        # native table/model read. It becomes the truthful scoped build role.
        self.hits['prefix'] += 1
        n.body[:start] = ast.parse(
            '_prefix=_private_prefix(cap,rom_sha,symbols_sha)\n'
            'build=_prefix["build"]\nsource=_prefix["source"]\nprocessed=_prefix["processed"]\n'
            'contract=_prefix["contract"]\ncoverage=_prefix["coverage"]\nbook=_prefix["book"]\n'
            'tracked=_prefix["tracked"]\nrom_name=_prefix["rom_name"]').body
        return self.generic_visit(n)

    def visit_Expr(self, n):
        boot = ast.parse("need(rom.offset(0x80400000)==0x3C00000 and int(build['boot']['boot_dma']['source'],16)==0x3C00000 and struct.unpack_from('>I',rom.data,0x1040)[0]==0x3C0403C0,'Actual matched BootDMA3C/native mapper proof required')").body[0]
        fighter = ast.parse("need(fighter==int(build['packages']['Gengar'],16)==authority['fighter_id'],'Derived actual GENGAR ID differs from this build')").body[0]
        if ast.dump(n) == ast.dump(boot):
            self.hits['boot'] += 1
            return ast.parse('boot_mapping=_check_boot(rom)').body[0]
        if ast.dump(n) == ast.dump(fighter):
            self.hits['fighter'] += 1
            return ast.parse("need(fighter==build['fighter_id'] and 0<=fighter<build['roster_count'],'Actual scoped GENGAR ID differs from matching compiled FTData table')").body[0]
        return self.generic_visit(n)

    def visit_Assign(self, n):
        if (len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id == 'protected'):
            self.hits['protected'] += 1
            return ast.parse('protected=dict(_prefix["_private_protected"])').body[0]
        return self.generic_visit(n)

    def visit_Call(self, n):
        if (isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                and n.func.value.id == 'protected' and n.func.attr == 'update'):
            # The existing update contains authority_path/AUTHORITY_SHA, which
            # belong to R3 only. Current scoped capture uses its real build pin.
            self.hits['protected'] += 1
            return ast.parse('protected.update({str(cap/"build.json"):EXPECTED_BUILD_SHA})', mode='eval').body
        if (isinstance(n.func, ast.Name) and n.func.id == 'dict'
                and any(k.arg == 'raw_source_files' for k in n.keywords)):
            self.hits['report'] += 1
            replacements = dict(authority_SHA256='None',
                parent_build_receipt_SHA256='EXPECTED_BUILD_SHA', raw_source_files='512',
                tracked_build_files='506')
            for k in n.keywords:
                if k.arg in replacements:
                    k.value = ast.parse(replacements[k.arg], mode='eval').body
            n.keywords.extend(ast.parse('dict(source_profile_SHA256=EXPECTED_PROFILE_SHA,boot_mapping=boot_mapping,source_role="actual185-saved-184-history-162-named-161-native-private512",selected_generated_sources=_prefix["_private_selected"])',mode='eval').body.keywords)
            return n
        return self.generic_visit(n)


def load_subject(cap, rom_sha, symbols_sha):
    B = base()
    original = ast.parse(BASE.read_bytes())
    function = next(n for n in original.body if isinstance(n, ast.FunctionDef) and n.name == 'load_subject')
    adapter = ScopedReadback()
    tree = adapter.visit(ast.Module(body=[function], type_ignores=[]))
    need(adapter.hits == dict(prefix=1, boot=1, fighter=1, report=1, protected=2, metadata=0),
         'Exact scoped-role/native readback boundary differs: '+repr(adapter.hits))
    ns = dict(B.__dict__)
    ns.update(SCHEMA=SCHEMA, SOURCE='inputs', PROCESSED='processed',
        EXPECTED_BUILD_SHA=EXPECTED_BUILD_SHA, EXPECTED_PROFILE_SHA=EXPECTED_PROFILE_SHA,
        _private_prefix=private_prefix, _check_boot=check_boot)
    exec(compile(ast.fix_missing_locations(tree), str(BASE)+'::<actual512-scoped-capture-only>', 'exec'), ns)
    view = ns['load_subject'](cap, None, rom_sha, symbols_sha)
    # Honest constructor metadata for a future separately reviewed observer.
    view['constructor_metadata'] = dict(schema=SCHEMA, rom_sha256=rom_sha,
        symbols_sha256=symbols_sha, package_sha256=view['source'])
    view['report']['scoped_role_AST'] = adapter.hits
    return view


def constructor_tree(view):
    """Preparation only; same75 q.* engine expressions, no CPU/pose changes."""
    B = base()
    B.SCHEMA = SCHEMA
    tree, hits = B.constructor_tree(view)
    class Paths(ast.NodeTransformer):
        source = 0
        processed = 0
        def visit_Constant(self, n):
            if n.value == 'source-snapshot-Gengar':
                self.source += 1
                n.value = 'inputs'
            elif n.value == 'processed-Gengar':
                self.processed += 1
                n.value = 'processed'
            return n
    p = Paths()
    tree = p.visit(tree)
    need((p.source, p.processed) == (1, 1), 'Exact actual512 constructor input paths required')
    return ast.fix_missing_locations(tree), dict(inherited=hits, scoped_source_paths=1, scoped_processed_paths=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--readback-only', action='store_true', required=True)
    args = parser.parse_args()
    need(EXPECTED_BUILD_SHA is not None, 'Actual compiled identities pending; reader disabled')
    B = base()
    cap, out = B.chain(args.capture), B.chain(args.output)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts')
         and not out.is_relative_to(cap) and not cap.is_relative_to(out), 'Fresh disjoint ignored output required')
    before = dict(source=B.inventory(cap/'inputs'), processed=B.inventory(cap/'processed'))
    view = load_subject(cap, EXPECTED_ROM_SHA, EXPECTED_SYMBOLS_SHA)
    need(before == dict(source=B.inventory(cap/'inputs'), processed=B.inventory(cap/'processed'))
         and all(sha(Path(p)) == h for p, h in view['protected_capture_inputs'].items()),
         'Actual private captured inputs changed')
    need(all(sha(Path(p)) == h for p, h in view['report']['consumed_helper_SHA256'].items()),
         'Existing consumed readback helpers changed')
    report = view['report']
    report.update(adapter_SHA256=sha(Path(__file__).absolute()), frozen_engine_SHA256=ENGINE_SHA,
        captured_inputs_unchanged=True, constructor_requested=False, constructor_or_observer_executed=False,
        native_or_public_accepted=False)
    out.mkdir(parents=True)
    (out/'captured-Gengar-private512-readback.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
