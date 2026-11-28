"""Export the reviewed own Native28 source surface with exact native materials.

The complete original32 reference stays untouched. This creates a separate
editable material-ready scene and a source-geometry payload for build_joints;
it does not install a fighter or change the reviewed rest-fit scene.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.giants.render_supplied_source import render_views


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def reference(actor, rig):
    return dict(vertices=[tuple(v.co) for v in actor.data.vertices],
        faces=[tuple(p.vertices) for p in actor.data.polygons],
        uv=[tuple(v.uv) for v in actor.data.uv_layers['OriginalDiffuseUV'].data],
        weights=[[(actor.vertex_groups[g.group].name, g.weight) for g in v.groups] for v in actor.data.vertices],
        bones={b.name: dict(parent=b.parent.name if b.parent else None,
                            matrix=[list(row) for row in b.matrix_local]) for b in rig.data.bones},
        materials=[m.name for m in actor.data.materials])


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit-dir', type=Path, required=True)
    parser.add_argument('--texture-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    fit_dir, texture_dir, output = (p.resolve() for p in (args.fit_dir, args.texture_dir, args.output_dir))
    fit_path, plan_path = fit_dir / 'native-fit-study.json', texture_dir / 'texture-plan.json'
    fit, plan = (json.loads(p.read_text()) for p in (fit_path, plan_path))
    if not plan['pass_all'] or fit['candidate_sha256'] != sha(fit['candidate']) or output.exists():
        raise ValueError('Reviewed own fit, exact material proof and fresh output required')
    bpy.ops.wm.open_mainfile(filepath=fit['candidate'], load_ui=False)
    original, source_rig = bpy.data.objects['GodzillaOriginalDS'], bpy.data.objects['GodzillaSourceRig']
    actor, native_rig = bpy.data.objects['GodzillaNativeFitDS600'], bpy.data.objects['GodzillaNativeRig28']
    original_before, actor_before = reference(original, source_rig), reference(actor, native_rig)
    mesh = actor.data
    if len(mesh.vertices) != 1094 or len(mesh.polygons) != 600 or len(native_rig.data.bones) != 28:
        raise ValueError('Actual complete source/own fit required')
    original_uv = mesh.uv_layers['OriginalDiffuseUV']
    derived_uv = mesh.uv_layers.new(name='NativeExactCI_UV', do_init=True)
    face_material, material_records = {}, {}
    mesh.materials.clear()
    for material_index, name in enumerate(('body', 'detail')):
        record = plan['materials'][name]
        if sha(record['image']) != record['image_sha256']:
            raise ValueError('Exact palette image changed')
        material = bpy.data.materials.new('GodzillaNative_' + name)
        material.use_nodes = True
        graph = material.node_tree
        graph.nodes.clear()
        image = bpy.data.images.load(record['image'], check_existing=False)
        image.pack()
        texture = graph.nodes.new('ShaderNodeTexImage')
        texture.image, texture.interpolation, texture.extension = image, 'Closest', 'REPEAT'
        shader = graph.nodes.new('ShaderNodeBsdfPrincipled')
        shader.inputs['Roughness'].default_value = 1.
        graph.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
        graph.links.new(texture.outputs['Alpha'], shader.inputs['Alpha'])
        graph.links.new(shader.outputs['BSDF'], graph.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
        for key, value in record['props'].items():
            material[key] = value
        mesh.materials.append(material)
        for face in record['faces']:
            if face in face_material:
                raise ValueError('One source face assigned multiple native materials')
            face_material[face] = name
            polygon = mesh.polygons[face]
            polygon.material_index = material_index
            for loop in polygon.loop_indices:
                u, v = original_uv.data[loop].uv
                derived_uv.data[loop].uv = (u, v * record['source_Blender_UV_transform']['v_scale'])
        material_records[name] = dict(record, source_name=material.name)
    if set(face_material) != set(range(600)):
        raise ValueError('All600 source faces must receive exact native materials')
    mesh.uv_layers.active = derived_uv
    derived_uv.active_render = True
    conversion = Matrix(fit['authoring_to_runtime'])
    normal_conversion = conversion.to_3x3().inverted().transposed()
    positions, normals, uv, colors, owners, source_indices, triangles = [], [], [], [], [], [], []
    original_corner_uv, faces = [], []
    for polygon in mesh.polygons:
        if len(polygon.vertices) != 3:
            raise ValueError('Keep original triangles; no triangulation or seam splitting')
        corners = []
        for loop_id in polygon.loop_indices:
            loop = mesh.loops[loop_id]
            vertex = mesh.vertices[loop.vertex_index]
            weights = [(actor.vertex_groups[g.group].name, g.weight) for g in vertex.groups
                       if actor.vertex_groups[g.group].name.startswith('joint_') and g.weight > 1e-6]
            if len(weights) != 1 or abs(weights[0][1] - 1) > 1e-6:
                raise ValueError('Every source vertex needs its measured one native owner')
            owner = int(weights[0][0][6:])
            corners.append(len(positions))
            positions.append(list(conversion @ vertex.co))
            normal = normal_conversion @ mesh.corner_normals[loop_id].vector
            normal.normalize()
            normals.append(list(normal))
            u, v = derived_uv.data[loop_id].uv
            # Native texture rows are top-down; original source UVs are Blender V-up.
            uv.append([u, 1. - v])
            original_corner_uv.append(list(original_uv.data[loop_id].uv))
            colors.append([1., 1., 1., 1.])
            owners.append(owner)
            source_indices.append(loop.vertex_index)
        triangles.append([face_material[polygon.index], corners])
        faces.append(list(polygon.vertices))
    if reference(original, source_rig) != original_before:
        raise ValueError('Complete original32 source reference changed')
    actor_after = reference(actor, native_rig)
    for key in ('vertices', 'faces', 'uv', 'weights', 'bones'):
        if actor_after[key] != actor_before[key]:
            raise ValueError('Material adaptation changed own fitted source ' + key)
    if [sorted({owners[i] for i in tri[1]}) for tri in triangles] != fit['actual_face_owners']:
        raise ValueError('Exact own face owner mapping changed')
    output.mkdir(parents=True)
    payload = dict(name='GodzillaNativeDS600', pos=positions, nrm=normals, uv=uv, col=colors,
        joint=owners, source_vertex_indices=source_indices, original_source_faces=faces,
        original_source_corner_UV=original_corner_uv, tris=triangles,
        source_vertices=1094, source_faces=600, native_wedges=len(positions),
        original_source_bones=32, native_body_joints=28,
        native_fit_sha256=sha(fit_path), texture_plan_sha256=sha(plan_path),
        materials=material_records, joints=fit['joints'],
        native_fit_schema=fit['schema'], native_joint_attributes=fit['native_joint_attributes'],
        authoring_to_runtime=fit['authoring_to_runtime'],
        original32_reference_exact=True, source_geometry_weights_original_UV_exact=True,
        material_derived_UV_layer='NativeExactCI_UV', original_UV_layer='OriginalDiffuseUV',
        native_animations_and_gameplay_pending=True, installed=False)
    (output / 'source-geometry.json').write_text(json.dumps(payload, indent=2) + '\n')
    candidate = output / 'godzilla-native-materials.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
    result = dict(pass_all=True, source_vertices=1094, source_faces=600, native_wedges=len(positions),
        candidate=str(candidate), candidate_sha256=sha(candidate),
        source_geometry_sha256=sha(output / 'source-geometry.json'),
        original32_reference_exact=True, source_geometry_weights_original_UV_exact=True,
        views=render_views(output, [actor]), installed=False)
    if sha(fit['candidate']) != fit['candidate_sha256']:
        raise ValueError('Reviewed original fit scene changed')
    (output / 'source-export.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, source_faces=600, material_count=2, installed=False)))


if __name__ == '__main__':
    main()
