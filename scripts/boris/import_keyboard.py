"""One-time keyboard import into a fresh candidate, never invoked by builds.

Read the supplied GoldenEye keyboard OBJ/MTL/PNGs straight from the pinned ZIP
as data, reduce only the key-face texture to 32x16, replace the featureless
casing map with its sampled flat gray, and author one rigid hand.R prop.
Existing source blocks are fingerprinted and must survive byte-for-byte at the
authored-data level. Ordinary builds read the saved source; they never rerun
this import.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.export_model import export_model
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices

SOURCE_SHA256 = 'f0e5bd5810aa58c82f509d4be25fdda70b142d97912ec15aeaeb2090cdebf4fe'
CREDIT = 'GoldenEye 007 keyboard model ripped by teh_supar_hackr (The Models Resource); used with thanks.'
# Native hand-local target: 180 units wide (torso-width, like the knife), keys
# facing palm-outward (-Z), centered at (35, 0, -14) so the grip sits in the
# fist. Source OBJ: X width 525, Y thickness 58 (keys at +Y), Z depth 175.
SCALE = 180 / 525
SOURCE_CENTER = (-3.0, 25.833252, -4.666397)
CENTER = (35.0, 0.0, -14.0)
KEYS_SIZE = (32, 16)
KEYS_IMAGE = 'ImgEd0344.png'
CASE_IMAGE = 'ImgEd01D4.png'


def read_source(zip_path):
    data = Path(zip_path).read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError('Keyboard ZIP differs from the inspected supplied source')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set(archive.namelist())
        expected = {'Keyboard/keyboard.obj', 'Keyboard/keyboard.mtl', 'Keyboard/' + KEYS_IMAGE,
                    'Keyboard/' + CASE_IMAGE, 'Keyboard/1A Read Me.txt'}
        if names - {'Keyboard/'} != expected:
            raise ValueError('Keyboard ZIP contents differ from the inspected supplied source')
        obj_text = archive.read('Keyboard/keyboard.obj').decode('ascii')
        mtl_text = archive.read('Keyboard/keyboard.mtl').decode('ascii')
        images = {name: archive.read('Keyboard/' + name) for name in (KEYS_IMAGE, CASE_IMAGE)}
    maps = {}
    current = None
    for line in mtl_text.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'newmtl':
            current = fields[1]
        elif fields[0] == 'map_Kd':
            maps[current] = fields[1]
    positions, uvs, faces = [], [], []
    for line in obj_text.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'v':
            positions.append(Vector(tuple(map(float, fields[1:4]))))
        elif fields[0] == 'vt':
            uvs.append(Vector(tuple(map(float, fields[1:3]))))
        elif fields[0] == 'usemtl':
            current = fields[1]
        elif fields[0] == 'f':
            corners = [tuple(int(i) - 1 for i in token.split('/')[:2]) for token in fields[1:]]
            for i in range(1, len(corners) - 1):
                triangle = (corners[0], corners[i], corners[i + 1])
                faces.append((current,
                              tuple(corner[0] for corner in triangle),
                              tuple(uvs[corner[1]].copy() for corner in triangle)))
    if not faces or any(material not in maps for material, _, _ in faces):
        raise ValueError('Keyboard source faces must reference mapped materials')
    return positions, faces, maps, images


def to_native(point):
    x, y, z = (point[k] - SOURCE_CENTER[k] for k in range(3))
    return Vector((z * SCALE + CENTER[0], x * SCALE + CENTER[1], -y * SCALE + CENTER[2]))


def build_images(images, work):
    paths = {}
    for name, data in images.items():
        path = work / name
        path.write_bytes(data)
        paths[name] = path
    keys = bpy.data.images.load(str(paths[KEYS_IMAGE]))
    keys.scale(*KEYS_SIZE)
    keys_pixels = list(keys.pixels)
    bpy.data.images.remove(keys)
    reduced = bpy.data.images.new('BorisKeyboardKeys', *KEYS_SIZE, alpha=True)
    reduced.pixels[:] = keys_pixels
    reduced.pack()
    reduced.colorspace_settings.name = 'sRGB'
    case = bpy.data.images.load(str(paths[CASE_IMAGE]))
    case_pixels = list(case.pixels)
    width, height = tuple(case.size)
    bpy.data.images.remove(case)
    if len(case_pixels) != width * height * 4:
        raise ValueError('Case texture pixels are missing or have an unexpected channel count')
    gray = [sum(case_pixels[i + channel] for i in range(0, len(case_pixels), 4)) / (width * height)
            for channel in range(3)]
    return reduced, gray


def build_material(name, image):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    bsdf = tree.nodes.new('ShaderNodeBsdfPrincipled')
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    bsdf.inputs['Roughness'].default_value = 1
    bsdf.inputs['Specular IOR Level'].default_value = 0
    tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    if image is not None:
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image, node.interpolation, node.extension = image, 'Closest', 'EXTEND'
        tree.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
    return material


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native-dir', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output.exists() or any(o.get('boris_role') == 'special_prop' for o in bpy.data.objects):
        raise FileExistsError('Use a fresh candidate and unmodified source; do not overwrite authored props')
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    backup = args.evidence_dir / ('source-before-' + source_hash[:12] + '.blend')
    if not backup.exists():
        shutil.copy2(source, backup)
    before = snapshot()
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    profile, rig = load_profile(), bpy.data.objects['HumanoidRig']
    native_main, native_model = [(args.native_dir / name).read_bytes() for name in ('main.bin', 'character.bin')]
    baseline_main, baseline_model, baseline_report = export_model(profile, rig, native_main, native_model)
    positions, faces, maps, images = read_source(args.zip)
    with tempfile.TemporaryDirectory() as temporary:
        keys_image, gray = build_images(images, Path(temporary))
        materials = {KEYS_IMAGE: build_material('BorisKeyboardKeys', keys_image),
                     CASE_IMAGE: build_material('BorisKeyboardCase', None)}
        # The exporter contract reads solid Base Color floats as the final
        # native bytes; the sampled sRGB average is stored directly.
        materials[CASE_IMAGE].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*gray, 1.0)
        hand = next(j['index'] for j in profile['joints'] if j['name'] == 'hand.R')
        to_authoring = (Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
                        @ runtime_world_matrices(profile)[hand])
        native_points = [to_native(point) for point in positions]
        center = sum(native_points, Vector()) / len(native_points)
        indices = []
        for _, triangle, _ in faces:
            a, b, c = (native_points[i] for i in triangle)
            normal = (b - a).cross(c - a)
            centroid = (a + b + c) / 3
            # The hand-local mapping flips handedness; keep normals outward on
            # this convex wedge so native backface culling keeps every face.
            if normal.dot(centroid - center) < 0:
                triangle = tuple(reversed(triangle))
            indices.append(triangle)
        mesh = bpy.data.meshes.new('BorisKeyboardMesh')
        mesh.from_pydata([to_authoring @ point for point in native_points], [], indices)
        mesh.update()
        obj = bpy.data.objects.new('BorisKeyboard', mesh)
        bpy.context.scene.collection.objects.link(obj)
        mesh.materials.append(materials[KEYS_IMAGE])
        mesh.materials.append(materials[CASE_IMAGE])
        uv_layer = mesh.uv_layers.new(name='UVMap')
        for polygon, (material, _, uvs) in zip(mesh.polygons, faces):
            polygon.material_index = 0 if maps[material] == KEYS_IMAGE else 1
            for loop, uv in zip(polygon.loop_indices, uvs):
                uv_layer.data[loop].uv = uv
        group = obj.vertex_groups.new(name='hand.R')
        group.add(list(range(len(mesh.vertices))), 1.0, 'REPLACE')
        modifier = obj.modifiers.new('Humanoid rigid attachment', 'ARMATURE')
        modifier.object = rig
        modifier.use_bone_envelopes = False
        obj['boris_role'] = 'special_prop'
        obj['boris_prop_id'] = 'keyboard'
        obj['boris_keyboard_source_sha256'] = SOURCE_SHA256
        obj['authoring_note'] = (CREDIT + ' Key face reduced to 32x16, casing replaced by its sampled '
                                 'flat gray. Rigid hand.R prop shown only during Up B; keep hidden '
                                 'while authoring, the runtime selects it from action identity.')
        obj.hide_set(True)
        obj.hide_render = True
        bounds = [[min(p[k] for p in native_points), max(p[k] for p in native_points)] for k in range(3)]
    compare(before, snapshot())
    registration = [{'prop_id': 'keyboard', 'mesh': 'BorisKeyboard'}]
    main_bytes, model_bytes, model = export_model(profile, rig, native_main, native_model,
                                                  special_props=registration)
    if len(model_bytes) > 256000:
        raise ValueError(f'Keyboard candidate exceeds 256000-byte budget: {len(model_bytes)}')
    if (model['display_offsets'] != baseline_report['display_offsets'] or
            model['attachments'] != baseline_report['attachments'] or
            model['hand_variants'] != baseline_report['hand_variants']):
        raise AssertionError('Keyboard changed existing body, arsenal or hand display offsets')
    if main_bytes != baseline_main:
        raise AssertionError('Keyboard changed default native hand forms')
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(source_before_sha256=source_hash, source_zip_sha256=SOURCE_SHA256, credit=CREDIT,
                  source_triangles=len(faces), scale=SCALE, center_native=list(CENTER),
                  keys_texture_size=list(KEYS_SIZE), case_gray_bytes=[round(v * 255) for v in gray],
                  model_bytes=len(model_bytes), added_model_bytes=len(model_bytes) - len(baseline_model),
                  preserved_existing_display_offsets=True,
                  keyboard=model['special_props']['keyboard'], bounds_native=bounds,
                  preserved_blocks={kind: len(blocks) for kind, blocks in before.items()})
    (args.evidence_dir / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n')
    (args.evidence_dir / 'model-report.json').write_text(json.dumps(model, indent=2) + '\n')
    (args.evidence_dir / 'source-after.json').write_text(json.dumps(snapshot(), indent=2) + '\n')
    (args.evidence_dir / 'character.bin').write_bytes(model_bytes)
    (args.evidence_dir / 'main.bin').write_bytes(main_bytes)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
