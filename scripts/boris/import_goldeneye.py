"""Fit the supplied GoldenEye Boris OBJ to the existing, immutable Humanoid rig.

One-time authoring operation, never part of a build. Open an existing foundation
blend and pass --input-dir and --output after Blender's -- separator. Existing
output files are refused unless --replace-source is explicitly supplied.
The fitted geometry, UVs, packed images and Actions are subsequently owned by
the saved .blend. The archive and intermediate files remain local evidence.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.rig import RIG_NAME

HAND_MAPS = {'48FF8A78_c.bmp', '60944829_c.bmp', '71AA0F1F_c.bmp',
             '2E8AC6D4_c.bmp', 'B392EA2_c.bmp'}
REGIONS = {'65322669_c.bmp': 'forearm', 'BEAA2D8_c.bmp': 'upper_arm',
           '53447286_c.bmp': 'foot', '2045302C_c.bmp': 'shin',
           '7B56703E_c.bmp': 'thigh', '190CD304_c.bmp': 'thigh',
           '380D7CA0_c.bmp': 'body', '15B849C5_c.bmp': 'body',
           '5D79F3BA_c.bmp': 'neck', '59B55364_c.bmp': 'neck'}
# Seam-ring centers measured from the supplied mesh, after Y-up -> Z-up.
LANDMARKS = {
    # Shoulder pivots sit inside the sleeve, beyond the inner attachment seam.
    'upper_arm.L': (9.1, -1.7, 86.6),
    'upper_arm.R': (-14.4, -1.2, 86.4),
    'forearm.L': (10.620167, -2.0795, 70.744),
    'forearm.R': (-16.558334, -1.921, 70.84616),
    'hand.L': (10.77575, -6.4845, 58.541252),
    'hand.R': (-16.60225, -8.1345, 59.570747),
    'thigh.L': (.913167, -1.182833, 56.272667),
    'thigh.R': (-6.301166, -1.158833, 56.000667),
    'shin.L': (3.396167, -2.061833, 37.4635),
    'shin.R': (-6.9996, -2.2746, 37.0398),
    'foot.L': (4.94775, -.02475, 7.3645),
    'foot.R': (-8.1035, -1.433, 7.01875),
    'neck': (-3.5054, -.174, 90.2026),
    'head': (-3.5264, -1.406, 93.289),
}


def key(point):
    return tuple(round(v, 3) for v in point)


def clip_height(corners, height, upper):
    """Clip source positions and per-corner UVs together at the rigid waist."""
    result = []
    for a, b in zip(corners, corners[1:] + corners[:1]):
        ia, ib = (a[0].z >= height) == upper, (b[0].z >= height) == upper
        if ia:
            result.append(a)
        if ia != ib:
            t = (height - a[0].z) / (b[0].z - a[0].z)
            result.append((a[0].lerp(b[0], t), a[1].lerp(b[1], t)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--replace-source', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.input_dir = args.input_dir.resolve()
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing authored source requires --replace-source')
    rig = bpy.data.objects[RIG_NAME]
    before = {b.name: tuple(tuple(row) for row in b.matrix_local) for b in rig.data.bones}
    prior_meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    existing = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(args.input_dir / 'boris.obj'),
                          forward_axis='NEGATIVE_Z', up_axis='Y')
    imported = [o for o in bpy.data.objects if o not in existing and o.type == 'MESH']
    if len(imported) != 1:
        raise ValueError('Expected the supplied single Boris OBJ mesh')
    source = imported[0]
    bpy.context.view_layer.objects.active = source
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    source.data.calc_loop_triangles()
    materials = list(source.data.materials)
    texture_report = []
    for mat in materials:
        old_image = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
        thresholded = 0
        if mat.name == '9806CD_c.png':
            pixels = list(old_image.pixels)
            for i in range(3, len(pixels), 4):
                thresholded += 0 < pixels[i] < 1
                pixels[i] = 1.0 if pixels[i] >= .5 else 0.0
            # Native RGBA16 cutouts have one alpha bit. Save a separate authored
            # PNG so the packed bytes and Blender preview show the same edges.
            args.report.parent.mkdir(parents=True, exist_ok=True)
            cutout_path = args.report.parent.resolve()/'boris-glasses-cutout.png'
            cutout = bpy.data.images.new('BorisGlassesCutout', width=old_image.size[0], height=old_image.size[1], alpha=True)
            cutout.pixels[:] = pixels
            cutout.filepath_raw = str(cutout_path)
            cutout.file_format = 'PNG'
            cutout.save()
            old_image = bpy.data.images.load(str(cutout_path), check_existing=False)
        old_image.pack()
        width, height = old_image.size
        mat.node_tree.nodes.clear()
        output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        surface = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        surface.inputs['Roughness'].default_value = 1
        surface.inputs['Specular IOR Level'].default_value = 0
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = old_image
        tex.interpolation = 'Closest'
        tex.extension = 'REPEAT' if width & (width-1) == 0 and height & (height-1) == 0 else 'EXTEND'
        mat.node_tree.links.new(tex.outputs['Color'], surface.inputs['Base Color'])
        mat.node_tree.links.new(surface.outputs['BSDF'], output.inputs['Surface'])
        if mat.name == '9806CD_c.png':
            mat.node_tree.links.new(tex.outputs['Alpha'], surface.inputs['Alpha'])
        texture_report.append({'image': old_image.name, 'size': [width, height],
                               'extension': tex.extension, 'packed': bool(old_image.packed_file),
                               'alpha_edge_pixels_thresholded':thresholded})

    target = {b.name: b.head_local.copy() for b in rig.data.bones}
    landmarks = {name: Vector(p) for name, p in LANDMARKS.items()}

    def segment(point, owner, child, thickness):
        a, b = landmarks[owner], landmarks[child]
        dest_a, dest_b = target[owner], target[child]
        direction, dest_dir = (b-a).normalized(), (dest_b-dest_a).normalized()
        offset = point-a
        along = offset.dot(direction)
        perpendicular = offset-direction*along
        rotation = direction.rotation_difference(dest_dir)
        return dest_a + dest_dir*(along/(b-a).length*(dest_b-dest_a).length) + rotation @ (perpendicular*thickness)

    def fitted(point, owner):
        part, _, side = owner.partition('.')
        suffix = '.'+side
        if part == 'upper_arm':
            return segment(point, owner, 'forearm'+suffix, .029)
        if part == 'forearm':
            return segment(point, owner, 'hand'+suffix, .026)
        if part == 'thigh':
            return segment(point, owner, 'shin'+suffix, .024)
        if part == 'shin':
            return segment(point, owner, 'foot'+suffix, .022)
        if part == 'hand':
            direction = (landmarks[owner]-landmarks['forearm'+suffix]).normalized()
            dest_dir = (target[owner]-target['forearm'+suffix]).normalized()
            return target[owner] + direction.rotation_difference(dest_dir) @ ((point-landmarks[owner])*.022)
        if part == 'foot':
            delta = point-landmarks[owner]
            # Shoe soles meet the floor while ankle pivots stay native.
            return target[owner] + Vector((delta.x*.022, delta.y*.022, delta.z*.0085))
        if part == 'neck':
            return segment(point, 'neck', 'head', .024)
        if part == 'head':
            return target['head'] + (point-landmarks['head'])*.025
        # Lower shirt follows the pelvis, upper shirt the spine. They meet at
        # the unchanged pelvis/spine pivot, with UV-interpolated split edges.
        z = point.z
        if z <= 68:
            height = 1.105811 + (z-56.1)/(68-56.1)*(target['pelvis'].z-1.105811)
        else:
            height = target['pelvis'].z + (z-68)/(90.2026-68)*(target['neck'].z-target['pelvis'].z)
        center_x = -2.7 + max(0, min(1, (z-56.1)/34.1))*(-.8054)
        center_y = -1.17 + max(0, min(1, (z-56.1)/34.1))*.996
        return Vector(((point.x-center_x)*.030, (point.y-center_y)*.024+.055, height))

    source_triangles = []
    uv = source.data.uv_layers.active.data
    for tri in source.data.loop_triangles:
        matname = materials[tri.material_index].name
        region = 'hand' if matname in HAND_MAPS else REGIONS.get(matname, 'head')
        corners = [(source.data.vertices[source.data.loops[i].vertex_index].co.copy(), uv[i].uv.copy()) for i in tri.loops]
        if region in ('hand', 'forearm', 'upper_arm', 'foot', 'shin', 'thigh'):
            center = sum((c[0] for c in corners), Vector())/3
            midline = -1.8-(center.z-37.2)*.047 if region == 'thigh' else -2
            region += '.L' if center.x > midline else '.R'
        pieces = [(region, corners)] if region != 'body' else [
            ('pelvis', clip_height(corners, 68, False)), ('spine', clip_height(corners, 68, True))]
        for owner, polygon in pieces:
            for i in range(1, len(polygon)-1):
                source_triangles.append((owner, tri.material_index, [polygon[0], polygon[i], polygon[i+1]]))

    # Fit each material section independently, then share exact rest positions
    # at duplicated OBJ seam coordinates. Torso borders follow limb endpoints.
    positions = defaultdict(dict)
    for owner, mat, corners in source_triangles:
        for p, _ in corners:
            positions[key(p)][owner] = fitted(p, owner)
    shared = {}
    for pkey, owners in positions.items():
        candidates = dict(owners)
        if any(n not in ('pelvis', 'spine') for n in owners):
            candidates = {n:p for n,p in owners.items() if n not in ('pelvis', 'spine')}
        shared[pkey] = sum(candidates.values(), Vector())/len(candidates)

    vertices, faces, owners, face_materials, face_uvs = [], [], [], [], []
    index = {}
    for owner, mat, corners in source_triangles:
        ids = []
        for point, _ in corners:
            identity = (owner, key(point))
            if identity not in index:
                index[identity] = len(vertices)
                vertices.append(tuple(shared[key(point)]))
                owners.append(owner)
            ids.append(index[identity])
        # OBJ contains a few zero-area triangles; never export collapsed faces.
        a,b,c = (Vector(vertices[i]) for i in ids)
        if (b-a).cross(c-a).length < 1e-8:
            continue
        faces.append(ids); face_materials.append(mat); face_uvs.append([c[1] for c in corners])
    # Seal open rigid sections with rounded caps, so bent elbows and knees do
    # not expose hollow OBJ limbs. Material/UV edge data carries onto each cap.
    edges = defaultdict(list)
    for face, owner, mat, uvs in zip(faces, (owners[f[0]] for f in faces), face_materials, face_uvs):
        for i in range(3):
            a,b = face[i],face[(i+1)%3]
            edges[(owner, min(a,b), max(a,b))].append((a,b,mat,uvs[i],uvs[(i+1)%3]))
    boundary = defaultdict(list)
    for (owner, a, b), uses in edges.items():
        if len(uses) == 1 and owner != 'head':
            boundary[owner].append(uses[0])
    cap_count = 0
    for owner, open_edges in boundary.items():
        remaining = list(open_edges)
        while remaining:
            loop = [remaining.pop(0)]
            while loop[-1][1] != loop[0][0]:
                nxt = next((i for i,e in enumerate(remaining) if e[0] == loop[-1][1]), None)
                if nxt is None:
                    break
                loop.append(remaining.pop(nxt))
            if loop[-1][1] != loop[0][0] or len(loop) < 3:
                continue
            ring = [Vector(vertices[e[0]]) for e in loop]
            center = sum(ring, Vector())/len(ring)
            section = [Vector(p) for p,o in zip(vertices,owners) if o == owner]
            outward = (center-sum(section,Vector())/len(section)).normalized()
            radius = sum((p-center).length for p in ring)/len(ring)
            extension = min(radius*.75,.085) if owner.startswith(('upper_arm','forearm','thigh','shin')) else .008
            midpoint = len(vertices)
            vertices.append(tuple(center+outward*extension)); owners.append(owner)
            for a,b,mat,ua,ub in loop:
                faces.append([b,a,midpoint]); face_materials.append(mat)
                face_uvs.append([ub,ua,(ua+ub)/2]); cap_count += 1
    mesh = bpy.data.meshes.new('BorisGoldenEyeGeometry')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new('BorisImportedMesh', mesh)
    bpy.context.collection.objects.link(obj)
    for mat in materials:
        mesh.materials.append(mat)
    layer = mesh.uv_layers.new(name='GoldenEyeUV')
    for polygon, mat, uvs in zip(mesh.polygons, face_materials, face_uvs):
        polygon.material_index = mat
        for li, value in zip(polygon.loop_indices, uvs):
            layer.data[li].uv = value
    for bone in rig.data.bones:
        group = obj.vertex_groups.new(name=bone.name)
        ids = [i for i, owner in enumerate(owners) if owner == bone.name]
        if ids:
            group.add(ids, 1, 'REPLACE')
    modifier = obj.modifiers.new('Rigid skeleton', 'ARMATURE')
    modifier.object = rig
    modifier.use_deform_preserve_volume = False
    for old in prior_meshes + imported:
        bpy.data.objects.remove(old, do_unlink=True)
    obj.name = 'HumanoidMesh'
    obj['source'] = 'User-supplied GoldenEye 007 Boris Grishenko OBJ'
    obj['fitting'] = 'Rigid section fit; native skeleton and Actions preserved'
    rig.data.pose_position = 'POSE'
    bpy.context.scene.frame_set(0)
    for old in bpy.context.selected_objects:
        old.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.shading.type = 'MATERIAL'
                area.spaces.active.region_3d.view_distance = 3
                area.spaces.active.region_3d.view_location = Vector((0,0,1))
    after = {b.name: tuple(tuple(row) for row in b.matrix_local) for b in rig.data.bones}
    assert before == after, 'Import must not edit the rest skeleton'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = {'source_obj_sha256': hashlib.sha256((args.input_dir/'boris.obj').read_bytes()).hexdigest(),
              'vertices':len(mesh.vertices), 'triangles':len(mesh.polygons), 'joint_cap_triangles':cap_count,
              'owners':{name: owners.count(name) for name in sorted(set(owners))},
              'textures':texture_report, 'rig_rest_unchanged': before == after,
              'actions':sorted(a.name for a in bpy.data.actions), 'output':str(args.output)}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
