"""Uninstalled original120-triangle Jet prop; preserve source53 and the base fighter."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.author_grabs_v8 import record, digest, plain
from scripts.bomberman.inspect_jet_demo_hierarchies_v3 import local

A = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protected(names):
    result = []
    for name in names:
        ob = bpy.data.objects[name]
        item = dict(name=name, matrix=[list(v) for v in ob.matrix_world],
            props={k: plain(ob[k]) for k in ob.keys()},
            modifiers=[(m.name, m.type, m.object.name if getattr(m, 'object', None) else None) for m in ob.modifiers])
        if ob.type == 'MESH':
            m = ob.data
            item['mesh'] = dict(vertices=[list(v.co) for v in m.vertices],
                faces=[(list(p.vertices), p.material_index, p.use_smooth) for p in m.polygons],
                normals=[list(n.vector) for n in m.corner_normals],
                uv={layer.name: [list(x.uv) for x in layer.data] for layer in m.uv_layers},
                materials=[x.name if x else None for x in m.materials],
                weights=[[(ob.vertex_groups[g.group].name, g.weight) for g in v.groups] for v in m.vertices])
        elif ob.type == 'ARMATURE':
            item['bones'] = [(b.name, b.parent.name if b.parent else None, [list(v) for v in b.matrix_local]) for b in ob.data.bones]
            item['pose'] = [(b.name, b.rotation_mode, [(c.name, c.type, c.mute) for c in b.constraints]) for b in ob.pose.bones]
        result.append(item)
    return digest(result)


def image_record(image):
    return image.filepath, sha_bytes(image.packed_file.data) if image.packed_file else None


def sha_bytes(data):
    return hashlib.sha256(bytes(data)).hexdigest()


def mesh_object(name, points, normals, uv, material_ids, materials, collection, rig):
    mesh = bpy.data.meshes.new(name + '-source-data')
    mesh.from_pydata(points, [], [(i, i + 1, i + 2) for i in range(0, len(points), 3)])
    for material in materials:
        mesh.materials.append(material)
    layer = mesh.uv_layers.new(name='UVMap')
    for polygon, material in zip(mesh.polygons, material_ids):
        polygon.material_index, polygon.use_smooth = material, True
        for loop in polygon.loop_indices:
            layer.data[loop].uv = uv[mesh.loops[loop].vertex_index]
    mesh.normals_split_custom_set(normals)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    collection.objects.link(ob)
    group = ob.vertex_groups.new(name='joint_02')
    group.add(list(range(len(points))), 1., 'REPLACE')
    modifier = ob.modifiers.new('Native rigid owner', 'ARMATURE')
    modifier.object = rig
    return ob


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--materials', type=Path, required=True)
    p.add_argument('--prepared', type=Path, required=True)
    p.add_argument('--fit', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh uninstalled source candidate required')
    source = a.package.resolve()
    before = {p.relative_to(source).as_posix(): sha(p) for p in source.rglob('*') if p.is_file()}
    fit = json.loads((a.fit / 'fit.json').read_bytes())
    review = json.loads((a.fit / 'root-visual-review.json').read_bytes())
    ledger = json.loads(a.materials.read_bytes())
    prepared = json.loads((a.prepared / 'prepared.json').read_bytes())
    if not review['CPU_fit_accepted_for_uninstalled_source_study'] or not ledger['passed'] or fit['package_inputs']['bomberman.blend'] != before['bomberman.blend']:
        raise ValueError('Reviewed fit and exact existing source scene required')
    for name, expected in review['reviewed'].items():
        if sha(a.fit / name) != expected:
            raise ValueError('Reviewed fit image changed')
    if sha(a.prepared / 'JetQuick-component2-editor.png') != prepared['editor_png_sha256']:
        raise ValueError('Exact row-flipped original image required')
    candidate = a.output / 'extra_characters/Bomberman'
    shutil.copytree(source, candidate)
    jet_source = candidate / 'jet_source'
    jet_source.mkdir()
    shutil.copyfile(a.prepared / 'JetQuick-component2-editor.png', jet_source / 'JetQuick-component2-editor.png')
    bpy.ops.wm.open_mainfile(filepath=str(source / 'bomberman.blend'), load_ui=False)
    old_parts = [o for o in bpy.data.objects if re.fullmatch(r'part[12]_(?:hi|lo)_j02(?:\.\d+)?', o.name)]
    if len(old_parts) != 4:
        raise ValueError('Exact existing high/low variants1/2 required')
    names = sorted(o.name for o in bpy.data.objects if o not in old_parts)
    old_protected = protected(names)
    old_actions = {x.name: digest(record(x)) for x in bpy.data.actions}
    old_images = {x.name: image_record(x) for x in bpy.data.images}
    if len(old_actions) != 53:
        raise ValueError('Exact existing53 Action scene required')
    profile = json.loads((source / 'profile.json').read_bytes())
    bind = Matrix(profile['joints'][2]['world'])
    if bind.translation != Vector((0., 110.5, 0.)):
        raise ValueError('Exact reviewed torso bind frame required')
    F = Matrix(local(fit['source_to_torso_TRS'], [17, 19, 21, 52, 51, 53]).tolist())
    transport = A @ bind @ F
    normal_transport = transport.to_3x3().inverted().transposed()
    image = bpy.data.images.load(str((jet_source / 'JetQuick-component2-editor.png').resolve()), check_existing=False)
    image.name = 'BomberJetHeroOriginalImage'
    image.pack()
    image.filepath = '//jet_source/JetQuick-component2-editor.png'
    materials = []
    for program, label in zip(ledger['programs'], ['Texture', 'Gray', 'Red', 'Green']):
        material = bpy.data.materials.new('BomberJetHero' + label)
        material.use_nodes = True
        material.use_backface_culling = True
        material['n64_lighting'] = 'on'
        material['n64_light_color'] = f'{program["VTX_light2_words"][0] >> 8:06X}'
        material['n64_shadow_color'] = f'{program["VTX_ambient3_words"][0] >> 8:06X}'
        shader = material.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = (1., 1., 1., 1.)
        if program['texture']:
            material['n64_format'] = 'RGBA16'
            material['n64_wrap_s'], material['n64_wrap_t'] = 'repeat', 'repeat'
            material['n64_state'] = 'FC127E05 FF17F3FF'
            node = material.node_tree.nodes.new('ShaderNodeTexImage')
            node.image, node.interpolation = image, 'Closest'
            material.node_tree.links.new(node.outputs['Color'], shader.inputs['Base Color'])
            material.node_tree.links.new(node.outputs['Alpha'], shader.inputs['Alpha'])
        else:
            material['n64_state'] = 'FCFFFFFF FFFE7D3E'
        materials.append(material)
    points, normals, uv, material_ids = [], [], [], []
    for triangle in ledger['triangles']:
        program = ledger['programs'][triangle['program']]
        material_ids.append(triangle['program'])
        for corner in triangle['corners']:
            raw = corner['raw']
            points.append(tuple(transport @ Vector(raw[:3])))
            normals.append(tuple((normal_transport @ Vector(corner['signed_normal'])).normalized()))
            uv.append((raw[4] / 512., raw[5] / 512.) if program['texture'] else (0., 0.))
    # Existing flames already use native bind-world coordinates: no prop fit.
    old = bpy.data.objects['part2_hi_j02']
    old.data.calc_loop_triangles()
    flames = []
    to_native = A.inverted() @ old.matrix_world
    normal_to_native = to_native.to_3x3().inverted().transposed()
    for triangle in old.data.loop_triangles:
        if old.data.materials[triangle.material_index].name != 'BomberJetExhaust':
            continue
        vertices = [to_native @ old.data.vertices[i].co for i in triangle.vertices]
        corner_normals = [(normal_to_native @ old.data.corner_normals[i].vector).normalized() for i in triangle.loops]
        flames.append((vertices, corner_normals))
    if not flames:
        raise ValueError('Actual old exhaust triangles not found')
    deltas, measurements = {}, []
    for side in (-1, 1):
        selected = [(v, n) for v, n in flames if np.sign(sum(p.x for p in v)) == side]
        coords = np.array([tuple(p) for vertices, _ in selected for p in vertices])
        high = coords[:, 1].max()
        rim = np.unique(np.round(coords[np.abs(coords[:, 1] - high) < 1e-4], 5), axis=0)
        if len(rim) < 3:
            raise ValueError('Old flame wide-rim boundary is not established')
        old_center = Vector(rim.mean(0))
        exit_point = bind @ F @ Vector((side * 18., 10., -19.))
        outward = (bind @ F).to_3x3() @ Vector((0., 0., -1.))
        outward.normalize()
        if outward.dot(Vector((0., -1., 0.))) < .99999:
            raise ValueError('Reviewed source outlet does not point down in bind frame')
        target_rim = exit_point + outward * 1.
        deltas[side] = target_rim - old_center
        measurements.append(dict(side=side, original_rim_vertices=rim.tolist(), original_rim_center=list(old_center),
            source_exit_center=list(exit_point), bind_outward_axis=list(outward),
            declared_cap_separation_native_units=1., translation_only_delta=list(deltas[side])))
    flame_points, flame_normals = [], []
    for vertices, ns in flames:
        side = int(np.sign(sum(v.x for v in vertices)))
        for point, normal in zip(vertices, ns):
            flame_points.append(tuple(A @ (point + deltas[side])))
            flame_normals.append(tuple(A.to_3x3() @ normal))
    collection, rig = bpy.data.collections['Model parts'], bpy.data.objects['fighter']
    for ob in old_parts:
        bpy.data.objects.remove(ob, do_unlink=True)
    for variant in (1, 2):
        for detail in ('hi', 'lo'):
            base = bpy.data.objects[f'part0_{detail}_j02']
            body = base.copy()
            body.data = base.data.copy()
            body.name = f'part{variant}_{detail}_j02'
            body['bomberman_jet_variant'] = variant
            collection.objects.link(body)
            mesh_object(f'part{variant}_{detail}_j02.001', points, normals, uv, material_ids, materials, collection, rig)
            if variant == 2:
                mesh_object(f'part{variant}_{detail}_j02.002', flame_points, flame_normals,
                    [(0., 0.)] * len(flame_points), [0] * len(flames), [bpy.data.materials['BomberJetExhaust']], collection, rig)
    def check():
        if protected(names) != old_protected or {x.name: digest(record(x)) for x in bpy.data.actions} != old_actions:
            raise ValueError('Original body/base0/rig/53Actions changed')
        if any(image_record(bpy.data.images[name]) != expected for name, expected in old_images.items()):
            raise ValueError('Original image path/packed bytes changed')
    check()
    path = candidate / 'bomberman.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False, relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    check()
    if before != {p.relative_to(source).as_posix(): sha(p) for p in source.rglob('*') if p.is_file()}:
        raise ValueError('Canonical package changed')
    report = dict(schema='Bomberman-uninstalled-original-Jet-source-v1', passed=True, installed=False,
        source_scene_sha256=before['bomberman.blend'], candidate_scene_sha256=sha(path),
        protected_body_base0_rig53Actions_original_images_exact=True, source_prop_triangles=120,
        source_to_torso_TRS=fit['source_to_torso_TRS'], source_material_ledger_sha256=sha(a.materials),
        editor_preparation=prepared, source_program_triangle_counts=[p['triangles'] for p in ledger['programs']],
        flames_triangles=len(flames), flame_placement=measurements,
        original_gameplay_attachment_or_GPU_accepted=False,
        limits=['Source color-informed one-light adaptation; source Light1 runtime/directions unknown.',
            'RGBA16 conversion preserves decoded source5551 pixels; emitted byte/UV/normal and part readback pending.',
            'Existing flame shape translated separately per side, one bind-native unit beyond exit cap; no physics/event changes.'])
    (jet_source / 'provenance.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (a.output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
