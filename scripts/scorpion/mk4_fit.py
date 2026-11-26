"""Explicit MK4 posed-part to native26 fit; usable only with explicit inputs.

Preserves source triangles/UVs/region widths. No proxy/body primitive generation.
Source regions are OBJ anatomical objects; no source skeleton is claimed.
"""
from collections import Counter
import json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

from scripts.scorpion.mk4_source import read_source
from scripts.blitz_humanoid.rig import runtime_world_matrices

WIDTH=.0185
MARKERS={
    'R':dict(shoulder=(-11,80,1),elbow=(-26.5,82,6),wrist=(-15,90.5,8.5),fingers=(-9,90,10.2),
        hip=(-5.5,53,4),knee=(-10.7,33,3),ankle=(-11.49,8.46,-7.32),toe=(-16.5,0,1.57)),
    'L':dict(shoulder=(12.5,82,-3),elbow=(22,71,-7),wrist=(29.8,60.8,1.8),fingers=(30.6,56.5,5.5),
        hip=(8,53,4),knee=(15,33,4),ankle=(14.24,7.51,-.51),toe=(17.1,0,9.4)),
}


def owner(face,source):
    x=sum(source['vertices'][i][0] for i,u in face['corners'])/3
    side='L' if x>1 else 'R';part=face['part']
    if part in ('Face','Mask'):return 'head'
    if part=='Body':
        return 'neck' if source['maps'][face['material']].name in ('Body (1).png','Body (3).png') else 'spine'
    if part in ('Front','Back'):return 'spine'
    if part in ('Hip','Cloth'):return 'pelvis'
    lookup={'Bicep':'upper_arm','Arm':'forearm','Hand':'hand','Thigh':'thigh','Leg':'shin','Foot':'foot'}
    if part not in lookup:raise ValueError('Unknown source anatomical object: '+str(part))
    return lookup[part]+'.'+side


def fitting(rig,source):
    targets={bone.name:bone.matrix_local.translation.copy() for bone in rig.data.bones}
    convert=lambda p:Vector((p[0],-p[2],p[1]))
    transforms={}
    feet={}
    # Actual original sole vertices define the up axis, and actual toe/heel
    # direction defines yaw. In the supplied pose the R boot is tilted; a
    # yaw-only fit mistakes its heel for a toe and leaves an upturned sole.
    for side,sole in (('R',(32,33,35)),('L',(37,38,41))):
        a,b,c=[convert(source['vertices'][i]) for i in sole]
        up=(b-a).cross(c-a).normalized()
        if up.z<0:up=-up
        level=up.rotation_difference(Vector((0,0,1)))
        marker=MARKERS[side];anchor=convert(marker['ankle'])
        forward=level@(convert(marker['toe'])-anchor);forward.z=0
        rotation=forward.normalized().rotation_difference(Vector((0,-1,0)))@level
        vertices={i for f in source['faces'] if f['part']=='Foot' and owner(f,source).endswith(side) for i,u in f['corners']}
        floor=min((rotation@((convert(source['vertices'][i])-anchor)*WIDTH)).z for i in vertices)
        feet['foot.'+side]=(anchor,rotation,floor)
    for side,marker in MARKERS.items():
        for base,start,end,next_joint in (('upper_arm','shoulder','elbow','forearm'),
            ('forearm','elbow','wrist','hand'),('hand','wrist','fingers',None),
            ('thigh','hip','knee','shin'),('shin','knee','ankle','foot')):
            a,b=convert(marker[start]),convert(marker[end]);axis=(b-a).normalized()
            native=targets[base+'.'+side]
            native_end=targets[next_joint+'.'+side] if next_joint else native+(native-targets['forearm.'+side]).normalized()*.10
            direction=native_end-native
            transforms[base+'.'+side]=(a,axis,native,axis.rotation_difference(direction.normalized()),direction.length/(b-a).length)
    def fit(name,point):
        p=convert(point)
        if name in transforms:
            a,axis,native,rotation,length=transforms[name];delta=p-a;along=axis*delta.dot(axis)
            return native+rotation@(along*length+(delta-along)*WIDTH)
        if name.startswith('foot.'):
            anchor,rotation,floor=feet[name]
            result=targets[name]+rotation@((p-anchor)*WIDTH)
            result.z-=targets[name].z+floor-.006
            return result
        # Uniform torso/hood/neck transform preserves actual source proportions
        # and alignment. Native skeleton pivots remain completely unchanged.
        return Vector((point[0]*WIDTH,-point[2]*WIDTH,point[1]*WIDTH+.08))
    return fit


