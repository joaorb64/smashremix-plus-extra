"""Read the saved scene's actual meshes and complete native-space action tracks."""
import argparse
import json
from pathlib import Path
import runpy
import shutil
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
from blend_gamespace import _GameSpace,sample_action


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,required=True)
    ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--sprites',action='store_true')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.work.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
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
        frames,values,keys=sample_action(gs,act)
        clips[act['bomberman_native_slot']]=dict(frames=frames,values=values,keys=keys,
               loop=bool(act['bomberman_loop']),ticks=act['bomberman_ticks'],action=act.name)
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
