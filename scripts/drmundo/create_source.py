"""Fit actual pinned Riot Mundo geometry to the native rig and export a baseline.

Source weights identify body regions; native transforms stay authoritative.
The unavailable SKL means the rigid limb calibration is explicitly first-pass.
"""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import create_rig,RIG_NAME,runtime_world_matrices
from scripts.blitz_humanoid.export_model import export_model
from scripts.humanoid.scene import add_diagnostic
from scripts.drmundo.skn import read_skn,owner


def clip(poly,axis,threshold,upper):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        va,vb=a[1][axis],b[1][axis]
        ia=va>=threshold-1e-10 if upper else va<=threshold+1e-10
        ib=vb>=threshold-1e-10 if upper else vb<=threshold+1e-10
        if ia:result.append(a)
        if ia!=ib:
            fraction=(threshold-va)/(vb-va)
            result.append((a[0].lerp(b[0],fraction),a[1].lerp(b[1],fraction)))
    return result


def fitter(rig):
    target={b.name:b.matrix_local.translation.copy() for b in rig.data.bones}
    transforms={}
    convert=lambda p:Vector((p[0],-p[2],p[1]))
    # Native authoring L is positive X. The source IDs are anatomical region
    # labels inferred from geometry, not extracted source skeleton names.
    for side,sign in (('L',1),('R',-1)):
        markers={'upper_arm':(sign*60,230,-8),'forearm':(sign*115,180,-5),
                 'hand':(sign*146,145,6),'fingers':(sign*161,120,8),
                 'thigh':(sign*25,130,0),'shin':(sign*23,65,-5),
                 'foot':(sign*25,12,2),'toe':(sign*27,5,35)}
        for base,following,width in (('upper_arm','forearm',.0052),('forearm','hand',.0052),
                                      ('hand','fingers',.0047),('thigh','shin',.0054),
                                      ('shin','foot',.0054),('foot','toe',.0054)):
            origin,end=convert(markers[base]),convert(markers[following])
            source_axis=(end-origin).normalized()
            native_start=target[base+'.'+side]
            if following in ('fingers','toe'):
                if following=='fingers':
                    native_end=native_start+(native_start-target['forearm.'+side]).normalized()*.10
                else:native_end=native_start+Vector((0,-.13,-.02))
            else:native_end=target[following+'.'+side]
            axis=native_end-native_start
            transforms[base+'.'+side]=(origin,source_axis,native_start,
                source_axis.rotation_difference(axis.normalized()),axis.length/(end-origin).length,width)
    zmap=((0,0),(12,target['foot.L'].z),(65,target['shin.L'].z),
          (130,target['pelvis'].z),(205,target['spine'].z+.14),
          (244,target['neck'].z),(270,target['head'].z+.10),(297,target['head'].z+.24))
    def height(y):
        a,b=next(((a,b) for a,b in zip(zmap,zmap[1:]) if a[0]<=y<=b[0]),
                 zmap[:2] if y<zmap[0][0] else zmap[-2:])
        return a[1]+(y-a[0])*(b[1]-a[1])/(b[0]-a[0])
    def fit(name,p):
        p=Vector(p)
        if name in transforms:
            origin,source_axis,start,rotation,length_scale,width=transforms[name]
            delta=convert(p)-origin;axial=source_axis*delta.dot(source_axis)
            return start+rotation@(axial*length_scale+(delta-axial)*width)
        if name=='head':
            return target['head']+Vector((p.x*.0055,-(p.z-10)*.0055,.10+(p.y-270)*.0055))
        if name=='neck':
            return target['neck']+Vector((p.x*.0055,-p.z*.0055,(p.y-244)*.0055))
        width=.0055 if name=='head' else .006 if p.y>185 else .005
        depth_offset=target['neck'].y*max(0,min(1,(p.y-130)/114))
        return Vector((p.x*width,depth_offset-p.z*.0052,height(p.y)))
    return fit,target


