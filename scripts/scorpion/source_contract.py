"""Scorpion-owned durable source identities; no other fighter's defaults."""
import hashlib
import json
from pathlib import Path
import struct

PACKAGE=Path(__file__).resolve().parents[2]/'extra_characters/Scorpion'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def content_sha(path):
    p=Path(path);data=p.read_bytes()
    if p.suffix.lower() in {'.asm','.json','.txt','.yaml','.yml','.md'}:data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()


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
    materials={};material_properties={}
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
        node_properties=[]
        if material.node_tree:
            for node in material.node_tree.nodes:
                parameters={name:getattr(node,name) for name in ('blend_type','operation','interpolation','extension','projection','vector_type','space','uv_map') if hasattr(node,name)}
                image=getattr(node,'image',None)
                node_properties.append(dict(name=node.name,type=node.type,parameters=parameters,
                    image=None if image is None else dict(name=image.name,colorspace=image.colorspace_settings.name,alpha_mode=image.alpha_mode,
                        packed_sha256=hashlib.sha256(image.packed_file.data).hexdigest() if image.packed_file else None)))
        material_properties[material.name]=digest(dict(use_nodes=material.use_nodes,diffuse_rgba=list(material.diffuse_color),
            viewport_roughness=getattr(material,'roughness',None),viewport_metallic=getattr(material,'metallic',None),
            use_backface_culling=material.use_backface_culling,surface_render_method=getattr(material,'surface_render_method',None),
            legacy_node_fields_hash=materials[material.name],node_properties=node_properties))
    return dict(meshes=meshes,materials=materials,material_properties=material_properties,
        bones=digest([(b.name,b.parent.name if b.parent else None,[tuple(r) for r in b.matrix_local]) for b in rig.data.bones]),
        rig_transform=[list(r) for r in rig.matrix_world],rotation_modes={b.name:b.rotation_mode for b in rig.pose.bones},
        packed_images={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file})


def assert_preserved(expected):
    actual=scene_fingerprint()
    if 'material_properties' not in expected:raise ValueError('Original nodeless RGBA/node properties require a refreshed source snapshot')
    for key in ('meshes','materials','material_properties','packed_images'):
        if any(actual[key].get(n)!=v for n,v in expected[key].items()):raise ValueError('Original source '+key+' changed')
    for key in ('bones','rig_transform','rotation_modes'):
        if actual[key]!=expected[key]:raise ValueError('Original source '+key+' changed')


def display_triangles(data,display):
    """Actual F3DEX2 display triangles; retained texture commands do not move Vtx."""
    cache={};triangles=[];active=set()
    def walk(start):
        if start in active:raise ValueError('Recursive native display list')
        active.add(start)
        for address in range(start,len(data)-7,8):
            first,second=struct.unpack_from('>II',data,address);opcode=first>>24
            if opcode==1:
                count=first>>12&255;index=(first>>1&127)-count;offset=(second&65535)*4
                if not 0<count<=30 or index<0 or offset+count*16>len(data):raise ValueError('Native Vtx batch outside real resource')
                for i in range(count):cache[index+i]=struct.unpack_from('>hhhHhhBBBB',data,offset+i*16)
            elif opcode in (5,6):
                for word in ((first,second) if opcode==6 else (first,)):
                    ids=[(word>>shift&255)//2 for shift in (16,8,0)]
                    if any(i not in cache for i in ids):raise ValueError('Native triangle outside loaded cache')
                    triangles.append([cache[i] for i in ids])
            elif opcode==0xDE:
                walk((second&65535)*4)
                if first>>16&255:active.remove(start);return
            elif opcode==0xDF:active.remove(start);return
            elif opcode in (0xDA,0xD8):raise ValueError('Unexpected matrix operation in rigid body display')
        raise ValueError('Unterminated real native display')
    walk(display);return triangles
