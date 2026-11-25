"""Author an original temporary masked-ninja source on the native Falcon rig.

This approximation is deliberately not represented as a ripped Mortal Kombat
model. A sourced replacement can replace the mesh while preserving the rig.
Run explicitly once; routine exports never recreate or save the source.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import create_rig, runtime_world_matrices

PACKAGE = ROOT / 'extra_characters/SubZero'
COLORS = [('NinjaBlack', (.025,.035,.055,1)), ('LinKueiBlue', (.025,.23,.67,1)),
          ('Skin', (.62,.40,.27,1)), ('IceEye', (.63,.88,1,1))]


def create_mesh(profile, rig):
    inverse = Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    positions = {j['name']: inverse @ w.translation for j,w in
                 zip(profile['joints'], runtime_world_matrices(profile))}
    vertices, faces, owners, materials = [], [], [], []

    def add(owner, points, triangles, material):
        start = len(vertices)
        vertices.extend(tuple(p) for p in points)
        owners.extend([owner]*len(points))
        faces.extend(tuple(start+i for i in face) for face in triangles)
        materials.extend([material]*len(triangles))

    def box(owner, center, radii, material):
        center = Vector(center)
        points = [center+Vector((x*radii[0],y*radii[1],z*radii[2]))
                  for x,y,z in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        add(owner, points, ((0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
                            (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)),material)

    def ellipsoid(owner, center, radii, material, sides=8, rings=4):
        points, rows, tris = [], [], []
        for r in range(rings+1):
            phi = -math.pi/2 + math.pi*r/rings
            row=[]
            for n in range(1 if r in (0,rings) else sides):
                theta=2*math.pi*n/sides
                row.append(len(points))
                points.append(Vector(center)+Vector((radii[0]*math.cos(phi)*math.cos(theta),
                    radii[1]*math.cos(phi)*math.sin(theta),radii[2]*math.sin(phi))))
            rows.append(row)
        for low,high in zip(rows,rows[1:]):
            for n in range(sides):
                nxt=(n+1)%sides
                if len(low)==1: tris.append((low[0],high[nxt],high[n]))
                elif len(high)==1: tris.append((low[n],low[nxt],high[0]))
                else: tris.extend(((low[n],low[nxt],high[nxt]),(low[n],high[nxt],high[n])))
        add(owner,points,tris,material)

    def limb(owner, a, b, ra, rb, material, sides=8):
        a,b=Vector(a),Vector(b)
        rotation=(b-a).to_track_quat('Z','Y')
        points=[]
        for origin,radius in ((a,ra),(b,rb)):
            points.extend(origin+rotation@Vector((radius*math.cos(2*math.pi*n/sides),
                         radius*math.sin(2*math.pi*n/sides),0)) for n in range(sides))
        points.extend((a,b))
        triangles=[]
        for n in range(sides):
            nxt=(n+1)%sides
            triangles.extend(((n,nxt,nxt+sides),(n,nxt+sides,n+sides),
                              (2*sides,nxt,n),(2*sides+1,n+sides,nxt+sides)))
        add(owner,points,triangles,material)

    pelvis,neck=positions['pelvis'],positions['neck']
    ellipsoid('pelvis',pelvis+Vector((0,0,-.10)),(.195,.125,.17),0)
    chest=(pelvis+neck)/2+Vector((0,.015,.025))
    ellipsoid('spine',chest,(.25,.135,.235),0)
    # Split blue sleeveless vest, sash and two hanging cloth panels.
    for side in (-1,1):
        box('spine',chest+Vector((side*.105,-.112,.02)),(.065,.028,.23),1)
        box('pelvis',pelvis+Vector((side*.08,-.13,-.22)),(.06,.018,.13),1)
    box('pelvis',pelvis+Vector((0,-.005,-.065)),(.205,.14,.042),1)
    limb('neck',positions['neck'],positions['head'],.07,.065,0)
    head=positions['head']+Vector((0,0,.105))
    ellipsoid('head',head,(.125,.12,.175),0)
    box('head',head+Vector((0,-.108,.045)),(.088,.021,.035),2)
    box('head',head+Vector((0,-.123,-.031)),(.092,.028,.048),1)
    for side in (-1,1):
        box('head',head+Vector((side*.039,-.133,.045)),(.018,.007,.007),3)
    for side in ('L','R'):
        p=lambda name:positions[f'{name}.{side}']
        limb(f'upper_arm.{side}',p('upper_arm'),p('forearm'),.092,.068,2)
        limb(f'forearm.{side}',p('forearm'),p('hand'),.068,.05,0)
        direction=(p('hand')-p('forearm')).normalized()
        center=p('hand')-direction*.11
        limb(f'forearm.{side}',center-direction*.065,center+direction*.075,.077,.061,1)
        ellipsoid(f'hand.{side}',p('hand')+direction*.04,(.06,.055,.073),0)
        limb(f'thigh.{side}',p('thigh'),p('shin'),.105,.075,0)
        limb(f'shin.{side}',p('shin'),p('foot'),.077,.054,0)
        limb(f'shin.{side}',p('shin')+Vector((0,-.035,-.075)),
             p('foot')+Vector((0,-.035,.075)),.075,.061,1)
        ellipsoid(f'foot.{side}',p('foot')+Vector((0,-.07,-.015)),(.075,.14,.065),0)
    mesh=bpy.data.meshes.new('SubZeroOriginalProxyGeometry')
    mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new('SubZeroOriginalProxy',mesh)
    bpy.context.collection.objects.link(obj)
    for name,color in COLORS:
        material=bpy.data.materials.new(name);material.use_nodes=True
        material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=color
        material.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
        mesh.materials.append(material)
    for face,material in zip(mesh.polygons,materials):face.material_index=material
    for name in sorted(set(owners)):
        group=obj.vertex_groups.new(name=name)
        group.add([i for i,o in enumerate(owners) if o==name],1,'REPLACE')
    mod=obj.modifiers.new('Native rigid skeleton','ARMATURE');mod.object=rig
    obj['source_kind']='original temporary Sub-Zero approximation, not a game rip'
    return obj


def idle(rig):
    rig.animation_data_create()
    action=bpy.data.actions.new('SUBZERO_IDLE');action.use_fake_user=True
    rig.animation_data.action=action
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    for frame,breath in ((0,0),(30,.006),(60,0)):
        rig.pose.bones['pelvis'].location=(0,0,breath)
        rig.pose.bones['pelvis'].keyframe_insert('location',frame=frame)
    return action


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=PACKAGE/'subzero.blend')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError('Preserve the authored source; choose a fresh candidate')
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    profile=load_profile(PACKAGE/'profile.json');rig=create_rig(profile)
    mesh=create_mesh(profile,rig);idle(rig)
    scene=bpy.context.scene;scene.render.fps=60;scene.frame_start=0;scene.frame_end=60
    scene.frame_set(0);scene['character']='Sub-Zero';scene['source_status']='original temporary approximation'
    bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    print(json.dumps(dict(source=str(args.output),triangles=len(mesh.data.polygons),
                          mesh_kind='original temporary approximation',rig_joints=len(rig.data.bones))))


if __name__=='__main__':main()
