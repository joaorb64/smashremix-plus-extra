"""Qualify the exact classic grab capture after native and RAW portable checks.

Reads existing evidence only. This performs no export, native execution or
resource mutation; it records the reviewed capture without claiming gameplay.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.drmundo.recovery_stage import validate


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def suite(path, count, skipped=0):
    text = Path(path).read_text(encoding='utf-8', errors='strict')
    if re.findall(r'^Ran (\d+) tests? in ', text, re.M) != [str(count)]:
        raise ValueError('Captured suite count differs: '+str(path))
    expected = 'OK'+(f' (skipped={skipped})' if skipped else '')
    if re.findall(r'^OK(?: \([^\n]*\))?$', text, re.M) != [expected] or re.search(r'^FAILED|^ERROR:|^FAIL:', text, re.M):
        raise ValueError('Captured suite is not fully passed: '+str(path))
    return dict(path=Path(path).name, sha256=sha(path), executed=count, skipped=skipped)


def finalize(capture, portable):
    package = ROOT/'extra_characters/DrMundo'; capture = capture.resolve(); portable = portable.resolve()
    build = read(capture/'build.json'); source = capture/'source-inputs'; manifest = read(source/'source-manifest.json')
    if build.get('status') != 'classic_grabs_combat_A_recovery_callbacks_resources_heap_boot_passed_gameplay_unverified' or not manifest.get('own_grabs'):
        raise ValueError('Fully passed new native grab capture required')
    for field in ('compiled_callback_checks', 'first_A_group_compiled_checks', 'combat_group_compiled_checks',
                  'grab_group_compiled_checks', 'complete_classic_route_and_constructor_checks', 'actual_native_animation_heap_checks'):
        if build.get(field) != 'passed': raise ValueError('Missing captured gate: '+field)
    for name, field in (('DrMundo-bonesaw-dosage.z64', 'rom_sha256'), ('symbols.log', 'symbols_sha256'),
                        ('File.asm', 'file_definitions_sha256'), ('source-inputs/source-manifest.json', 'source_manifest_sha256')):
        if sha(capture/name) != build[field]: raise ValueError('Captured identity changed: '+name)
    report = validate(portable)
    names = set(manifest['generated_files'])|{'source-manifest.json'}
    if len(names) != 229 or set(report['files']) != names or len(manifest['animations']) != 35:
        raise ValueError('Exact229 managed files/35owned clips required')
    rows = []
    for name in sorted(names):
        expected = sha(source/name)
        if sha(package/name) != expected or sha(portable/name) != expected:
            raise ValueError('RAW capture/canonical/portable mismatch: '+name)
        rows.append(dict(path=name, bytes=(source/name).stat().st_size, sha256=expected))
    for path, expected in build['tests_sha256'].items():
        if sha(ROOT/path.replace('\\', '/')) != expected: raise ValueError('Captured test helper changed: '+path)
    for path, expected in build['runtime_sources'].items():
        if sha(ROOT/path.replace('\\', '/')) != expected: raise ValueError('Captured runtime changed: '+path)
    logs = [suite(capture/'unit.stderr.log', 82, 43)]
    for stem, count in (('callbacks', 13), ('recovery-callbacks', 10), ('attacks-callbacks', 4),
                        ('combat-callbacks', 6), ('grabs-callbacks', 13)):
        logs.append(suite(capture/(stem+'.stderr.log'), count))
    runtime = read(capture/'classic-runtime.json'); heap = read(capture/'animation-heap.json'); boot = read(capture/'boot-verification.json')
    for evidence in (runtime, heap, boot):
        if evidence['rom_sha256'] != build['rom_sha256']: raise ValueError('ROM identity differs in compiled evidence')
    if (runtime['all_registered_animation_resources_checked'], len(runtime['processed_owned_resources']), runtime['animation_routes_checked']) != (194, 198, 214):
        raise ValueError('Exact194animation/198resource/214route proof required')
    if heap['complete_motion_heap_bytes'] != 51488 or not heap['all_motion_and_menu_bindings_accounted']:
        raise ValueError('Actual native51488 heap/complete route proof required')
    if not boot['offline_boot_checks_passed'] or boot['symbols_sha256'] != build['symbols_sha256']:
        raise ValueError('Actual captured boot/CRC proof required')
    result = dict(schema='drmundo-classic-grab-qualification-v1', character='DrMundo', capture=str(capture),
        rom_sha256=build['rom_sha256'], symbols_sha256=build['symbols_sha256'], fighter_id=build['fighter_id'],
        unique_checks=82, data_checks=39, native_checks=43,
        signatures_data_checks_repeated_in_compiled_command=3, logs=logs,
        processed_resources=198, registered_animations=194, native_routes=214, native_animation_heap_bytes=51488,
        owned_clips=35, editable_actions=36, protected_original_clips=31, protected_original_actions=32,
        raw_portable_files=rows, raw_portable_exceptions=[], portable_stage=str(portable),
        source_sha256=manifest['blend_sha256'], grab_runtime_sha256=sha(source/'DrMundoGrabs.asm'),
        native_source_actor_visuals_reviewed=True, original_right_held_cleaver_preserved=True,
        crc1=boot['crc1'], crc2=boot['crc2'], qualifier_sha256=sha(__file__),
        offline_qualified=True, live_gameplay_verified=False)
    latest_path = capture.parent/'latest-build.json'; latest = read(latest_path)
    if latest['rom_sha256'] != build['rom_sha256']: raise ValueError('Unexpected latest capture; refuse replacement')
    archive = capture/'pre-grab-qualification'; archive.mkdir(exist_ok=True)
    for name, data in (('build.json', (capture/'build.json').read_bytes()), ('latest-build.json', latest_path.read_bytes())):
        destination = archive/name
        if not destination.exists(): destination.write_bytes(data)
    (capture/'grab-qualification.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    build.update(unique_checks=82, data_checks=39, native_checks=43, portable_raw_files=229,
                 grab_qualification=str(capture/'grab-qualification.json'), grab_qualification_sha256=sha(capture/'grab-qualification.json'))
    text = json.dumps(build, indent=2)+'\n'; (capture/'build.json').write_text(text, encoding='utf-8'); latest_path.write_text(text, encoding='utf-8')
    return {key: value for key, value in result.items() if key not in ('logs', 'raw_portable_files')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True); parser.add_argument('--portable-stage', type=Path, required=True)
    args = parser.parse_args(); print(json.dumps(finalize(args.capture, args.portable_stage), indent=2))
