"""One-time Slapper import into a fresh candidate, never invoked by builds.

Read the supplied OBJ/MTL as data, remove its first-person sleeve/forearm, retain
the skin UVs in shared small atlases, and author four rigid hand replacements.
Existing source blocks are fingerprinted and must survive byte-for-byte at the
authored-data level. The 2x and 4x meshes share one natural fitting reference.
The accepted final wrist-cover pass is recorded in refine_slapper_wrist.py;
it runs once on this fresh candidate, never on an already refined source.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.export_model import export_model
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices

SOURCE_SHA256 = 'e831a1530ccbae0f01eb88ce5928be38222998c302db10307d6ad2f2c5a33754'
NATURAL_SCALE = .35
WRIST_Z = 0.0


def read_source(folder):
    source = folder / 'slapper.obj'
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError('Slapper OBJ differs from the inspected supplied source')
    positions, uvs, faces, maps = [], [], [], {}
    current = None
    for line in (folder / 'slapper.mtl').read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'newmtl':
            current = fields[1]
        elif fields[0] == 'map_Kd':
            if Path(fields[1]).name != fields[1]:
                raise ValueError('Texture must be inside source folder')
            maps[current] = fields[1]
    for line in source.read_text().splitlines():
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
            if len(fields) != 4:
                raise ValueError('Source must contain triangles')
            corners = [tuple(int(i)-1 for i in token.split('/')[:2]) for token in fields[1:]]
            # Sutherland-Hodgman retains UVs exactly on the wrist cut plane.
            poly = [(positions[i].copy(), uvs[j].copy()) for i, j in corners]
            if 'Clamp' not in current:
                # Source finger materials deliberately repeat in S (two are
                # authored in the [1,2] tile). Preserve that sampling before
                # converting the independent textures into clamped atlases.
                for _, uv in poly:
                    uv.x -= math.floor(uv.x)
                    uv.y -= math.floor(uv.y)
            clipped = []
            for previous, following in zip(poly[-1:] + poly[:-1], poly):
                a, ua = previous
                b, ub = following
                inside_a, inside_b = a.z >= WRIST_Z, b.z >= WRIST_Z
                if inside_a != inside_b:
                    weight = (WRIST_Z-a.z)/(b.z-a.z)
                    clipped.append((a.lerp(b, weight), ua.lerp(ub, weight)))
                if inside_b:
                    clipped.append((b, ub))
            for i in range(1, len(clipped)-1):
                faces.append((current, (clipped[0], clipped[i], clipped[i+1])))
    return faces, maps


def compact_reference(folder, ratio, tile_size):
    faces, maps = read_source(folder)
    used = sorted({material for material, _ in faces})
    mesh = bpy.data.meshes.new('SlapperReferenceTemporary')
    vertices, indices, face_uvs = [], [], []
    for material, corners in faces:
        indices.append(tuple(range(len(vertices), len(vertices)+3)))
        vertices.extend(point for point, _ in corners)
        face_uvs.append([uv for _, uv in corners])
    mesh.from_pydata(vertices, [], indices)
    uv_layer = mesh.uv_layers.new(name='UVMap')
    # Temporary slots preserve the source's material and UV boundaries during
    # reduction. Source sleeve/cuff textures have no retained polygons.
    temporary_materials = []
    for name in used:
        mat = bpy.data.materials.new('SlapperTemporary_'+name)
        temporary_materials.append(mat)
        mesh.materials.append(mat)
    for polygon, (material, _), values in zip(mesh.polygons, faces, face_uvs):
        polygon.material_index = used.index(material)
        for index, uv in zip(polygon.loop_indices, values):
            uv_layer.data[index].uv = uv
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0001)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new('SlapperReferenceTemporary', mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    modifier = obj.modifiers.new('Compact new Slapper geometry', 'DECIMATE')
    modifier.ratio = ratio
    modifier.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = [v.co.copy() for v in mesh.vertices]
    compact_faces = [(p.material_index, tuple(p.vertices),
                      [mesh.uv_layers.active.data[i].uv.copy() for i in p.loop_indices])
                     for p in mesh.polygons]
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    for material in temporary_materials:
        bpy.data.materials.remove(material)

    # Eight 16px source tiles per 64x32 atlas fit the native 4KB TMEM. Only new
    # hand textures are reduced. Existing body/arsenal textures stay untouched.
    materials, tile_map = [], {}
    for atlas_index in range((len(used)+7)//8):
        atlas_names = used[atlas_index*8:atlas_index*8+8]
        width, height = tile_size*4, tile_size*(2 if len(atlas_names)>4 else 1)
        pixels = [0.0]*(width*height*4)
        for tile_index, name in enumerate(atlas_names):
            source = bpy.data.images.load(str((folder/maps[name]).resolve()), check_existing=False)
            source.scale(tile_size, tile_size)
            source_pixels = list(source.pixels)
            tx, ty = tile_index%4, tile_index//4
            for y in range(tile_size):
                start = ((ty*tile_size+y)*width+tx*tile_size)*4
                pixels[start:start+tile_size*4] = source_pixels[y*tile_size*4:(y+1)*tile_size*4]
            tile_map[name] = (atlas_index, tx, ty, width, height)
            bpy.data.images.remove(source)
        atlas = bpy.data.images.new(f'BorisSlapperSkinAtlas{atlas_index}', width, height, alpha=True)
        atlas.pixels[:] = pixels
        atlas.pack()
        atlas.colorspace_settings.name = 'sRGB'
        mat = bpy.data.materials.new(f'BorisSlapperSkin{atlas_index}')
        mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()
        bsdf = tree.nodes.new('ShaderNodeBsdfPrincipled')
        output = tree.nodes.new('ShaderNodeOutputMaterial')
        image = tree.nodes.new('ShaderNodeTexImage')
        image.image, image.interpolation, image.extension = atlas, 'Closest', 'EXTEND'
        tree.links.new(image.outputs['Color'], bsdf.inputs['Base Color'])
        tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        bsdf.inputs['Roughness'].default_value = 1
        bsdf.inputs['Specular IOR Level'].default_value = 0
        materials.append(mat)
    remapped_faces = []
    for material_index, indices, uvs in compact_faces:
        atlas_index, tx, ty, width, height = tile_map[used[material_index]]
        # Half-pixel inset prevents a tile's edge from sampling its neighbour.
        remapped = [((tx*tile_size+.5+min(1,max(0,uv.x))*(tile_size-1))/width,
                     (ty*tile_size+.5+min(1,max(0,uv.y))*(tile_size-1))/height) for uv in uvs]
        remapped_faces.append((atlas_index, indices, remapped))
    return points, remapped_faces, materials, len(faces), used


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native-dir', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    parser.add_argument('--ratio', type=float, default=.30)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists() or any(o.get('boris_role') == 'hand_variant' for o in bpy.data.objects):
        raise FileExistsError('Use a fresh candidate and unmodified source; do not overwrite authored hands')
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    backup = args.evidence_dir / ('source-before-'+source_hash[:12]+'.blend')
    if not backup.exists():
        shutil.copy2(source, backup)
    before = snapshot()
    (args.evidence_dir/'source-before.json').write_text(json.dumps(before, indent=2)+'\n')
    profile, rig = load_profile(), bpy.data.objects['HumanoidRig']
    native_main, native_model = [(args.native_dir/name).read_bytes() for name in ('main.bin', 'character.bin')]
    baseline_main, baseline_model, baseline_report = export_model(profile, rig, native_main, native_model)
    points, faces, materials, original_count, used = compact_reference(args.input_dir, args.ratio, 16)
    to_authoring = Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    runtime = runtime_world_matrices(profile)
    records = []
    # Anatomical source coordinates: +Z points through the fingers, +Y points
    # toward the thumb, +X faces out of the palm. Runtime +X follows the hand.
    reference = [Vector((p.z-WRIST_Z, p.y-3.0, -(p.x+13.0)))*NATURAL_SCALE for p in points]
    for scale in (2, 4):
        for side in ('L', 'R'):
            joint = next(j['index'] for j in profile['joints'] if j['name'] == f'hand.{side}')
            native_points = []
            seam = []
            for i, value in enumerate(reference):
                p = value.copy()
                if side == 'L':
                    p.y = -p.y
                # The first 12 source units form a short fitted wrist transition.
                # All palm/finger vertices scale exactly from the same reference.
                amount = min(1.0,max(0.0, p.x/(12*NATURAL_SCALE)))
                factor = 1+(scale-1)*amount
                p *= factor
                if amount < 1e-5:
                    seam.append(i)
                    p.x = -2.0  # two native units inside the existing cuff
                native_points.append(p)
            transform = to_authoring @ runtime[joint]
            mesh = bpy.data.meshes.new(f'BorisSlapper{scale}x.{side}Mesh')
            indices = [tuple(reversed(face)) if side == 'L' else face for _,face,_ in faces]
            mesh.from_pydata([transform@p for p in native_points], [], indices)
            mesh.update()
            obj = bpy.data.objects.new(f'BorisSlapper{scale}x.{side}', mesh)
            bpy.context.scene.collection.objects.link(obj)
            for mat in materials:
                mesh.materials.append(mat)
            uv_layer = mesh.uv_layers.new(name='UVMap')
            for polygon, (material_index, _, uvs) in zip(mesh.polygons, faces):
                polygon.material_index = material_index
                values = list(reversed(uvs)) if side == 'L' else uvs
                for loop, uv in zip(polygon.loop_indices, values):
                    uv_layer.data[loop].uv = uv
            group = obj.vertex_groups.new(name=f'hand.{side}')
            group.add(list(range(len(mesh.vertices))), 1.0, 'REPLACE')
            modifier = obj.modifiers.new('Humanoid rigid attachment', 'ARMATURE')
            modifier.object = rig
            modifier.use_bone_envelopes = False
            obj['boris_role'] = 'hand_variant'
            obj['boris_hand_size'], obj['boris_hand_side'] = scale, side
            obj['boris_hand_scale'] = scale
            obj['boris_slapper_reference_native'] = [coordinate for p in reference for coordinate in p]
            obj['boris_slapper_wrist_vertices'] = seam
            obj['boris_slapper_source_sha256'] = SOURCE_SHA256
            obj['authoring_note'] = 'GoldenEye Slapper rip by teh_supar_hackr; fitted and compacted. Fixed wrist, 2x/4x palm/fingers. Runtime replaces body hand and weapon; hide alternatives for authoring.'
            obj.hide_set(True)
            obj.hide_render = True
            directions = {}
            bone_inverse = rig.data.bones[f'hand.{side}'].matrix_local.inverted().to_3x3()
            for key, vector in [('fingers',(1,0,0)), ('palm_normal',(0,0,-1))]:
                directions[key] = list((bone_inverse @ transform.to_3x3() @ Vector(vector)).normalized())
            bounds = [[min(p[k] for p in native_points), max(p[k] for p in native_points)] for k in range(3)]
            obj['boris_hand_finger_direction'] = directions['fingers']
            obj['boris_hand_palm_normal'] = directions['palm_normal']
            records.append(dict(name=obj.name, joint=joint, scale=scale, vertices=len(mesh.vertices),
                                triangles=len(mesh.polygons), bounds_native=bounds,
                                bone_local_directions=directions, wrist_vertices=seam))
    compare(before, snapshot())
    main_bytes, model_bytes, model = export_model(profile, rig, native_main, native_model)
    if len(model_bytes) > 256000:
        raise ValueError(f'Slapper candidate exceeds 256000-byte budget: {len(model_bytes)}')
    if model['display_offsets'] != baseline_report['display_offsets'] or model['attachments'] != baseline_report['attachments']:
        raise AssertionError('Slapper changed existing body or arsenal display offsets')
    if main_bytes != baseline_main:
        raise AssertionError('Slapper changed default native hand forms')
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(source_before_sha256=source_hash, source_obj_sha256=SOURCE_SHA256,
                  original_trimmed_triangles=original_count, reduced_triangles=len(faces),
                  source_skin_materials=used, source_texture_tile_size=16,
                  natural_scale=NATURAL_SCALE, source_wrist_cut_z=WRIST_Z,
                  model_bytes=len(model_bytes), added_model_bytes=len(model_bytes)-len(baseline_model),
                  preserved_existing_display_offsets=True, meshes=records,
                  preserved_blocks={kind:len(blocks) for kind,blocks in before.items()})
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report, indent=2)+'\n')
    (args.evidence_dir/'model-report.json').write_text(json.dumps(model, indent=2)+'\n')
    (args.evidence_dir/'source-after.json').write_text(json.dumps(snapshot(), indent=2)+'\n')
    (args.evidence_dir/'character.bin').write_bytes(model_bytes)
    (args.evidence_dir/'main.bin').write_bytes(main_bytes)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