def materials(folder):
    result=[];lookup={}
    for key,tiles in (('body',4),('weapon',2)):
        for row in range(tiles):
            for col in range(tiles):
                path=folder/f'{key}_{col}_{row}.png'
                image=bpy.data.images.load(str(path),check_existing=False);image.pack()
                mat=bpy.data.materials.new('Mundo_'+path.stem);mat.use_nodes=True
                nodes=mat.node_tree.nodes;nodes.clear()
                out=nodes.new('ShaderNodeOutputMaterial');surface=nodes.new('ShaderNodeBsdfPrincipled')
                tex=nodes.new('ShaderNodeTexImage');tex.image=image
                tex.interpolation='Closest';tex.extension='EXTEND'
                mat.node_tree.links.new(tex.outputs['Color'],surface.inputs['Base Color'])
                mat.node_tree.links.new(surface.outputs['BSDF'],out.inputs['Surface'])
                lookup[(key,col,row)]=len(result);result.append(mat)
    return result,lookup


def temporary_mesh(name,records):
    vertices=[];faces=[];uvs=[];dedup={}
    for corners in records:
        face=[]
        for point,uv in corners:
            key=tuple(round(v,7) for v in (*point,*uv))
            if key not in dedup:dedup[key]=len(vertices);vertices.append(tuple(point))
            face.append(dedup[key])
        faces.append(face);uvs.append([uv for point,uv in corners])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    uv_layer=mesh.uv_layers.new(name='SourceUV')
    for polygon,uv in zip(mesh.polygons,uvs):
        for loop,value in zip(polygon.loop_indices,uv):uv_layer.data[loop].uv=value
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    return obj


def import_source(profile,rig,source,texture_dir):
    ranges,vertices,indices=read_skn(source/'drmundo_base.skn')
    properties=json.loads((source/'skin0.bin.json').read_text())['Characters/DrMundo/Skins/Skin0']['skinMeshProperties']
    hidden=set(properties['initialSubmeshToHide'].split())
    groups=defaultdict(list);fit,target=fitter(rig)
    selected=[]
    for part in ranges:
        if part.name in hidden:continue
        selected.append(part.name)
        texture='body' if part.name in ('BodyNormal','Body') else 'weapon'
        for start in range(part.first_index,part.first_index+part.index_count,3):
            corners=[];weights=Counter()
            for index in indices[start:start+3]:
                vertex=vertices[index]
                if part.name=='Weapon':
                    name='hand.R';weights[name]+=1
                    # Source bonesaw is stored as detached geometry. Fit its
                    # actual grip to the native right hand, retaining its mesh.
                    p=Vector(vertex.position)-Vector((-129,50,-30))
                    point=target['hand.R']+Vector((p.x*.0045,-p.z*.0045,p.y*.0045))
                else:
                    point=Vector()
                    for bone,weight in zip(vertex.bones,vertex.weights):
                        if weight<=1e-6:continue
                        name=owner(bone);weights[name]+=weight;point+=fit(name,vertex.position)*weight
                uv=Vector((min(1,max(0,vertex.uv[0])),min(1,max(0,1-vertex.uv[1]))))
                corners.append((point,uv))
            groups[(weights.most_common(1)[0][0],texture)].append(corners)
    mats,mat_lookup=materials(texture_dir)
    totals=sum(len(v) for v in groups.values());records=[];reduction=[]
    for (name,texture),triangles in groups.items():
        obj=temporary_mesh('Mundo_reduce_'+name+'_'+texture,triangles)
        bpy.context.view_layer.objects.active=obj;obj.select_set(True)
        budget=max(16,round(1600*len(triangles)/totals))
        if len(triangles)>budget:
            decimate=obj.modifiers.new('Native_budget','DECIMATE')
            decimate.ratio=budget/len(triangles);decimate.use_collapse_triangulate=True
            bpy.ops.object.modifier_apply(modifier=decimate.name)
        triangulate=obj.modifiers.new('Triangulate','TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=triangulate.name)
        reduction.append(dict(owner=name,source_triangles=len(triangles),reduced_triangles=len(obj.data.polygons)))
        tile_count=4 if texture=='body' else 2
        for polygon in obj.data.polygons:
            poly=[(obj.data.vertices[obj.data.loops[i].vertex_index].co.copy(),
                   obj.data.uv_layers.active.data[i].uv.copy()) for i in polygon.loop_indices]
            for row in range(tile_count):
                for col in range(tile_count):
                    clipped=poly
                    for axis,bound,upper in ((0,col/tile_count,True),(0,(col+1)/tile_count,False),
                                             (1,row/tile_count,True),(1,(row+1)/tile_count,False)):
                        clipped=clip(clipped,axis,bound,upper)
                        if len(clipped)<3:break
                    for i in range(1,len(clipped)-1):
                        triangle=[clipped[0],clipped[i],clipped[i+1]]
                        records.append((name,[p for p,uv in triangle],
                            [(uv.x*tile_count-col,uv.y*tile_count-row) for p,uv in triangle],
                            mat_lookup[(texture,col,tile_count-1-row)]))
        bpy.data.objects.remove(obj,do_unlink=True)
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    local={joint['name']:world.inverted()@conversion for joint,world in zip(profile['joints'],runtime_world_matrices(profile))}
    points=[];faces=[];face_uv=[];face_material=[];owners=[];dedup={};dropped=0
    for name,triangle,uv,mat in records:
        packed=[Vector(tuple(round(v) for v in local[name]@p)) for p in triangle]
        if (packed[1]-packed[0]).cross(packed[2]-packed[0]).length_squared==0:
            dropped+=1;continue
        face=[]
        for p in triangle:
            key=(name,*(round(v,7) for v in p))
            if key not in dedup:
                dedup[key]=len(points);points.append(tuple(p));owners.append(name)
            face.append(dedup[key])
        faces.append(face);face_uv.append(uv);face_material.append(mat)
    mesh=bpy.data.meshes.new('DrMundo_native_source_mesh');mesh.from_pydata(points,[],faces);mesh.update()
    for mat in mats:mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name='MundoUV')
    for polygon,uv,mat in zip(mesh.polygons,face_uv,face_material):
        polygon.material_index=mat
        for loop,value in zip(polygon.loop_indices,uv):layer.data[loop].uv=value
    obj=bpy.data.objects.new('DrMundo_Riot_import',mesh);bpy.context.collection.objects.link(obj)
    for name in sorted(set(owners)):
        obj.vertex_groups.new(name=name).add([i for i,value in enumerate(owners) if value==name],1,'REPLACE')
    mod=obj.modifiers.new('Native rigid skeleton','ARMATURE');mod.object=rig
    return dict(source_ranges=selected,hidden_ranges=sorted(hidden),source_visible_triangles=totals,
                reduction=reduction,clipped_triangles=len(records),quantization_degenerates_removed=dropped,
                native_triangles=len(faces),source_skl_available=False,fit='recorded first-pass rigid anatomy calibration')


