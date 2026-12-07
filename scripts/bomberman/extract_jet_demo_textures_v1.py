"""Recover original image/TLUT bytes and per-triangle Hero texture provenance."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman.hero_source_textures_v1 import Reader


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--geometry', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh texture recovery required')
    a.output.mkdir(parents=True)
    data = (a.source / 'decoded-source-bank.bin').read_bytes()
    geometry = json.loads((a.geometry / 'geometry.json').read_bytes())
    if hashlib.sha256(data).hexdigest() != geometry['decoded_bank_sha256']:
        raise ValueError('Exact already-inspected source bank required')
    report = dict(schema='bomberman-Jet-demo-original-texture-ledger-v1', passed=False,
        decoded_bank_sha256=geometry['decoded_bank_sha256'], components=[],
        native_filtering_lighting_billboarding_camera_GPU_or_fighter_adoption=False)
    def save():
        (a.output / 'textures.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    reader = None
    try:
        for component in geometry['components']:
            number, base = component['component'], component['source_base']
            out = a.output / f'component{number}'
            out.mkdir()
            reader = Reader(data[base:], number, base)
            meshes = []
            for mesh in component['meshes']:
                begin = len(reader.triangles)
                reader.run(component['sections'][mesh['section']]['offset'])
                triangles = reader.triangles[begin:]
                values = [[list(v) for v in tri['vertices']] for tri in triangles]
                if values != mesh['source_vertex_records']:
                    raise ValueError('Texture pass changed original primitive order/attributes/ST')
                meshes.append(dict(node=mesh['node'], section=mesh['section'], triangles=triangles))
            textures = []
            for item in reader.textures.values():
                name = item['name']
                image = out / (name + '.png')
                Image.fromarray(item['rgba']).save(image)
                (out / (name + '-image.bin')).write_bytes(item['image_raw'])
                (out / (name + '-palette.bin')).write_bytes(item['palette_raw'])
                textures.append(dict(name=name, **item['record'],
                    decoded_PNG_sha256=hashlib.sha256(image.read_bytes()).hexdigest()))
            report['components'].append(dict(component=number, meshes=meshes, textures=textures,
                instance_triangles=len(reader.triangles), unique_DL_sections=len({m['section'] for m in meshes}),
                original_triangle_order_and_raw_attributes_exact=True,
                original_primitive_commands=reader.commands, unresolved_dependencies=[]))
            save()
        actual = [c['instance_triangles'] for c in report['components']]
        if actual != [1191, 512, 120]:
            raise ValueError('Original mesh-instance totals changed')
        report['passed'] = True
        save()
        print(json.dumps([dict(component=c['component'], triangles=c['instance_triangles'],
            textures=len(c['textures'])) for c in report['components']]), flush=True)
    except BaseException:
        report['exception'] = traceback.format_exc()
        report['last_commands'] = reader.commands[-8:] if reader else []
        save()
        raise


if __name__ == '__main__':
    main()
