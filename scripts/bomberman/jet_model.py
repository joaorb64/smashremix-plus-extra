"""Editable paired Hero-inspired jet pods; original fighter geometry stays intact."""
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
SCALE=85.
A=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))


def material(name,color):
    m=bpy.data.materials.get(name)or bpy.data.materials.new(name);m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
    m['n64_lighting']='on';return m


def add_jet(rig):
    collection=bpy.data.collections['Model parts']
    if any(o.name.startswith('part1_hi_j02')for o in collection.objects):return
    layer=bpy.context.view_layer.layer_collection.children['Model parts']
    layer.exclude=False;layer.hide_viewport=False
    bpy.context.view_layer.active_layer_collection=layer
    body=next(o for o in bpy.data.collections['Costume 0'].objects if o.type=='MESH'and o.vertex_groups[0].name=='joint_02')
    shell=material('BomberJetShell',(.78,.8,.83));cap=material('BomberJetGreen',(.12,.65,.13))
    exhaust=material('BomberJetExhaust',(1,.42,.02))
    for variant in range(3):
        pieces=[]
        dup=body.copy();dup.data=body.data.copy();collection.objects.link(dup);pieces.append(dup)
        for side in (-1,1):
            for y,depth,radius,mat in [(1.25,.62,.145,shell),(1.63,.16,.16,cap)]:
                p=A@Vector((side*.34*SCALE,y*SCALE,-.40*SCALE))
                if variant:
                    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=radius*SCALE,depth=depth*SCALE,location=p)
                    obj=bpy.context.object;obj.data.materials.append(mat);pieces.append(obj)
            if variant:
                # Flat green fin on the outside: a small recognizable paired
                # rocket silhouette, deliberately simpler than the source gear.
                x=side*.34;pts=[(x,1.55,-.40),(x+side*.22,1.25,-.40),(x,1.15,-.40)]
                mesh=bpy.data.meshes.new('BomberJetFin');mesh.from_pydata([A@Vector(tuple(c*SCALE for c in v))for v in pts],[],[(0,1,2)])
                obj=bpy.data.objects.new('BomberJetFin',mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(cap);pieces.append(obj)
            if variant==2:
                p=A@Vector((side*.34*SCALE,.76*SCALE,-.40*SCALE))
                bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=.02*SCALE,radius2=.12*SCALE,depth=.36*SCALE,location=p)
                obj=bpy.context.object;obj.data.materials.append(exhaust);pieces.append(obj)
        # Bake transforms in the generated prop meshes before joining to body.
        for ob in pieces[1:]:
            bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
            bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        bpy.ops.object.select_all(action='DESELECT')
        for ob in pieces:ob.select_set(True)
        bpy.context.view_layer.objects.active=dup
        if len(pieces)>1:bpy.ops.object.join()
        dup.vertex_groups.clear();vg=dup.vertex_groups.new(name='joint_02');vg.add(list(range(len(dup.data.vertices))),1.,'REPLACE')
        dup.name=f'part{variant}_hi_j02'
        dup['bomberman_jet_variant']=variant
        low=dup.copy();low.data=dup.data;low.name=f'part{variant}_lo_j02';collection.objects.link(low)
    collection.hide_render=True
    layer.hide_viewport=True
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children['Costume 0']


if __name__=='__main__':
    path=ROOT/'extra_characters/Bomberman/bomberman.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    add_jet(bpy.data.objects['fighter'])
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
