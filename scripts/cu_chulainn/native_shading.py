"""Cu-owned, explicit native per-vertex color extension; shared defaults exact.

The native unlit serializer already stores RGBA at each vertex. This adapter
retains its format/relocations/geometry checks, supplies those bytes from the
authored CuVertexRGBA corner attribute, and explicitly enables smooth mode.
Uncolored input takes the
unchanged shared path. Other characters never import this module.
"""
import hashlib
import math
import struct
from scripts.blitz_humanoid.model import build_model as flat_build_model
from scripts.blitz_humanoid.profile import target

ATTRIBUTE='CuVertexRGBA'
# F3DEX2 SDK gbi.h: https://n64decomp.github.io/mk64/gbi_8h_source.html
SMOOTH_FLAG=0x00200000


def collect_triangles(profile,rig):
    import bpy
    from scripts.blitz_humanoid.export_model import collect_triangles as flat_collect
    meshes=sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:(bool(o.get('blitz_role')),o.name))
    originals=[];temporary=[]
    try:
        for obj in meshes:
            if not obj.get('cu_native_vertex_colors'):continue
            attribute=obj.data.color_attributes.get(ATTRIBUTE)
            if attribute is None or attribute.domain!='CORNER' or len(attribute.data)!=len(obj.data.loops):
                raise ValueError('Explicit Cu corner color attribute required: '+obj.name)
            for i,material in enumerate(list(obj.data.materials)):
                nodes=list(material.node_tree.nodes);links=list(material.node_tree.links)
                colors=[n for n in nodes if n.type=='VERTEX_COLOR'];surfaces=[n for n in nodes if n.type=='BSDF_PRINCIPLED'];outputs=[n for n in nodes if n.type=='OUTPUT_MATERIAL']
                if len(nodes)!=3 or len(links)!=2 or len(colors)!=1 or len(surfaces)!=1 or len(outputs)!=1 or colors[0].layer_name!=ATTRIBUTE or any(n.mute for n in nodes):
                    raise ValueError('Cu color material must be one exact named-attribute surface')
                expected={(colors[0].outputs['Color'],surfaces[0].inputs['Base Color']),(surfaces[0].outputs['BSDF'],outputs[0].inputs['Surface'])}
                if {(link.from_socket,link.to_socket) for link in links}!=expected:
                    raise ValueError('Unsupported Cu material links')
                copy=material.copy();temporary.append(copy)
                copy.node_tree.nodes.remove(next(n for n in copy.node_tree.nodes if n.type=='VERTEX_COLOR'))
                originals.append((obj,i,material));obj.data.materials[i]=copy
        triangles=flat_collect(profile,rig)
    finally:
        for obj,i,material in originals:obj.data.materials[i]=material
        for material in temporary:bpy.data.materials.remove(material)
    cursor=0
    for obj in meshes:
        attribute=obj.data.color_attributes.get(ATTRIBUTE) if obj.get('cu_native_vertex_colors') else None
        for polygon in obj.data.polygons:
            if attribute:
                colors=[]
                for loop in polygon.loop_indices:
                    value=attribute.data[loop].color
                    if any(not math.isfinite(v) or not 0<=v<=1 for v in value) or abs(value[3]-1)>1e-6:
                        raise ValueError('Native Cu color must contain finite opaque RGBA')
                    colors.append(tuple(round(v*255) for v in value))
                triangles[cursor]['vertex_colors']=colors
            cursor+=1
    if cursor!=len(triangles):raise ValueError('Cu corner attribution differs from strict source collector')
    return triangles


def build_model(profile,native_main,native_model,triangles):
    main,model,report=flat_build_model(profile,native_main,native_model,triangles)
    if not any('vertex_colors' in t for t in triangles):return main,model,report
    mapping={}
    for triangle in triangles:
        colors=triangle.get('vertex_colors',[triangle['color']]*3)
        if len(colors)!=3:raise ValueError('Three native corner colors required')
        for point,color in zip(triangle['vertices'],colors):
            if len(color)!=4 or any(type(v)!=int or not 0<=v<=255 for v in color):raise ValueError('Native corner color byte overflow')
            if color[3]!=255:raise ValueError('Native Cu corner colors must remain opaque')
            key=(triangle['joint'],tuple(round(v) for v in point),tuple(triangle['color']));value=tuple(color)
            if key in mapping and mapping[key]!=value:raise ValueError('Conflicting corner shades at an actual shared packed vertex')
            mapping[key]=value
    data=bytearray(model);patched=set();smooth_joints=set()
    colored_joints={t['joint'] for t in triangles if 'vertex_colors' in t}
    for owner,display in report['display_offsets'].items():
        pc=display;commands=0
        while True:
            a,b=struct.unpack_from('>II',model,pc);op=a>>24;commands+=1
            if commands>50000:raise ValueError('Unbounded Cu actor display')
            if op==0xdf:break
            if owner in colored_joints and a==0xd9fdffff and b==5:
                struct.pack_into('>I',data,pc+4,b|SMOOTH_FLAG);smooth_joints.add(owner)
            if op==1:
                count=(a>>12)&255;start=target(model,pc+4)
                for index in range(count):
                    address=start+index*16;position=struct.unpack_from('>hhh',model,address);color=tuple(model[address+12:address+16])
                    key=(owner,position,color)
                    if key not in mapping:raise ValueError('Native Cu vertex is absent from source corner proof')
                    data[address+12:address+16]=bytes(mapping[key]);patched.add(address)
            pc+=8
    if smooth_joints!=colored_joints:raise ValueError('Every Cu colored joint must explicitly initialize native smooth shading')
    for triangle in report['packed_triangles']:
        triangle['vertex_colors']=[mapping[(triangle['joint'],tuple(p),tuple(triangle['color']))] for p in triangle['vertices']]
    report.update(character_sha256=hashlib.sha256(data).hexdigest(),native_vertex_color_attribute=ATTRIBUTE,
        actual_native_vertex_color_records=len(patched),native_color_contract='authored opaque corner RGBA; exact native vertex-byte substitution')
    report['explicit_smooth_geometry_joints']=sorted(smooth_joints)
    return main,bytes(data),report
