"""Read actual native material words/order in an already qualified suit capture."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import render_preview as R
import materials as MAT


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def exact(a, b):
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        return np.array_equal(a, b)
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)):
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--preview', type=Path, required=True)
    p.add_argument('--palettes', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing lease and fresh result required')
    build = json.loads((a.capture / 'build.json').read_bytes())
    qual_path = a.capture / 'qualification-v1/qualification.json'
    qual = json.loads(qual_path.read_bytes())
    if not qual['passed'] or qual['rom_sha256'] != sha(a.capture / 'ssb64asm_extra.z64') or qual['rom_sha256'] != build['rom_sha256']:
        raise ValueError('Exact already-qualified ROM required')
    package = a.capture / 'inputs'
    old_dir, new_dir = a.preview / 'original-decode', a.preview / 'study-decode'
    old_man, new_man = [json.loads((p / 'manifest.json').read_bytes()) for p in (old_dir, new_dir)]
    old_raw = (old_dir / old_man['fighter_files']['char']).read_bytes()
    new_raw = (new_dir / new_man['fighter_files']['char']).read_bytes()
    for key, filename in [('main', 'main.bin'), ('char', 'character.bin')]:
        if (new_dir / new_man['fighter_files'][key]).read_bytes() != (package / filename).read_bytes():
            raise ValueError('Decoded/native capture subject mismatch')
    body_name = new_man['mobj_order']['hi']['4'][0]
    body = new_man['materials'][body_name]
    if body['format'] != 'RGBA16' or body['costume_map'] != [[i, 0] for i in range(5)] or len(body['image_addrs']) != 5:
        raise ValueError('Five supported RGBA16 costume images required')
    words = []
    original_face = old_man['materials'][old_man['mobj_order']['hi']['8'][0]]
    for costume, at in enumerate(body['image_addrs']):
        if costume == 0:
            expected = old_raw[original_face['image_addrs'][0]:original_face['image_addrs'][0] + 1024]
        else:
            rgba = np.array(Image.open(a.palettes / f'suit-c{costume}.png').convert('RGBA'))
            expected = MAT.encode_direct(rgba[::-1], 0, 2)
        actual = new_raw[at:at + 1024]
        if actual != expected or len(actual) != 1024:
            raise ValueError('Native costume words differ: ' + str(costume))
        words.append(dict(costume=costume, native_image_offset=at, bytes=len(actual), sha256=hashlib.sha256(actual).hexdigest()))
    for detail in ('hi', 'lo'):
        old_head, new_head = old_man['mobj_order'][detail]['8'], new_man['mobj_order'][detail]['8']
        if len(old_head) != 1 or new_head != old_head:
            raise ValueError('Original sole head Face slot0 changed')
        old_face, new_face = old_man['materials'][old_head[0]], new_man['materials'][new_head[0]]
        if new_face['format'] != 'RGBA16' or len(new_face['image_addrs']) != 11 or new_face['costume_map'] != [[0, 0]] * 5:
            raise ValueError('Original eleven Face expressions changed')
        for key in ('format', 'size', 'wrap', 'state', 'flags', 'image_source'):
            if old_face[key] != new_face[key]:
                raise ValueError('Face material contract changed: ' + key)
        for old_at, new_at in zip(old_face['image_addrs'], new_face['image_addrs']):
            if old_raw[old_at:old_at + 1024] != new_raw[new_at:new_at + 1024]:
                raise ValueError('Native Face texel words changed')
    f = R.native_fighter(package)
    model = R.AnimatedModel(package, new_dir, f, 0)
    old_package = ROOT / 'extra_characters/Bomberman'
    old_f = R.native_fighter(old_package)
    old_model = R.AnimatedModel(old_package, old_dir, old_f, 0)
    pose = R.clip_data(package, f, ['IDLE'])['IDLE'][1][0]
    old_pose = R.clip_data(old_package, old_f, ['IDLE'])['IDLE'][1][0]
    for face in range(11):
        old, new = old_model.geometry(old_pose, face, {}), model.geometry(pose, face, {})
        if len(old) != 286 or not exact(old, new):
            raise ValueError('Ordered native C0 triangle attributes/material sampling differ at face' + str(face))
    report = dict(schema='bomberman-qualified-native-suit-assets-v1', passed=True,
        rom_sha256=build['rom_sha256'], qualification_sha256=sha(qual_path),
        native_model_bytes=len(new_raw), costume_words=words, head_Face_only_slot0_both_details=True,
        all11_Face_images_1024bytes_each_RAW_exact=True,
        all11_ordered286_C0_geometry_material_arrays_exact=True,
        native_actor_costume_application_or_GPU_execution=False)
    a.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
