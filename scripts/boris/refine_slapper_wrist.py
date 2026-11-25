"""One-time final Slapper wrist-cover authoring record; never run by builds.

Open an imported 140-triangle Slapper candidate (optionally with melee Actions)
and write a NEW candidate with --output, --native-dir and --evidence-dir.
This records the two fitting passes used for the accepted final source: compact
only the new hands, cover the unchanged forearm texture's colored end-cap strip,
then derive every variant from one right-hand reference with exact mirroring.
The existing body, arsenal, skeleton, Actions, materials and images are kept.
"""
from __future__ import annotations

import argparse
import hashlib
import json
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


def preliminary_covers(conversion, runtime):
    """Preserve the actual first fitting pass, including its reference floats."""
    for size in (2, 4):
        for side, joint in (('L', 6), ('R', 12)):
            obj = bpy.data.objects[f'BorisSlapper{size}x.{side}']
            bpy.context.view_layer.objects.active = obj
            obj.hide_set(False)
            modifier = obj.modifiers.new('Wrist budget', 'DECIMATE')
            modifier.ratio = .89
            modifier.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=modifier.name)
            mesh = obj.data
            seam, reference = [], []
            to_local = runtime[joint].inverted() @ conversion
            to_world = to_local.inverted()
            for vertex in mesh.vertices:
                point = to_local @ vertex.co
                if abs(point.x + 2) < .001:
                    seam.append(vertex.index)
                    natural = Vector((0, point.y, point.z))
                else:
                    natural = point / size
                if side == 'L':
                    natural.y = -natural.y
                reference.extend(natural)
            obj['boris_slapper_reference_native'] = reference
            obj['boris_slapper_wrist_vertices'] = seam
            bm = bmesh.new()
            bm.from_mesh(mesh)
            previous_vertices = set(bm.verts)
            uv_layer = bm.loops.layers.uv.active
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=36, matrix=Matrix.Identity(4))
            cover_vertices = set(bm.verts) - previous_vertices
            for vertex in cover_vertices:
                vertex.co = to_world @ vertex.co
            for face in bm.faces:
                if all(vertex in cover_vertices for vertex in face.verts):
                    face.material_index = 0
                    for loop in face.loops:
                        loop[uv_layer].uv = (.125, .25)
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
            obj.vertex_groups[f'hand.{side}'].add(list(range(len(mesh.vertices))), 1, 'REPLACE')
            obj['boris_slapper_collar_vertices'] = list(range(len(reference)//3, len(mesh.vertices)))
            obj['boris_slapper_collar_radius_native'] = 36
            obj['authoring_note'] = str(obj['authoring_note']) + (
                ' Added fixed skin wrist sphere to cover original forearm end cap through articulation; '
                'sphere is outside palm/finger scale reference.')
            obj.hide_set(True)


def finalize_shared_reference(conversion, runtime):
    """Use the same compact palm and a fixed 40-unit skin joint cover four times."""
    source = bpy.data.objects['BorisSlapper2x.R']
    reference = list(source['boris_slapper_reference_native'])
    seam = list(source['boris_slapper_wrist_vertices'])
    collar = list(source['boris_slapper_collar_vertices'])
    native = [runtime[12].inverted() @ conversion @ vertex.co for vertex in source.data.vertices]
    face_data = [(tuple(polygon.vertices), polygon.material_index,
                  [tuple(source.data.uv_layers.active.data[index].uv) for index in polygon.loop_indices])
                 for polygon in source.data.polygons]
    materials = list(source.data.materials)
    for size in (2, 4):
        for side, joint in (('L', 6), ('R', 12)):
            obj = bpy.data.objects[f'BorisSlapper{size}x.{side}']
            points = []
            for index, point in enumerate(native):
                if index in collar:
                    point = point * (40 / 36)
                elif index not in seam:
                    point = point * (size / 2)
                else:
                    point = point.copy()
                if side == 'L':
                    point = Vector((point.x, -point.y, point.z))
                points.append(conversion.inverted() @ runtime[joint] @ point)
            mesh = bpy.data.meshes.new(obj.name + 'FinalMesh')
            mesh.from_pydata(points, [], [tuple(reversed(indices)) if side == 'L' else indices
                                         for indices, _, _ in face_data])
            mesh.update()
            obj.data = mesh
            for material in materials:
                mesh.materials.append(material)
            uv_layer = mesh.uv_layers.new(name='UVMap')
            for polygon, (indices, material, uvs) in zip(mesh.polygons, face_data):
                polygon.material_index = material
                if all(index in collar for index in indices):
                    # An existing skin texel; no new image or material resource.
                    uvs = [(.5078125, .921875)] * 3
                if side == 'L':
                    uvs = list(reversed(uvs))
                for loop_index, value in zip(polygon.loop_indices, uvs):
                    uv_layer.data[loop_index].uv = value
            obj.vertex_groups.new(name=f'hand.{side}').add(list(range(len(mesh.vertices))), 1, 'REPLACE')
            obj['boris_slapper_reference_native'] = reference
            obj['boris_slapper_wrist_vertices'] = seam
            obj['boris_slapper_collar_vertices'] = collar
            obj['boris_slapper_collar_radius_native'] = 40


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native-dir', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == source:
        raise FileExistsError('Write a fresh candidate; never overwrite the source')
    variants = [bpy.data.objects[f'BorisSlapper{size}x.{side}'] for size in (2, 4) for side in ('L', 'R')]
    if any(len(obj.data.polygons) != 140 or obj.get('boris_slapper_collar_vertices') for obj in variants):
        raise ValueError('Start from the unrefined 140-triangle import; never compact the final source again')
    before = snapshot()
    for obj in variants:
        before['meshes'].pop(obj.name)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    backup = args.evidence_dir / ('wrist-before-' + source_hash[:12] + '.blend')
    if not backup.exists():
        shutil.copy2(source, backup)
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    runtime = runtime_world_matrices(profile)
    preliminary_covers(conversion, runtime)
    finalize_shared_reference(conversion, runtime)
    compare(before, snapshot())
    main_bytes, model_bytes, report = export_model(profile, rig,
        (args.native_dir/'main.bin').read_bytes(), (args.native_dir/'character.bin').read_bytes())
    if len(model_bytes) > 256000:
        raise ValueError('Wrist refinement exceeded the existing model budget')
    if hashlib.sha256(source.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError('Source changed during fitting')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    (args.evidence_dir/'model-report.json').write_text(json.dumps(report, indent=2)+'\n')
    (args.evidence_dir/'source-after.json').write_text(json.dumps(snapshot(), indent=2)+'\n')
    print(json.dumps(dict(candidate=str(args.output), source_before_sha256=source_hash,
                         model_bytes=len(model_bytes), hand_variants=report['hand_variants'])))


if __name__ == '__main__':
    main()