def clip(poly,bound,lower):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        va,vb=a[1][1],b[1][1]
        ia=va>=bound-1e-10 if lower else va<=bound+1e-10
        ib=vb>=bound-1e-10 if lower else vb<=bound+1e-10
        if ia:result.append(a)
        if ia!=ib:
            fraction=(bound-va)/(vb-va)
            result.append((a[0].lerp(b[0],fraction),a[1].lerp(b[1],fraction)))
    return result


def import_fitted(profile,rig,source_folder,texture_folder,*,prefix):
    source=read_source(source_folder);texture_folder=Path(texture_folder).resolve()
    texture_report=json.loads((texture_folder/'textures.json').read_text());materials=[];lookup={}
    for tile in texture_report['tiles']:
        image=bpy.data.images.load(str(texture_folder/tile['file']),check_existing=False)
        image.colorspace_settings.name='sRGB';image.alpha_mode='STRAIGHT';image.pack()
        mat=bpy.data.materials.new(prefix+'_'+tile['file']);mat.use_nodes=True
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest';tex.extension='EXTEND'
        bsdf=mat.node_tree.nodes['Principled BSDF'];bsdf.inputs['Roughness'].default_value=1
        mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
        if tile['binary_alpha']:mat.node_tree.links.new(tex.outputs['Alpha'],bsdf.inputs['Alpha'])
        lookup[tile['file']]=len(materials);materials.append(mat)
    fit=fitting(rig,source);conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    local={j['name']:w.inverted()@conversion for j,w in zip(profile['joints'],runtime_world_matrices(profile))}
    points=[];faces=[];owners=[];face_uv=[];material_ids=[];source_ids=[];drops=[];covered=set()
    for face_id,face in enumerate(source['faces']):
        name=owner(face,source)
        original=[(fit(name,source['vertices'][vi]),Vector(source['uvs'][ui])) for vi,ui in face['corners']]
        for tile in texture_report['tiles']:
            if tile['material']!=face['material']:continue
            w,h=tile['source_size'];nw,nh=tile['native_size'];lo=1-tile['bottom']/h;hi=1-tile['top']/h
            poly=clip(clip(original,lo,True),hi,False)
            for i in range(1,len(poly)-1):
                triangle=[poly[0],poly[i],poly[i+1]]
                packed=[Vector(tuple(round(v) for v in local[name]@p)) for p,uv in triangle]
                if (packed[1]-packed[0]).cross(packed[2]-packed[0]).length_squared==0:
                    drops.append(face_id);continue
                start=len(points);points.extend(tuple(p) for p,uv in triangle);owners.extend([name]*3)
                faces.append((start,start+1,start+2));source_ids.append(face_id);covered.add(face_id)
                face_uv.append([(uv.x*w/nw,(uv.y*h-(h-tile['bottom']))/nh) for p,uv in triangle])
                material_ids.append(lookup[tile['file']])
    mesh=bpy.data.meshes.new(prefix+'_actual_MK4_geometry');mesh.from_pydata(points,[],faces);mesh.update()
    for mat in materials:mesh.materials.append(mat)
    uv_layer=mesh.uv_layers.new(name=prefix+'_source_UV')
    for poly,uv,mat in zip(mesh.polygons,face_uv,material_ids):
        poly.material_index=mat
        for loop,value in zip(poly.loop_indices,uv):uv_layer.data[loop].uv=value
    obj=bpy.data.objects.new(prefix+'_actual_MK4_fitted',mesh);bpy.context.collection.objects.link(obj)
    for name in sorted(set(owners)):
        obj.vertex_groups.new(name=name).add([i for i,o in enumerate(owners) if o==name],1,'REPLACE')
    modifier=obj.modifiers.new(prefix+'_native_rigid_skin','ARMATURE');modifier.object=rig;modifier.use_deform_preserve_volume=False
    attr=mesh.attributes.new('mk4_source_face','INT','FACE')
    for item,face_id in zip(attr.data,source_ids):item.value=face_id
    obj['source']='MK4 N64 Scorpion user-selected original mesh; BillyGaming964'
    report=dict(source_vertices=len(source['vertices']),source_triangles=len(source['faces']),native_triangles=len(faces),
        original_triangles_covered=len(covered),missing_original_faces=sorted(set(range(len(source['faces'])))-covered),
        quantized_uv_slivers_dropped=len(drops),original_parts=dict(Counter(f['part'] for f in source['faces'])),
        material_count=len(source['maps']),native_tile_count=len(materials),width_scale=WIDTH,source_markers=MARKERS,
        geometry='Actual source geometry; UV row clipping only, no decimation or primitive body replacement',
        original_rig_available=False)
    return obj,report
