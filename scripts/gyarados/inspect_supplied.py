"""Preserve and statically inventory the user's Pokemon X/Y Gyarados archive.

No importer, pose playback, native compatibility, or gameplay claim is made.
Run with the existing repository Python; output belongs in ignored artifacts.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image


NS = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
EXPECTED_SHA = '25145c9a36a5b41a4d6e9ee4dc1d5fe36e7a67ac78e770a80dfb347258c301d6'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def txt(node):
    return '' if node is None else (node.text or '').strip()


def dae_inventory(path):
    root = ET.parse(path).getroot()
    images = {i.get('id'): txt(i.find('c:init_from', NS))
              for i in root.findall('c:library_images/c:image', NS)}
    effects = {}
    for effect in root.findall('c:library_effects/c:effect', NS):
        params = {p.get('sid'): p for p in effect.findall('c:profile_COMMON/c:newparam', NS)}
        bindings = []
        for tex in effect.findall('.//c:technique/*/c:diffuse/c:texture', NS):
            sampler = params[tex.get('texture')]
            surface = params[txt(sampler.find('c:sampler2D/c:source', NS))]
            image_id = txt(surface.find('c:surface/c:init_from', NS))
            bindings.append({'image_id': image_id, 'source_path': images[image_id],
                             'texcoord': tex.get('texcoord')})
        effects[effect.get('id')] = bindings
    materials = []
    for material in root.findall('c:library_materials/c:material', NS):
        effect_id = material.find('c:instance_effect', NS).get('url').lstrip('#')
        materials.append({'id': material.get('id'), 'name': material.get('name'),
                          'effect': effect_id, 'diffuse_bindings': effects[effect_id]})
    geometries = []
    for geo in root.findall('c:library_geometries/c:geometry', NS):
        mesh = geo.find('c:mesh', NS)
        sources = {s.get('id'): s for s in mesh.findall('c:source', NS)}
        positions = mesh.find('c:vertices/c:input[@semantic="POSITION"]', NS)
        pos = sources[positions.get('source').lstrip('#')]
        vertex_count = int(pos.find('c:technique_common/c:accessor', NS).get('count'))
        primitives = []
        for primitive in mesh:
            kind = primitive.tag.rsplit('}', 1)[-1]
            if kind not in {'triangles', 'polylist', 'polygons', 'trifans', 'tristrips'}:
                continue
            if kind == 'triangles':
                count = int(primitive.get('count'))
            elif kind == 'polylist':
                count = sum(int(n) - 2 for n in txt(primitive.find('c:vcount', NS)).split())
            else:
                raise ValueError('Unsupported primitive requires explicit accounting: ' + kind)
            primitives.append({'kind': kind, 'count': int(primitive.get('count')),
                               'triangles': count, 'material': primitive.get('material'),
                               'inputs': [dict(i.attrib) for i in primitive.findall('c:input', NS)]})
        geometries.append({'id': geo.get('id'), 'name': geo.get('name'),
                           'position_vertices': vertex_count, 'primitives': primitives,
                           'triangles': sum(p['triangles'] for p in primitives)})
    controllers = []
    for controller in root.findall('c:library_controllers/c:controller', NS):
        skin = controller.find('c:skin', NS)
        joint_input = skin.find('c:joints/c:input[@semantic="JOINT"]', NS)
        source = skin.find('c:source[@id="' + joint_input.get('source').lstrip('#') + '"]', NS)
        array = source.find('c:Name_array', NS)
        if array is None:
            array = source.find('c:IDREF_array', NS)
        joints = txt(array).split()
        weights = skin.find('c:vertex_weights', NS)
        counts = [int(n) for n in txt(weights.find('c:vcount', NS)).split()]
        controllers.append({'id': controller.get('id'), 'geometry': skin.get('source'),
                            'joints': joints, 'joint_count': len(joints),
                            'weighted_vertices': int(weights.get('count')),
                            'influence_histogram': dict(Counter(counts)),
                            'zero_influence_vertices': counts.count(0),
                            'max_influences': max(counts)})
    joint_nodes = [dict(n.attrib) for n in root.findall('.//c:visual_scene//c:node[@type="JOINT"]', NS)]
    return {'asset': {k: txt(root.find('c:asset/c:' + k, NS)) for k in ('created', 'modified', 'up_axis')},
            'images': images, 'materials': materials, 'geometries': geometries,
            'position_vertices': sum(g['position_vertices'] for g in geometries),
            'triangles': sum(g['triangles'] for g in geometries),
            'controllers': controllers, 'visual_joint_nodes': joint_nodes,
            'animation_count': len(root.findall('.//c:animation', NS)),
            'animation_channel_count': len(root.findall('.//c:channel', NS)),
            'animation_clip_count': len(root.findall('.//c:animation_clip', NS))}


def smd_inventory(path):
    lines = path.read_text(encoding='utf-8').splitlines()
    nodes, times, triangle_materials = [], [], []
    section = None
    triangle_line = 0
    for line in lines:
        line = line.strip()
        if line in {'nodes', 'skeleton', 'triangles'}:
            section = line
            continue
        if line == 'end':
            section = None
            continue
        if not line:
            continue
        if section == 'nodes':
            match = re.fullmatch(r'(\d+)\s+"(.*)"\s+(-?\d+)', line)
            if not match:
                raise ValueError('Unexpected SMD node: ' + line)
            nodes.append({'id': int(match[1]), 'name': match[2], 'parent': int(match[3])})
        elif section == 'skeleton' and line.startswith('time '):
            times.append(int(line.split()[1]))
        elif section == 'triangles':
            if triangle_line % 4 == 0:
                triangle_materials.append(line)
            triangle_line += 1
    if triangle_line % 4:
        raise ValueError('Incomplete SMD triangle record')
    return {'nodes': nodes, 'node_count': len(nodes), 'skeleton_time_samples': times,
            'triangles': triangle_line // 4,
            'triangle_material_histogram': dict(Counter(triangle_materials))}


def variant_comparison(base):
    roots = [ET.parse(base / ('Gyarados' + sex + '_OpenCollada.DAE')).getroot()
             for sex in ('M', 'F')]
    arrays = [root.findall('c:library_geometries/c:geometry/c:mesh/c:source/c:float_array', NS)
              for root in roots]
    if len(arrays[0]) != len(arrays[1]):
        raise ValueError('Male/female geometry array layout differs')
    differences = []
    for male, female in zip(*arrays):
        male_values = [float(n) for n in txt(male).split()]
        female_values = [float(n) for n in txt(female).split()]
        if len(male_values) != len(female_values):
            raise ValueError('Male/female geometry array lengths differ')
        differences.append({'male_array': male.get('id'), 'female_array': female.get('id'),
                            'values': len(male_values),
                            'unequal_values': sum(m != f for m, f in zip(male_values, female_values)),
                            'max_absolute_difference': max(abs(m - f) for m, f in zip(male_values, female_values))})
    shiny_diff = []
    shiny_equal = []
    for normal in sorted((base / 'images').glob('*.png')):
        shiny = base / 'images_shiny' / normal.name
        if not shiny.is_file():
            raise ValueError('Missing matching shiny texture: ' + normal.name)
        (shiny_equal if normal.read_bytes() == shiny.read_bytes() else shiny_diff).append(normal.name)
    return {'male_female_geometry_arrays': differences,
            'normal_shiny_different_file_bytes': shiny_diff,
            'normal_shiny_equal_file_bytes': shiny_equal,
            'working_import_suggestion': {
                'variant': 'GyaradosM (ordinary form, normal palette), reversible default',
                'geometry_source': 'GyaradosM.FBX or GyaradosM_OpenCollada.DAE; inspect imported parity first',
                'dae_diffuse_images': ['images/pm0130_00_BodyA1.png', 'images/pm0130_00_BodyB1.png',
                                       'images/pm0130_00_Eye1.png', 'images/pm0130_00_Iris1.png'],
                'notes': ['Female and Mega are supplied alternatives, not an authorized Mega mechanic.',
                          'Male/female UV arrays differ; retain each variant matched to its source.',
                          'Shiny uses matching filenames in images_shiny; keep separate from normal.',
                          'Do not use Id/normal-map images as diffuse textures.',
                          'DAE has 40 deform joints, SMD 63 named nodes; establish native contract separately.']}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    archive_data = args.archive.read_bytes()
    if sha(archive_data) != EXPECTED_SHA:
        raise ValueError('Expected exact user-supplied Gyarados archive')
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    saved_archive = output / args.archive.name
    if saved_archive.exists() and saved_archive.read_bytes() != archive_data:
        raise ValueError('Preserve conflicting existing archive')
    shutil.copyfile(args.archive, saved_archive)
    extracted = output / 'original'
    extracted.mkdir(exist_ok=True)
    files = []
    with zipfile.ZipFile(args.archive) as archive:
        for info in archive.infolist():
            relative = PurePosixPath(info.filename)
            if relative.is_absolute() or '..' in relative.parts or '\\' in info.filename:
                raise ValueError('Unsafe archive path')
            if info.is_dir():
                continue
            target = extracted.joinpath(*relative.parts)
            if not target.resolve().is_relative_to(extracted.resolve()):
                raise ValueError('Path escaped extraction directory')
            data = archive.read(info)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.read_bytes() != data:
                raise ValueError('Preserve conflicting extracted member')
            target.write_bytes(data)
            if target.read_bytes() != data:
                raise ValueError('Member readback differs')
            files.append({'path': info.filename, 'bytes': len(data), 'sha256': sha(data)})
    base = extracted / 'Pokemon XY' / 'Gyarados'
    texture_rows = []
    for path in sorted(base.rglob('*.png')):
        with Image.open(path) as image:
            image.load()
            texture_rows.append({'path': path.relative_to(base).as_posix(),
                                 'size': list(image.size), 'mode': image.mode})
    report = {'archive': str(args.archive.resolve()), 'archive_sha256': sha(archive_data),
              'archive_bytes': len(archive_data), 'files': files,
              'tag_encoding': 'cp1252', 'tag_text': (base / 'Tag.txt').read_text(encoding='cp1252'),
              'dae': {p.name: dae_inventory(p) for p in sorted(base.glob('*.DAE'))},
              'smd': {p.name: smd_inventory(p) for p in sorted(base.glob('*.SMD'))},
              'textures': texture_rows,
              'variant_comparison': variant_comparison(base),
              'limits': ['Static source inventory only; no imported or fitted view.',
                         'SMD time 0 and skin controllers do not supply an animated moveset.',
                         'No native donor, scale, rig fit, budget or gameplay verification.']}
    (output / 'inventory.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'archive_sha256': report['archive_sha256'], 'files': len(files),
                      'dae': {n: {k: v[k] for k in ('position_vertices', 'triangles', 'animation_count', 'animation_channel_count')}
                              for n, v in report['dae'].items()},
                      'smd': {n: {k: v[k] for k in ('node_count', 'skeleton_time_samples', 'triangles')}
                              for n, v in report['smd'].items()},
                      'textures': len(texture_rows), 'report': str(output / 'inventory.json')}, indent=2))


if __name__ == '__main__':
    main()
