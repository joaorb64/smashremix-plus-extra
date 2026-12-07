"""Fresh scene: explicit textured torso/Buckle shader across flat-color Jet transitions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.author_costume_study_v3 import geometry, assignment_snapshot, face_record
from scripts.bomberman.author_grabs_v8 import record, digest, plain


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh uninstalled shader candidate required')
    source = a.package.resolve()
    before = {p.relative_to(source).as_posix(): sha(p) for p in source.rglob('*') if p.is_file()}
    candidate = a.output.resolve() / 'extra_characters/Bomberman'
    shutil.copytree(source, candidate)
    bpy.ops.wm.open_mainfile(filepath=str(source / 'bomberman.blend'), load_ui=False)
    protected = geometry(), assignment_snapshot(), face_record(), {x.name: digest(record(x)) for x in bpy.data.actions}
    if len(protected[-1]) != 53:
        raise ValueError('Exact saved53 Action scene required')
    body = bpy.data.materials['BombermanBuckle']
    previous = {k: plain(body[k]) for k in body.keys()}
    state = body.get('n64_state', '')
    if not isinstance(state, str) or any(s.strip().upper().startswith('FC') for s in state.split(';')):
        raise ValueError('Unexpected existing Body combiner; review rather than replacing it')
    body['n64_state'] = '; '.join(s for s in [state.strip().rstrip(';'), 'FC127E05 FF17F3FF'] if s)
    # Do not change images, UVs, geometry, material assignments or timing.
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file and image.filepath.startswith('//'):
            original = Path(bpy.path.abspath(image.filepath)).resolve()
            target = (candidate / image.filepath[2:]).resolve()
            if not target.is_relative_to(a.output.resolve()) or not original.is_file():
                raise ValueError('Missing/escaping relative dependency')
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                shutil.copyfile(original, target)
            if sha(original) != sha(target):
                raise ValueError('Relative image transport differs')
    def check():
        actual = geometry(), assignment_snapshot(), face_record(), {x.name: digest(record(x)) for x in bpy.data.actions}
        if actual != protected:
            raise ValueError('Shader candidate changed protected geometry/rig/face/Actions')
        props = {k: plain(body[k]) for k in body.keys() if k != 'n64_state'}
        if props != {k: v for k, v in previous.items() if k != 'n64_state'}:
            raise ValueError('Unrelated torso/Buckle property changed')
    check()
    path = candidate / 'bomberman.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False, relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    body = bpy.data.materials['BombermanBuckle']
    check()
    if before != {p.relative_to(source).as_posix(): sha(p) for p in source.rglob('*') if p.is_file()}:
        raise ValueError('Canonical package changed')
    report = dict(schema='Bomberman-explicit-torso-Buckle-textured-combiner-v2', installed=False, passed=True,
        source_scene_sha256=before['bomberman.blend'], candidate_scene_sha256=sha(path),
        only_authored_change='BombermanBuckle.n64_state appends FC127E05 FF17F3FF',
        geometry_rig53Actions_face_assignments_exact=True,
        source_property_before=previous.get('n64_state'), source_property_after=body['n64_state'],
        native_export_and_GPU_acceptance=False)
    (a.output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
