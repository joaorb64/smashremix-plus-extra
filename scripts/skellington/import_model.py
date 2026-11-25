"""One-time KH2 SMD fit to the immutable native HumanoidRig; no add-ons needed.

The saved .blend owns the result. Routine exports never rerun this import.
Source SMD weights identify rigid body regions; they do not replace the game rig.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.rig import runtime_world_matrices


def read_smd(path):
    lines = path.read_text().splitlines()
    start = lines.index('nodes') + 1
    nodes = {}
    for line in lines[start:lines.index('end', start)]:
        match = re.fullmatch(r'\s*(\d+) "([^"]+)"\s+(-?\d+)\s*', line)
        nodes[int(match[1])] = (match[2], int(match[3]))
    start = lines.index('skeleton') + 2
    world = {}
    for line in lines[start:lines.index('end', start)]:
        values = line.split()
        index = int(values[0])
        x, y, z, rx, ry, rz = map(float, values[1:])
        local = Matrix.Translation((x, y, z)) @ Euler((rx, ry, rz), 'XYZ').to_matrix().to_4x4()
        parent = nodes[index][1]
        world[index] = local if parent == -1 else world[parent] @ local
    start = lines.index('triangles') + 1
    triangles = []
    while lines[start] != 'end':
        material = int(re.search(r'(\d+)\.png', lines[start])[1])
        corners = []
        for line in lines[start + 1:start + 4]:
            values = line.split()
            count = int(values[9])
            weights = [(int(values[10 + 2*i]), float(values[11 + 2*i])) for i in range(count)]
            # This SMD uses top-origin V; the companion OBJ confirms 1-v.
            corners.append((Vector(tuple(map(float, values[1:4]))),
                            Vector((float(values[7]), 1-float(values[8]))),
                            [(bone, weight) for bone, weight in weights if weight > 1e-7]))
        triangles.append((material, corners))
        start += 4
    return nodes, world, triangles


def mapped_owner(index):
    if 6 <= index <= 7:
        return 'thigh.L'
    if index == 8:
        return 'shin.L'
    if 9 <= index <= 14:
        return 'foot.L'
    if 15 <= index <= 16:
        return 'thigh.R'
    if index == 17:
        return 'shin.R'
    if 18 <= index <= 23:
        return 'foot.R'
    if 34 <= index <= 36:
        return 'upper_arm.L'
    if index == 37:
        return 'forearm.L'
    if 38 <= index <= 62:
        return 'hand.L'
    if 156 <= index <= 158:
        return 'upper_arm.R'
    if index == 159:
        return 'forearm.R'
    if 160 <= index <= 184:
        return 'hand.R'
    if 74 <= index <= 76:
        return 'neck'
    if 77 <= index <= 153:
        return 'head'
    if index <= 5 or index >= 195:
        return 'pelvis'
    return 'spine'


def interpolate(value, points):
    if value <= points[0][0]:
        a, b = points[:2]
    elif value >= points[-1][0]:
        a, b = points[-2:]
    else:
        a, b = next((a, b) for a, b in zip(points, points[1:]) if a[0] <= value <= b[0])
    return a[1] + (value-a[0]) * (b[1]-a[1]) / (b[0]-a[0])


def make_fitter(rig, source):
    target = {bone.name: bone.matrix_local.translation.copy() for bone in rig.data.bones}
    segments = {
        'upper_arm.L': (36, 37, 'upper_arm.L', 'forearm.L', .0085),
        'forearm.L': (37, 40, 'forearm.L', 'hand.L', .0085),
        'hand.L': (40, 44, 'hand.L', None, .0085),
        'upper_arm.R': (158, 159, 'upper_arm.R', 'forearm.R', .0085),
        'forearm.R': (159, 162, 'forearm.R', 'hand.R', .0085),
        'hand.R': (162, 166, 'hand.R', None, .0085),
        'thigh.L': (7, 8, 'thigh.L', 'shin.L', .010),
        'shin.L': (8, 11, 'shin.L', 'foot.L', .010),
        'thigh.R': (16, 17, 'thigh.R', 'shin.R', .010),
        'shin.R': (17, 20, 'shin.R', 'foot.R', .010),
    }
    transforms = {}
    for owner, (a, b, ta, tb, width) in segments.items():
        origin = source[a].translation
        direction = source[b].translation - origin
        axis = direction.normalized()
        end = target[tb] if tb else target[ta] + (target[ta]-target['forearm.'+owner[-1]]).normalized()*.05
        vector = end-target[ta]
        rotation = axis.rotation_difference(vector.normalized())
        length_scale = vector.length / direction.length if tb else width
        transforms[owner] = (origin, axis, target[ta], rotation, length_scale, width)
    zmap = [(0, 0), (7.059, .057), (79.572, .626), (140.959, 1.106),
            (151.535, 1.3342), (166.834, 1.42), (195.176, 1.6042), (208.558, 1.6942)]

    def fit(owner, point, source_bone=None):
        if owner in transforms:
            origin, axis, destination, rotation, length_scale, width = transforms[owner]
            delta = point-origin
            axial = axis*delta.dot(axis)
            return destination + rotation @ (axial*length_scale + (delta-axial)*width)
        if owner.startswith('foot.'):
            index = 11 if owner.endswith('L') else 20
            return target[owner] + (point-source[index].translation)*.010
        if owner == 'head':
            return target['head'] + (point-source[83].translation)*.0115
        if owner == 'neck':
            base = source[74].translation
            return Vector((point.x*.0085, target['neck'].y+(point.y-base.y)*.0085,
                           interpolate(point.z, zmap)))
        # Narrow waist, broader peaked shoulders; retain the original coat tails.
        width = interpolate(point.z, [(90, .010), (141, .012), (151.5, .013),
                                      (167, .014), (189.45, .02315), (195.2, .020)])
        width = max(.010, min(.02315, width))
        if source_bone is not None and (64 <= source_bone <= 72 or 186 <= source_bone <= 194):
            width = .0105  # Keep the bat bow tie at the source silhouette's scale.
        return Vector((point.x*width, point.y*.0085+.052,
                       interpolate(point.z, zmap)))
    return fit


def clip_uv(polygon, axis, threshold, keep_upper):
    result = []
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        va, vb = a[1][axis], b[1][axis]
        inside_a = va >= threshold-1e-10 if keep_upper else va <= threshold+1e-10
        inside_b = vb >= threshold-1e-10 if keep_upper else vb <= threshold+1e-10
        if inside_a:
            result.append(a)
        if inside_a != inside_b:
            t = (threshold-va)/(vb-va)
            result.append((a[0].lerp(b[0], t), a[1].lerp(b[1], t)))
    return result


def prepare_materials(source_dir, evidence_dir):
    subprocess.run([str(ROOT/'.venv/Scripts/python.exe'), str(ROOT/'scripts/skellington/prepare_textures.py'),
                    '--input-dir', str(source_dir), '--output-dir', str(evidence_dir)], check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
    materials = []
    for image_index in (0, 1):
        for row in range(2):
            for column in range(2):
                tile = bpy.data.images.load(str(evidence_dir/f'Skellington_{image_index}_{column}_{row}.png'),
                                            check_existing=False)
                tile.pack()
                material = bpy.data.materials.new(tile.name)
                material.use_nodes = True
                nodes = material.node_tree.nodes
                nodes.clear()
                output = nodes.new('ShaderNodeOutputMaterial')
                surface = nodes.new('ShaderNodeBsdfPrincipled')
                surface.inputs['Roughness'].default_value = 1
                tex = nodes.new('ShaderNodeTexImage')
                tex.image = tile
                tex.interpolation = 'Closest'
                tex.extension = 'EXTEND'
                material.node_tree.links.new(tex.outputs['Color'], surface.inputs['Base Color'])
                material.node_tree.links.new(surface.outputs['BSDF'], output.inputs['Surface'])
                materials.append(material)
    dark = bpy.data.materials.new('SkellingtonJointCaps')
    dark.use_nodes = True
    dark.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.025, .025, .025, 1)
    materials.append(dark)
    return materials


def make_mesh(name, records, rig, materials, profile, role=None):
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    worlds = runtime_world_matrices(profile)
    local = {j['name']: worlds[j['index']].inverted() @ conversion for j in profile['joints']}
    vertices, faces, face_uvs, face_mats, owners = [], [], [], [], []
    index_by_key = {}
    dropped = 0
    for owner, points, uv, material in records:
        packed = [tuple(round(x) for x in local[owner] @ p) for p in points]
        a,b,c = (Vector(p) for p in packed)
        if (b-a).cross(c-a).length_squared == 0:
            dropped += 1
            continue
        face = []
        for point in points:
            key = (owner, *(round(x, 7) for x in point))
            if key not in index_by_key:
                index_by_key[key] = len(vertices)
                vertices.append(tuple(point)); owners.append(owner)
            face.append(index_by_key[key])
        faces.append(face); face_uvs.append(uv); face_mats.append(material)
    mesh = bpy.data.meshes.new(name+'Geometry')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for mat in materials:
        mesh.materials.append(mat)
    layer = mesh.uv_layers.new(name='SkellingtonUV')
    for polygon, uv, mat in zip(mesh.polygons, face_uvs, face_mats):
        polygon.material_index = mat
        for index, value in zip(polygon.loop_indices, uv):
            layer.data[index].uv = value
    for owner in sorted(set(owners)):
        group = obj.vertex_groups.new(name=owner)
        group.add([i for i, value in enumerate(owners) if value == owner], 1, 'REPLACE')
    modifier = obj.modifiers.new('Native rigid skeleton', 'ARMATURE')
    modifier.object = rig
    if role:
        obj['skellington_role'] = role
        obj.hide_render = True
        obj.hide_set(True)
    return obj, dropped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.input_dir = args.input_dir.resolve()
    args.output = args.output.resolve()
    args.evidence_dir = args.evidence_dir.resolve()
    if args.output.exists():
        raise FileExistsError('Preserve authored source; write a new candidate')
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    rig = bpy.data.objects['HumanoidRig']
    profile = load_profile(ROOT/'extra_characters/Skellington/profile.json')
    before = {b.name: [list(row) for row in b.matrix_local] for b in rig.data.bones}
    smd = args.input_dir/'Jack_Skellington.smd'
    nodes, source, triangles = read_smd(smd)
    fit = make_fitter(rig, source)
    materials = prepare_materials(args.input_dir, args.evidence_dir)
    records = []
    for material, corners in triangles:
        weights = Counter()
        fitted = []
        for point, uv, influences in corners:
            regions = Counter()
            for bone, weight in influences:
                regions[mapped_owner(bone)] += weight
                weights[mapped_owner(bone)] += weight
            fitted.append((sum((fit(mapped_owner(bone), point, bone)*weight for bone, weight in influences), Vector()) /
                           sum(regions.values()), uv))
        owner = weights.most_common(1)[0][0]
        # Clamp a few source edge UVs, then clip triangles into four native TMEM tiles.
        fitted = [(point, Vector((max(0,min(1,uv.x)), max(0,min(1,uv.y))))) for point,uv in fitted]
        for row in range(2):
            for col in range(2):
                polygon = fitted
                for axis, threshold, upper in ((0,col*.5,True),(0,(col+1)*.5,False),
                                                (1,row*.5,True),(1,(row+1)*.5,False)):
                    polygon = clip_uv(polygon, axis, threshold, upper)
                    if len(polygon)<3:break
                for i in range(1,len(polygon)-1):
                    triangle = [polygon[0],polygon[i],polygon[i+1]]
                    uv = [(p[1].x*2-col,p[1].y*2-row) for p in triangle]
                    records.append((owner,[p[0] for p in triangle],uv,material*4+row*2+col))
    # Close only ownership seams, leaving intended facial openings intact.
    edges = defaultdict(list)
    for owner, points, uv, mat in records:
        for i in range(3):
            a,b = points[i],points[(i+1)%3]
            ka,kb = tuple(round(x,5) for x in a),tuple(round(x,5) for x in b)
            edges[tuple(sorted((ka,kb)))].append((owner,a,b))
    boundary = defaultdict(list)
    for sharing in edges.values():
        if len({record[0] for record in sharing})>1:
            for owner,a,b in sharing:boundary[owner].append((a,b))
    caps = 0
    for owner, ring in boundary.items():
        # Separate seam components so an arm's shoulder and elbow have distinct caps.
        pending=list(ring)
        while pending:
            component=[pending.pop()]
            keys={tuple(round(x,5) for x in p) for p in component[0]}
            changed=True
            while changed:
                changed=False
                for i in range(len(pending)-1,-1,-1):
                    a,b=pending[i]
                    if any(tuple(round(x,5) for x in p) in keys for p in (a,b)):
                        component.append(pending.pop(i));keys.update(tuple(round(x,5) for x in p) for p in (a,b));changed=True
            if len(component)<3:continue
            center=sum((Vector(p) for p in keys),Vector())/len(keys)
            for a,b in component:
                records.append((owner,[b,a,center],[(.5,.5)]*3,len(materials)-1));caps+=1
    previous=[obj for obj in bpy.data.objects if obj.type=='MESH']
    body,dropped=make_mesh('HumanoidMesh',records,rig,materials,profile)
    body['source_asset']='The Models Resource 284121 / KH2 / Roxas358'
    head_records=[r for r in records if r[0]=='head']
    head_origin=rig.data.bones['head'].matrix_local.translation
    hand_origin=rig.data.bones['hand.R'].matrix_local.translation
    head_center=head_origin+Vector((0,-.05,.10))
    held_center=hand_origin+Vector((0,-.04,-.12))
    held_records=[('hand.R',[p-head_center+held_center for p in points],uv,mat) for _,points,uv,mat in head_records]
    scare_records=[('head',[head_origin+Vector(((p-head_origin).x*1.8,(p-head_origin).y*1.8-.035,(p-head_origin).z*1.9)) for p in points],uv,mat) for _,points,uv,mat in head_records]
    held,held_dropped=make_mesh('SkellingtonHeldHead',held_records,rig,materials,profile,'held_head')
    scare,scare_dropped=make_mesh('SkellingtonScareHead',scare_records,rig,materials,profile,'scare_head')
    for obj in previous:bpy.data.objects.remove(obj,do_unlink=True)
    assert before=={b.name:[list(row) for row in b.matrix_local] for b in rig.data.bones}
    scene=bpy.context.scene
    scene.render.fps=60;scene.render.fps_base=1
    rig.animation_data.action=bpy.data.actions.get('USER_IDLE')
    scene.frame_set(0)
    bpy.context.view_layer.objects.active=rig
    for obj in bpy.context.selected_objects:obj.select_set(False)
    rig.select_set(True)
    bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report=dict(source_sha256=hashlib.sha256(smd.read_bytes()).hexdigest(),source_nodes=len(nodes),
                source_triangles=len(triangles),body_triangles=len(body.data.polygons),
                held_triangles=len(held.data.polygons),scare_triangles=len(scare.data.polygons),
                seam_caps=caps,quantized_degenerates_removed=dropped+held_dropped+scare_dropped,
                texture_tiles=8,texture_bytes=8*64*32*2,rig_unchanged=True,
                output=str(args.output.resolve()))
    (args.evidence_dir/'model-import.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()
