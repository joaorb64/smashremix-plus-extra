"""Reversible local source-derived cache candidate, full source kept untouched.

Only existing same-dominant-owner manifold edges bordering blocked native seams
are eligible. Eye/iris materials, whiskers, material/UV borders and flipped
surfaces are protected. This is a measured source study, not native acceptance.
BMesh merge API: https://docs.blender.org/api/current/bmesh.ops.html
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
RECOVERY='8dc4baf86e41eeb2e07fe35b8c1143ea21d3fa4aa85f27493c07109503f5e29b'
SOURCE='92dc295b75c3e665ff9613316b525c9e7a87fd37811741c296eae619662e12df'
REVIEW='9eb172e68846f34525fa9c17465369008d48b15d2875da8614afb93bd9a7dd93'
ATTEMPT_OUTPUT=None


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    parser=argparse.ArgumentParser();parser.add_argument('--recovery',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--maximum-collapses',type=int,default=120)
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);base,out=a.recovery.resolve(),a.output.resolve()
    out.mkdir(parents=True,exist_ok=False);ATTEMPT_OUTPUT=out
    import bpy,bmesh
    from mathutils import Vector,Matrix
    from mathutils.bvhtree import BVHTree
    from scripts.gyarados.recover_source_rig import mesh_record,bone_record
    if not 1<=a.maximum_collapses<=120:raise ValueError('This first local study may collapse at most120 existing edges, not globally decimate')
    proof=read(base/'source-recovery.json');source=Path(proof['candidate'])
    if (sha(base/'source-recovery.json')!=RECOVERY or sha(source)!=SOURCE or not proof['pass_all']
            or sha(base/'reference-rigid-views-v1/root-full-source-visual-review-v1.json')!=REVIEW):
        raise ValueError('Actual recovered/posed/viewed62/40 source plus33 study required')
    plan_path=ROOT/'artifacts/gyarados/native-plan-20261128/v1/contract.json'
    if sha(plan_path)!=proof['plan_sha256']:raise ValueError('Actual source-derived native33 map required')
    plan=read(plan_path);rows=plan['proposed_joints'];byname={r['name']:r['index']for r in rows};fold=plan['proposed_secondary_bone_folds']
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    reference,source_rig=bpy.data.objects['GyaradosM'],bpy.data.objects['Armature']
    runtime_rig=bpy.data.objects['Gyarados_Runtime33Study']
    reference.hide_set(False);source_rig.hide_set(False);runtime_rig.hide_set(False)
    original_mesh,original_bones=mesh_record(reference),bone_record(source_rig)
    if len(reference.data.polygons)!=5598 or len(source_rig.data.bones)!=62 or len(runtime_rig.data.bones)!=33:
        raise ValueError('Actual full original anatomy/reference required')
    for name,h in {**proof['packed_original_PNGs'],**proof['packed_shiny_PNGs']}.items():
        image=bpy.data.images[name]
        if image.packed_file is None or hashlib.sha256(bytes(image.packed_file.data)).hexdigest()!=h:raise ValueError('Packed source normal/shiny pixels changed')
    soft=reference.copy();soft.data=reference.data.copy();soft.name='Gyarados_LocalLOD_SoftSource40'
    bpy.context.scene.collection.objects.link(soft);soft.hide_set(False)
    names={g.index:g.name for g in soft.vertex_groups}
    bm=bmesh.new();bm.from_mesh(soft.data);deform=bm.verts.layers.deform.verify();uv=bm.loops.layers.uv.active
    if uv is None:raise ValueError('Actual original source UV layer required')
    bm.verts.index_update();bm.faces.index_update()
    source_vertex=bm.verts.layers.int.new('GyaradosSourceVertex')
    source_face=bm.faces.layers.int.new('GyaradosSourceFace')
    for vertex in bm.verts:vertex[source_vertex]=vertex.index
    for face in bm.faces:face[source_face]=face.index
    ancestry=list(range(len(soft.data.vertices)))
    def ancestor(i):
        while ancestry[i]!=i:i=ancestry[i]
        return i
    def owner(v):
        weights=defaultdict(float)
        for index,value in v[deform].items():
            if value>1e-6:weights[byname[fold.get(names[index],names[index])]]+=value
        if abs(sum(weights.values())-1)>.001:raise ValueError('Source-derived LOD skin row lost unit weights')
        return max(weights,key=lambda j:(weights[j],-j))
    allowed_materials=set()
    for i,material in enumerate(soft.data.materials):
        images={n.image.name for n in material.node_tree.nodes if n.type=='TEX_IMAGE' and n.image} if material and material.use_nodes else set()
        if images and images<={'Map #26','Map #28'}:allowed_materials.add(i)
    if not allowed_materials:raise ValueError('Actual body materials could not be distinguished from protected eyes/iris')

    def pressure():
        bm.normal_update();shared=defaultdict(set)
        for face in bm.faces:
            owners=[owner(loop.vert)for loop in face.loops]
            if len(face.verts)!=3 or len(set(owners))>3:raise ValueError('Existing native triangle owner limit exceeded')
            later=max(owners)
            for loop,earlier in zip(face.loops,owners):
                if earlier!=later:
                    normal=loop.vert.normal if face.smooth else face.normal
                    key=(tuple(round(x,7)for x in loop.vert.co),tuple(round(x,7)for x in normal),tuple(round(x,7)for x in loop[uv].uv),face.material_index)
                    shared[earlier,later].add(key)
        reservation={};failures=[];peak=0
        for joint in range(33):
            reservation.pop(joint,None)
            for (earlier,later),points in sorted(shared.items()):
                if earlier!=joint:continue
                low=min(reservation.values(),default=32)-len(points);peak=max(peak,32-low)
                if low<9:failures.append(dict(earlier=earlier,later=later,complete_wedges=len(points),simultaneously_retained=32-low))
                reservation[later]=min(reservation.get(later,32),low)
        return dict(peak_retained=peak,failures=failures,actual_emitted_native_cache=False)

    initial=pressure();current=initial;decisions=[]
    for step in range(a.maximum_collapses):
        if not current['failures']:break
        blocked={(r['earlier'],r['later'])for r in current['failures']};eligible=[]
        bm.verts.ensure_lookup_table();bm.edges.ensure_lookup_table()
        for edge in bm.edges:
            left,right=edge.verts
            if not edge.is_manifold or edge.seam or len(edge.link_faces)!=2 or owner(left)!=owner(right):continue
            joint=owner(left)
            if 18<=joint<=29:continue # all long whisker source chains protected
            faces=set(left.link_faces)|set(right.link_faces)
            if any(f.material_index not in allowed_materials for f in faces):continue
            if len({f.material_index for f in faces})!=1:continue
            if any(len({tuple(round(x,7)for x in loop[uv].uv)for loop in v.link_loops})!=1 for v in(left,right)):continue
            cross=set()
            for face in edge.link_faces:
                owners={owner(v)for v in face.verts}
                cross|={(earlier,max(owners))for earlier in owners if earlier!=max(owners)}
            if not cross&blocked:continue
            common={e.other_vert(left)for e in left.link_edges}&{e.other_vert(right)for e in right.link_edges}
            opposite={v for face in edge.link_faces for v in face.verts if v not in(left,right)}
            if common!=opposite:continue # manifold link condition
            keep,drop=(left,right) if left.index<right.index else (right,left)
            valid=True
            for face in drop.link_faces:
                if keep in face.verts:continue
                positions=[keep.co if v==drop else v.co for v in face.verts]
                normal=(positions[1]-positions[0]).cross(positions[2]-positions[0])
                if normal.length<1e-9 or normal.normalized().dot(face.normal)<.98:valid=False;break
            if valid:eligible.append((edge.calc_length(),keep.index,drop.index,keep,drop,joint))
        if not eligible:break
        length,ki,di,keep,drop,joint=min(eligible,key=lambda row:row[:3])
        before_faces=len(bm.faces);weights=dict(keep[deform]);position=list(keep.co);old=list(drop.co)
        kept_id,dropped_id=keep[source_vertex],drop[source_vertex]
        bmesh.ops.pointmerge_facedata(bm,verts=[keep,drop],vert_target=keep)
        bmesh.ops.weld_verts(bm,targetmap={drop:keep})
        keep[source_vertex]=kept_id;keep.co=Vector(position);ancestry[dropped_id]=kept_id
        for key in list(keep[deform].keys()):del keep[deform][key]
        for key,value in weights.items():keep[deform][key]=value
        bm.normal_update();current=pressure()
        decisions.append(dict(step=step,actual_owner=joint,source_endpoint_kept=position,removed_source_position=old,
            edge_length_source_units=length,source_reference_not_changed=True,faces_removed=before_faces-len(bm.faces),cache_after=current))
    uv_errors=[];surviving_faces=set()
    original_uv=reference.data.uv_layers.active
    for face in bm.faces:
        fid=face[source_face];surviving_faces.add(fid);old_face=reference.data.polygons[fid]
        for loop in face.loops:
            wanted=loop.vert[source_vertex]
            matches=[i for i in old_face.loop_indices if ancestor(reference.data.loops[i].vertex_index)==wanted]
            if len(matches)!=1:raise ValueError('Reduced corner lost unambiguous original face/UV ancestry')
            uv_errors.append((loop[uv].uv-original_uv.data[matches[0]].uv).length)
    uv_comparison=dict(maximum_normalized_UV_corner_delta=max(uv_errors,default=0.),
        RMS_normalized_UV_corner_delta=math.sqrt(sum(x*x for x in uv_errors)/len(uv_errors)),
        actual_surviving_source_corners=len(uv_errors),source_face_records_removed=5598-len(surviving_faces),
        original_reference_UVs_exact=True,derived_UV_corner_changes_declared=True)
    bm.to_mesh(soft.data);bm.free();soft.data.update()
    # The reduced surface recomputes normals; all exact imported normals stay
    # available in the original reference. Zero custom vectors request auto
    # normals rather than retaining stale split normals on changed topology.
    soft.data.normals_split_custom_set([(0.,0.,0.)]*len(soft.data.loops))
    if not decisions:raise ValueError('No eligible same-owner local collapse; preserve this explicit failed study')
    rigid=soft.copy();rigid.data=soft.data.copy();rigid.name='Gyarados_LocalLOD_Rigid33'
    bpy.context.scene.collection.objects.link(rigid);rigid.parent=runtime_rig;rigid.matrix_world=soft.matrix_world.copy()
    for modifier in rigid.modifiers:
        if modifier.type=='ARMATURE':modifier.object=runtime_rig;modifier.use_deform_preserve_volume=False
    group_names={g.index:g.name for g in rigid.vertex_groups};assignments=[]
    for vertex in rigid.data.vertices:
        weights=defaultdict(float)
        for g in vertex.groups:weights[byname[fold.get(group_names[g.group],group_names[g.group])]]+=g.weight
        assignments.append(max(weights,key=lambda j:(weights[j],-j)))
    rigid.vertex_groups.clear();groups={r['index']:rigid.vertex_groups.new(name='joint_'+str(r['index']).zfill(2))for r in rows}
    for i,j in enumerate(assignments):groups[j].add([i],1.,'REPLACE')
    basis={b.name:b.matrix_basis.copy()for b in source_rig.pose.bones}
    def pose(label):
        for b in source_rig.pose.bones:b.matrix_basis=basis[b.name]
        for b in runtime_rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        def rotate(name,axis,angle):
            bone=source_rig.pose.bones[name];axis=source_rig.matrix_world.to_3x3().inverted()@Vector(axis);axis.normalize();pivot=bone.matrix.translation.copy()
            bone.matrix=Matrix.Translation(pivot)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-pivot)@bone.matrix;bpy.context.view_layer.update()
        if label=='body_sway':
            for i in range(1,10):rotate('Tail'+str(i),(0,0,1),.06*math.sin(i*.7))
            for i in range(1,6):rotate('Spine'+str(i),(0,0,1),-.035*math.sin(i*.6))
        elif label=='open_jaw':
            for name,angle in(('LowerBeak',.35),('Tongue1',.08),('Tongue2',.06)):rotate(name,(1,0,0),angle)
        elif label=='whisker_sway':
            for side,sign in(('L',1),('R',-1)):
                for i in range(1,7):rotate(side+'FeelerA'+str(i),(0,0,1),sign*.055*math.sin(i*.8))
        if label!='rest':
            for row in rows:
                runtime_rig.pose.bones['joint_'+str(row['index']).zfill(2)].matrix=source_rig.pose.bones[row['name']].matrix.copy();bpy.context.view_layer.update()
    def surface(obj):
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
        try:
            vertices=[evaluated.matrix_world@v.co for v in mesh.vertices];faces=[list(f.vertices)for f in mesh.polygons]
            samples=vertices+[sum((vertices[i]for i in face),Vector())/len(face)for face in faces]
            return BVHTree.FromPolygons(vertices,faces,all_triangles=True),samples
        finally:evaluated.to_mesh_clear()
    measured=[]
    for label in('rest','body_sway','open_jaw','whisker_sway'):
        pose(label);trees={name:surface(obj)for name,obj in(('original',reference),('soft_LOD',soft),('rigid_LOD',rigid))}
        errors={}
        for left,right in(('original','soft_LOD'),('soft_LOD','original'),('soft_LOD','rigid_LOD'),('rigid_LOD','soft_LOD')):
            values=[trees[right][0].find_nearest(point)[3]for point in trees[left][1]]
            errors[left+'_to_'+right]=dict(maximum_source_world_units=max(values),RMS_source_world_units=math.sqrt(sum(x*x for x in values)/len(values)),actual_vertex_and_face_centroid_samples=len(values))
        measured.append(dict(pose=label,sampled_surface_distances=errors,not_continuous_Hausdorff_or_native_scaled_error=True))
    pose('rest')
    if mesh_record(reference)!=original_mesh or bone_record(source_rig)!=original_bones:raise ValueError('Original62/40/full5598/UV/skin reference changed')
    candidate=out/'gyarados-local-cache-lod-study.blend'
    soft_name,rigid_name=soft.name,rigid.name
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate));bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
    if mesh_record(bpy.data.objects['GyaradosM'])!=original_mesh or bone_record(bpy.data.objects['Armature'])!=original_bones:
        raise ValueError('Saved original reference lost exact source records')
    result=dict(pass_all=True,source_study_only=True,accepted_native_fit=False,source_recovery_sha256=RECOVERY,root_original_view_review_sha256=REVIEW,
        candidate=str(candidate),candidate_sha256=sha(candidate),helper_sha256=sha(__file__),original_source_sha256=SOURCE,
        full_original62_40_5598_UVs_weights_pixels_untouched=True,derived_faces=len(bpy.data.objects[soft_name].data.polygons),
        derived_vertices=len(bpy.data.objects[soft_name].data.vertices),derived_normals_recomputed=True,
        derived_soft_mesh=soft_name,derived_rigid_mesh=rigid_name,UV_comparison=uv_comparison,
        maximum_local_collapses=a.maximum_collapses,actual_local_collapses=len(decisions),collapses=decisions,
        initial_cache_estimate=initial,final_cache_estimate=current,cache_estimate_fits_unchanged32_MIN9=not current['failures'],
        representative_poses=measured,actual_emitted_native_cache_resource_fit_and_visual_motion_review_pending=True,
        source_game_motion_imported=False,native_model_exported=False,installed=False,live_gameplay_verified=False)
    if sha(source)!=SOURCE:raise ValueError('Local source study changed recovered editable reference')
    (out/'local-cache-lod.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(pass_all=True,local_collapses=len(decisions),derived_faces=result['derived_faces'],cache_estimate_fits=result['cache_estimate_fits_unchanged32_MIN9'],native_fit_accepted=False)))


if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:(ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
