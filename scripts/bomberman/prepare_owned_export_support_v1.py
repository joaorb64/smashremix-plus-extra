"""Reconstruct Bom's locked native export support in a fresh output only.

No Blender, package installation, shared support repair or native execution.
The optional comparison is a preparation diagnostic, never a routine read set.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import captured_tuck_matched_contract_v2 as SAFE
from scripts.bomberman import prepare

HELPERS = ('scripts/bomberman/prepare_owned_export_support_v1.py',
    'scripts/bomberman/prepare.py', 'scripts/ssb64_model/new_character.py',
    'scripts/ssb64_model/export_model.py', 'scripts/ssb64_model/model_files.py',
    'scripts/ssb64_model/motions.py', 'SSB.py')
OLD = {'native-fit/Bomberman': 'artifacts/bomberman/native_fit/Bomberman',
    'authoring-reference': 'artifacts/bomberman/authoring-reference',
    'native-mario': 'artifacts/bomberman/native-mario'}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def inventory(folder):
    return SAFE.SAFE.snapshot(SAFE.chain(folder), 4096)


def prepare_at(destination):
    """Execute the unchanged fitted-origin recipe in a private namespace."""
    tree = ast.parse(Path(prepare.__file__).read_text())
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main']
    SAFE.need(len(functions) == 1, 'Exact one existing prepare.main required')
    namespace = dict(vars(prepare)); namespace['BASE'] = destination
    exec(compile(ast.Module(body=functions, type_ignores=[]), prepare.__file__, 'exec'), namespace)
    namespace['main']()


def compare(fresh, old):
    """All support bytes, except explicitly transported manifest source.folder."""
    actual, expected = inventory(fresh), inventory(old)
    # prepare.load_folder's resolved-character.bin is an old disposable cache;
    # it is not a read by the recipe or any export stage.
    omitted = 'resolved-character.bin'
    if omitted in expected:
        SAFE.need(omitted not in actual, 'Fresh support unexpectedly wrote a resolved cache')
        expected.pop(omitted)
    SAFE.need(set(actual) == set(expected), 'Fresh support file domain differs: '+str(
        {'added': sorted(set(actual)-set(expected)), 'missing': sorted(set(expected)-set(actual))}))
    differences = []
    for name, raw in actual.items():
        before = expected[name]
        if raw == before:
            continue
        if name == 'manifest.json':
            a, b = json.loads(raw), json.loads(before)
            old_folder, new_folder = b['source']['folder'], a['source']['folder']
            a['source']['folder'] = old_folder
            SAFE.need(a == b, 'Fresh support manifest differs beyond its declared output source.folder')
            differences.append(dict(path=name, field='source.folder', old=old_folder, new=new_folder))
        else:
            raise ValueError('Fresh support payload differs: '+name+' '+sha(before)+' -> '+sha(raw))
    return dict(all_payload_bytes_exact=True, named_path_transports=differences,
        old_unused_resolved_cache_omitted=omitted in inventory(old), files=len(actual))


def generate(out, compare_qualified=False):
    import export_model as EX
    import new_character as NC
    import motions as MO
    out = SAFE.chain(out, True)
    SAFE.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh artifact output required')
    SAFE.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Use the existing sole heavy-resource lease')
    rom = SAFE.chain(ROOT/'smashremix/roms/original.z64')
    SAFE.need(SAFE.chain(MO.ORIGINAL_ROM) == rom, 'Native donor must read the explicit locked original ROM')
    rom_hash = sha(rom.read_bytes())
    helper_hashes = {n: sha(SAFE.chain(ROOT/n).read_bytes()) for n in HELPERS}
    comparison_before = {n: inventory(ROOT/p) for n,p in OLD.items()} if compare_qualified else {}
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-output-local-native-export-support-v1', passed=False,
        output=str(out), original_ROM_sha256=rom_hash, helpers=helper_hashes,
        routine_historical_support_dependency=False, phase='native-fitted-pair')
    try:
        fitted = out/'native-fit/Bomberman'
        prepare_at(fitted)
        report['phase'] = 'fitted-reference'
        EX.main([str(fitted), str(out/'authoring-reference'), '--no-preview', '--no-animations', '--no-reference'])
        report['phase'] = 'original-Mario-reference'
        donor = out/'original-native/Bomberman'
        NC.main(['MARIO', str(donor), '--name', 'Bomberman'])
        EX.main([str(donor), str(out/'native-mario'), '--no-preview', '--no-reference'])
        report['support_RAW'] = {n: {p:sha(b) for p,b in inventory(out/n).items()} for n in OLD}
        if compare_qualified:
            report['preparation_comparison'] = {n: compare(out/n, ROOT/p) for n,p in OLD.items()}
        report.update(passed=True, phase='complete', native_or_GPU_qualification=False)
        return report
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        checks = dict(original_ROM_RAW_exact=sha(rom.read_bytes()) == rom_hash,
            helpers_RAW_exact=helper_hashes == {n:sha(SAFE.chain(ROOT/n).read_bytes()) for n in HELPERS},
            optional_old_support_unmodified=not compare_qualified or comparison_before == {n:inventory(ROOT/p) for n,p in OLD.items()})
        report['final_protection'] = checks
        report['passed'] = report['passed'] and all(checks.values())
        with (out/'support.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False); stream.write('\n')
        if not all(checks.values()):
            raise ValueError('Native support source/helper protection failed')


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--compare-qualified', action='store_true')
    a = p.parse_args()
    print(json.dumps(generate(a.output, a.compare_qualified)))


if __name__ == '__main__':
    main()
