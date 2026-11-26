"""Mises-owned source preservation and actual native book surface helpers."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/Mises'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


TEXT_SUFFIXES={'.asm','.json','.txt','.yaml','.yml','.md'}


def content_bytes(path):
    path=Path(path);data=path.read_bytes()
    return data.replace(b'\r\n',b'\n') if path.suffix.lower() in TEXT_SUFFIXES else data


def content_sha(path):return hashlib.sha256(content_bytes(path)).hexdigest()


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def curves(action):
    if action.is_action_legacy:return list(action.fcurves)
    return [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def action_fingerprint(action):
    return digest(dict(curves=[(c.data_path,c.array_index,c.extrapolation,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),
        k.interpolation,k.handle_left_type,k.handle_right_type) for k in c.keyframe_points]) for c in curves(action)],
        markers=[(m.name,m.frame) for m in action.pose_markers],frame_range=tuple(action.frame_range),fake_user=action.use_fake_user))


def scene_fingerprint():
    import bpy
    rig=bpy.data.objects['HumanoidRig'];meshes={}
    for obj in bpy.data.objects:
        if obj.type!='MESH':continue
        meshes[obj.name]=digest(dict(matrix=[tuple(v) for v in obj.matrix_world],vertices=[(tuple(v.co),[(g.group,g.weight) for g in v.groups]) for v in obj.data.vertices],
            faces=[(tuple(p.vertices),p.material_index,p.use_smooth) for p in obj.data.polygons],materials=[m.name for m in obj.data.materials],
            uv=[(u.name,[tuple(v.uv) for v in u.data]) for u in obj.data.uv_layers],groups=[g.name for g in obj.vertex_groups],
            modifiers=[(m.type,m.object.name if m.type=='ARMATURE' and m.object else None,m.show_render,m.show_viewport) for m in obj.modifiers]))
    materials={}
    for material in bpy.data.materials:
        fields=[]
        if material.node_tree:
            for node in material.node_tree.nodes:
                fields.append((node.name,node.type))
                for socket in node.inputs:
                    value=getattr(socket,'default_value',None)
                    if hasattr(value,'__iter__') and not isinstance(value,str):value=tuple(value)
                    fields.append((socket.name,str(value)))
            fields.append([(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in material.node_tree.links])
        materials[material.name]=digest(fields)
    return dict(meshes=meshes,materials=materials,
        bones=digest([(b.name,b.parent.name if b.parent else None,[tuple(r) for r in b.matrix_local]) for b in rig.data.bones]),
        rig_transform=[list(r) for r in rig.matrix_world],rotation_modes={b.name:b.rotation_mode for b in rig.pose.bones},
        packed_images={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file})


def display_triangles(data,display):
    cache=[];triangles=[]
    for address in range(display,len(data)-7,8):
        first,second=struct.unpack_from('>II',data,address);opcode=first>>24
        if opcode==1:
            count=first>>12&255;start=(second&65535)*4
            if not 0<count<=30 or start+count*16>len(data):raise ValueError('Book native vertex batch out of range')
            cache=[struct.unpack_from('>hhhHhhBBBB',data,start+i*16) for i in range(count)]
        elif opcode in (5,6):
            for word in ((first,second) if opcode==6 else (first,)):
                ids=[(word>>shift&255)//2 for shift in (16,8,0)]
                if any(i>=len(cache) for i in ids):raise ValueError('Native book triangle outside loaded cache')
                triangles.append([cache[i] for i in ids])
        elif opcode==0xdf:return triangles
        elif opcode==0xde:raise ValueError('Unexpected nested display in original native book hand')
    raise ValueError('Native hand display has no terminator')


def actual_book_contract(profile,model):
    """Attribute real source book faces to real emitted native hand triangles."""
    import bpy
    from mathutils import Matrix
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    book=bpy.data.objects['MisesVisualBook'];rig=bpy.data.objects['HumanoidRig']
    joint=next(j for j in profile['joints'] if j['name']=='hand.L');world=runtime_world_matrices(profile)[joint['index']]
    transform=world.inverted()@Matrix(profile['authoring_to_runtime']).to_4x4();expected=[]
    for polygon in book.data.polygons:
        if len(polygon.vertices)!=3:raise ValueError('Source book is not triangulated')
        color=book.data.materials[polygon.material_index].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        rgba=tuple(round(v*255) for v in color);triangle=[]
        for index in polygon.vertices:
            vertex=book.data.vertices[index];owners=[(book.vertex_groups[g.group].name,g.weight) for g in vertex.groups if g.weight>0]
            if owners!=[('hand.L',1.)]:raise ValueError('Actual book lost its original left-hand ownership')
            triangle.append((*tuple(round(v) for v in transform@book.matrix_world@vertex.co),*rgba))
        expected.append(triangle)
    field=profile['descriptor']['high_offset']+joint['index']*44+4;display=(struct.unpack_from('>I',model,field)[0]&65535)*4
    actual=display_triangles(model,display);available=Counter(tuple(sorted((*v[:3],*v[6:]) for v in tri)) for tri in actual)
    for triangle in expected:
        key=tuple(sorted(triangle))
        if not available[key]:raise ValueError('An original book face is missing from actual native geometry')
        available[key]-=1
    points=sorted(set(v[:3] for triangle in expected for v in triangle));low=[min(v[i] for v in points) for i in range(3)];high=[max(v[i] for v in points) for i in range(3)]
    center=[round((a+b)/2) for a,b in zip(low,high)]
    raw_radius=max(__import__('math').dist(v,center) for v in points)
    default_size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    radius=__import__('math').ceil(raw_radius*default_size)+2
    return dict(source_object=book.name,source_triangles=len(expected),native_actual_faces_matched=len(expected),joint_index=joint['index'],engine_joint=joint['engine_id'],
        local_vertices=points,local_bounds=dict(min=low,max=high),hitbox_center=center,hitbox_radius=radius,
        radius_local_before_default_size=raw_radius,actual_default_size=default_size,default_size_baked_into_radius_once=True,
        center_remains_hand_local_for_full_native_joint_transform=True,
        actual_source_faces_in_native_display=True,geometry_sha256=sha(PACKAGE/'character.bin'))
