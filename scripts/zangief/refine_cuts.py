"""Stage source-derived arm joint cuts/caps, preserving canonical rig/Actions.

Geometry-only candidate: reproduce and verify the existing acquired reduction
before clipping its actual surfaces. Strict simple rings precede every cap.
No canonical install; write diagnostics even when topology blocks a candidate.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
import itertools

import bpy
from mathutils import Matrix,Vector
from mathutils.geometry import tessellate_polygon

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.profile import read_donor
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.zangief.create_source import simplify,fitter,SOURCE
from scripts.zangief.obj_source import read_obj
from scripts.zangief.pose_coverage import audit as audit_coverage
from scripts.zangief.audit_seams import audit as audit_seams

EPS=1e-7
ARM_PREFIX=('upper_arm.','forearm.','hand.')
ERROR_EVIDENCE=None


def clip(polygon,plane,positive):
    """Clip one convex source polygon, interpolating its original corner UVs."""
    result=[]
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        da=a[0].x-plane;db=b[0].x-plane
        inside_a=da>=-EPS if positive else da<=EPS
        inside_b=db>=-EPS if positive else db<=EPS
        if inside_a:result.append(a)
        if inside_a!=inside_b:
            t=da/(da-db);result.append((a[0].lerp(b[0],t),a[1].lerp(b[1],t)))
    cleaned=[]
    for p,uv in result:
        if not cleaned or (p-cleaned[-1][0]).length>EPS:cleaned.append((p,uv))
    if len(cleaned)>1 and (cleaned[0][0]-cleaned[-1][0]).length<=EPS:cleaned.pop()
    return cleaned if len(cleaned)>=3 else []


def key(point):return tuple(round(float(v),5) for v in point)


def rings_from_edges(edges):
    unique={};points={};adjacency=defaultdict(set)
    for a,b,material in edges:
        ka,kb=key(a[0]),key(b[0])
        if ka==kb:continue
        edge=tuple(sorted((ka,kb)));unique.setdefault(edge,(a,b,material))
        points.setdefault(ka,a);points.setdefault(kb,b)
        adjacency[ka].add(kb);adjacency[kb].add(ka)
    wrong={str(k):len(v) for k,v in adjacency.items() if len(v)!=2}
    if wrong:return [],dict(passed=False,vertices=len(adjacency),non_ring_degrees=wrong)
    remaining=set(adjacency);rings=[]
    while remaining:
        start=min(remaining);loop=[start];previous=None;current=start
        while True:
            following=next(v for v in sorted(adjacency[current]) if v!=previous)
            if following==start:break
            if following in loop:raise ValueError('Joint boundary is not a simple loop')
            loop.append(following);previous,current=current,following
        remaining-=set(loop)
        ring=[]
        for a,b in zip(loop,loop[1:]+loop[:1]):
            ea,eb,mat=unique[tuple(sorted((a,b)))];ring.append((points[a],mat))
        rings.append(ring)
    return rings,dict(passed=True,vertices=len(adjacency),rings=[len(r) for r in rings])


def animations(profile,rig):
    return {action.name:hashlib.sha256(export_action(profile,rig,action,
        loop=action.name in ('ZANGIEF_IDLE','ZANGIEF_FALL_SPECIAL'))[0]).hexdigest()
        for action in bpy.data.actions if action.name.startswith('ZANGIEF_')}


def coherent_source(source,epsilon=1e-6):
    """Weld source positional duplicates before reduction; retain every UV loop.

    A material/UV split is not a gap in the acquired skin. Reducing those
    coincident positions independently created the measured20mm section crack.
    This weld moves no representative, never closes a larger source gap, and
    preserves corner UV indices/materials exactly.
    """
    grid=defaultdict(list);vertices=[];mapping=[];maximum=0.;welded=[]
    for index,point in enumerate(source['vertices']):
        cell=tuple(math.floor(v/epsilon) for v in point);matches=[]
        for delta in itertools.product((-1,0,1),repeat=3):
            for candidate in grid[tuple(cell[i]+delta[i] for i in range(3))]:
                distance=math.dist(point,vertices[candidate])
                if distance<=epsilon:matches.append((distance,candidate))
        if matches:
            distance,candidate=min(matches);maximum=max(maximum,distance);welded.append((index,candidate,distance))
        else:
            candidate=len(vertices);vertices.append(point);grid[cell].append(candidate)
        mapping.append(candidate)
    faces=[dict(face,corners=tuple((mapping[v],uv) for v,uv in face['corners'])) for face in source['faces']]
    if any(new['material']!=old['material'] or [uv for v,uv in new['corners']]!=[uv for v,uv in old['corners']]
           for new,old in zip(faces,source['faces'])):raise AssertionError('Source weld changed UV loops or material identity')
    return dict(source,vertices=vertices,faces=faces),dict(epsilon_original_source=epsilon,original_vertices=len(mapping),
        coherent_vertices=len(vertices),welded_vertices=len(welded),maximum_source_position_distance=maximum,
        maximum_nominal_native_distance=maximum*333.3333333333333,all_corner_uvs_and_materials_preserved=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--evidence-dir',type=Path,required=True)
    p.add_argument('--visual-candidate-with-pending-coverage',action='store_true',
        help='Save ignored source for visual review when actual native coverage is still blocked; never installs anything')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:raise ValueError('Write a fresh geometry candidate')
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    report=dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),status='candidate_not_installed',
                scope='coherent same-budget acquired-source reduction and arm recut/overlap caps; non-arm rigid seams remain pending')
    global ERROR_EVIDENCE
    ERROR_EVIDENCE=(report,args.evidence_dir/'cut-refinement.json')
    def evidence():
        (args.evidence_dir/'cut-refinement.json').write_text(json.dumps(report,indent=2)+'\n')
    profile=load_profile(ROOT/'extra_characters/Zangief/profile.json');rig=bpy.data.objects['HumanoidRig']
    original=bpy.data.objects['ZangiefFittedAcquiredMesh'];materials=list(original.data.materials)
    before_actions=animations(profile,rig);before_rest=[list(v for row in b.matrix_local for v in row) for b in rig.data.bones]
    before_images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
    lock=json.loads((ROOT/'scripts/zangief/source-lock.json').read_text());source_records=read_obj(SOURCE)
    if source_records['sha256']!=lock['files']['cadnav.com_model/GameCharacter_A1017425/ZANGIEF.obj']['sha256']:
        raise ValueError('Acquired source hash changed')
    imported=json.loads((ROOT/'extra_characters/Zangief/model-import.json').read_text())
    records=simplify(source_records,materials,imported['reduction_ratio']);fit,one=fitter(profile,rig,with_owner_transform=True)
    canonical=[face for face in original.data.polygons if face.material_index!=4]
    if len(records)!=len(canonical):raise ValueError('Reconstructed source triangle count differs from canonical')
    maximum=0.
    for face,(owner,points,uv,mat) in zip(canonical,records):
        if len(face.vertices)!=3 or face.material_index!=mat:raise ValueError('Reconstructed material/topology differs')
        for vi,loop,point,value in zip(face.vertices,face.loop_indices,points,uv):
            vertex=original.data.vertices[vi]
            group=max(vertex.groups,key=lambda x:x.weight)
            if original.vertex_groups[group.group].name!=owner:raise ValueError('Reconstructed source owner differs')
            maximum=max(maximum,(original.matrix_world@vertex.co-fit(point)).length,
                        (original.data.uv_layers.active.data[loop].uv-value).length)
    report['reconstruction']=dict(source_triangles=len(records),maximum_position_uv_error=maximum)
    if maximum>3e-5:evidence();raise ValueError('Cannot reproduce exact preserved acquired reduction')
    coherent,weld=coherent_source(source_records)
    records=simplify(coherent,materials,imported['reduction_ratio']);report['source_positional_weld']=weld
    report['coherent_reduced_source_triangles']=len(records)
    # Cut in the original source T-pose, where cross-sections are anatomical.
    # New shared boundary corners use the same child-pivot transform on both
    # owners; original source subfaces retain interpolated source UV/material.
    planes=(-1.07,-.77,-.43,.43,.77,1.07)
    owners=('hand.R','forearm.R','upper_arm.R','spine','upper_arm.L','forearm.L','hand.L')
    cuts={-.43:('spine','upper_arm.R'),-.77:('upper_arm.R','forearm.R'),-1.07:('forearm.R','hand.R'),
          .43:('spine','upper_arm.L'),.77:('upper_arm.L','forearm.L'),1.07:('forearm.L','hand.L')}
    pieces=[];boundaries=defaultdict(list)
    for owner,points,uv,mat in records:
        if not (owner=='spine' or owner.startswith(ARM_PREFIX)):
            pieces.append((owner,[(fit(point),value) for point,value in zip(points,uv)],mat));continue
        polygon=list(zip(points,uv))
        for index,new_owner in enumerate(owners):
            part=polygon
            if index:part=clip(part,planes[index-1],True)
            if part and index<len(planes):part=clip(part,planes[index],False)
            if not part:continue
            def converted(point):
                for plane,(parent,child) in cuts.items():
                    if abs(point.x-plane)<EPS:return one(child,point)
                return one(new_owner,point) if new_owner!='spine' else fit(point)
            converted_part=[(converted(point),value) for point,value in part]
            pieces.append((new_owner,converted_part,mat))
            for plane,(parent,child) in cuts.items():
                if new_owner!=child:continue
                for a,b in zip(part,part[1:]+part[:1]):
                    if abs(a[0].x-plane)<EPS and abs(b[0].x-plane)<EPS:
                        boundaries[plane].append(((converted(a[0]),a[1]),(converted(b[0]),b[1]),mat))
    caps=[];cap_centers=[];cap_normals=[];diagnostics={}
    for plane,(parent,child) in cuts.items():
        rings,detail=rings_from_edges(boundaries[plane]);diagnostics[str(plane)]=detail
        if not detail['passed'] or not rings:
            report['joint_boundaries']=diagnostics;evidence();raise ValueError('Actual source cut did not produce closed simple joint rings')
        pivot=rig.data.bones[child].matrix_local.translation
        # Actual child segment direction defines the circular section normal.
        child_tail={'upper_arm':'forearm','forearm':'hand','hand':None}[child.split('.')[0]]
        side=child[-1]
        axis=((rig.data.bones[child_tail+'.'+side].matrix_local.translation-pivot) if child_tail else
              (pivot-rig.data.bones['forearm.'+side].matrix_local.translation)).normalized()
        detail['pivot']=list(pivot);detail['source_ring_maximum_axis_error']=max(abs((p-pivot).dot(axis)) for ring in rings for (p,uv),mat in ring)
        detail['ring_geometry']=[dict(points=[list(p) for (p,uv),mat in ring],corner_uvs=[list(uv) for (p,uv),mat in ring],
            materials=[mat for point,mat in ring],centroid=list(sum((p for (p,uv),mat in ring),Vector())/len(ring)),
            bounds=[[min(p[i] for (p,uv),mat in ring),max(p[i] for (p,uv),mat in ring)] for i in range(3)]) for ring in rings]
        detail['native_segment_axis']=list(axis)
        if detail['source_ring_maximum_axis_error']>.005:
            report['joint_boundaries']=diagnostics;evidence();raise ValueError('Source joint section is not centered on native pivot plane')
        for ring in rings:
            # A closed, source-derived rounded cap extends into the neighboring
            # part. Each original ring corner/UV is retained; never connect a
            # branched graph or unrelated ring with an arbitrary centroid fan.
            radial=[p-pivot-axis*(p-pivot).dot(axis) for (p,uv),mat in ring]
            radius=max(v.length for v in radial)
            if radius>.25 or radius<.015:raise ValueError('Source section radius is not a bounded arm joint')
            basis=radial[0].normalized();other=axis.cross(basis).normalized()
            angles=[math.atan2(v.dot(other),v.dot(basis)) for v in radial]
            turns=[(b-a+math.pi)%(2*math.pi)-math.pi for a,b in zip(angles,angles[1:]+angles[:1])]
            star=(abs(abs(sum(turns))-2*math.pi)<=1e-4 and (all(t>0 for t in turns) or all(t<0 for t in turns)))
            if not star:
                # A legitimate closed wrist/cuff section can be concave and
                # exclude the bone pivot. Preserve that exact source volume:
                # ear-clip its original contour rather than stretching a fan
                # through the pivot or joining independent source components.
                projected=[(v.dot(basis),v.dot(other)) for v in radial]
                area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(projected,projected[1:]+projected[:1])))/2
                original_points=[p for (p,uv),mat in ring];native_triangles=tessellate_polygon([original_points])
                # Locked Blender5.2 returns index triples; older releases
                # returned vectors. Validate the actual ABI before geometry.
                if all(len(t)==3 and all(isinstance(i,int) for i in t) for t in native_triangles):
                    if any(not 0<=i<len(original_points) for t in native_triangles for i in t):raise ValueError('Tessellator index outside actual source ring')
                    triangles=[tuple(original_points[i] for i in t) for t in native_triangles]
                else:
                    if any(len(t)!=3 or any(not isinstance(v,Vector) for v in t) for t in native_triangles):raise ValueError('Unsupported source tessellator return contract')
                    triangles=native_triangles
                triangle_area=sum((b-a).cross(c-a).length/2 for a,b,c in triangles)
                if len(triangles)!=len(ring)-2 or abs(triangle_area-area)>1e-8:
                    report['joint_boundaries']=diagnostics;evidence();raise ValueError('Concave source section did not triangulate into its exact enclosed area')
                detail.setdefault('cap_modes',[]).append(dict(mode='ear_clipped_source_contour',source_area=area,
                    triangulated_area=triangle_area,triangles_per_owner=len(triangles),component_joined=False))
                for cap_owner,direction in ((parent,1),(child,-1)):
                    for triangle in triangles:
                        indices=[min(range(len(ring)),key=lambda i:(ring[i][0][0]-p).length_squared) for p in triangle]
                        caps.append((cap_owner,[(p,ring[i][0][1]) for p,i in zip(triangle,indices)],ring[indices[0]][1]))
                        cap_centers.append(pivot.copy());cap_normals.append(axis*direction)
                continue
            detail.setdefault('cap_modes',[]).append(dict(mode='rounded_source_ring_at_native_pivot',component_joined=False))
            detail.setdefault('overlap_radii',[]).append(radius)
            for cap_owner,direction in ((parent,1),(child,-1)):
                first_cap=len(caps)
                old=[p for (p,uv),mat in ring]
                for angle in (math.pi/6,math.pi/3):
                    new=[pivot+r*math.cos(angle)+axis*(direction*radius*math.sin(angle)) for r in radial]
                    for i in range(len(ring)):
                        n=(i+1)%len(ring);uv0,uv1=ring[i][0][1],ring[n][0][1];mat=ring[i][1]
                        caps.extend(((cap_owner,[(old[i],uv0),(old[n],uv1),(new[n],uv1)],mat),
                                     (cap_owner,[(old[i],uv0),(new[n],uv1),(new[i],uv0)],mat)))
                    old=new
                tip=pivot+axis*(direction*radius)
                for i in range(len(ring)):
                    n=(i+1)%len(ring);uv0,uv1=ring[i][0][1],ring[n][0][1]
                    caps.append((cap_owner,[(old[i],uv0),(old[n],uv1),(tip,(uv0+uv1)/2)],ring[i][1]))
                cap_centers.extend([pivot.copy()]*(len(caps)-first_cap))
                cap_normals.extend([None]*(len(caps)-first_cap))
    # The corrected coherent source reduction changes old cap boundaries, so
    # never retain stale baseline fans. Other joints are measured and left for
    # their own source-derived cut pass; no branched/nonplanar graph is hidden
    # under an arbitrary centroid fan. This candidate's scope is the arm cuts.
    retained_caps=0
    surface_subfaces=sum(len(poly)-2 for owner,poly,mat in pieces)
    geometry=pieces+caps;vertices=[];faces=[];uvs=[];mats=[];groups=[]
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    native_local={joint['name']:world.inverted()@conversion for joint,world in zip(profile['joints'],runtime_world_matrices(profile))}
    quantized_degenerates=Counter()
    for geometry_index,(owner,poly,mat) in enumerate(geometry):
        for k in range(1,len(poly)-1):
            triangle=(poly[0],poly[k],poly[k+1])
            if (triangle[1][0]-triangle[0][0]).cross(triangle[2][0]-triangle[0][0]).length_squared<1e-16:continue
            packed=[Vector(tuple(round(v) for v in native_local[owner]@p)) for p,uv in triangle]
            if (packed[1]-packed[0]).cross(packed[2]-packed[0]).length_squared==0:
                quantized_degenerates['source' if geometry_index<len(pieces) else 'support']+=1;continue
            if geometry_index>=len(pieces):
                center=cap_centers[geometry_index-len(pieces)]
                direction=cap_normals[geometry_index-len(pieces)]
                outward=direction if direction is not None else sum((p for p,uv in triangle),Vector())/3-center
                if (triangle[1][0]-triangle[0][0]).cross(triangle[2][0]-triangle[0][0]).dot(outward)<0:
                    triangle=(triangle[0],triangle[2],triangle[1])
            indices=tuple(range(len(vertices),len(vertices)+3));vertices.extend(tuple(p) for p,uv in triangle)
            faces.append(indices);uvs.append([uv for p,uv in triangle]);mats.append(mat);groups.extend([owner]*3)
    old_name=original.name;bpy.data.objects.remove(original,do_unlink=True)
    mesh=bpy.data.meshes.new('ZangiefAcquiredClosedArmCuts');mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new(old_name,mesh);bpy.context.collection.objects.link(obj)
    for mat in materials:mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name='ZangiefSourceUV')
    for face,uv,mat in zip(mesh.polygons,uvs,mats):
        face.material_index=mat
        for loop,value in zip(face.loop_indices,uv):layer.data[loop].uv=value
    for owner in sorted(set(groups)):
        group=obj.vertex_groups.new(name=owner);group.add([i for i,g in enumerate(groups) if g==owner],1,'REPLACE')
    modifier=obj.modifiers.new('Native rigid skeleton','ARMATURE');modifier.object=rig
    obj['source']='Preserved acquired CadNav reduction; source-surface joint clips and source-derived overlap sections'
    after_actions=animations(profile,rig)
    if after_actions!=before_actions or before_rest!=[list(v for row in b.matrix_local for v in row) for b in rig.data.bones]:raise ValueError('Geometry helper changed native rest rig or Actions')
    if before_images!={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}:raise ValueError('Geometry helper changed packed source skins')
    report.update(joint_boundaries=diagnostics,original_surface_triangles=len(source_records['faces']),clipped_surface_triangles=surface_subfaces,
                  retained_unrelated_caps=retained_caps,new_source_derived_support_triangles=len(caps),total_triangles=len(faces),
                  zero_native_area_triangles_removed=dict(quantized_degenerates),
                  actions_preserved=before_actions,rest_rig_and_packed_skins_preserved=True,canonical_unchanged=True)
    # Stage actual native bytes read-only, including independently decoded posed
    # coverage and remaining seam movement. No installed package is touched.
    resources,native_main,native_model=read_donor(ROOT/'smashremix/roms/original.z64')
    main_bytes,model_bytes,model=export_model(profile,rig,native_main,native_model)
    clips={action.name.removeprefix('ZANGIEF_'):export_action(profile,rig,action,
        loop=action.name in ('ZANGIEF_IDLE','ZANGIEF_FALL_SPECIAL'))[0]
        for action in bpy.data.actions if action.name.startswith('ZANGIEF_')}
    inputs=dict(profile=profile,packed_triangles=model['packed_triangles'],animations={slot:data.hex() for slot,data in clips.items()})
    coverage=audit_coverage(profile,model['packed_triangles'],clips)
    (args.evidence_dir/'pose-coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
    (args.evidence_dir/'pose-coverage-inputs.json').write_text(json.dumps(inputs)+'\n')
    (args.evidence_dir/'remaining-seams.json').write_text(json.dumps(audit_seams(inputs),indent=2)+'\n')
    native_dir=args.evidence_dir/'native';native_dir.mkdir(exist_ok=True)
    (native_dir/'main.bin').write_bytes(main_bytes);(native_dir/'character.bin').write_bytes(model_bytes)
    report['native_model']=dict(bytes=len(model_bytes),triangles=model['triangles'],sha256=hashlib.sha256(model_bytes).hexdigest(),
        resource_budget=0x3fffc,inside_budget=len(model_bytes)<0x3fffc,active_arm_coverage_passed=coverage['passed'])
    if len(model_bytes)>=0x3fffc:evidence();raise ValueError('Actual native candidate exceeds model resource budget')
    if not coverage['passed'] and not args.visual_candidate_with_pending_coverage:
        evidence();raise ValueError('Actual native arm coverage differs after source-derived cuts')
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);bpy.context.scene['zangief_cut_refinement']=json.dumps(report)
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report['candidate_sha256']=hashlib.sha256(args.output.read_bytes()).hexdigest()
    report['status']='arm_geometry_candidate_manual_review_pending' if coverage['passed'] else 'visual_only_candidate_native_coverage_pending'
    evidence()
    if hashlib.sha256(source.read_bytes()).hexdigest()!=report['source_sha256']:raise ValueError('Canonical source changed')
    print(json.dumps({k:v for k,v in report.items() if k not in ('joint_boundaries','actions_preserved')}))


if __name__=='__main__':
    try:main()
    except BaseException as error:
        if ERROR_EVIDENCE:
            report,path=ERROR_EVIDENCE
            report['status']='candidate_failed_no_install';report['error']=dict(type=type(error).__name__,message=str(error))
            path.write_text(json.dumps(report,indent=2)+'\n')
        raise
