"""Install only the qualified native disposable-parent/visible-child resource, then repeat the public producer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT/'extra_characters/Bomberman'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(p):
    return {q.relative_to(p).as_posix(): sha(q) for q in p.rglob('*') if q.is_file()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('capture', 'cold-native', 'actor', 'baseline', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Sole existing lease and fresh installation required')
    cap = a.capture
    build = json.loads((cap/'build.json').read_bytes())
    rom_sha = sha(cap/'ssb64asm_extra.z64')
    if rom_sha != build['rom_sha256'] or sha(cap/'symbols.log') != build['symbols_sha256']:
        raise ValueError('Exact immutable compiled capture required')
    gates = ['owned-aux-graph-v1.json', 'qualification-v1/qualification.json', 'native-suit-assets-v1.json',
             'native-materials-v10.json', 'native-CSS-budget-v1.json']
    evidence = {}
    for name in gates:
        path = cap/name
        gate = json.loads(path.read_bytes())
        if not gate['passed'] or gate['rom_sha256'] != rom_sha:
            raise ValueError('Actual matching gate required: '+name)
        evidence[name] = sha(path)
    cold, actor = [json.loads(p.read_bytes()) for p in (a.cold_native, a.actor)]
    if any(not j['passed'] or j['rom_sha256'] != rom_sha for j in (cold, actor)):
        raise ValueError('Matching native cold publication and fresh construction required')
    if not cold['native_owned_aux_publication_accepted'] or not cold['no_explicit_aux_repair_load_or_pointer_seed'] or not cold['all_four_status_guards_intact']:
        raise ValueError('Genuine cold publication with intact native capacity guards required')
    if not cold['same_kind_setup_no_additional_alloc_or_IO'] or not actor['native_FP_free_pool_roundtrip_exact']:
        raise ValueError('Native repeat and actor destruction evidence required')
    if not cold.get('native_root_promotion',{}).get('unchanged_native_ejection_executed') or not cold.get('native_item',{}).get('explicit_native_cleanup_complete') or not cold['native_item']['native_IT_free_pool_roundtrip_exact']:
        raise ValueError('Actual native child promotion, first map dispatch and real IT cleanup roundtrip required')
    before = inventory(PACKAGE)
    inputs = cap/'inputs'
    if inventory(inputs) != json.loads((cap/'source-inputs.json').read_bytes()):
        raise ValueError('Immutable captured source inputs changed')
    changed = ['bomb.bin', 'bomb_fx_layout.asm', 'source-manifest.json']
    if len(before) != 267 or any(sha(inputs/n) != digest for n, digest in before.items() if n not in changed):
        raise ValueError('All original267 files outside dependency declarations must remain exact')
    baseline_manifest = json.loads((a.baseline/'inputs/source-manifest.json').read_bytes())
    manifest = json.loads((inputs/'source-manifest.json').read_bytes())
    if len(manifest['files']) != 224 or set(manifest['files']) != set(baseline_manifest['files']):
        raise ValueError('Matched224-file producer contract required')
    if any(digest != baseline_manifest['files'][n] for n, digest in manifest['files'].items() if n not in changed):
        raise ValueError('All222 non-dependency producer payloads must remain exact')
    a.output.mkdir(parents=True)
    backup = a.output/'previous267'
    shutil.copytree(PACKAGE, backup)
    if inventory(backup) != before:
        raise ValueError('Complete reversible backup differs')
    report = dict(schema='bomberman-qualified-native-Item-tree-install-v1', installed=False,
        rom_sha256=rom_sha, evidence=evidence, cold_native_sha256=sha(a.cold_native), actor_sha256=sha(a.actor),
        before_RAW=before, backup=str(backup.resolve()), changed=changed,
        native_factory_and_first_map_dispatch_accepted=True,natural_scheduler_lifetime_accepted=False,
        full_battle_Item_dispatch_GPU_or_gameplay_accepted=False)
    def save():
        (a.output/'installation.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    save()
    try:
        for name in changed:  # Manifest is last: only fully matched packages can select v9.
            shutil.copyfile(inputs/name, PACKAGE/name)
        after = inventory(PACKAGE)
        if any(after[n] != value for n, value in before.items() if n not in changed):
            raise ValueError('Unrelated canonical bytes changed')
        argv = [sys.executable, '-B', str(ROOT/'scripts/bomberman/export.py'), '--output', str((a.output/'canonical-export').resolve())]
        with (a.output/'canonical-export.stdout.log').open('wb') as stdout, (a.output/'canonical-export.stderr.log').open('wb') as stderr:
            proc = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=900)
        if proc.returncode:
            raise RuntimeError('Public canonical export failed; preserve logs')
        execution = json.loads((a.output/'canonical-export/export.json').read_bytes())
        selection = execution['public_producer_selection']
        if selection['producer'] != 'scripts.bomberman.export_v10' or selection['owned_aux_source_contract']['pending_stock_processor_anchor_slots'] != 2:
            raise ValueError('Actual public producer did not select the deferred-root contract')
        fresh = Path(execution['stage'])
        if any((fresh/n).read_bytes() != (inputs/n).read_bytes() for n in list(manifest['files'])+['source-manifest.json']):
            raise ValueError('Actual public canonical224-payload/manifest repeat differs')
        if inventory(PACKAGE) != after:
            raise ValueError('Public producer changed its canonical source')
        report.update(installed=True, after_RAW=after, public_canonical_224_and_manifest_RAW_exact=True,
            public_producer_selection=selection, public_dispatcher_sha256=sha(ROOT/'scripts/bomberman/export.py'))
        save()
    except BaseException:
        for name in changed:
            shutil.copyfile(backup/name, PACKAGE/name)
        report['rollback_RAW_exact'] = inventory(PACKAGE) == before
        save()
        raise
    print(json.dumps({k:v for k,v in report.items() if k not in ('before_RAW','after_RAW','public_producer_selection')}), flush=True)


if __name__ == '__main__':
    main()
