"""Read actual56 source with explicit captured role and full control restoration."""
import argparse
import json
from pathlib import Path
import runpy
import shutil
import sys
import bpy
site=Path(__file__).absolute().parents[2]/'.venv/Lib/site-packages'
if str(site) not in sys.path:sys.path.append(str(site))

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from blend_gamespace import _GameSpace,sample_action
from scripts.bomberman.captured_tuck_source_contract_v1 import action_metadata,validate_clips,source_slot,ACTION,SLOT
from scripts.bomberman import study_captured_torso_tuck_v1 as H
from scripts.bomberman.author_combined_capture_source56_v3 import fractional_sample
from scripts.bomberman.grab_data import TAKES
from mathutils import Matrix,Vector
import math


def main():
    ap=argparse.ArgumentParser(allow_abbrev=False);ap.add_argument('--work',type=Path,required=True)
    ap.add_argument('--source-package',type=Path,required=True)
    ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--sprites',action='store_true')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.work.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
    source=a.source_package.absolute()
    owned_profile=json.loads((source/'capture_source/profile.json').read_bytes())
    if len(bpy.data.actions)!=56:raise ValueError('Actual complete56 source required')
    gs=_GameSpace.make(ROOT/'artifacts/bomberman/authoring-reference')
    H.restore_control_pose(gs,owned_profile['complete_original_control_context'])
    actual_actions={x.name:H.A.digest(H.A.record(x))for x in bpy.data.actions}
    expected=dict(owned_profile['protected55_Action_records']);expected[ACTION]=owned_profile['captured_Action_record_sha256']
    if actual_actions!=expected:raise ValueError('Actual all56 Action records differ')
    if H.A.digest(H.I.asset_records(gs.arm))!=owned_profile['assets_sha256']:raise ValueError('Actual source56 assets differ')
    if H.A.digest(H.material_users())!=H.A.digest(owned_profile['material_ownership']):raise ValueError('Actual source56 material ownership differs')
    original_control=owned_profile['complete_original_control_context']
    order=[x.name for x in bpy.data.actions if x.name!=ACTION]
    if order!=owned_profile['retained55_sampling_order']:raise ValueError('Original55 relative sampling order changed')
    order.append(ACTION)
    if order!=owned_profile['sampling_order']:raise ValueError('Actual complete56 sampling order differs')
    control_checks=[dict(stage='source-open',exact=H.capture_control_pose(gs)==original_control)]
    # The generic exporter saves packed images. Redirect its temporary saves
    # before invoking it, preserving every supplied source file byte for byte.
    isolated=a.work/'images/saved-scene';isolated.mkdir(parents=True,exist_ok=True)
    for index,image in enumerate(bpy.data.images):
        if image.source!='FILE':continue
        original=Path(bpy.path.abspath(image.filepath))if image.filepath else None
        destination=isolated/f'{index:03d}.png'
        if original and original.is_file():shutil.copyfile(original,destination)
        image.filepath_raw=str(destination.resolve());image.file_format='PNG'
    restore=gs.keep();clips={}
    for action_name in order:
        act=bpy.data.actions[action_name]
        slot=source_slot(act)
        if slot in clips:raise ValueError('Duplicate saved source slot '+slot)
        frames,values,keys=sample_action(gs,act)
        clips[slot]=dict(action_metadata(slot,act,frames),values=values,keys=keys)
    mode=validate_clips(clips)
    if mode=='captured_tuck56':
        # Recordactualsame56 quarters, not receipt-only/old54 substitution.
        gs.use(bpy.data.actions[ACTION]);sample_at=fractional_sample();quarters=[]
        for t in [i/4 for i in range(13)]+[4,5,8]:
            quarters.append(dict(clock=t,source_local={n:H.I.matrix(Matrix(m.tolist()))for n,m in sample_at(gs,t).items()}))
        (a.work/'captured-quarter-local.json').write_text(json.dumps(dict(schema='bomberman-fresh56-captured-quarter-readback-v1',scene_sha256=H.sha(a.blend.read_bytes()),rows=quarters))+'\n')
        H.restore_control_pose(gs,original_control)
        control_checks.append(dict(stage='after-all56-samples',exact=H.capture_control_pose(gs)==original_control))
        # Match the actual author recipe: raw high-detail source vertices at
        # Idle0, transformed into hand12 local space. No nearest-neighbour fit.
        gs.use(bpy.data.actions['BOMBERMAN_IDLE']);local=gs.sample(0)
        profile=json.loads((source/'profile.json').read_text())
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
    H.restore_control_pose(gs,original_control)
    control_checks.append(dict(stage='before-model-export',exact=H.capture_control_pose(gs)==original_control))
    if not all(r['exact']for r in control_checks):raise ValueError('Complete original controlchannel restoration failed')
    (a.work/'source56-sampling-context.json').write_text(json.dumps(dict(schema='bomberman-actual56-sampling-order-control-context-v1',sampling_order=order,retained55_order_exact=True,captured_last=True,control_checks=control_checks,fullcontrol_RAW=original_control))+'\n')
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
