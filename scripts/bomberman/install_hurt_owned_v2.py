"""Publish five qualified hurt paths in place, then repeat the public producer."""
import argparse
import json
import os
import subprocess
import stat
import sys
import traceback
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import hurt_audio_contract_v1 as V1
from scripts.bomberman import hurt_audio_contract_v2 as V2

QUALIFICATION = 'f619deab91e750a4e71ea508bbbf9211a9897bcaba8bf7a501cd7de3db3baa68'
ROM = '751ea04c2087aa9a533e06106de943e444efede1b0ec8e6cd3d4133fe09a7094'
SYMBOLS = '88aa0dfa4ee4c9fffbdc3ca52f90a551ec13abf0dc41167b0f62f4dbb0fe2e86'


def sha(path):
    return V1.sha(Path(path).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repeat', 'capture', 'private-capture', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    a = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Existing sole heavy lease required')
    out = V2.chain(a.output.resolve(), missing=True)
    if out.exists():
        raise ValueError('Fresh installation journal required')
    repeat = json.loads((a.repeat/'repeat.json').read_bytes())
    if (repeat['schema'] != 'bomberman-owned-hurt-V13-two-fresh-exports-v1' or
            not repeat['passed'] or repeat['actual_independent_source_exports'] != 2 or repeat['installed']):
        raise ValueError('Two actual fresh uninstalled V13 exports required')
    checked = [V2.guard_v2(Path(p)) for p in repeat['stages']]
    if len(checked) != 2 or checked[0].source_files != checked[1].source_files:
        raise ValueError('Actual two-source repeat differs')
    source = checked[0]
    expected = {n: V1.sha(b) for n, b in source.source_files.items()}
    if expected != repeat['source275_RAW']:
        raise ValueError('Repeated source inventory changed')
    for name, digest in repeat['helpers'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('Qualified producer helper changed: '+name)
    build = json.loads((a.capture/'build.json').read_bytes())
    if (not build['passed'] or not build['complete_ROM_byte_parity'] or
            not build['complete_symbols_byte_parity'] or
            build['private_qualification_sha256'] != QUALIFICATION or
            V2.guard_v2(a.capture.resolve()/'inputs').source_files != source.source_files):
        raise ValueError('Actual matching owned-schema compiled projection required')
    if sha(a.private_capture/'root-hurt-qualification-v1.json') != QUALIFICATION:
        raise ValueError('Exact independently reviewed native private qualification required')
    for capture in (a.capture, a.private_capture):
        if sha(capture/'ssb64asm_extra.z64') != ROM or sha(capture/'symbols.log') != SYMBOLS:
            raise ValueError('Actual qualified ROM or symbols differ')
    package = V2.chain(ROOT/'extra_characters/Bomberman')
    old = V2.snapshot(package, 272)
    if old != source.predecessor_files or V1.sha(V1.encode(V1.inventory(package))) != V1.PREFIX272_SHA:
        raise ValueError('Complete canonical272 source changed; unknown files are preserved')
    order = [*sorted(V2.NEW_FILES), 'config.yaml', 'source-manifest.json']
    delta = {n for n in expected if n not in old or V1.sha(old[n]) != expected[n]}
    if delta != set(order) or set(source.source_files) != set(old)|V2.NEW_FILES:
        raise ValueError('Only the declared five-path/three-addition migration is permitted')
    if out == package or out.is_relative_to(package) or package.is_relative_to(out):
        raise ValueError('Installation evidence must be separate from canonical source')
    out.mkdir(parents=True, exist_ok=False)
    backup = out/'previous272'
    backup.mkdir()
    for name, raw in old.items():
        path = backup.joinpath(*V2.relative(name))
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
    if V2.snapshot(backup, 272) != old or V2.snapshot(package, 272) != old:
        raise ValueError('Complete backup or canonical readback changed')
    report = dict(schema='bomberman-qualified-owned-hurt-install-v2', installed=False,
        phase='prepared', before_RAW={n: V1.sha(b) for n, b in old.items()}, expected_RAW=expected,
        backup=str(backup), ordered_paths=order, operations=[],
        repeat_sha256=sha(a.repeat/'repeat.json'), build_sha256=sha(a.capture/'build.json'),
        native_qualification_sha256=QUALIFICATION, ROM_sha256=ROM, symbols_sha256=SYMBOLS,
        public_canonical_repeat=False, standalone_texture_independence_qualified=False,
        audible_GPU_or_gameplay_accepted=False, helper_sha256=sha(__file__))
    created_dirs = []
    temporary = []
    written = []
    def save():
        path = out/'installation.pending.json'
        with path.open('wb') as f:
            f.write((json.dumps(report, indent=2)+'\n').encode())
            f.flush()
            os.fsync(f.fileno())
        os.replace(path, out/'installation.json')
    def current(path):
        V2.chain(path, missing=True)
        if not path.exists():return None
        if not stat.S_ISREG(os.lstat(path).st_mode):raise ValueError('Nonregular destination: '+str(path))
        return sha(path)
    def publish(name, raw, prior):
        path = package.joinpath(*V2.relative(name))
        missing = []
        parent = path.parent
        while not parent.exists():
            missing.append(parent)
            parent = parent.parent
        for parent in reversed(missing):
            V2.chain(parent, missing=True)
            parent.mkdir()
            st = os.lstat(parent)
            created_dirs.append((parent, (st.st_dev, st.st_ino)))
        V2.chain(path.parent)
        if current(path) != prior:
            raise ValueError('Concurrent destination edit: '+name)
        tmp = path.parent/('.hurt-install-'+uuid.uuid4().hex+'.tmp')
        with tmp.open('xb') as f:
            st = os.fstat(f.fileno())
            record = dict(path=tmp, identity=(st.st_dev, st.st_ino), expected=raw, published=False)
            temporary.append(record)
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        V2.chain(tmp);pending_stat=os.lstat(tmp)
        if (not stat.S_ISREG(pending_stat.st_mode) or
                (pending_stat.st_dev,pending_stat.st_ino)!=record['identity'] or
                sha(tmp) != V1.sha(raw) or current(path) != prior):
            raise ValueError('Pending identity/bytes or destination changed: '+name)
        os.replace(tmp, path)
        record['published'] = True
        installed_stat=os.lstat(path)
        if ((installed_stat.st_dev,installed_stat.st_ino)!=record['identity'] or
                not stat.S_ISREG(installed_stat.st_mode) or current(path) != V1.sha(raw)):
            raise ValueError('Atomic replacement readback differs: '+name)
    save()
    try:
        for name in order:
            report['phase'] = 'publishing'
            report['operations'].append(dict(path=name, phase='intent'))
            save()
            written.append(name)
            publish(name, source.source_files[name], V1.sha(old[name]) if name in old else None)
            report['operations'][-1]['phase'] = 'verified'
            save()
        if V2.guard_v2(package).source_files != source.source_files:
            raise ValueError('Complete canonical275 installation differs')
        report['phase'] = 'canonical_repeat'
        save()
        argv = [sys.executable, '-B', str(ROOT/'scripts/bomberman/export.py'),
                '--source-package', str(package), '--output', str(out/'canonical-export')]
        with (out/'canonical.stdout.log').open('wb') as stdout, (out/'canonical.stderr.log').open('wb') as stderr:
            # The owning outer resource helper bounds and owns the whole tree.
            subprocess.run(argv, cwd=ROOT, check=True, stdout=stdout, stderr=stderr)
        receipt = out/'canonical-export/export.json'
        execution = json.loads(receipt.read_bytes())
        if (execution['public_producer_selection']['producer'] != 'scripts.bomberman.export_v13' or
                not execution['passed'] or execution['installed'] or
                V2.guard_v2(Path(execution['stage'])).source_files != source.source_files or
                V2.guard_v2(package).source_files != source.source_files):
            raise ValueError('Actual complete canonical public V13 repeat differs')
        report.update(phase='complete', installed=True, public_canonical_repeat=True,
                      canonical_export_sha256=sha(receipt), after_RAW=V1.inventory(package))
        save()
    except BaseException:
        report.update(phase='rollback', exception=traceback.format_exc())
        try:
            save()
        except Exception as error:
            report.setdefault('journal_errors', []).append(repr(error))
        conflicts = []
        for name in [n for n in written if n != 'source-manifest.json']:
            path = package.joinpath(*V2.relative(name))
            try:
                actual = current(path)
                prior = V1.sha(old[name]) if name in old else None
                if actual == prior:
                    continue
                if actual != expected[name]:
                    conflicts.append(name)
                elif name in old:
                    publish(name, old[name], expected[name])
                else:
                    path.unlink()
            except Exception as error:
                conflicts.append(name+': '+repr(error))
        for name, raw in old.items():
            if name == 'source-manifest.json':
                continue
            try:
                if current(package/name) != V1.sha(raw):
                    conflicts.append('protected predecessor data: '+name)
            except Exception as error:
                conflicts.append(name+': '+repr(error))
        if any(os.path.lexists(package/n) for n in V2.NEW_FILES):
            conflicts.append('owned addition remains')
        for record in temporary:
            path = record['path']
            if not os.path.lexists(path):
                continue
            try:
                V2.chain(path)
                st = os.lstat(path)
                raw = path.read_bytes()
                if (record['published'] or (st.st_dev, st.st_ino) != record['identity'] or
                        not record['expected'].startswith(raw)):
                    raise ValueError('Temporary pathname is no longer owned')
                recovery = out/'unpublished-temporaries'
                recovery.mkdir(exist_ok=True)
                os.rename(path, recovery/path.name)
            except Exception as error:
                conflicts.append(str(path)+': '+repr(error))
        try:
            data = V2.snapshot(package, 275)
            if {n: b for n, b in data.items() if n != 'source-manifest.json'} != {
                    n: b for n, b in old.items() if n != 'source-manifest.json'}:
                conflicts.append('complete predecessor data domain')
        except Exception as error:
            conflicts.append('pre-manifest inventory: '+repr(error))
        if 'source-manifest.json' in written:
            try:
                actual = current(package/'source-manifest.json')
                if actual == V1.sha(old['source-manifest.json']):
                    pass
                elif conflicts or actual != expected['source-manifest.json']:
                    conflicts.append('source-manifest.json')
                else:
                    publish('source-manifest.json', old['source-manifest.json'], expected['source-manifest.json'])
            except Exception as error:
                conflicts.append('source-manifest.json: '+repr(error))
        for path, identity in reversed(created_dirs):
            try:
                V2.chain(path)
                st = os.lstat(path)
                if (st.st_dev, st.st_ino) != identity:
                    raise ValueError('Created directory identity changed')
                if not any(path.iterdir()):
                    path.rmdir()
            except FileNotFoundError:
                pass
            except Exception as error:
                conflicts.append(str(path)+': '+repr(error))
        try:
            exact = V2.snapshot(package, 275) == old
        except Exception as error:
            exact = False
            conflicts.append('rollback inventory: '+repr(error))
        report.update(phase='rolled_back' if not conflicts and exact else 'rollback_conflict',
                      rollback_conflicts=conflicts, rollback_RAW_exact=exact)
        try:
            save()
        except Exception as error:
            report.setdefault('journal_errors', []).append(repr(error))
            print(json.dumps(dict(phase=report['phase'], rollback_conflicts=conflicts,
                                  journal_errors=report['journal_errors'])), file=sys.stderr, flush=True)
        raise
    print(json.dumps({k: report[k] for k in ('installed', 'ROM_sha256', 'public_canonical_repeat')}), flush=True)


if __name__ == '__main__':
    main()
