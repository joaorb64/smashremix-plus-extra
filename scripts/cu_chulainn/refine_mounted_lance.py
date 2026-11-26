"""Reach-only charge-lance derivative; preserve every actor Action/other source."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.cu_chulainn.author_vehicle import snapshot
from scripts.cu_chulainn.signature_data import SLOTS


def mesh_snapshot(obj):
    return dict(name=obj.name,vertices=[list(v.co) for v in obj.data.vertices],faces=[list(p.vertices) for p in obj.data.polygons],
        material_indices=[p.material_index for p in obj.data.polygons],uvs={uv.name:[list(v.uv) for v in uv.data] for uv in obj.data.uv_layers},
        weights=[[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in obj.data.vertices])


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath);sha=hashlib.sha256(source.read_bytes()).hexdigest()
    if args.output.exists() or args.output.resolve()==source.resolve():raise ValueError('Fresh ignored source output required')
    args.evidence_dir.mkdir(parents=True,exist_ok=True);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    profile=load_profile(ROOT/'extra_characters/CuChulainn/profile.json');lance=bpy.data.objects['CuChulainnMountedLance']
    other=[o for o in scene.objects if o.type=='MESH' and o!=lance];before={o.name:mesh_snapshot(o) for o in other}
    original=[bpy.data.objects[n] for n in ('CuChulainnOriginalWarrior','CuChulainnVisualSpear','CuChulainnVisualShield')];rest_before=snapshot(original,rig)
    actions={slot:export_action(profile,rig,bpy.data.actions['CUCHULAINN_'+slot],loop=slot in ('IDLE','FALL_SPECIAL'))[0] for slot in ('IDLE',*SLOTS)}
    grip=rig.data.bones['hand.R'].head_local+Vector((0,-.018,0));old=[tuple(v.co) for v in lance.data.vertices]
    for vertex in lance.data.vertices:vertex.co.z=grip.z+(vertex.co.z-grip.z)*(1.30/1.25)
    lance['source_kind']='Original authored spear surface derivative, axial factor1.30 for charge-only leading reach'
    if any(tuple(v.co)[:2]!=point[:2] for v,point in zip(lance.data.vertices,old)):raise ValueError('Reach-only refinement changed spear thickness/width')
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    action=bpy.data.actions['CUCHULAINN_MOUNT_RUN'];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    body=bpy.data.objects['CuChulainnOriginalWarrior'];feet={}
    for side in ('L','R'):
        group=body.vertex_groups['foot.'+side].index
        feet[side]=[v.index for v in body.data.vertices if any(g.group==group and g.weight>.999 for g in v.groups)]
    horses=[bpy.data.objects['CuChariotHorse.'+side] for side in ('L','R')];rows=[]
    for frame in range(37):
        scene.frame_set(frame);graph=bpy.context.evaluated_depsgraph_get()
        obj=body.evaluated_get(graph);mesh=obj.to_mesh();boots={s:[obj.matrix_world@mesh.vertices[i].co for i in ids] for s,ids in feet.items()};obj.to_mesh_clear()
        row=dict(frame=frame,deck_top=.345,actual_boot_soles={s:min(p.z for p in cloud) for s,cloud in boots.items()})
        if any(abs(z-.345)>.012 for z in row['actual_boot_soles'].values()) or any(abs(p.x)>.45 or abs(p.y)>.35 for cloud in boots.values() for p in cloud):
            raise ValueError('Actual existing mounted boot/deck contact changed')
        leading=1e9
        for horse in horses:
            obj=horse.evaluated_get(graph);mesh=obj.to_mesh();leading=min(leading,*(float((obj.matrix_world@v.co).y) for v in mesh.vertices));obj.to_mesh_clear()
        obj=lance.evaluated_get(graph);mesh=obj.to_mesh();tip=min(float((obj.matrix_world@v.co).y) for v in mesh.vertices);obj.to_mesh_clear()
        row.update(actual_horse_lead_y=leading,actual_lance_tip_y=tip,tip_lead=leading-tip);rows.append(row)
    if min(r['tip_lead'] for r in rows)<.33:raise ValueError('Reach correction does not lead actual all-frame horse surfaces')
    if before!={o.name:mesh_snapshot(o) for o in other} or rest_before!=snapshot(original,rig):raise ValueError('Reach correction changed another mesh/rest rig')
    for slot,data in actions.items():
        if data!=export_action(profile,rig,bpy.data.actions['CUCHULAINN_'+slot],loop=slot in ('IDLE','FALL_SPECIAL'))[0]:raise ValueError('Reach correction changed actual native Action bytes: '+slot)
    report=dict(source=str(source.resolve()),source_sha256=sha,source_saved=False,charge_only_lance_factor=1.30,
        original_baseline_spear_exact=True,all_other_meshes_rig_exact=True,
        actual_action_sha256={name:hashlib.sha256(data).hexdigest() for name,data in actions.items()},all12_action_binaries_exact=True,
        mounted37frames=rows,minimum_source_tip_lead=min(r['tip_lead'] for r in rows),
        reason='Decoded head center724.155 with horseforward693 could not fit unchanged body cap centerminus35; extend only owned charge lance')
    scene['cu_lance_refinement']=json.dumps(report);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    rig.animation_data.action=bpy.data.actions['CUCHULAINN_MOUNT_RUN'];scene.frame_set(0)
    for obj in scene.objects:
        if obj.get('cu_native_prop'):obj.hide_render=obj.get('cu_native_prop')=='sword'
    bpy.data.objects['CuChulainnVisualSpear'].hide_render=True
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=sha:raise ValueError('Reach-only author changed original candidate')
    report['candidate_sha256']=hashlib.sha256(args.output.read_bytes()).hexdigest()
    (args.evidence_dir/'lance-refinement.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(output=str(args.output),minimum_source_tip_lead=report['minimum_source_tip_lead'],all12_action_binaries_exact=True)))


if __name__=='__main__':main()
