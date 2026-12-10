"""Disabled explicit full29/Gengar511 readback and constructor metadata role.

No native clock observer is supplied. Frozen engine845 remains immutable; only
its subject metadata is adapted. Every ROM/table read requires Root's shared
lease and a separately pinned truthful capture authority. No source is written.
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
ENGINE = ROOT / 'scripts/blitz/probe_native_movement_battle_v1.py'
ENGINE_SHA = '8458381c54e82f866e300e308fc049609f699f8d3563a2596e698dd5147a6308'
AUTHORITY_SHA = None
SCHEMA = 'gengar-current-full29-native-clock-context-v1'
AUTHORITY_SCHEMA = 'gengar-current-full29-captured-authority-v1'
SOURCE = 'source-snapshot-Gengar'
PROCESSED = 'processed-Gengar'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def chain(path):
    p = path.absolute()
    for node in [*reversed(p.parents), p]:
        if node.exists():
            need(not node.is_symlink() and not getattr(node.lstat(), 'st_file_attributes', 0) & 0x400,
                 'Reparse capture/output path refused')
    return p


def inventory(root):
    root = chain(root)
    result = {}
    for p in sorted(root.rglob('*')):
        need(not p.is_symlink() and not getattr(p.lstat(), 'st_file_attributes', 0) & 0x400,
             'Reparse capture input refused')
        if p.is_file():
            result[p.relative_to(root).as_posix()] = sha(p)
        need(len(result) <= 2048, 'Bounded Gengar capture inventory exceeded')
    return result


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def load_subject(cap, authority_path, rom_sha, symbols_sha):
    need(AUTHORITY_SHA is not None, 'Gengar full29 capture authority is pending; adapter disabled')
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    need(sha(authority_path) == AUTHORITY_SHA, 'Exact Root capture authority required')
    authority = json.loads(authority_path.read_bytes())
    need(authority['schema'] == AUTHORITY_SCHEMA and authority['passed'] is True,
         'Honest full29/Gengar captured authority required')
    need(sha(ENGINE) == ENGINE_SHA, 'Frozen native constructor engine differs')
    need({'build-receipt.json', 'File.asm', 'symbols.log', 'package-before.json', 'package-after.json'}
         <= set(authority['parent_evidence_SHA256']), 'Complete actual parent evidence identity required')
    # These are actual parent records, never overwritten by private build.json.
    for name, digest in authority['parent_evidence_SHA256'].items():
        need('/' not in name and '\\' not in name and sha(cap / name) == digest,
             'Actual parent capture evidence differs: ' + name)
    build = json.loads((cap / 'build-receipt.json').read_bytes())
    need(build['package_count'] == 29 and build['append_exit'] == build['assemble_exit'] == 0
         and build['package_inputs_unchanged'] and build['source_inputs_unchanged'],
         'Actual successful full29 build required')
    rom_name = authority['ROM_filename']
    need(Path(rom_name).name == rom_name and sha(cap / rom_name) == rom_sha == authority['ROM_sha256'] == build['rom_sha256'],
         'Matching actual full29 ROM required')
    need(sha(cap / 'symbols.log') == symbols_sha == authority['symbols_sha256'] == build['boot']['symbols_sha256'],
         'Matching actual full29 symbols required')
    source = inventory(cap / SOURCE)
    processed = inventory(cap / PROCESSED)
    need(len(source) == 511 and source == authority['source511_SHA256'], 'Exact captured physical511 Gengar inputs required')
    need(processed == authority['processed_SHA256'], 'Exact captured processed Gengar domain required')
    before = json.loads((cap / 'package-before.json').read_bytes())
    prefix = 'extra_characters/Gengar/'
    tracked = {n.replace('\\', '/')[len(prefix):]: h for n, h in before.items()
               if n.replace('\\', '/').startswith(prefix)}
    need(len(tracked) == 505 and all(source.get(n) == h for n, h in tracked.items()),
         'Actual505 tracked build inputs must match captured511; ignored extras are retained separately')
    contract = json.loads((cap / SOURCE / 'model-abi-v1.json').read_bytes())
    need(sha(ROOT/'extra_characters/Gengar/model-abi-v1.json') == source['model-abi-v1.json'],
         'Current typed contract must equal the exact captured contract')
    coverage = json.loads((cap / SOURCE / 'animation-coverage.json').read_bytes())
    book = json.loads((cap / SOURCE / 'ghost-pose-book.json').read_bytes())
    need(contract['runtime_abi']['joint_count'] == 32 and len(contract['runtime_abi']['joints']) == 32
         and coverage['clip_count'] == 161 and coverage['binding_count'] == 229
         and len(coverage['bindings']) == 229 and len(book['clips']) == 161,
         'Exact actual Gengar32/161/229 source role required')

    # Heavy readback starts only after the explicit lease, authority and inputs.
    sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
    from scripts.bomberman.probe_native_source_throw_v1 import InitRom
    from tests.blitz_mips import symbols
    from tests.css_native_files import compiled_file_table
    from scripts.gengar_action_contract import MF
    from scripts.gengar.audit_movement_transitions_v2 import typed_domain
    rom = InitRom(cap / rom_name)
    labels = symbols(cap / 'symbols.log')
    need(rom.offset(0x80400000) == 0x3C00000
         and int(build['boot']['boot_dma']['source'], 16) == 0x3C00000
         and struct.unpack_from('>I', rom.data, 0x1040)[0] == 0x3C0403C0,
         'Actual matched BootDMA3C/native mapper proof required')
    ft = labels['Character.GENGAR_character_struct']
    fighter = rom.fighter_id(ft)
    need(fighter == int(build['packages']['Gengar'], 16) == authority['fighter_id'],
         'Derived actual GENGAR ID differs from this build')
    table = compiled_file_table(rom)
    ids = {name: int(value, 16) for name, value in re.findall(
        r'constant\s+(GENGAR_[A-Za-z0-9_]+)\(0x([0-9a-fA-F]+)\)', (cap / 'File.asm').read_text())}
    main_id, model_id = rom.word(ft), rom.word(ft + 0xC)
    need((main_id, model_id) == (ids['GENGAR_MAIN'], ids['GENGAR_CHARACTER']),
         'Actual File definitions and GENGAR FTData pair disagree')
    pair = {}
    for name, fid, filename in (('Main', main_id, 'main.bin'), ('model', model_id, 'character.bin')):
        actual = bytes(table[fid].extract('data'))
        need(actual == (cap / PROCESSED / filename).read_bytes(), 'Compiled/processed pair differs: ' + name)
        pair[name] = dict(file_id=fid, bytes=len(actual), SHA256=hashlib.sha256(actual).hexdigest(),
                          source_RAW_SHA256=source[filename], processed_SHA256=processed[filename])
    source_fighter = MF.load(cap / SOURCE / 'main.bin', cap / SOURCE / 'character.bin',
                             main_int_head=0x1C0, main_ext_head=0, char_int_head=4)
    processed_fighter = MF.load(cap / PROCESSED / 'main.bin', cap / PROCESSED / 'character.bin',
                                main_int_head=0x1C0, main_ext_head=0, char_int_head=4)
    domains = dict(source=typed_domain(source_fighter), processed=typed_domain(processed_fighter))
    setup = {}
    for name, f in (('source', source_fighter), ('processed', processed_fighter)):
        where = f.ptr_main(f.attr + 0x29C)
        need(where is not None and where[0] == 'main', 'Actual own setup mask must be in matching Main')
        words = struct.unpack_from('>2I', f.main, where[1])
        need(words == (0xFFFFFFFF, 0), 'Exact32 setup / unbuilt static auxiliary mask required')
        setup[name] = dict(offset=where[1], words=list(words))

    motion_aliases = {n.removeprefix('GENGAR_ANIM_'): i for n, i in ids.items() if n.startswith('GENGAR_ANIM_')}
    packets = {Path(n).stem: h for n, h in source.items() if n.startswith('animations/') and n.endswith('.bin')}
    need(set(motion_aliases) == set(packets) and len(packets) == 162
         and set(packets) - set(book['clips']) == {'ARTICULATION_TEST'},
         'Exact161 authored plus retained articulation diagnostic motion File domain required')
    resources = {}
    for stem, fid in sorted(motion_aliases.items()):
        actual = bytes(table[fid].extract('data'))
        need(hashlib.sha256(actual).hexdigest() == packets[stem]
             and actual == (cap / SOURCE / 'animations' / (stem + '.bin')).read_bytes(),
             'Actual captured motion File differs: ' + stem)
        if stem in book['clips']:
            need(packets[stem] == book['clips'][stem]['sha256'], 'Current authored motion identity differs: ' + stem)
        resources[stem] = dict(file_id=fid, bytes=len(actual), SHA256=packets[stem], authored=stem in book['clips'])
    need(set(book['clips']) <= set(resources), 'All161 current authored clips must be in compiled File inventory')
    descriptors = []
    for domain, array, count in (('main', rom.word(ft + 0x64), rom.word(ft + 0x6C)),
                                 ('menu', rom.word(ft + 0x68), rom.word(rom.word(ft + 0x70)))):
        need(0 < count <= 512, 'Exact bounded compiled motion extent required')
        for i in range(count):
            fid, offset, flags = struct.unpack('>3I', rom.block(array + i * 12, 12))
            row = dict(domain=domain, index=i, file_id_or_shield_offset=fid, event_offset=offset, flags=flags)
            if fid and not flags & 2:
                need(fid < len(table), 'Actual current motion File outside compiled table')
                actual = bytes(table[fid].extract('data'))
                row.update(File_id=fid, bytes=len(actual), SHA256=hashlib.sha256(actual).hexdigest())
            else:
                row['role'] = 'shieldpose-local offset' if flags & 2 else 'no animation File'
            descriptors.append(row)
    raw_fields = {}
    for name, off in (('dash_run_frames', 0x70), ('jumpsquat_frames', 0x34), ('gravity', 0x58),
                       ('aerial_jump_vel_x', 0x44), ('num_jumps', 0x64)):
        fmt = '>i' if name == 'num_jumps' else '>f'
        raw_fields[name] = {role: struct.unpack_from(fmt, f.main, f.attr + off)[0]
                            for role, f in (('source', source_fighter), ('processed', processed_fighter))}
    need(raw_fields['dash_run_frames']['processed'] == 16 and raw_fields['jumpsquat_frames']['processed'] == 5
         and raw_fields['num_jumps']['processed'] == 6
         and struct.pack('>f', raw_fields['gravity']['processed']) == struct.pack('>f', 1.9)
         and struct.pack('>f', raw_fields['aerial_jump_vel_x']['processed']) == struct.pack('>f', .4),
         'Actual processed Gengar movement overrides differ')
    report = dict(schema=SCHEMA, passed=True, constructor_or_observer_executed=False,
        authority_SHA256=AUTHORITY_SHA, parent_build_receipt_SHA256=sha(cap / 'build-receipt.json'),
        ROM_sha256=rom_sha, symbols_sha256=symbols_sha, actual_fighter_id=fighter,
        actual_FTData=ft, native_custom_ROM_source=rom.offset(0x80400000), File_count=len(table),
        raw_source_files=511, tracked_build_files=505, retained_untracked_or_ignored_inputs=sorted(set(source)-set(tracked)),
        pair=pair, typed_domains=domains, setup_masks=setup, raw_vs_processed_attributes=raw_fields,
        current_motion_Files=resources, all_current_main_menu_descriptors=descriptors,
        retained_non_gameplay_diagnostic='ARTICULATION_TEST',
        source_RAW_not_assumed_equal_processed=True, native_clock_or_gameplay_accepted=False)
    protected = {str(cap/name): h for name, h in authority['parent_evidence_SHA256'].items()}
    protected.update({str(cap/rom_name): rom_sha, str(authority_path): AUTHORITY_SHA,
                      str(ENGINE): ENGINE_SHA})
    helpers = {}
    for loaded in list(sys.modules.values()):
        name = getattr(loaded, '__file__', None)
        if name:
            path = Path(name).absolute()
            if path.is_relative_to(ROOT) and path.suffix == '.py' and path.is_file():
                helpers[str(path)] = sha(path)
    report['consumed_helper_SHA256'] = helpers
    return dict(report=report, model_contract=contract, coverage=coverage, source=source, ROM_filename=rom_name,
                protected_capture_inputs=protected,
                constructor_metadata=dict(schema=SCHEMA, rom_sha256=rom_sha, symbols_sha256=symbols_sha, package_sha256=source))


class Role(ast.NodeTransformer):
    """Metadata-only adaptations; all native initialization expressions retained."""
    def __init__(self, view):
        self.view = view
        self.hits = dict(schema=0, build=0, profile=0, bindings=0, rig_guard=0, binding_guard=0,
                         source_path=0, canonical=0, ft_label=0, processed=0, rom_name=0, report_schema=0)

    def visit_Tuple(self, n):
        if all(isinstance(x, ast.Constant) for x in n.elts) and [x.value for x in n.elts] == [
                'blitz-private-movement-polish-compiled-v2', 'blitz-private-movement-polish-compiled-v3']:
            self.hits['schema'] += 1
            return ast.Tuple(elts=[ast.Constant(SCHEMA)], ctx=ast.Load())
        return self.generic_visit(n)

    def visit_Assign(self, n):
        for name, expression, field in (
                ('build', "json.loads((cap/'build.json').read_bytes())", 'constructor_metadata'),
                ('profile', "json.loads((cap/'inputs/profile.json').read_bytes())", 'model_contract'),
                ('bindings', "json.loads((cap/'inputs/animation_sources.json').read_bytes())", 'coverage')):
            expected = ast.parse(name+'='+expression).body[0]
            if ast.dump(n) == ast.dump(expected):
                self.hits[name] += 1
                n.value = ast.Subscript(value=ast.Name(id='_gengar_view', ctx=ast.Load()),
                                        slice=ast.Constant(field), ctx=ast.Load())
                return n
        return self.generic_visit(n)

    def visit_Expr(self, n):
        for key, text in (
                ('rig_guard', "need(len(profile['joints'])==26,'Current native26 source required')"),
                ('binding_guard', "need(len(bindings['animations'])==73 if 'animations' in bindings else len(bindings)==73,'Current73 active binding domain required')")):
            if ast.dump(n) == ast.dump(ast.parse(text).body[0]):
                self.hits[key] += 1
                return ast.parse("need(_gengar_view['report']['passed'],'Exact authenticated full29/Gengar511 role required')").body[0]
        return self.generic_visit(n)

    def visit_BinOp(self, n):
        if ast.dump(n) == ast.dump(ast.parse("cap/'inputs'", mode='eval').body):
            self.hits['source_path'] += 1
            return ast.parse("cap/'source-snapshot-Gengar'", mode='eval').body
        return self.generic_visit(n)

    def visit_Constant(self, n):
        replacements = {'extra_characters/Blitz': ('canonical', 'extra_characters/Gengar'),
                        'Character.BLITZ_character_struct': ('ft_label', 'Character.GENGAR_character_struct'),
                        'processed-Blitz': ('processed', 'processed-Gengar'),
                        'ssb64asm_extra.z64': ('rom_name', self.view['ROM_filename']),
                        'blitz-fresh-native-battle-actor-status-context-v1': ('report_schema', SCHEMA)}
        if isinstance(n.value, str) and n.value in replacements:
            key, n.value = replacements[n.value]
            self.hits[key] += 1
        return n


def constructor_tree(view):
    need(sha(ENGINE) == ENGINE_SHA, 'Frozen constructor engine differs')
    adapter = Role(view)
    tree = adapter.visit(ast.parse(ENGINE.read_bytes()))
    need(adapter.hits == dict(schema=1, build=1, profile=1, bindings=1, rig_guard=1, binding_guard=1,
                             source_path=1, canonical=2, ft_label=2, processed=1, rom_name=2, report_schema=1),
         'Exact metadata-only constructor adapter shape differs: '+repr(adapter.hits))
    return ast.fix_missing_locations(tree), adapter.hits


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('capture', 'authority', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    for name in ('rom-sha256', 'symbols-sha256'):
        p.add_argument('--'+name, required=True)
    p.add_argument('--readback-only', action='store_true')
    p.add_argument('--observer', type=Path)
    p.add_argument('--observer-sha256')
    a = p.parse_args()
    need(AUTHORITY_SHA is not None, 'Root capture authority pending; Gengar adapter disabled')
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    cap, out, authority_path = chain(a.capture), chain(a.output), chain(a.authority)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts') and cap not in out.parents
         and cap != out and out not in cap.parents,
         'Fresh ignored output outside captured inputs required')
    before = dict(source=inventory(cap/SOURCE), processed=inventory(cap/PROCESSED))
    view = load_subject(cap, authority_path, a.rom_sha256, a.symbols_sha256)
    if a.readback_only:
        need(a.observer is None, 'Readback-only cannot execute an observer')
        out.mkdir(parents=True)
    else:
        need(a.observer is not None and a.observer_sha256 is not None, 'Separately reviewed actual observer required')
        tree, hits = constructor_tree(view)
        ns = dict(__name__='_gengar_explicit_full29_metadata_only_constructor', __file__=str(ENGINE), _gengar_view=view)
        exec(compile(tree, str(ENGINE)+'::<honest-full29-Gengar511-metadata-only>', 'exec'), ns)
        argv = sys.argv
        try:
            sys.argv = [str(ENGINE), '--capture', str(cap), '--output', str(out), '--observer', str(a.observer),
                        '--rom-sha256', a.rom_sha256, '--symbols-sha256', a.symbols_sha256,
                        '--observer-sha256', a.observer_sha256]
            ns['main']()
        finally:
            sys.argv = argv
    need(before == dict(source=inventory(cap/SOURCE), processed=inventory(cap/PROCESSED)),
         'Captured Gengar source/processed inputs changed')
    need(all(sha(Path(n)) == h for n, h in view['protected_capture_inputs'].items()),
         'Actual authority/ROM/symbol/parent/engine capture inputs changed')
    need(all(sha(Path(n)) == h for n, h in view['report']['consumed_helper_SHA256'].items()),
         'Actual consumed readback helpers changed')
    report = view['report']
    report.update(adapter_SHA256=sha(Path(__file__).absolute()), frozen_engine_SHA256=ENGINE_SHA,
                  captured_inputs_unchanged=True, constructor_requested=not a.readback_only,
                  constructor_or_observer_executed=not a.readback_only)
    (out/'captured-Gengar-readback.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
