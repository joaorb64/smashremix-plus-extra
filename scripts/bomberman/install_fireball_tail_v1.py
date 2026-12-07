"""Install the qualified six-phase fade only; preserve a complete previous267 backup."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/Bomberman'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(p):
    return {q.relative_to(p).as_posix(): sha(q) for q in p.rglob('*') if q.is_file()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--visual', type=Path, required=True)
    p.add_argument('--flames', type=Path, required=True)
    p.add_argument('--tail-visual', type=Path, required=True)
    p.add_argument('--native-aux', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh installation output required')
    rom_sha = sha(a.capture / 'ssb64asm_extra.z64')
    build = json.loads((a.capture / 'build.json').read_bytes())
    seven = json.loads((a.capture / 'qualification-v1/qualification.json').read_bytes())
    native = json.loads((a.capture / 'native-suit-assets-v1.json').read_bytes())
    materials = json.loads((a.capture / 'native-materials-v9.json').read_bytes())
    visual = json.loads((a.visual / 'root-visual-review.json').read_bytes())
    if any(not r['passed'] or r['rom_sha256'] != rom_sha for r in (seven, native, materials)) or build['rom_sha256'] != rom_sha:
        raise ValueError('Actual same-ROM seven/native-assets/fresh-materials qualification required')
    if len(seven['steps']) != 7 or any(row['exit_code'] or not row['helper_unchanged'] for row in seven['steps']):
        raise ValueError('Incomplete seven-group receipt')
    if not visual['CPU_appearance_accepted'] or len(visual['reviewed']) != 6:
        raise ValueError('Actual complete C0/C4 three-view critical review required')
    for name, expected in visual['reviewed'].items():
        if sha(a.visual / name) != expected:
            raise ValueError('Reviewed board changed')
    for costume in (0, 4):
        movie = json.loads((a.visual / f'c{costume}/manifest.json').read_bytes())
        if movie['rendered_frames'] != 159 or any((a.capture / 'inputs' / name).read_bytes() == b'' or sha(a.capture / 'inputs' / name) != value for name, value in movie['inputs'].items()):
            raise ValueError('Reviewed movies no longer match captured resources')
    tail_visual=json.loads((a.tail_visual/'root-visual-review.json').read_bytes())
    tail_review=json.loads((a.tail_visual/'review.json').read_bytes())
    aux=json.loads(a.native_aux.read_bytes())
    if not tail_visual['CPU_appearance_accepted'] or len(tail_visual['reviewed'])!=5 or not tail_review['passed'] or tail_review['rom_sha256']!=rom_sha:
        raise ValueError('Actual same-ROM complete six-phase CPU review required')
    if not aux['passed'] or aux['rom_sha256']!=rom_sha or not aux['native_separate_bomb_File']['both16byte_guards_intact'] or aux['native_separate_bomb_File']['bytes']!=24976:
        raise ValueError('Actual same-ROM guarded separate bomb File with live actor required')
    for name,digest in tail_visual['reviewed'].items():
        if sha(a.tail_visual/name)!=digest:raise ValueError('Reviewed fireball board changed')
    callbacks=json.loads((a.capture/'qualification-v1/callbacks.json').read_bytes())
    gfx=json.loads((a.capture/'qualification-v1/gfx-state.json').read_bytes())
    bridge=json.loads((a.capture/'unchanged-Jet-event-bridge.json').read_bytes())
    if not callbacks['passed'] or callbacks['tests']!=31 or not gfx['passed'] or len(gfx['rows'])!=24 or not bridge['passed'] or bridge['new_ROM_sha256']!=rom_sha:
        raise ValueError('Complete31/24 matched controls and unchanged Jet bridge required')
    inputs = a.capture / 'inputs'
    original = json.loads((a.capture / 'original-Jet-native-data.json').read_bytes())
    flames = json.loads(a.flames.read_bytes())
    if not original['passed'] or not flames['passed'] or original['model_sha256'] != sha(inputs / 'character.bin') or flames['model_sha256'] != sha(inputs / 'character.bin'):
        raise ValueError('Actual same-model source prop and exhaust/source-ST negative qualification required')
    if inventory(inputs) != json.loads((a.capture / 'source-inputs.json').read_bytes()):
        raise ValueError('Captured source inputs changed')
    manifest = json.loads((inputs / 'source-manifest.json').read_bytes())
    if len(manifest['files']) != 224 or sha(inputs / 'bomberman.blend') != manifest['blend_sha256']:
        raise ValueError('Exact matched source53/224 payloads required')
    before = inventory(PACKAGE)
    a.output.mkdir(parents=True)
    backup = a.output / 'previous267'
    shutil.copytree(PACKAGE, backup)
    if inventory(backup) != before:
        raise ValueError('Full previous package backup differs')
    changed = ['bomb.bin','bomb_fx_layout.asm','BombermanSpecial.asm','source-manifest.json']
    if len(before)!=267 or any(sha(inputs/name)!=digest for name,digest in before.items() if name not in changed):
        raise ValueError('Exact original267 package outside the three outputs/manifest required')
    # Version-selecting manifest is last; no producer can observe half an install.

    report = dict(schema='bomberman-qualified-six-phase-fireball-install-v1', installed=False,
        rom_sha256=rom_sha, seven_groups_sha256=sha(a.capture / 'qualification-v1/qualification.json'),
        native_asset_sha256=sha(a.capture / 'native-suit-assets-v1.json'),
        native_material_sha256=sha(a.capture / 'native-materials-v9.json'),
        CPU_review_sha256=sha(a.visual / 'root-visual-review.json'), original_prop_sha256=sha(a.capture / 'original-Jet-native-data.json'),
        exhaust_and_ST_negative_sha256=sha(a.flames), before_RAW=before, backup=str(backup.resolve()),
        actual_native_actor_costume_GPU_and_gameplay_accepted=False)
    report.update(tail_CPU_review_sha256=sha(a.tail_visual/'root-visual-review.json'),native_aux_sha256=sha(a.native_aux),
        public_dispatcher_sha256=sha(ROOT/'scripts/bomberman/export.py'))
    def save():
        (a.output / 'installation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    save()
    try:
        for name in changed:
            src, dst = inputs / name, PACKAGE / name
            if name in manifest['files'] and sha(src) != manifest['files'][name]:
                raise ValueError('Matched managed source changed: ' + name)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        after = inventory(PACKAGE)
        if any(after.get(n) != v for n, v in before.items() if n not in changed):
            raise ValueError('Unrelated canonical package file changed')
        argv = [sys.executable, '-B', str(ROOT / 'scripts/bomberman/export.py'), '--output', str((a.output / 'canonical-export').resolve())]
        with (a.output / 'canonical-export.stdout.log').open('wb') as stdout, (a.output / 'canonical-export.stderr.log').open('wb') as stderr:
            proc = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=900)
        if proc.returncode:
            raise RuntimeError('Canonical-only producer failed')
        public=json.loads((a.output/'canonical-export/export.json').read_bytes())['public_producer_selection']
        if public['producer']!='scripts.bomberman.export_v7' or Path(public['source_package']).resolve()!=PACKAGE.resolve():
            raise ValueError('Fresh public canonical producer did not execute selected v7')
        fresh = a.output / 'canonical-export/Bomberman'
        if any((fresh / n).read_bytes() != (inputs / n).read_bytes() for n in list(manifest['files']) + ['source-manifest.json']):
            raise ValueError('Canonical-only224-file/manifest parity failed')
        if inventory(PACKAGE) != after:
            raise ValueError('Canonical-only producer mutated its source package')
        report.update(installed=True, canonical_only_224_and_manifest_RAW_exact=True,
                      after_RAW=after, source_blend_sha256=sha(PACKAGE / 'bomberman.blend'))
        save()
    except Exception:
        for name in changed:
            dst = PACKAGE / name
            if name in before:
                shutil.copyfile(backup / name, dst)
            elif dst.exists():
                dst.unlink()
        report['rollback_RAW_exact'] = inventory(PACKAGE) == before
        save()
        raise
    print(json.dumps({k: v for k, v in report.items() if k not in ('before_RAW', 'after_RAW')}), flush=True)


if __name__ == '__main__':
    main()
