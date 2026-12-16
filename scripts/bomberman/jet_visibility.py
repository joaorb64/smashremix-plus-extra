"""Enlarge Bomberman's recovered Hero pods and their existing thrust-only exhaust."""
from collections import Counter
import hashlib
import struct

BASE = '0e3fef8820cc4f2fbe8828a932fb3ce30a92bdcb3b122a6c734e7dd9def41262'
R13 = '34da21fcfa311c36c73da29fd3299f97a358712ab3ffb332e3b2b64d54627afd'
PACK_VERTS = range(0x97e8, 0xae68, 16)  # 120 original source triangles
FIRE_VERTS = range(0xb3a0, 0xbe20, 16)  # 28 exhaust triangles per nozzle
COLORS = {0: (255, 234, 147), 1: (255, 92, 23)}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def position(point, exhaust=False):
    x, y, z = point
    scale = 1.42
    # Keep the front of the fitted pack near the torso. Scale the source rigidly.
    if not exhaust:
        return tuple(round(v) for v in (x*scale,y*scale+2,(z+20)*scale-28))
    distance = (-28-y)/30
    if not 0 <= distance <= 1 or not x:
        raise ValueError('Unexpected R11 exhaust vertex or vanished nozzle side')
    side = 1 if x>0 else -1
    return tuple(round(v) for v in (x*scale+side*12*distance,
                   -28*scale+2-70*distance,(z+20)*scale-28-21*distance))


def stage(raw):
    if sha(raw) != BASE or len(PACK_VERTS)!=360 or len(FIRE_VERTS)!=168:
        raise ValueError('The exact grounded R11/R12 Jet model is required')
    out = bytearray(raw)
    for vertices, exhaust in ((PACK_VERTS,False),(FIRE_VERTS,True)):
        for at in vertices:
            point = struct.unpack_from('>hhh',raw,at)
            struct.pack_into('>hhh',out,at,*position(point,exhaust))
            if exhaust:
                if point[1] not in (-28,-58):
                    raise ValueError('Unexpected exhaust ring height')
                struct.pack_into('>3B',out,at+12,*COLORS[int(point[1]==-58)])
    # The existing FC327E05 combiner multiplies shade by primitive. Consume
    # the vertex RGB directly on these 56 triangles; the following pod block
    # restores lighting, its own prim and the original Hero materials.
    if struct.unpack_from('>4I',raw,0xbe70) != (0xd9fdf9ff,0x20000,0xfa000000,0xffad27ff):
        raise ValueError('Unexpected thrust material setup')
    struct.pack_into('>I',out,0xbe74,0)
    struct.pack_into('>I',out,0xbe7c,0xffffffff)
    result = bytes(out)
    if sha(result) != R13:
        raise ValueError('Unexpected R13 prop or exhaust geometry')
    return result, dict(base_character_sha256=BASE, character_sha256=sha(result),
            origin='Original JetQuick Hero twin pods, installed textured 120-triangle geometry',
            source_prop_scale=1.42, pack_anchor_z=-20, mounted_anchor_z=-28,
            start_and_coast_variant=1, thrust_variant=2, thrust_ticks=[8,35],
            flame_source_triangles_per_side=28, flame_length_y=70, tip_splay_x=12, tip_splay_z=-21,
            nozzle_RGB=COLORS[0], tip_RGB=COLORS[1])


def apply_scene():
    """Apply the same source mesh edit to the active, already-open matched .blend."""
    import bpy
    from mathutils import Matrix, Vector
    # Original JetQuick source fit was baked in source-world coordinates.
    A = Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    joint = Matrix.Translation((0,110.5,0))
    changed = []
    seen = set()
    for detail in ('hi','lo'):
        for variant in (1,2):
            objects = [(f'part{variant}_{detail}_j02.001',False)]
            if variant == 2:
                objects.append((f'part2_{detail}_j02.002',True))
            for name, exhaust in objects:
                obj = bpy.data.objects[name]
                mesh = obj.data
                if len(mesh.polygons) != (56 if exhaust else 120):
                    raise ValueError(f'Unexpected source topology for {name}')
                changed.append(name)
                if mesh.as_pointer() in seen:
                    continue
                seen.add(mesh.as_pointer())
                local_to_joint = joint.inverted() @ A.inverted() @ obj.matrix_world
                joint_to_local = local_to_joint.inverted()
                colors = None
                if exhaust:
                    colors=mesh.color_attributes.get('Jet exhaust RGB')
                    if colors is None:
                        colors=mesh.color_attributes.new(name='Jet exhaust RGB',type='BYTE_COLOR',domain='POINT')
                for v in mesh.vertices:
                    old = tuple(round(n) for n in local_to_joint @ v.co)
                    v.co = joint_to_local @ Vector(position(old,exhaust))
                    if colors is not None:
                        if old[1] not in (-28,-58):
                            raise ValueError('Source exhaust rings differ from the packed baseline')
                        rgb=COLORS[int(old[1]==-58)]
                        colors.data[v.index].color_srgb=tuple(c/255 for c in rgb)+(1.,)
                mesh.update()
    # Store the visible source color ramp as emission as well as packed RGB.
    mat = bpy.data.materials['BomberJetExhaust']
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    attr = nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Jet exhaust RGB'
    emit = nodes.new('ShaderNodeEmission')
    links.new(attr.outputs['Color'], emit.inputs['Color'])
    out = next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    links.new(emit.outputs['Emission'], out.inputs['Surface'])
    return changed


def verify_scene(raw):
    """Verify the saved source geometry, vertex color and weighted attachment against the native File."""
    import bpy
    from mathutils import Matrix
    if sha(raw)!=R13:
        raise ValueError('Verify the final R13 character File')
    A = Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    joint = Matrix.Translation((0,110.5,0))
    rows=[]
    for detail in ('hi','lo'):
        for variant in (1,2):
            for exhaust in ((False,True) if variant==2 else (False,)):
                name=f'part{variant}_{detail}_j02.'+('002' if exhaust else '001')
                obj=bpy.data.objects[name]
                group=obj.vertex_groups.get('joint_02')
                if group is None or any(abs(group.weight(v.index)-1)>1e-5 for v in obj.data.vertices):
                    raise ValueError('Jet accessory lost its rigid torso attachment: '+name)
                matrix=joint.inverted() @ A.inverted() @ obj.matrix_world
                attr=obj.data.color_attributes.get('Jet exhaust RGB') if exhaust else None
                got=Counter()
                for poly in obj.data.polygons:
                    for index in poly.vertices:
                        xyz=tuple(round(val) for val in matrix @ obj.data.vertices[index].co)
                        rgb=tuple(round(c*255) for c in attr.data[index].color_srgb[:3]) if exhaust else ()
                        got[xyz,rgb]+=1
                want=Counter((struct.unpack_from('>3h',raw,at),tuple(raw[at+12:at+15]) if exhaust else ())
                             for at in (FIRE_VERTS if exhaust else PACK_VERTS))
                if got!=want:
                    raise ValueError(f'Saved Jet mesh does not match the native vertex cloud for {name}: '
                                     f'{list((got-want).items())[:3]} vs {list((want-got).items())[:3]}')
                rows.append(dict(object=name, matched_corners=sum(got.values()), joint=2))
    return rows
