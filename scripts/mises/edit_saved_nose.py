"""Bounded edit to the accepted scene: replace only the old five-vertex nose."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import bpy
import bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mises.nose import nose_geometry

EXPECTED='050fb77deede50f92f1975cb11e85a05fa2e218366fc7ee10e04de60908d1eb7'


def mesh_payload(obj,excluded):
    vertices=[];faces=[]
    for vertex in obj.data.vertices:
        if vertex.index in excluded:continue
        groups=tuple(sorted((obj.vertex_groups[g.group].name,g.weight) for g in vertex.groups))
        vertices.append((tuple(vertex.co),groups))
    for face in obj.data.polygons:
        if any(index in excluded for index in face.vertices):continue
        points=tuple(tuple(obj.data.vertices[index].co) for index in face.vertices)
        # Equivalent cyclic loop starts retain face orientation and geometry.
        points=min(points[index:]+points[:index] for index in range(len(points)))
        faces.append((points,face.material_index))
    return sorted(vertices),sorted(faces)


def rig_payload(rig):
    return ([(bone.name,tuple(tuple(row) for row in bone.matrix_local)) for bone in rig.data.bones],
            [(bone.name,tuple(tuple(row) for row in bone.matrix_basis)) for bone in rig.pose.bones],
            rig.animation_data.action.name)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--evidence-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath).resolve();expected_path=(ROOT/'extra_characters/Mises/mises.blend').resolve()
    if source!=expected_path or hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError('Nose correction requires the exact reviewed original saved scene')
    rig=bpy.data.objects['HumanoidRig'];body=bpy.data.objects['MisesOriginalSuitedFigure']
    book=bpy.data.objects['MisesVisualBook'];head=rig.data.bones['head'].head_local+Vector((0,0,.105))
    origin=head+Vector((0,-.103,.006))
    old=[origin+Vector(delta) for delta in ((-.020,0,.075),(.020,0,.075),(.023,0,-.035),(-.023,0,-.035),(0,-.063,-.009))]
    indices=set()
    for point in old:
        matches=[vertex.index for vertex in body.data.vertices if (vertex.co-point).length<1e-6]
        if len(matches)!=1:raise ValueError('Old nose vertex is missing or ambiguous')
        indices.add(matches[0])
    old_faces=[face for face in body.data.polygons if any(index in indices for index in face.vertices)]
    if len(indices)!=5 or len(old_faces)!=4 or any(not set(face.vertices)<=indices for face in old_faces):
        raise ValueError('Nose geometry is connected to an unrelated source region')
    before_body=mesh_payload(body,indices);before_book=mesh_payload(book,set());before_rig=rig_payload(rig)
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    backup=args.evidence_dir/'mises-before-nose-fix.blend'
    if backup.exists():raise FileExistsError('Preserve existing source backup')
    shutil.copy2(source,backup)
    for name in ('portrait.png','stock_icon_0.png','export-manifest.json'):
        shutil.copy2(source.parent/name,args.evidence_dir/name)
    mesh=bmesh.new();mesh.from_mesh(body.data);mesh.verts.ensure_lookup_table()
    deform=mesh.verts.layers.deform.active
    if deform is None:raise ValueError('Native vertex-group layer is absent')
    owner=body.vertex_groups['head'].index
    bmesh.ops.delete(mesh,geom=[mesh.verts[index] for index in indices],context='VERTS')
    points,triangles=nose_geometry(head);new=[]
    for point in points:
        vertex=mesh.verts.new(point);vertex[deform][owner]=1.0;new.append(vertex)
    for triangle in triangles:
        face=mesh.faces.new([new[index] for index in triangle]);face.material_index=0;face.smooth=False
    mesh.to_mesh(body.data);mesh.free();body.data.update()
    new_indices={vertex.index for vertex in body.data.vertices if any((vertex.co-Vector(point)).length<1e-6 for point in points)}
    if len(new_indices)!=len(points) or mesh_payload(body,new_indices)!=before_body:
        raise ValueError('Nose edit altered other body geometry or bindings')
    if mesh_payload(book,set())!=before_book or rig_payload(rig)!=before_rig:
        raise ValueError('Nose edit altered book, rig or idle assignment')
    bpy.context.scene['nose_revision']='bounded saved-scene edit: short sloped bridge with blunt tip'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(source))
    report=dict(original_source_sha256=EXPECTED,corrected_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                old_nose_vertices=5,new_nose_vertices=len(points),old_nose_triangles=4,new_nose_triangles=len(triangles),
                other_body_geometry_preserved=True,book_preserved=True,native_rig_and_idle_preserved=True,
                original_backup=str(backup),source=str(source))
    (args.evidence_dir/'nose-edit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()
