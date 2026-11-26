"""Replace only modern visible geometry in a fresh classic source candidate.

The native26-joint rest skeleton and every editable Action remain authoritative.
This is anatomical calibration of real SKN vertices, not source SKL extraction.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action
from scripts.drmundo.skn import read_skn
from scripts.drmundo.classic import owner,syringe_triangle,LOCK
from scripts.drmundo.create_source import clip
from scripts.drmundo.classic_topology import pieces as topology_pieces,area as source_area


def rig_snapshot(rig):
    return [(b.name,b.parent.name if b.parent else None,[list(row) for row in b.matrix_local]) for b in rig.data.bones]


def action_snapshot():
    result={}
    for action in bpy.data.actions:
        curves=[]
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        curves.append((curve.data_path,curve.array_index,[(list(k.co),k.interpolation,
                            list(k.handle_left),list(k.handle_right)) for k in curve.keyframe_points]))
        result[action.name]=dict(curves=curves,markers=[(m.name,m.frame) for m in action.pose_markers],
            properties={key:action[key] for key in action.keys()})
    return result


def fitter(rig,mode='fixed-joint-v2'):
    target={b.name:b.head_local.copy() for b in rig.data.bones};transforms={}
    if mode in ('calibrated-rest','calibrated-seams','calibrated-seams-v3','calibrated-seams-v4'):
        direct=lambda p:Vector((p[0]*.01,-p[2]*.01,p[1]*.01))
        return lambda name,p:direct(p),direct,target,((0,0),(219,2.19))
    silhouette=mode in ('silhouette-v3','topology-v4','topology-v5')
    convert=lambda p:Vector((p[0],-p[2],p[1]))
    # Classic influence markers are measured from11.11 geometry, independently
    # of the modern297-unit source. Keep the broad head, chest and thick limbs.
    for side,sign in (('L',1),('R',-1)):
        markers={'upper_arm':(sign*53,153,0),'forearm':(sign*80,108,0),
                 'hand':(sign*99,64,0),'fingers':(sign*104,31,6),
                 'thigh':(sign*17,63,17),'shin':(sign*17,35,15),
                 'foot':(sign*20,12,8),'toe':(sign*23,7,46)}
        for base,following,width in (('upper_arm','forearm',.0130),('forearm','hand',.0120),
                ('hand','fingers',.0100),('thigh','shin',.0120),('shin','foot',.0120),('foot','toe',.0120)):
            origin,end=convert(markers[base]),convert(markers[following]);source_axis=(end-origin).normalized()
            start=target[base+'.'+side].copy()
            if silhouette and base in ('upper_arm','forearm','hand'):
                start.x+=sign*{'upper_arm':.13,'forearm':.10,'hand':.07}[base]
            if following=='fingers':end_native=start+(start-target['forearm.'+side]).normalized()*(.30 if silhouette else .18)
            elif following=='toe':end_native=start+Vector((0,-.25,-.02))
            else:
                end_native=target[following+'.'+side].copy()
                if silhouette and following in ('forearm','hand'):
                    end_native.x+=sign*{'forearm':.10,'hand':.07}[following]
            axis=end_native-start
            transforms[base+'.'+side]=(origin,source_axis,start,source_axis.rotation_difference(axis.normalized()),
                axis.length/(end-origin).length,width)
    # Visual knee/shorts placement is deliberately independent of source bone
    # weights. The old mesh's very short legs cannot be joint-centered on the
    # longer native donor limbs. Chunky boots and extended shorts cover much
    # of that difference while the native rest/animation contract stays fixed.
    zmap=((0,0),(12,target['foot.L'].z),(30,.42),(35,target['shin.L'].z),
          (51,.72),(63,.95),(95,target['pelvis'].z),(151,target['spine'].z+.24),
          (174,target['neck'].z+.12),(198,target['head'].z+.25),(219,target['head'].z+.45))
    if silhouette:zmap=((0,0),(219,2.19))
    def height(y):
        a,b=next(((a,b) for a,b in zip(zmap,zmap[1:]) if a[0]<=y<=b[0]),
                 zmap[:2] if y<0 else zmap[-2:])
        return a[1]+(y-a[0])*(b[1]-a[1])/(b[0]-a[0])
    def fit(name,p):
        p=Vector(p)
        if name in transforms:
            origin,axis,start,rotation,length,width=transforms[name]
            delta=convert(p)-origin;axial=axis*delta.dot(axis)
            return start+rotation@(axial*length+(delta-axial)*width)
        return Vector((p.x*(.0105 if silhouette else .0125),
            target['neck'].y*max(0,min(1,(p.y-95)/79))-p.z*.0095,height(p.y)))
    def surface(p):
        # One continuous source-position map eliminates weight-dependent shirt
        # bands and UV-seam cracks. Original weights select rigid owners only.
        p=Vector(p);core=fit('spine',p)
        t=max(0,min(1,(abs(p.x)-35)/35));t=t*t*(3-2*t)
        if not t:return core
        side='L' if p.x>0 else 'R'
        smooth=lambda a,b:max(0,min(1,(p.y-a)/(b-a)))**2*(3-2*max(0,min(1,(p.y-a)/(b-a))))
        arm=fit('hand.'+side,p).lerp(fit('forearm.'+side,p),smooth(54,74))
        arm=arm.lerp(fit('upper_arm.'+side,p),smooth(98,118))
        return core.lerp(arm,t)
    return fit,surface,target,zmap


def materials(folder):
    result=[]
    for row in range(4):
        for col in range(4):
            image=bpy.data.images.load(str((folder/f'classic_{col}_{row}.png').resolve()),check_existing=False);image.pack()
            mat=bpy.data.materials.new(f'Mundo_classic_{col}_{row}');mat.use_nodes=True
            nodes=mat.node_tree.nodes;nodes.clear();out=nodes.new('ShaderNodeOutputMaterial');surface=nodes.new('ShaderNodeBsdfPrincipled')
            tex=nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest';tex.extension='EXTEND'
            mat.node_tree.links.new(tex.outputs['Color'],surface.inputs['Base Color'])
            mat.node_tree.links.new(surface.outputs['BSDF'],out.inputs['Surface']);result.append(mat)
    return result


def make_projectile(source_vertices,source_faces,fit,target,profile,image_path):
    # Separate non-fighter scene preserves the existing native exporter ABI.
    scene=bpy.data.scenes.new('DrMundoBonesawSource');points=[];faces=[];colors=[]
    image=bpy.data.images.load(str(image_path.resolve()),check_existing=False);image.pack();pixels=list(image.pixels);w,h=image.size
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    for triangle in source_faces:
        face=[]
        for index in triangle:
            vertex=source_vertices[index];point=fit('hand.R',vertex.position)-target['hand.R']
            face.append(len(points));points.append(tuple((conversion.to_3x3()@point)/333.333333333))
            x=min(w-1,max(0,int(vertex.uv[0]*w)));y=min(h-1,max(0,int((1-vertex.uv[1])*h)))
            colors.append(pixels[(y*w+x)*4:(y*w+x+1)*4])
        faces.append(face)
    mesh=bpy.data.meshes.new('Classic_actual_cleaver_projectile');mesh.from_pydata(points,[],faces);mesh.update()
    attr=mesh.color_attributes.new(name='SourceDiffuse',type='BYTE_COLOR',domain='POINT')
    for item,color in zip(attr.data,colors):item.color_srgb=(*color[:3],1)
    obj=bpy.data.objects.new('DrMundoBonesawSource',mesh);scene.collection.objects.link(obj)
    obj['source_note']='All86 original11.11 DrMundo_Weapon triangles; classic diffuse sampled, same hand fit as held prop'
    scene['runtime_units_per_metre']=333.333333333
    return len(faces)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','textures','output','evidence-dir'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--fit-mode',choices=('fixed-joint-v2','silhouette-v3','topology-v4','topology-v5','calibrated-rest','calibrated-seams','calibrated-seams-v3','calibrated-seams-v4'),default='fixed-joint-v2')
    p.add_argument('--profile',type=Path,default=ROOT/'extra_characters/DrMundo/profile.json')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source_scene=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source_scene:raise FileExistsError('Preserve original scene; choose a fresh candidate')
    canonical_hash=hashlib.sha256(source_scene.read_bytes()).hexdigest();rig=bpy.data.objects['HumanoidRig']
    profile=load_profile(args.profile);rest_before=rig_snapshot(rig);actions_before=action_snapshot()
    native_before={a.name:export_action(profile,rig,a,loop=a.name=='DRMUNDO_IDLE')[0] for a in bpy.data.actions}
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0)
    ranges,vertices,indices=read_skn(args.source/'drmundo.skn');lock=json.loads(LOCK.read_text())
    for name,record in lock['files'].items():
        if hashlib.sha256((args.source/name).read_bytes()).hexdigest()!=record['sha256']:raise ValueError('Unpinned classic source: '+name)
    # Delete modern geometry only from this fresh in-memory candidate.
    for obj in list(bpy.data.objects):
        if obj.type=='MESH':bpy.data.objects.remove(obj,do_unlink=True)
    old=bpy.data.scenes.get('DrMundoBonesawSource')
    if old:bpy.data.scenes.remove(old)
    fit,surface,target,zmap=fitter(rig,args.fit_mode);mats=materials(args.textures);records=[];removed=[];weapon=[];owners=Counter()
    source_accounting=[];topology_counts=Counter();weapon_record_start=None
    for part in ranges:
        if part.name=='DrMundo_Weapon':weapon_record_start=len(records)
        for cursor in range(part.first_index,part.first_index+part.index_count,3):
            triangle=indices[cursor:cursor+3];original=[vertices[i] for i in triangle]
            if syringe_triangle(original):removed.append(cursor//3);continue
            weights=Counter();poly=[];source_poly=[]
            for vertex in original:
                if part.name=='DrMundo_Weapon':point=fit('hand.R',vertex.position);weights['hand.R']+=1
                else:
                    point=surface(vertex.position)
                    for bone,weight in zip(vertex.bones,vertex.weights):
                        if weight<=1e-6:continue
                        name=owner(bone);weights[name]+=weight
                uv=(min(1,max(0,vertex.uv[0])),min(1,max(0,1-vertex.uv[1])))
                poly.append((point,Vector(uv)));source_poly.append((tuple(vertex.position),uv))
            if part.name=='DrMundo_Weapon':weapon.append(triangle)
            name=weights.most_common(1)[0][0];owners[name]+=1
            fitted=[(name,poly)]
            if args.fit_mode in ('topology-v4','topology-v5','calibrated-seams','calibrated-seams-v3','calibrated-seams-v4') and part.name!='DrMundo_Weapon':
                recipe='calibrated-v4' if args.fit_mode=='calibrated-seams-v4' else 'calibrated-v3' if args.fit_mode=='calibrated-seams-v3' else 'calibrated' if args.fit_mode=='calibrated-seams' else 'v5' if args.fit_mode=='topology-v5' else 'v4'
                parts=topology_pieces(source_poly,name,recipe)
                before_area=source_area(source_poly);after_area=sum(source_area(p) for n,p in parts)
                if abs(before_area-after_area)>max(1e-6,before_area*1e-6):raise ValueError('Source triangle area changed during ownership cuts')
                source_accounting.append(dict(source_triangle=cursor//3,area=before_area,partition_area=after_area,pieces=len(parts)))
                fitted=[]
                for new_name,source_part in parts:
                    topology_counts[new_name]+=len(source_part)-2
                    fitted.append((new_name,[(surface(point),Vector(uv)) for point,uv in source_part]))
            for name,poly in fitted:
                for row in range(4):
                    for col in range(4):
                        clipped=poly
                        for axis,bound,upper in ((0,col/4,True),(0,(col+1)/4,False),(1,row/4,True),(1,(row+1)/4,False)):
                            clipped=clip(clipped,axis,bound,upper)
                            if len(clipped)<3:break
                        for index in range(1,len(clipped)-1):
                            corners=[clipped[0],clipped[index],clipped[index+1]]
                            records.append((name,[point for point,uv in corners],[(uv.x*4-col,uv.y*4-row) for point,uv in corners],(3-row)*4+col))
    source_record_count=len(records);collar_report={}
    if args.fit_mode in ('calibrated-seams','calibrated-seams-v3','calibrated-seams-v4'):
        from scripts.drmundo.classic_collars import close_source_rings
        records,collar_report=close_source_rings(records,rig,compact=args.fit_mode in ('calibrated-seams-v3','calibrated-seams-v4'))
    local={joint['name']:world.inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()
           for joint,world in zip(profile['joints'],runtime_world_matrices(profile))}
    points=[];faces=[];uvs=[];indices_material=[];point_owners=[];dedup={};degenerate=0;native_source=native_support=0;weapon_faces=[]
    for record_index,(name,triangle,uv,material) in enumerate(records):
        packed=[Vector(tuple(round(v) for v in local[name]@point)) for point in triangle]
        if (packed[1]-packed[0]).cross(packed[2]-packed[0]).length_squared==0:degenerate+=1;continue
        face=[]
        for point in triangle:
            key=(name,*(round(v,7) for v in point))
            if key not in dedup:dedup[key]=len(points);points.append(tuple(point));point_owners.append(name)
            face.append(dedup[key])
        faces.append(face);uvs.append(uv);indices_material.append(material)
        weapon_faces.append(weapon_record_start is not None and weapon_record_start<=record_index<source_record_count)
        if record_index<source_record_count:native_source+=1
        else:native_support+=1
    mesh=bpy.data.meshes.new('Classic_Riot_native_source_mesh');mesh.from_pydata(points,[],faces);mesh.update()
    for material in mats:mesh.materials.append(material)
    uv=mesh.uv_layers.new(name='Classic_Riot_UV')
    source_weapon=mesh.attributes.new(name='ClassicSourceWeapon',type='BOOLEAN',domain='FACE')
    for item,value in zip(source_weapon.data,weapon_faces):item.value=value
    for poly,values,material in zip(mesh.polygons,uvs,indices_material):
        poly.material_index=material
        for loop,value in zip(poly.loop_indices,values):uv.data[loop].uv=value
    obj=bpy.data.objects.new('DrMundo_Riot_import',mesh);bpy.context.scene.collection.objects.link(obj)
    for name in sorted(set(point_owners)):obj.vertex_groups.new(name=name).add([i for i,n in enumerate(point_owners) if n==name],1,'REPLACE')
    obj.modifiers.new('Native rigid skeleton','ARMATURE').object=rig
    projectile_count=make_projectile(vertices,weapon,fit,target,profile,args.source/'drmundo_base_tx_cm.png')
    imported=dict(source_variant='classic-11.11',source_ranges=[p.name for p in ranges],source_triangles=3129,
        source_visible_triangles=3129-len(removed),syringe_source_triangle_indices=removed,back_syringe_present=False,
        reduction=[],source_faces_decimated=False,anatomical_source_triangle_counts=dict(owners),clipped_triangles=len(records),
        quantization_degenerates_removed=degenerate,native_triangles=len(faces),source_skl_available=False,
        fit=('separately named calibrated source-axis cuts and verified source-contour collars; canonical untouched'
             if args.fit_mode in ('calibrated-seams','calibrated-seams-v3','calibrated-seams-v4') else
             'separately named calibrated-rest proposal; actual classic source positions; original canonical profile untouched'
             if args.fit_mode=='calibrated-rest' else
             'v5 anatomy-preserving source-plane cuts; no torso-to-forearm or cross-crotch ownership; original profile/Actions'
             if args.fit_mode=='topology-v5' else
             'v4 source-surface plane cuts; native thigh inside shorts, visible classic leg follows native shin; original profile/Actions'
             if args.fit_mode=='topology-v4' else
             'v3 near-uniform classic torso/leg proportions with broader local arm fit; off-center visual leg pivots require motion review'
             if args.fit_mode=='silhouette-v3' else
             'v2 continuous source-position map; broad torso/arms and chunky boots/longer shorts; fixed native rest matrices/Actions'),
        fit_mode=args.fit_mode,
        topology_source_faces_accounted=len(source_accounting),topology_partition_triangles=dict(topology_counts),
        topology_total_source_faces_accounted=len(source_accounting)+len(weapon) if source_accounting else 0,
        topology_cap_triangles=collar_report.get('cap_triangles',0),topology_collar_triangles=collar_report.get('collar_triangles',0),
        native_source_triangles=native_source,native_support_triangles=native_support,source_clipped_triangles=source_record_count,
        fit_height_knots=[list(v) for v in zmap],source_weapon_triangles=len(weapon),projectile_source_triangles=projectile_count,
        source_lock='scripts/drmundo/classic-source-lock.json',source_game='League of Legends patch11.11')
    bpy.context.scene['mundo_import_report']=json.dumps(imported)
    if rig_snapshot(rig)!=rest_before or action_snapshot()!=actions_before:raise ValueError('Original rig/editable Actions changed')
    native_after={a.name:export_action(profile,rig,a,loop=a.name=='DRMUNDO_IDLE')[0] for a in bpy.data.actions}
    if native_after!=native_before:raise ValueError('Native Action bytes changed during visual replacement')
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);bpy.context.scene.render.fps=60
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if hashlib.sha256(source_scene.read_bytes()).hexdigest()!=canonical_hash:raise ValueError('Original source file changed')
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    (args.evidence_dir/'classic-fit.json').write_text(json.dumps(dict(canonical_before_sha256=canonical_hash,
        canonical_after_sha256=hashlib.sha256(source_scene.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        original_rest_rig_preserved=True,original_editable_actions_preserved=True,
        original_native_actions_sha256={name:hashlib.sha256(data).hexdigest() for name,data in native_before.items()},
        import_report=imported,live_gameplay_verified=False),indent=2)+'\n')
    if source_accounting:(args.evidence_dir/'source-face-accounting.json').write_text(json.dumps(source_accounting,indent=2)+'\n')
    if collar_report:(args.evidence_dir/'source-collars.json').write_text(json.dumps(collar_report,indent=2)+'\n')
    print(json.dumps(imported))


if __name__=='__main__':main()
