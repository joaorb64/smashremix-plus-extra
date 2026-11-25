"""One-time Slapper size, palm orientation and skin-palette revision.

Run on the first accepted Slapper source and write a fresh candidate. Ordinary
builds export the saved blend; they never apply this authoring operation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.melee import load_melee
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    parser.add_argument('--skin-rgb', type=float, nargs=3, required=True)
    parser.add_argument('--contrast', type=float, default=.55)
    parser.add_argument('--wrist-radius', type=float, default=22.)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == source:
        raise FileExistsError('Write a fresh candidate, never overwrite the source')
    config = load_melee(ROOT/'extra_characters/Boris/melee.json')
    scales = {2:config['hand_scales']['normal'],4:config['hand_scales']['smash']}
    before = snapshot()
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    (args.evidence_dir/'source-before.json').write_text(json.dumps(before,indent=2)+'\n')
    variants = [bpy.data.objects[f'BorisSlapper{size}x.{side}']
                for size in (2,4) for side in ('L','R')]
    if any(obj.get('boris_slapper_revision') for obj in variants):
        raise ValueError('This revision is only applied once to the original Slapper source')
    profile = load_profile()
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    runtime = runtime_world_matrices(profile)
    # Actual source palm is native +Z. Rotate 180 degrees around the finger
    # axis to match the authored -Z palm direction; do not reflect anatomy.
    roll = Matrix.Diagonal(Vector((1.,-1.,-1.,1.)))
    for obj in variants:
        size,side = obj['boris_hand_size'],obj['boris_hand_side']
        joint = 6 if side=='L' else 12
        to_local = runtime[joint].inverted() @ conversion
        to_world = to_local.inverted()
        reference = list(obj['boris_slapper_reference_native'])
        seam = set(obj['boris_slapper_wrist_vertices'])
        collar = set(obj['boris_slapper_collar_vertices'])
        transformed_reference = []
        for i in range(0,len(reference),3):
            transformed_reference.extend(roll @ Vector(reference[i:i+3]))
        for vertex in obj.data.vertices:
            index = vertex.index
            if index in collar:
                point = roll @ (to_local @ vertex.co)
                point *= args.wrist_radius/obj['boris_slapper_collar_radius_native']
            else:
                point = Vector(transformed_reference[index*3:index*3+3])
                if side=='L':
                    point.y = -point.y
                if index in seam:
                    point.x = -2.
                else:
                    point *= scales[size]
            vertex.co = to_world @ point
        obj.data.update()
        obj['boris_slapper_reference_native'] = transformed_reference
        obj['boris_hand_scale'] = scales[size]
        obj['boris_slapper_collar_radius_native'] = args.wrist_radius
        obj['boris_slapper_revision'] = 'smaller-anatomical-skin-2026-09-20'
        obj['boris_hand_thumb_direction_native'] = [0,-1 if side=='R' else 1,0]
        obj['boris_hand_palm_normal'] = [0,0,-1]
        obj['authoring_note'] = (
            'GoldenEye Slapper rip by teh_supar_hackr. Legacy size class '
            f'{size}; actual palm/finger scale {scales[size]:g}x. '
            'Palm orientation corrected by a proper 180-degree roll, not a reflection; '
            'smaller fitted skin wrist cover and Boris-matched skin palette.')
        before['meshes'].pop(obj.name)
    images = [bpy.data.images[f'BorisSlapperSkinAtlas{i}'] for i in range(2)]
    image_pixels = {image.name:list(image.pixels) for image in images}
    opaque = [pixels[i:i+3] for pixels in image_pixels.values()
              for i in range(0,len(pixels),4) if pixels[i+3]>.5]
    mean = [sum(p[k] for p in opaque)/len(opaque) for k in range(3)]
    target = [value/255 for value in args.skin_rgb]
    for image in images:
        pixels = image_pixels[image.name]
        for i in range(0,len(pixels),4):
            if pixels[i+3]>.5:
                for k in range(3):
                    pixels[i+k] = min(1,max(0,target[k]+args.contrast*(pixels[i+k]-mean[k])))
        image.pixels.foreach_set(pixels)
        image.update()
        image.pack()
        before['images'].pop(image.name)
    # Use an existing corrected midtone for the fitted wrist cover, avoiding
    # the large bright flat patch produced by its old isolated skin texel.
    atlas = images[0]
    pixels = list(atlas.pixels)
    match = min((i for i in range(0,len(pixels),4) if pixels[i+3]>.5),
                key=lambda i:sum((pixels[i+k]-target[k])**2 for k in range(3)))//4
    uv = ((match%atlas.size[0]+.5)/atlas.size[0],(match//atlas.size[0]+.5)/atlas.size[1])
    for obj in variants:
        collar = set(obj['boris_slapper_collar_vertices'])
        for face in obj.data.polygons:
            if all(index in collar for index in face.vertices):
                face.material_index = 0
                for index in face.loop_indices:
                    obj.data.uv_layers.active.data[index].uv = uv
    compare(before,snapshot())
    # The original forearm's terminal UVs sampled a colored texture footer.
    # The first large spheres concealed it. Correct only those terminal UVs
    # now that the wrist is fitted; body vertices/materials/textures stay intact.
    body = bpy.data.objects['HumanoidMesh']
    wrist_faces = {'L':[*range(20,30),*range(516,520)],
                   'R':[*range(42,52),*range(526,530)]}
    wrist_uv_changes = []
    uv_layer = body.data.uv_layers.active
    for side,indices in wrist_faces.items():
        expected_group = body.vertex_groups[f'forearm.{side}'].index
        for index in indices:
            face = body.data.polygons[index]
            assert body.data.materials[face.material_index].name == '65322669_c.bmp'
            assert all(any(g.group==expected_group and g.weight==1 for g in body.data.vertices[i].groups)
                       for i in face.vertices)
            for loop_index in face.loop_indices:
                uv = uv_layer.data[loop_index].uv
                if uv.y < .20:
                    old = list(uv)
                    uv.y = .20
                    wrist_uv_changes.append(dict(face=index,loop=loop_index,before=old,after=list(uv)))
    assert wrist_uv_changes
    corrected_uv_snapshot = snapshot()
    for change in wrist_uv_changes:
        uv_layer.data[change['loop']].uv = change['before']
    compare(before,snapshot())  # Verify that only the declared body UVs changed.
    for change in wrist_uv_changes:
        uv_layer.data[change['loop']].uv = change['after']
    before['meshes'][body.name] = corrected_uv_snapshot['meshes'][body.name]
    compare(before,snapshot())
    (args.evidence_dir/'preserved-baseline.json').write_text(json.dumps(before,indent=2)+'\n')
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  candidate=str(args.output),scales=scales,skin_target_rgb=args.skin_rgb,
                  skin_before_mean_rgb=[v*255 for v in mean],contrast=args.contrast,
                  wrist_radius_native=args.wrist_radius,rotation_determinant=roll.determinant(),
                  wrist_uv_changes=wrist_uv_changes,
                  existing_body_geometry_rig_actions_and_weapons_preserved=True)
    (args.evidence_dir/'revision.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':
    main()
