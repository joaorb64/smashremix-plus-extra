"""Stage acquired-source leg cuts/fit on the reviewed arm candidate only.

Copy every non-lower-body face exactly, preserving complete reviewed arms,
native rest profile, packed skins and all nine editable Actions. No install.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector
from mathutils.geometry import tessellate_polygon

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.zangief.create_source import SOURCE,simplify,fitter
from scripts.zangief.obj_source import read_obj
from scripts.zangief.refine_cuts import coherent_source,animations,rings_from_edges
from scripts.zangief.leg_sections import section
from scripts.zangief.audit_seams import audit as audit_seams
import scripts.zangief.pose_coverage as coverage_module

LOWER={'pelvis',*('thigh.'+s for s in 'LR'),*('shin.'+s for s in 'LR'),*('foot.'+s for s in 'LR')}
DIAGNOSTIC=None
EPS=1e-7


def clip(polygon,origin,normal,positive):
    result=[]
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        da=(a[0]-origin).dot(normal);db=(b[0]-origin).dot(normal)
        ia=da>=-EPS if positive else da<=EPS;ib=db>=-EPS if positive else db<=EPS
        if ia:result.append(a)
        if ia!=ib:
            t=da/(da-db);result.append((a[0].lerp(b[0],t),a[1].lerp(b[1],t)))
    cleaned=[]
    for p,uv in result:
        if not cleaned or (p-cleaned[-1][0]).length>EPS:cleaned.append((p,uv))
    if len(cleaned)>1 and (cleaned[0][0]-cleaned[-1][0]).length<=EPS:cleaned.pop()
    return cleaned if len(cleaned)>=3 else []


def mesh_faces(obj):
    result=[]
    for face in obj.data.polygons:
        vertex=obj.data.vertices[face.vertices[0]];owner=obj.vertex_groups[max(vertex.groups,key=lambda g:g.weight).group].name
        result.append((owner,[(obj.data.vertices[i].co.copy(),obj.data.uv_layers.active.data[loop].uv.copy())
                              for i,loop in zip(face.vertices,face.loop_indices)],face.material_index))
    return result


def face_identity(faces):
    return [(owner,tuple((tuple(p),tuple(uv)) for p,uv in poly),mat) for owner,poly,mat in faces]


def cap_contours(edges,pivot,axis,parent,child,diagnostic):
    rings,report=rings_from_edges(edges)
    diagnostic.update(report);report=diagnostic
    report['source_boundary_edges']=[dict(points=[list(a[0]),list(b[0])],uvs=[list(a[1]),list(b[1])],material=mat) for a,b,mat in edges]
    if not report['passed'] or not rings:raise ValueError('Leg source cut does not form closed simple contours: '+str(report))
    report['pivot']=list(pivot);report['axis']=list(axis);report['contours']=[];caps=[]
    for ring in rings:
        points=[p for (p,uv),mat in ring];radial=[p-pivot-axis*(p-pivot).dot(axis) for p in points]
        error=max(abs((p-pivot).dot(axis)) for p in points);radius=max(v.length for v in radial)
        detail=dict(vertices=len(ring),plane_error=error,radius=radius,points=[list(p) for p in points],materials=[mat for point,mat in ring])
        report['contours'].append(detail)
        if error>.005 or not .015<radius<.26:raise ValueError('Leg section does not fit bounded native articulation plane')
        basis=radial[0].normalized();other=axis.cross(basis).normalized()
        projected=[(v.dot(basis),v.dot(other)) for v in radial]
        angles=[math.atan2(b,a) for a,b in projected];turns=[(b-a+math.pi)%(2*math.pi)-math.pi for a,b in zip(angles,angles[1:]+angles[:1])]
        star=abs(abs(sum(turns))-2*math.pi)<1e-4 and (all(t>0 for t in turns) or all(t<0 for t in turns))
        if not star:
            raw=tessellate_polygon([points])
            if not all(len(t)==3 and all(isinstance(i,int) and 0<=i<len(points) for i in t) for t in raw):raise ValueError('Unexpected locked tessellator index ABI')
            triangles=[tuple(points[i] for i in t) for t in raw]
            area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(projected,projected[1:]+projected[:1])))/2
            triangulated=sum((b-a).cross(c-a).length/2 for a,b,c in triangles)
            if len(raw)!=len(points)-2 or abs(triangulated-area)>1e-8:raise ValueError('Source leg contour tessellation differs from exact enclosed area')
            detail.update(mode='exact_area_ear_clipped_source_contour',area=area,triangulated_area=triangulated)
            for owner,direction in ((parent,1),(child,-1)):
                for t in raw:caps.append((owner,[(points[i],ring[i][0][1]) for i in t],ring[t[0]][1],axis*direction,None))
            continue
        detail['mode']='rounded_source_ring_at_native_pivot'
        for owner,direction in ((parent,1),(child,-1)):
            height=radius
            if child.startswith('foot.') and owner==parent:
                # The donor ankle is only ~57mm above the floor. Keep the
                # source section/radius/UVs, but flatten this added downward
                # shin cap inside that actual boot height. Never move sole or
                # source faces to accommodate a spherical support artifact.
                height=min(radius,pivot.z-.006)
                if height<=.005:raise ValueError('Native ankle cannot support a bounded above-floor closure')
            detail.setdefault('owner_cap_heights',{})[owner]=height
            old=points
            for angle in (math.pi/6,math.pi/3):
                new=[pivot+r*math.cos(angle)+axis*(direction*height*math.sin(angle)) for r in radial]
                for i in range(len(ring)):
                    n=(i+1)%len(ring);u,v=ring[i][0][1],ring[n][0][1];mat=ring[i][1]
                    caps.extend(((owner,[(old[i],u),(old[n],v),(new[n],v)],mat,None,pivot),
                                 (owner,[(old[i],u),(new[n],v),(new[i],u)],mat,None,pivot)))
                old=new
            tip=pivot+axis*(direction*height)
            for i in range(len(ring)):
                n=(i+1)%len(ring);u,v=ring[i][0][1],ring[n][0][1]
                caps.append((owner,[(old[i],u),(old[n],v),(tip,(u+v)/2)],ring[i][1],None,pivot))
    return caps,report


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--evidence-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:raise ValueError('Write fresh combined candidate')
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    report=dict(status='combined_candidate_not_installed',source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    global DIAGNOSTIC
    DIAGNOSTIC=(report,args.evidence_dir/'leg-refinement.json')
    def evidence():DIAGNOSTIC[1].write_text(json.dumps(report,indent=2)+'\n')
    if 'zangief_cut_refinement' not in bpy.context.scene:raise ValueError('Expected the reviewed source-derived arm candidate')
    profile=load_profile(ROOT/'extra_characters/Zangief/profile.json');rig=bpy.data.objects['HumanoidRig'];original=bpy.data.objects['ZangiefFittedAcquiredMesh']
    materials=list(original.data.materials);before_actions=animations(profile,rig)
    before_rest=[tuple(v for row in b.matrix_local for v in row) for b in rig.data.bones]
    images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}
    kept=[f for f in mesh_faces(original) if f[0] not in LOWER];kept_identity=face_identity(kept)
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
    acquired=read_obj(SOURCE);lock=json.loads((ROOT/'scripts/zangief/source-lock.json').read_text())
    if acquired['sha256']!=lock['files']['cadnav.com_model/GameCharacter_A1017425/ZANGIEF.obj']['sha256']:raise ValueError('Acquired source lock changed')
    coherent,weld=coherent_source(acquired);imported=json.loads((ROOT/'extra_characters/Zangief/model-import.json').read_text())
    records=simplify(coherent,materials,imported['reduction_ratio']);old_fit=fitter(profile,rig)
    report.update(source_positional_weld=weld,coherent_source_triangles=len(records),preserved_upper_body_faces=len(kept),source_obj_sha256=acquired['sha256'])
    planes={};centers={};native={};target_axes={};source_sections={}
    for side,sign in (('L',1),('R',-1)):
        specs={'HIP':(Vector((0,-.4,0)),Vector((0,-1,0))),
               'KNEE':(Vector((sign*.5,-.61,0)),Vector((sign*.2,-.41,0)).normalized()),
               'ANKLE':(Vector((0,-1.077,0)),Vector((0,-1,0)))}
        for name,(origin,normal) in specs.items():
            key=name+'.'+side;planes[key]=(origin,normal)
            row=section(acquired,origin=tuple(origin),normal=tuple(normal));source_sections[key]=row
            if not row['passed'] or row['primary_section_centroids'][side] is None:raise ValueError('Original acquired section is not a valid side-specific contour: '+key)
            centers[key]=Vector(row['primary_section_centroids'][side])
        for name,bone in (('HIP','thigh'),('KNEE','shin'),('ANKLE','foot')):native[name+'.'+side]=rig.data.bones[bone+'.'+side].matrix_local.translation.copy()
        target_axes['HIP.'+side]=(native['KNEE.'+side]-native['HIP.'+side]).normalized()
        target_axes['KNEE.'+side]=(native['ANKLE.'+side]-native['KNEE.'+side]).normalized()
        target_axes['ANKLE.'+side]=Vector((0,0,-1))
    report['original_sections']=source_sections
    convert=lambda v:Vector((v.x,v.z,v.y))
    def section_map(key,point):
        center=centers[key];origin,normal=planes[key];radial=point-center
        radial-=normal*radial.dot(normal)
        return native[key]+convert(normal).rotation_difference(target_axes[key])@convert(radial)*.76
    def segment_map(a,b,point):
        da=abs((point-planes[a][0]).dot(planes[a][1]));db=abs((point-planes[b][0]).dot(planes[b][1]))
        if da+db<1e-7:raise ValueError('Degenerate source section interpolation')
        t=da/(da+db);center=centers[a].lerp(centers[b],t);normal=planes[a][1].lerp(planes[b][1],t).normalized()
        radial=point-center;radial-=normal*radial.dot(normal);axis=target_axes[a].lerp(target_axes[b],t).normalized()
        return native[a].lerp(native[b],t)+convert(normal).rotation_difference(axis)@convert(radial)*.76
    soles={side:min(v[1] for v in acquired['vertices'] if v[0]*(1 if side=='L' else -1)>0 and v[1]<-1.077) for side in 'LR'}
    def mapped(owner,point):
        if owner=='pelvis':
            if point.y>=-.05:return old_fit(point)
            t=max(0.,min(1.,(-.05-point.y)/.35));top=old_fit(Vector((point.x,-.05,point.z)))
            projected=Vector((point.x,-.4,point.z));left=section_map('HIP.L',projected);right=section_map('HIP.R',projected)
            w=max(0.,min(1.,(point.x+.02)/.04));w=w*w*(3-2*w)
            return top.lerp(right.lerp(left,w),t)
        side=owner[-1]
        if owner.startswith('thigh.'):return segment_map('HIP.'+side,'KNEE.'+side,point)
        if owner.startswith('shin.'):return segment_map('KNEE.'+side,'ANKLE.'+side,point)
        center=centers['ANKLE.'+side];target=native['ANKLE.'+side]
        scale=target.z/(-1.077-soles[side])
        return Vector((target.x+(point.x-center.x)*.76,target.y+(point.z-center.z)*.76,(point.y-soles[side])*scale))
    pieces=[];boundary={key:[] for key in planes}
    def add(owner,polygon,material):
        if not polygon:return
        converted=[(mapped(owner,p),uv) for p,uv in polygon];pieces.append((owner,converted,material,None,None))
        side=owner[-1] if owner!='pelvis' else None
        test={'thigh.':'HIP','shin.':'KNEE','foot.':'ANKLE'}
        kind=next((kind for prefix,kind in test.items() if owner.startswith(prefix)),None)
        if kind:
            key=kind+'.'+side;origin,normal=planes[key]
            for (a,uva),(b,uvb) in zip(polygon,polygon[1:]+polygon[:1]):
                if abs((a-origin).dot(normal))<EPS and abs((b-origin).dot(normal))<EPS:
                    boundary[key].append(((mapped(owner,a),uva),(mapped(owner,b),uvb),material))
    for old_owner,points,uv,mat in records:
        if old_owner not in LOWER:continue
        polygon=list(zip(points,uv));hip_origin,hip_normal=planes['HIP.L']
        add('pelvis',clip(polygon,hip_origin,hip_normal,False),mat)
        lower=clip(polygon,hip_origin,hip_normal,True)
        if not lower:continue
        for side,sign in (('L',1),('R',-1)):
            part=clip(lower,Vector(),Vector((sign,0,0)),True)
            if not part:continue
            ko,kn=planes['KNEE.'+side];ao,an=planes['ANKLE.'+side]
            add('thigh.'+side,clip(part,ko,kn,False),mat)
            distal=clip(part,ko,kn,True)
            if distal:
                add('shin.'+side,clip(distal,ao,an,False),mat);add('foot.'+side,clip(distal,ao,an,True),mat)
    support=[];reports={}
    for side in 'LR':
        for name,parent,child in (('HIP','pelvis','thigh.'+side),('KNEE','thigh.'+side,'shin.'+side),('ANKLE','shin.'+side,'foot.'+side)):
            key=name+'.'+side
            reports[key]={};report['cut_contours']=reports
            support_part,detail=cap_contours(boundary[key],native[key],target_axes[key],parent,child,reports[key])
            support.extend(support_part);reports[key]=detail;report['cut_contours']=reports
    report['source_lower_body_subfaces']=sum(len(p)-2 for o,p,m,d,c in pieces)
    report['source_derived_leg_support_triangles']=len(support)
    all_geometry=[(o,p,m,None,None) for o,p,m in kept]+pieces+support
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    local={j['name']:world.inverted()@conversion for j,world in zip(profile['joints'],runtime_world_matrices(profile))}
    verts=[];faces=[];uvs=[];materials_index=[];owners=[];discarded=Counter()
    for index,(owner,polygon,mat,direction,center) in enumerate(all_geometry):
        for k in range(1,len(polygon)-1):
            tri=(polygon[0],polygon[k],polygon[k+1]);normal=(tri[1][0]-tri[0][0]).cross(tri[2][0]-tri[0][0])
            if index>=len(kept):
                packed=[Vector(tuple(round(v) for v in local[owner]@p)) for p,uv in tri]
                if (packed[1]-packed[0]).cross(packed[2]-packed[0]).length_squared==0:
                    discarded['source' if index<len(kept)+len(pieces) else 'support']+=1;continue
                if direction is not None or center is not None:
                    desired=direction if direction is not None else sum((p for p,uv in tri),Vector())/3-center
                    if normal.dot(desired)<0:tri=(tri[0],tri[2],tri[1])
            start=len(verts);verts.extend(tuple(p) for p,uv in tri);owners.extend([owner]*3);faces.append((start,start+1,start+2))
            uvs.append([uv for p,uv in tri]);materials_index.append(mat)
    name=original.name;bpy.data.objects.remove(original,do_unlink=True)
    mesh=bpy.data.meshes.new('ZangiefAcquiredCombinedJointCuts');mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    for material in materials:mesh.materials.append(material)
    layer=mesh.uv_layers.new(name='ZangiefSourceUV')
    for face,uv,mat in zip(mesh.polygons,uvs,materials_index):
        face.material_index=mat
        for loop,value in zip(face.loop_indices,uv):layer.data[loop].uv=value
    for owner in sorted(set(owners)):
        group=obj.vertex_groups.new(name=owner);group.add([i for i,v in enumerate(owners) if v==owner],1,'REPLACE')
    obj.modifiers.new('Native rigid skeleton','ARMATURE').object=rig
    if face_identity(mesh_faces(obj)[:len(kept)])!=kept_identity:raise ValueError('Combined helper changed reviewed upper-body/arm faces or UVs')
    if animations(profile,rig)!=before_actions or before_rest!=[tuple(v for row in b.matrix_local for v in row) for b in rig.data.bones]:raise ValueError('Combined helper changed exact Actions or native rest rig')
    if images!={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}:raise ValueError('Combined helper changed packed source skins')
    resources,donor_main,donor_model=read_donor(ROOT/'smashremix/roms/original.z64')
    main_bytes,model_bytes,model=export_model(profile,rig,donor_main,donor_model)
    clips={a.name.removeprefix('ZANGIEF_'):export_action(profile,rig,a,loop=a.name in ('ZANGIEF_IDLE','ZANGIEF_FALL_SPECIAL'))[0]
           for a in bpy.data.actions if a.name.startswith('ZANGIEF_')}
    inputs=dict(profile=profile,packed_triangles=model['packed_triangles'],animations={k:v.hex() for k,v in clips.items()})
    rest=coverage_module.worlds(profile,decode_tracks(clips['IDLE'],len(profile['joints'])),0)
    foot_points=[coverage_module.transform(rest[t['joint']],p) for t in model['packed_triangles']
        if profile['joints'][t['joint']]['name'].startswith(('shin.','foot.')) for p in t['vertices']]
    floor_min=min(p[1] for p in foot_points)
    # Source soles map to zero. Two native units cover the actual integer
    # packing/rest-matrix margin; the original captured baseline was−1.64063.
    report['native_rest_contact']=dict(minimum_shin_foot_y=floor_min,baseline_minimum_y=-1.640626597367735,
        lower_quantization_bound=-2.,passed=floor_min>=-2.,source_boot_sole_geometry_unchanged=True)
    native_edges={}
    for triangle in model['packed_triangles']:
        owner=profile['joints'][triangle['joint']]['name']
        if owner not in LOWER:continue
        counter=native_edges.setdefault(owner,Counter());points=[tuple(p) for p in triangle['vertices']]
        for a,b in zip(points,points[1:]+points[:1]):counter[tuple(sorted((a,b)))]+=1
    report['native_lower_body_topology']={owner:dict(open_edges=sum(n==1 for n in counter.values()),
        nonmanifold_edges=sum(n>2 for n in counter.values())) for owner,counter in native_edges.items()}
    # The proposed+3native extents are evidence only. Canonical move data stays
    # frozen until geometry/pose review accepts this matched source set.
    previous=coverage_module.LARIAT_HITBOXES
    try:
        coverage_module.LARIAT_HITBOXES=tuple((j,i,o,235 if j==6 else 153) for j,i,o,r in previous)
        coverage=coverage_module.audit(profile,model['packed_triangles'],clips)
        coverage['proposal_only_not_installed']=True;coverage['proposed_hitboxes']=coverage_module.LARIAT_HITBOXES
    finally:coverage_module.LARIAT_HITBOXES=previous
    (args.evidence_dir/'pose-coverage-inputs.json').write_text(json.dumps(inputs)+'\n')
    (args.evidence_dir/'pose-coverage-proposed.json').write_text(json.dumps(coverage,indent=2)+'\n')
    (args.evidence_dir/'remaining-seams.json').write_text(json.dumps(audit_seams(inputs),indent=2)+'\n')
    native_dir=args.evidence_dir/'native';native_dir.mkdir(exist_ok=True)
    (native_dir/'main.bin').write_bytes(main_bytes);(native_dir/'character.bin').write_bytes(model_bytes)
    report.update(native_model=dict(bytes=len(model_bytes),triangles=model['triangles'],sha256=hashlib.sha256(model_bytes).hexdigest(),
        inside_budget=len(model_bytes)<0x3fffc),zero_native_area_triangles_removed=dict(discarded),
        all_upper_body_arms_exact=True,all_nine_actions_preserved=before_actions,rest_rig_and_packed_skins_exact=True,
        proposed_arm_coverage_passed=coverage['passed'],canonical_move_data_unchanged=True)
    if len(model_bytes)>=0x3fffc or not coverage['passed'] or floor_min<-2.:
        evidence();raise ValueError('Combined native budget, proposed actual arm coverage or exact floor contact failed')
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);bpy.context.scene['zangief_leg_refinement']=json.dumps(report)
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report.update(status='combined_source_candidate_visual_review_pending',candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest());evidence()
    if hashlib.sha256(source.read_bytes()).hexdigest()!=report['source_sha256']:raise ValueError('Read-only arm source changed')
    print(json.dumps({k:v for k,v in report.items() if k not in ('cut_contours','original_sections','all_nine_actions_preserved')}))


if __name__=='__main__':
    try:main()
    except BaseException as error:
        if DIAGNOSTIC:
            report,path=DIAGNOSTIC;report.update(status='candidate_failed_no_install',error=dict(type=type(error).__name__,message=str(error)))
            path.write_text(json.dumps(report,indent=2)+'\n')
        raise
