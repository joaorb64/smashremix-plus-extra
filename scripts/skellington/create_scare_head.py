"""Author a separate Fright skull expression, preserving normal/held geometry.

One-time Blender operation; save a fresh candidate. The game still selects a
static rigid display. No face bones, shape keys or shared texture edits are added.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.rig import runtime_world_matrices
from scripts.skellington_humanoid.export_model import export_model


def fingerprint_geometry(obj):
    data = bytearray()
    for vertex in obj.data.vertices:
        data.extend(struct.pack('>3f', *vertex.co))
        for group in vertex.groups:
            data.extend(struct.pack('>If', group.group, group.weight))
    for polygon in obj.data.polygons:
        data.extend(struct.pack('>II', polygon.material_index, len(polygon.vertices)))
        data.extend(struct.pack('>'+'I'*len(polygon.vertices), *polygon.vertices))
    for layer in obj.data.uv_layers:
        for loop in layer.data:
            data.extend(struct.pack('>2f', *loop.uv))
    return hashlib.sha256(data).hexdigest()


def fingerprint_actions():
    result = {}
    for action in bpy.data.actions:
        curves = list(action.fcurves) if action.is_action_legacy else [
            curve for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for curve in bag.fcurves]
        value = [(curve.data_path, curve.array_index,
                  [(tuple(key.co), tuple(key.handle_left), tuple(key.handle_right), key.interpolation)
                   for key in curve.keyframe_points]) for curve in curves]
        value.append([(marker.name, marker.frame) for marker in action.pose_markers])
        result[action.name] = hashlib.sha256(repr(value).encode()).hexdigest()
    return result


def material(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    surface = mat.node_tree.nodes.get('Principled BSDF')
    surface.inputs['Base Color'].default_value = (*rgb, 1)
    surface.inputs['Roughness'].default_value = 1
    return mat


def fingerprint_images():
    return {image.name:hashlib.sha256(image.packed_file.data).hexdigest()
            for image in bpy.data.images if image.packed_file}


def fingerprint_materials():
    result={}
    for mat in bpy.data.materials:
        values=[]
        if mat.node_tree:
            for node in mat.node_tree.nodes:
                values.append((node.name,node.type))
                for socket in node.inputs:
                    value=getattr(socket,'default_value',None)
                    if hasattr(value,'__iter__') and not isinstance(value,str):value=tuple(value)
                    values.append((socket.name,str(value)))
                if node.type=='TEX_IMAGE':values.append(('image',node.image.name))
            values.append([(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name)
                           for l in mat.node_tree.links])
        result[mat.name]=hashlib.sha256(repr(values).encode()).hexdigest()
    return result


def create_expression(rig, obj, profile):
    """Keep the source back/cranium silhouette and replace only the front face."""
    origin = rig.data.bones['head'].matrix_local.translation.copy()
    old = obj.data
    vertices, faces, uvs, materials = [], [], [], []
    mats = list(old.materials)
    uv_layer = old.uv_layers.active
    # Source bone and shader assets are never edited. Keep the original skull's
    # posterior and temples, with a small overlap under the newly sculpted face.
    kept = 0
    for polygon in old.polygons:
        points = [old.vertices[i].co-origin for i in polygon.vertices]
        if sum(p.y for p in points)/3 < -.115:
            continue
        start = len(vertices)
        vertices.extend(tuple(p) for p in points)
        faces.append(tuple(range(start, start+3)))
        uvs.append([tuple(uv_layer.data[i].uv) for i in polygon.loop_indices])
        materials.append(polygon.material_index)
        kept += 1

    palette = [(.86,.84,.76), (.74,.72,.65), (.62,.60,.55), (.48,.47,.43),
               (.30,.29,.27), (.012,.009,.012), (.92,.90,.80)]
    base = len(mats)
    mats.extend(material('SkellingtonScare_'+name, rgb) for name,rgb in zip(
        ('BoneLight','Bone','BoneMid','BoneShadow','SocketRim','MouthDark','Teeth'), palette))

    def add_triangle(points, color, orient=None):
        points = [Vector(p) for p in points]
        normal = (points[1]-points[0]).cross(points[2]-points[0])
        if normal.length_squared < 1e-13:
            return
        if orient is not None and normal.dot(Vector(orient)) < 0:
            points[1], points[2] = points[2], points[1]
        start = len(vertices)
        vertices.extend(tuple(p) for p in points)
        faces.append((start,start+1,start+2))
        uvs.append([(.5,.5)]*3)
        materials.append(base+color)

    def front_y(x,z):
        # The face is fitted to the source's enlarged cranium envelope.
        t = 1-(x/.251)**2-((z-.214)/.253)**2
        return -.115-.255*math.sqrt(max(.015,t))

    def clip_face(polygon, a, b, inside):
        """Clip in facial X/Z while interpolating depth on the source triangle."""
        result=[]
        def distance(p):return (b[0]-a[0])*(p.z-a[1])-(b[1]-a[1])*(p.x-a[0])
        for p,q in zip(polygon,polygon[1:]+polygon[:1]):
            dp,dq=distance(p),distance(q)
            ip=dp>=-1e-9 if inside else dp<=1e-9
            iq=dq>=-1e-9 if inside else dq<=1e-9
            if ip:result.append(p)
            if ip!=iq:result.append(p.lerp(q,dp/(dp-dq)))
        return result

    eye=[(.038,.303),(.204,.363),(.188,.311),(.064,.270)]
    mouth_cz,rx,rz=.102,.183,.145
    cutouts=[[(rx*math.cos(2*math.pi*i/24),mouth_cz+rz*math.sin(2*math.pi*i/24)) for i in range(24)]]
    for side in (-1,1):cutouts.append([(side*x,z) for x,z in eye])
    for hole in cutouts:
        area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(hole,hole[1:]+hole[:1]))
        if area<0:hole.reverse()

    def add_face_shell(points,color,outward):
        fragments=[list(points)]
        for hole in cutouts:
            next_fragments=[]
            for polygon in fragments:
                # A polygon wholly outside one half-plane cannot intersect the
                # convex opening; leave it intact rather than tessellating it.
                if any(all((b[0]-a[0])*(p.z-a[1])-(b[1]-a[1])*(p.x-a[0]) < -1e-8
                           for p in polygon) for a,b in zip(hole,hole[1:]+hole[:1])):
                    next_fragments.append(polygon)
                    continue
                remainder=polygon
                for a,b in zip(hole,hole[1:]+hole[:1]):
                    if len(remainder)<3:break
                    outside=clip_face(remainder,a,b,False)
                    if len(outside)>=3:next_fragments.append(outside)
                    remainder=clip_face(remainder,a,b,True)
            fragments=next_fragments
        for polygon in fragments:
            for i in range(1,len(polygon)-1):add_triangle((polygon[0],polygon[i],polygon[i+1]),color,outward)

    # Elliptical front hemisphere. It preserves the source skull outline while
    # replacing its smile/round eyes with independent untextured facial geometry.
    rings = []
    segments = 24
    for row in range(7):
        depth = row/6
        radius = math.sqrt(max(0,1-depth*depth))
        rings.append([Vector((.251*radius*math.cos(2*math.pi*i/segments),
                              -.115-.255*depth,
                              .214+.253*radius*math.sin(2*math.pi*i/segments)))
                      for i in range(segments)])
    light = Vector((-.3,-.6,.8)).normalized()
    center = Vector((0,-.115,.214))
    for row in range(6):
        for i in range(segments):
            j=(i+1)%segments
            for points in ((rings[row][i],rings[row+1][i],rings[row+1][j]),
                           (rings[row][i],rings[row+1][j],rings[row][j])):
                outward=sum(points,Vector())/3-center
                shade=outward.normalized().dot(light)
                color=0 if shade>.6 else (1 if shade>.2 else (2 if shade>-.3 else 3))
                add_face_shell(points,color,outward)

    def patch(points, color, lift=.012):
        surface=[Vector((x,front_y(x,z)-lift,z)) for x,z in points]
        middle=sum(surface,Vector())/len(surface)
        for a,b in zip(surface,surface[1:]+surface[:1]):
            add_triangle((middle,a,b),color,(0,-1,0))

    # Angry eyes slope downward toward the bridge, bounded by bony brows.
    for side in (-1,1):
        patch([(side*x,z) for x,z in eye],5,.016)
        inner=Vector((side*.035,front_y(side*.035,.309)-.025,.309))
        outer=Vector((side*.211,front_y(side*.211,.372)-.020,.372))
        raised_inner=inner+Vector((0,-.030,.026))
        raised_outer=outer+Vector((0,-.020,.023))
        add_triangle((inner,outer,raised_outer),3,(0,-1,0))
        add_triangle((inner,raised_outer,raised_inner),1,(0,-1,0))
        add_triangle((raised_inner,raised_outer,raised_outer+Vector((0,.025,.016))),0,(0,-1,1))
        add_triangle((raised_inner,raised_outer+Vector((0,.025,.016)),raised_inner+Vector((0,.025,.016))),0,(0,-1,1))
        # A faint lower socket ridge gives the narrowed opening depth in profile.
        a=(side*.064,.264); b=(side*.188,.304)
        patch([a,b,(b[0],b[1]-.012),(a[0],a[1]-.012)],2,.019)

    # Triangular nasal cavity and a short raised bridge maintain the skull read.
    patch([(-.030,.270),(.030,.270),(.017,.225),(-.017,.225)],5,.022)
    add_triangle(((-.033,front_y(-.033,.272)-.018,.272),
                  (0,-.399,.282),(.033,front_y(.033,.272)-.018,.272)),1,(0,-1,.2))

    # Wide, open mouth, a bony jaw rim and deliberately uneven pointed teeth.
    inner=[];outer=[]
    for i in range(24):
        angle=2*math.pi*i/24
        x,z=rx*math.cos(angle),mouth_cz+rz*math.sin(angle)
        inner.append(Vector((x,front_y(x,z)-.016,z)))
        xo,zo=(rx+.022)*math.cos(angle),mouth_cz+(rz+.016)*math.sin(angle)
        outer.append(Vector((xo,front_y(xo,zo)-.019,zo)))
    middle=Vector((0,front_y(0,mouth_cz)-.026,mouth_cz))
    for i in range(24):
        j=(i+1)%24
        add_triangle((middle,inner[i],inner[j]),5,(0,-1,0))
        color=0 if i<12 else 2
        add_triangle((inner[i],outer[i],outer[j]),color,(0,-1,0))
        add_triangle((inner[i],outer[j],inner[j]),color,(0,-1,0))

    for upper,count in ((True,8),(False,7)):
        for i in range(count):
            x=-.151+.302*i/(count-1)
            boundary=rz*math.sqrt(max(.03,1-(x/rx)**2))
            z=mouth_cz+(boundary-.009)*(1 if upper else -1)
            length=.032+.011*((i*3)%4)/3
            tip=z-length if upper else z+length
            width=.025 if upper else .024
            points=[Vector((x-width/2,front_y(x-width/2,z)-.033,z)),
                    Vector((x+width/2,front_y(x+width/2,z)-.033,z)),
                    Vector((x+.004*math.sin(i),front_y(x,tip)-.037,tip))]
            add_triangle(points,6,(0,-1,0))
            back=[p+Vector((0,.014,0)) for p in points]
            add_triangle((points[0],back[0],points[2]),2,(-1,0,0))
            add_triangle((points[1],points[2],back[1]),0,(1,0,0))
            add_triangle((points[2],back[0],back[1]),2,(0,1,0))

    # Carry the cavity around both cheeks so a gaping mouth, rather than only
    # the front mask's teeth, reads in the two gameplay profile views.
    source_bvh=BVHTree.FromPolygons([v.co-origin for v in old.vertices],
                                  [tuple(p.vertices) for p in old.polygons],all_triangles=True)
    def cheek(side,y,z,lift=.012):
        hit=source_bvh.ray_cast(Vector((side*.7,y,z)),Vector((-side,0,0)),1.4)[0]
        t=1-((y+.115)/.277)**2-((z-.214)/.253)**2
        shell=.251*math.sqrt(max(.015,t))
        x=max(abs(hit.x) if hit else 0,shell)+lift
        return Vector((side*x,y,z))
    outline=[(-.315,.216),(-.19,.197),(-.045,.154),(.015,.116),
             (.006,.039),(-.12,-.008),(-.275,-.032),(-.345,.047)]
    cy=sum(p[0] for p in outline)/len(outline);cz=sum(p[1] for p in outline)/len(outline)
    for side in (-1,1):
        center=cheek(side,cy,cz)
        rings=[]
        for fraction in (.33,.66,1):
            rings.append([cheek(side,cy+(y-cy)*fraction,cz+(z-cz)*fraction) for y,z in outline])
        for i in range(len(outline)):
            j=(i+1)%len(outline)
            add_triangle((center,rings[0][i],rings[0][j]),5,(side,0,0))
            for r in range(2):
                add_triangle((rings[r][i],rings[r+1][i],rings[r+1][j]),5,(side,0,0))
                add_triangle((rings[r][i],rings[r+1][j],rings[r][j]),5,(side,0,0))
        for y in (-.255,-.165,-.075):
            z=.215-(y+.30)*.30
            a=cheek(side,y-.017,z,.023);b=cheek(side,y+.017,z-.009,.023)
            tip=cheek(side,y+.003,z-.055,.024)
            add_triangle((a,b,tip),6,(side,0,0))
        for y in (-.24,-.12):
            z=-.025+(y+.26)*.22
            a=cheek(side,y-.016,z,.023);b=cheek(side,y+.016,z+.007,.023)
            tip=cheek(side,y+.004,z+.043,.024)
            add_triangle((a,b,tip),6,(side,0,0))

    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    head=next(j for j in profile['joints'] if j['name']=='head')
    native=runtime_world_matrices(profile)[head['index']].inverted() @ conversion
    kept_faces=[];kept_uv=[];kept_mats=[];dropped=0;winding_dropped=0
    for face,uv,mat in zip(faces,uvs,materials):
        native_points=[native @ (Vector(vertices[i])+origin) for i in face]
        points=[tuple(round(v) for v in p) for p in native_points]
        a,b,c=(Vector(p) for p in points)
        quantized_normal=(b-a).cross(c-a)
        if quantized_normal.length_squared==0:
            dropped+=1
            continue
        a,b,c=native_points
        if (b-a).cross(c-a).dot(quantized_normal)<0:
            winding_dropped+=1
            continue
        kept_faces.append(face);kept_uv.append(uv);kept_mats.append(mat)
    mesh=bpy.data.meshes.new('SkellingtonScareHeadExpression')
    mesh.from_pydata([tuple(Vector(p)+origin) for p in vertices],[],kept_faces)
    mesh.update()
    for mat in mats:mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name='SkellingtonUV')
    for polygon,uv,mat in zip(mesh.polygons,kept_uv,kept_mats):
        polygon.material_index=mat
        for li,value in zip(polygon.loop_indices,uv):layer.data[li].uv=value
    obj.data=mesh
    obj.vertex_groups.clear()
    obj.vertex_groups.new(name='head').add(list(range(len(vertices))),1,'REPLACE')
    obj['scare_expression']='Angry sockets, brow ridges, open jagged-tooth jaw; original skull back retained'
    return dict(original_triangles=len(old.polygons),
                retained_original_back_triangles=sum(mat<base for mat in kept_mats),
                triangles=len(mesh.polygons),quantized_degenerates_removed=dropped,
                quantized_winding_reversals_removed=winding_dropped,
                new_materials=len(palette),new_texture_bytes=0,mesh_name=mesh.name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    parser.add_argument('--donor-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists() or args.output.resolve()==Path(bpy.data.filepath).resolve():
        raise FileExistsError('Write a new candidate; preserve authored source')
    source=Path(bpy.data.filepath)
    source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
    rig=bpy.data.objects['HumanoidRig'];obj=bpy.data.objects['SkellingtonScareHead']
    before_mesh={o.name:fingerprint_geometry(o) for o in bpy.data.objects if o.type=='MESH' and o!=obj}
    before_actions=fingerprint_actions()
    before_images=fingerprint_images()
    before_materials=fingerprint_materials()
    before_transforms={o.name:tuple(tuple(row) for row in o.matrix_world) for o in bpy.data.objects}
    before_rest={b.name:tuple(tuple(row) for row in b.matrix_local) for b in rig.data.bones}
    profile=load_profile()
    report=create_expression(rig,obj,profile)
    assert before_mesh=={o.name:fingerprint_geometry(o) for o in bpy.data.objects if o.type=='MESH' and o!=obj}
    assert before_actions==fingerprint_actions()
    assert before_images==fingerprint_images()
    after_materials=fingerprint_materials()
    assert all(after_materials.get(name)==value for name,value in before_materials.items())
    assert before_transforms=={o.name:tuple(tuple(row) for row in o.matrix_world) for o in bpy.data.objects}
    assert before_rest=={b.name:tuple(tuple(row) for row in b.matrix_local) for b in rig.data.bones}
    donor=args.donor_dir.resolve()
    _,model,model_report=export_model(profile,rig,(donor/'main.bin').read_bytes(),(donor/'character.bin').read_bytes())
    assert len(model)<=256000, f'Scare head exceeds model budget: {len(model)}'
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    report.update(model_bytes=len(model),working_headroom=256000-len(model),
                  source_sha256=source_sha,normal_and_held_meshes_unchanged=True,
                  actions_unchanged=True,rest_rig_unchanged=True,
                  images_unchanged=True,existing_materials_unchanged=True,object_transforms_unchanged=True,
                  original_mesh_fingerprints=before_mesh,original_action_fingerprints=before_actions,
                  original_material_fingerprints=before_materials,original_image_fingerprints=before_images,
                  candidate=str(args.output.resolve()),scare_bounds=model_report['variants']['scare_head']['bounds'])
    (args.evidence_dir/'scare-head-report.json').write_text(json.dumps(report,indent=2)+'\n')
    (args.evidence_dir/'model-report.json').write_text(json.dumps({k:v for k,v in model_report.items() if k!='packed_triangles'},indent=2)+'\n')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    assert hashlib.sha256(source.read_bytes()).hexdigest()==source_sha
    print(json.dumps({k:v for k,v in report.items() if not k.startswith('original_')}))


if __name__=='__main__':main()
