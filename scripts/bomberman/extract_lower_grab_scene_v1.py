"""Read all55 lower-source Actions and actual meshes; no source/Action filtering."""
import argparse
import json
from pathlib import Path
import runpy
import shutil
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from blend_gamespace import _GameSpace,sample_action
from scripts.bomberman.lower_grab_source_contract_v1 import action_metadata,validate_clips
from scripts.bomberman.grab_data import TAKES
from mathutils import Matrix,Vector
import math


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,required=True)
    ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--sprites',action='store_true')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.work.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
    if len(bpy.data.actions)!=55:raise ValueError('Actual complete55 source required')
    # The generic exporter saves packed images. Redirect its temporary saves
    # before invoking it, preserving every supplied source file byte for byte.
    isolated=a.work/'images/saved-scene';isolated.mkdir(parents=True,exist_ok=True)
    for index,image in enumerate(bpy.data.images):
        if image.source!='FILE':continue
        original=Path(bpy.path.abspath(image.filepath))if image.filepath else None
        destination=isolated/f'{index:03d}.png'
        if original and original.is_file():shutil.copyfile(original,destination)
        image.filepath_raw=str(destination.resolve());image.file_format='PNG'
    gs=_GameSpace.make(ROOT/'artifacts/bomberman/authoring-reference')
    restore=gs.keep();clips={}
    for act in bpy.data.actions:
        if not act.name.startswith('BOMBERMAN_'):continue
        slot=act['bomberman_native_slot']
        if slot in clips:raise ValueError('Duplicate saved source slot '+slot)
        frames,values,keys=sample_action(gs,act)
        clips[slot]=dict(action_metadata(slot,act,frames),values=values,keys=keys)
    mode=validate_clips(clips)
    if mode=='lower_grabs55':
        # Match the actual author recipe: raw high-detail source vertices at
        # Idle0, transformed into hand12 local space. No nearest-neighbour fit.
        gs.use(bpy.data.actions['BOMBERMAN_IDLE']);local=gs.sample(0)
        profile=json.loads((a.blend.parent/'profile.json').read_text())
        world={}
        for joint in profile['joints']:
            i,parent=joint['index'],joint['parent'];m=Matrix(local[f'joint_{i:02d}'])
            world[i]=m if parent is None else world[parent]@m
        candidates=[o for o in bpy.data.collections['Costume 0'].objects if o.type=='MESH' and o.get('bomberman_sprite') and any(g.name=='joint_12' for g in o.vertex_groups)]
        if len(candidates)!=1:raise ValueError('Unique actual Hero right glove required')
        glove=candidates[0];AI=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
        points=[world[12].inverted()@AI@glove.matrix_world@v.co for v in glove.data.vertices]
        lo=Vector(tuple(min(v[i] for v in points) for i in range(3)));hi=Vector(tuple(max(v[i] for v in points) for i in range(3)))
        center=[round(x) for x in (lo+hi)/2];radius=math.ceil(max((v-Vector(center)).length for v in points))+1
        geometry=dict(right_glove_local=dict(source_joint=12,game_joint=16,source_vertices=len(points),center=center,radius=radius,actual_source_local_points=[list(v) for v in points],camera_facing_quad_not_solid_mesh=True))
        (a.work/'grab-geometry.json').write_text(json.dumps(geometry,indent=2)+'\n')
    restore()
    (a.work/'owned-actions.json').write_text(json.dumps(clips)+'\n')
    # Native compatibility hands can change variants. Own empty table entries
    # are handled in the staged native base; no donor art is imported here.
    # Keep electric damage as the actual fighter silhouette, not Mario's bones.
    c0=bpy.data.collections['Costume 0'];sk=bpy.data.collections['Electric skeleton']
    groups={}
    for ob in list(c0.objects):
        if ob.type!='MESH':continue
        j=int(ob.vertex_groups[0].name[-2:]);dest=j
        dup=ob.copy();dup.data=ob.data.copy();dup.name=f'skel1_j{dest:02d}'
        dup.vertex_groups.clear();vg=dup.vertex_groups.new(name=f'joint_{dest:02d}')
        vg.add(list(range(len(dup.data.vertices))),1.,'REPLACE');sk.objects.link(dup)
        if ob.get('bomberman_sprite'):
            # The source34px RGBA16 row is68B; the native body material path
            # requires8B row alignment. Preserve all34 columns and add two
            # transparent padding columns; compensate UVs, never resize pixels.
            for index,mat in enumerate(list(dup.data.materials)):
                if mat.name!='BombermanBalls':continue
                new=mat.copy();new.name='BombermanElectricBalls'
                node=next(n for n in new.node_tree.nodes if n.type=='TEX_IMAGE')
                node.image=bpy.data.images.load(str(a.work/'images/electric-ball-padded.png'),check_existing=True)
                dup.data.materials[index]=new
            for loop in dup.data.uv_layers.active.data:loop.uv.x*=34/36
        groups.setdefault(dest,[]).append(dup)
    # Mario's extra pelvis-electric entry must also be replaced. Keep a
    # zero-area inline triangle there so no donor bone or shared texture stays
    # reachable, while the actual torso is drawn once on descriptor2.
    m=bpy.data.materials.new('BombermanElectricEmpty');m.use_nodes=True
    mesh=bpy.data.meshes.new('BombermanElectricEmpty')
    mesh.from_pydata([(0,0,95.2),(0.01,0,95.2),(0,0.01,95.2)],[],[(0,1,2)])
    empty=bpy.data.objects.new('skel1_j01',mesh);sk.objects.link(empty);mesh.materials.append(m)
    vg=empty.vertex_groups.new(name='joint_01');vg.add([0,1,2],1.,'REPLACE')
    mod=empty.modifiers.new('Native owner','ARMATURE');mod.object=gs.arm
    groups[1]=[empty]
    for j,obs in groups.items():
        lc=bpy.context.view_layer.layer_collection.children['Electric skeleton']
        lc.exclude=False;lc.hide_viewport=False
        bpy.ops.object.select_all(action='DESELECT')
        for ob in obs:ob.select_set(True)
        bpy.context.view_layer.objects.active=obs[0]
        if len(obs)>1:bpy.ops.object.join()
        obs[0].name=f'skel1_j{j:02d}'
    if a.sprites:
        for ob in list(bpy.data.objects):
            if ob.type=='MESH' and ob.get('bomberman_sprite') and not ob.name.startswith('skel'):
                bpy.data.objects.remove(ob,do_unlink=True)
    # Native source metadata is regenerated from the locked donor. Material
    # order belongs to the new model; expression slot0 is face material0.
    reference=ROOT/'artifacts/bomberman/authoring-reference'
    manifest=json.loads((reference/'manifest.json').read_text())
    manifest['mobj_order']={'hi':{'8':['BombermanFace']},'lo':{'8':['BombermanFace']}}
    manifest['model_parts']=[];manifest['skeletons']=[]
    (a.work/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    sys.argv=[str(ROOT/'scripts/ssb64_model/blend_to_gltf.py'),'--',str(a.work.resolve())]
    runpy.run_path(str(ROOT/'scripts/ssb64_model/blend_to_gltf.py'),run_name='__main__')


if __name__=='__main__':main()
