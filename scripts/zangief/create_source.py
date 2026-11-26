"""Fit and simplify the actual acquired Zangief mesh to the native rigid rig.

One-time authoring only. The saved scene owns the reduced, fitted mesh and skins;
routine exports read it without rerunning decimation or altering the scene.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import create_rig,runtime_world_matrices
from scripts.zangief.obj_source import read_obj,owner_for

PACKAGE=ROOT/'extra_characters/Zangief'
SOURCE=ROOT/'artifacts/zangief/source/cadnav.com_model/GameCharacter_A1017425/ZANGIEF.obj'
MATERIALS=('mesh0189mat','mesh0190mat','mesh0191mat','mesh0199mat')


def materials():
    result=[]
    for code in ('0189','0190','0191','0199'):
        image=bpy.data.images.load(str(PACKAGE/f'textures/t{code}_0.png'),check_existing=False)
        image.pack()
        mat=bpy.data.materials.new('ZangiefSkin'+code);mat.use_nodes=True
        nodes=mat.node_tree.nodes;nodes.clear()
        output=nodes.new('ShaderNodeOutputMaterial');surface=nodes.new('ShaderNodeBsdfPrincipled')
        surface.inputs['Roughness'].default_value=.9
        texture=nodes.new('ShaderNodeTexImage');texture.image=image
        texture.interpolation='Closest';texture.extension='EXTEND'
        mat.node_tree.links.new(texture.outputs['Color'],surface.inputs['Base Color'])
        mat.node_tree.links.new(surface.outputs['BSDF'],output.inputs['Surface'])
        result.append(mat)
    cap=bpy.data.materials.new('ZangiefJointCap');cap.use_nodes=True
    cap.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.31,.16,.09,1)
    result.append(cap)
    return result


def simplify(source,mats,ratio):
    mesh=bpy.data.meshes.new('AcquiredZangiefTemporary')
    mesh.from_pydata(source['vertices'],[],[[v for v,uv in face['corners']] for face in source['faces']]);mesh.update()
    for material in mats:mesh.materials.append(material)
    uvs=mesh.uv_layers.new(name='SourceUV')
    material_index={name:i for i,name in enumerate(MATERIALS)}
    # The acquired MilkShape OBJ places every V coordinate in [1,2]. The
    # original repeating material wraps this integer offset; normalize it
    # explicitly for native EXTEND surfaces instead of clamping the whole skin.
    v_offset=math.floor(min(value[1] for value in source['uvs']))
    for polygon,face in zip(mesh.polygons,source['faces']):
        polygon.material_index=material_index.get(face['material'],1)
        for loop,corner in zip(polygon.loop_indices,face['corners']):
            if corner[1] is None:raise ValueError('Source corner lacks a texture coordinate')
            u,v=source['uvs'][corner[1]]
            uvs.data[loop].uv=(u,v-v_offset)
    obj=bpy.data.objects.new('ZangiefReductionTemporary',mesh)
    bpy.context.collection.objects.link(obj);bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    modifier=obj.modifiers.new('One-time native budget reduction','DECIMATE')
    modifier.ratio=ratio;modifier.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    # The acquired OBJ uses X left/right, Y up, Z depth.
    records=[]
    for face in obj.data.polygons:
        loops=list(face.loop_indices)
        for i in range(1,len(loops)-1):
            triangle=[loops[0],loops[i],loops[i+1]]
            points=[obj.data.vertices[obj.data.loops[loop].vertex_index].co.copy() for loop in triangle]
            uv=[obj.data.uv_layers.active.data[loop].uv.copy() for loop in triangle]
            center=sum(points,Vector())/3
            records.append((owner_for(center),points,uv,face.material_index))
    bpy.data.objects.remove(obj,do_unlink=True)
    return records


def fitter(profile,rig,*,with_owner_transform=False):
    target={bone.name:bone.matrix_local.translation.copy() for bone in rig.data.bones}
    convert=lambda p:Vector((p[0],p[2],p[1]))
    transforms={}
    for sign,side in ((1,'L'),(-1,'R')):
        source={
            'upper_arm':((sign*.43,.43,0),(sign*.77,.43,0),'forearm'),
            'forearm':((sign*.77,.43,0),(sign*1.07,.43,0),'hand'),
            'hand':((sign*1.07,.43,0),(sign*1.36,.43,0),None),
            'thigh':((sign*.19,-.12,0),(sign*.50,-.61,0),'shin'),
            'shin':((sign*.50,-.61,0),(sign*.70,-1.02,0),'foot'),
        }
        for name,(a,b,end) in source.items():
            owner=name+'.'+side;origin=convert(a);axis=(convert(b)-origin).normalized()
            destination=target[owner]
            ending=target[end+'.'+side] if end else destination+(target[owner]-target['forearm.'+side]).normalized()*.11
            vector=ending-destination
            transforms[owner]=(origin,axis,destination,axis.rotation_difference(vector.normalized()),
                vector.length/(convert(b)-origin).length,.76)
    def one(owner,point):
        p=convert(point)
        if owner in transforms:
            origin,axis,destination,rotation,length,width=transforms[owner]
            delta=p-origin;axial=axis*delta.dot(axis)
            return destination+rotation@(axial*length+(delta-axial)*width)
        if owner.startswith('foot.'):
            sign=1 if owner.endswith('L') else -1
            return target[owner]+Vector((0,0,.04))+(p-convert((sign*.70,-1.02,0)))*.76
        if owner=='head':return target['head']+(p-convert((0,.64,-.015)))*.88
        if owner=='neck':return target['neck']+(p-convert((0,.545,0)))*.76
        pelvis,neck=target['pelvis'],target['neck']
        z=pelvis.z+(point[1]+.05)/.60*(neck.z-pelvis.z)
        return Vector((point[0]*.76,point[2]*.76,z))
    def fit(point):return one(owner_for(point),point)
    return (fit,one) if with_owner_transform else fit


def make_mesh(records,profile,rig,mats):
    fit=fitter(profile,rig)
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    local={joint['name']:world.inverted()@conversion for joint,world in
           zip(profile['joints'],runtime_world_matrices(profile))}
    fitted=[(owner,[fit(p) for p in points],uv,material) for owner,points,uv,material in records]
    # Add small ownership-seam caps, retaining source silhouettes and UVs.
    edges=defaultdict(list)
    for owner,points,uv,material in fitted:
        for a,b in zip(points,points[1:]+points[:1]):
            key=tuple(sorted((tuple(round(v,5) for v in a),tuple(round(v,5) for v in b))))
            edges[key].append((owner,a,b))
    rings=defaultdict(list)
    for sharing in edges.values():
        if len({x[0] for x in sharing})>1:
            for owner,a,b in sharing:rings[owner].append((a,b))
    cap_count=0
    for owner,edges in rings.items():
        while edges:
            component=[edges.pop()];keys={tuple(round(v,5) for v in p) for p in component[0]}
            changed=True
            while changed:
                changed=False
                for i in range(len(edges)-1,-1,-1):
                    if any(tuple(round(v,5) for v in p) in keys for p in edges[i]):
                        pair=edges.pop(i);component.append(pair)
                        keys.update(tuple(round(v,5) for v in p) for p in pair);changed=True
            if len(component)<3:continue
            center=sum((Vector(p) for p in keys),Vector())/len(keys)
            for a,b in component:
                fitted.append((owner,[b,a,center],[(.5,.5)]*3,4));cap_count+=1
    vertices,faces,uvs,owners,material_ids=[],[],[],[],[]
    dropped=0
    for owner,points,uv,material in fitted:
        packed=[Vector(tuple(round(v) for v in local[owner]@p)) for p in points]
        if (packed[1]-packed[0]).cross(packed[2]-packed[0]).length_squared==0:
            dropped+=1;continue
        start=len(vertices);vertices.extend(tuple(p) for p in points);owners.extend([owner]*3)
        faces.append((start,start+1,start+2));uvs.append(uv);material_ids.append(material)
    mesh=bpy.data.meshes.new('ZangiefFittedAcquiredGeometry');mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new('ZangiefFittedAcquiredMesh',mesh);bpy.context.collection.objects.link(obj)
    for mat in mats:mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name='ZangiefSourceUV')
    for polygon,uv,material in zip(mesh.polygons,uvs,material_ids):
        polygon.material_index=material
        for loop,value in zip(polygon.loop_indices,uv):layer.data[loop].uv=value
    for name in sorted(set(owners)):
        group=obj.vertex_groups.new(name=name);group.add([i for i,o in enumerate(owners) if o==name],1,'REPLACE')
    mod=obj.modifiers.new('Native rigid skeleton','ARMATURE');mod.object=rig
    obj['source']='CadNav model22670; actual acquired OBJ fitted and reduced'
    return obj,dict(source_triangles=len(records),fitted_triangles=len(faces),seam_caps=cap_count,
                    quantized_degenerates_removed=dropped)


def idle(rig):
    rig.animation_data_create();action=bpy.data.actions.new('ZANGIEF_IDLE');action.use_fake_user=True
    rig.animation_data.action=action
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    for frame,height in ((0,0),(30,.008),(60,0)):
        rig.pose.bones['pelvis'].location=(0,0,height)
        rig.pose.bones['pelvis'].keyframe_insert('location',frame=frame)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE)
    ap.add_argument('--output',type=Path,default=PACKAGE/'zangief.blend')
    ap.add_argument('--ratio',type=float,default=.115)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError('Preserve existing authored source; write a fresh candidate')
    lock=json.loads((ROOT/'scripts/zangief/source-lock.json').read_text())
    expected=lock['files']['cadnav.com_model/GameCharacter_A1017425/ZANGIEF.obj']['sha256']
    if hashlib.sha256(args.source.read_bytes()).hexdigest()!=expected:raise ValueError('Acquired OBJ differs from source lock')
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    profile=load_profile(PACKAGE/'profile.json');rig=create_rig(profile)
    mats=materials();source=read_obj(args.source)
    records=simplify(source,mats,args.ratio);mesh,report=make_mesh(records,profile,rig,mats)
    idle(rig);scene=bpy.context.scene;scene.render.fps=60;scene.frame_end=60;scene.frame_set(0)
    scene['character']='Zangief';scene['source_page']=lock['source_page']
    scene['source_credit']='CadNav.com; original ripper and game unverified'
    report.update(original_triangles=len(source['faces']),reduction_ratio=args.ratio,
                  source_uv_v_integer_offset=math.floor(min(uv[1] for uv in source['uvs'])),
                  source_obj_sha256=expected,source_game='unverified',source_page=lock['source_page'])
    text=bpy.data.texts.new('Zangief source provenance');text.write(json.dumps(report,indent=2))
    bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    (PACKAGE/'model-import.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()