def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',type=Path,required=True)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--textures',type=Path,required=True)
    p.add_argument('--donor',type=Path,required=True);p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--blend',type=Path,required=True);p.add_argument('--create',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);profile=load_profile(args.profile)
    if args.create:
        if args.blend.exists():raise FileExistsError('Preserve the authored Mundo scene')
        bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
        rig=create_rig(profile);import_report=import_source(profile,rig,args.source,args.textures)
        action=add_diagnostic(rig);action.name='MUNDO_ARTICULATION_CHECK';rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis.identity()
        bpy.context.scene['mundo_import_report']=json.dumps(import_report)
        bpy.context.scene.render.fps=60;bpy.context.scene.frame_set(0)
        args.blend.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False)
        rig=bpy.data.objects[RIG_NAME]
        import_report=json.loads(bpy.context.scene['mundo_import_report'])
    before=hashlib.sha256(args.blend.read_bytes()).hexdigest()
    main_data,model_data,report=export_model(profile,rig,
        (args.donor/'main.bin').read_bytes(),(args.donor/'character.bin').read_bytes())
    args.stage.mkdir(parents=True,exist_ok=True)
    (args.stage/'main.bin').write_bytes(main_data);(args.stage/'character.bin').write_bytes(model_data)
    report.update(source_blend_sha256=before,import_report=import_report,
                  source_game='League of Legends patch15.8',custom_cleaver_implemented=False)
    (args.stage/'model-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(args.blend.read_bytes()).hexdigest()!=before:raise RuntimeError('Export changed source')
    print(json.dumps({k:v for k,v in report.items() if k!='packed_triangles'}),flush=True)


if __name__=='__main__':main()
