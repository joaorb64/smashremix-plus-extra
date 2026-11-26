"""Stage sourced horses and a clearly adapted two-wheel open chariot.

Preserve the authored warrior/profile/idle. Original Quaternius rig/Run motion
is retained; native-facing copies reduce only that actual source mesh. Lotnik
wheel/board/axle geometry is adapted with explicitly authored wood/bronze finish
because its original wood images are missing. No canonical install or game-rip
claim. Source scripts must be disabled on the Blender command line.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves as action_curves
from scripts.blitz.create_actions import _pose_two_link

ERROR=None


def snapshot(objects,rig):
    return ([(o.name,[tuple(v.co) for v in o.data.vertices],
              [[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices],
              [(tuple(p.vertices),p.material_index) for p in o.data.polygons],
              [tuple(v.uv) for v in o.data.uv_layers.active.data] if o.data.uv_layers.active else [],
              [(m.name,tuple(m.diffuse_color),tuple(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value)) for m in o.data.materials])
             for o in objects],[(b.name,tuple(v for row in b.matrix_local for v in row)) for b in rig.data.bones])


def material(name,color):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=color
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
    return m


def center_world(obj):return sum((obj.matrix_world@Vector(v) for v in obj.bound_box),Vector())/8


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy resource lease')
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--evidence-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:raise ValueError('Write fresh ignored source candidate')
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    report=dict(status='vehicle_source_candidate_not_installed',source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    global ERROR
    ERROR=(report,args.evidence_dir/'vehicle-authoring.json')
    scene=bpy.context.scene;profile=load_profile(ROOT/'extra_characters/CuChulainn/profile.json');rig=bpy.data.objects['HumanoidRig']
    originals=[o for o in scene.objects if o.type=='MESH'];before=snapshot(originals,rig)
    idle,_=export_action(profile,rig,bpy.data.actions['CUCHULAINN_IDLE'],loop=True)
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.render.fps=60;scene.frame_set(0)
    vehicle=bpy.data.collections.new('CuVehicleAuthoring');scene.collection.children.link(vehicle)
    refs=bpy.data.collections.new('CuPropSourceReferences');scene.collection.children.link(refs);refs.hide_render=True;refs.hide_viewport=True
    vehicle['native_export']='sampled independent variants; excluded from base fighter collector'
    refs['native_export']='reference only; never native-exported'
    root=bpy.data.objects.new('CuChariotRoot',None);vehicle.objects.link(root)
    root['native_anchor']='existing immutable model root engine4; geometry exported in root-local native coordinates'
    horse_path=ROOT/'artifacts/cu_chulainn/source_props/farm/Farm Animals by @Quaternius/Blends/Horse.blend'
    with bpy.data.libraries.load(str(horse_path),link=False) as (catalog,loaded):loaded.objects=list(catalog.objects);loaded.actions=list(catalog.actions)
    horse_objects=[o for o in loaded.objects if o];raw_rig=next(o for o in horse_objects if o.type=='ARMATURE');raw_mesh=next(o for o in horse_objects if o.type=='MESH')
    source_actions={a.name:a for a in loaded.actions if a};raw_run=source_actions['Run']
    for obj in horse_objects:refs.objects.link(obj);obj.hide_render=True;obj.hide_viewport=True;obj.name='CuReference_'+obj.name
    for name,action in source_actions.items():action.name='CU_PROP_SOURCE_'+name;action.use_fake_user=True
    gallop=raw_run.copy();gallop.name='CUPROP_GALLOP';gallop.use_fake_user=True
    for curve in action_curves(gallop):
        for key in curve.keyframe_points:key.co.x*=.6;key.handle_left.x*=.6;key.handle_right.x*=.6
        if not any(mod.type=='CYCLES' for mod in curve.modifiers):curve.modifiers.new('CYCLES')
    stagger=gallop.copy();stagger.name='CUPROP_GALLOP_STAGGER';stagger.use_fake_user=True
    for curve in action_curves(stagger):
        for key in curve.keyframe_points:key.co.x-=6;key.handle_left.x-=6;key.handle_right.x-=6
    # These are the actual acquired Horse.mtl Kd values, converted from its
    # same-source flat materials; no external texture or horse body is invented.
    horse_mats=[material('CuHorseSourceBrown',(.139718,.059371,.037332,1)),material('CuHorseSourceMane',(.016303,.016303,.016303,1))]
    horses=[]
    for side,sign,action in (('L',1,gallop),('R',-1,stagger)):
        placement=bpy.data.objects.new('CuHorsePlacement.'+side,None);vehicle.objects.link(placement);placement.parent=root
        placement.location=(sign*.35,-1.,0);placement.scale=(.2,.2,.2)
        animal_rig=raw_rig.copy();animal_rig.data=raw_rig.data.copy();animal_rig.name='CuHorseRig.'+side;vehicle.objects.link(animal_rig)
        animal_rig.hide_render=False;animal_rig.hide_viewport=False;animal_rig.parent=placement;animal_rig.matrix_parent_inverse=Matrix.Identity(4);animal_rig.matrix_basis=raw_rig.matrix_world.copy()
        animal_rig.animation_data_create();animal_rig.animation_data.action=action;animal_rig.animation_data.action_slot=action.slots[0]
        animal=raw_mesh.copy();animal.data=raw_mesh.data.copy();animal.name='CuChariotHorse.'+side;vehicle.objects.link(animal)
        animal.hide_render=False;animal.hide_viewport=False;animal.parent=placement;animal.matrix_parent_inverse=Matrix.Identity(4);animal.matrix_basis=raw_mesh.matrix_world.copy()
        for modifier in animal.modifiers:
            if modifier.type=='ARMATURE':modifier.object=animal_rig
        names=[m.name for m in animal.data.materials];animal.data.materials.clear()
        for name in names:animal.data.materials.append(horse_mats[1 if name.endswith('006') else 0])
        reduction=animal.modifiers.new('Bounded actual-source native reduction','DECIMATE');reduction.ratio=.38;reduction.use_collapse_triangulate=True
        bpy.context.view_layer.objects.active=animal;animal.select_set(True);bpy.ops.object.modifier_move_up(modifier=reduction.name)
        animal['cu_native_prop']='horse';animal['source_mesh_sha256']=hashlib.sha256(horse_path.read_bytes()).hexdigest()
        horses.append((animal,placement))
    # One uniform placement correction grounds the lowest real hoof over all
    # native phases, preserving the source Run's relative bone/vertex motion.
    ground=1e9;horse_counts=[]
    for frame in (0,4,8):
        scene.frame_set(frame);graph=bpy.context.evaluated_depsgraph_get()
        for animal,placement in horses:
            evaluated=animal.evaluated_get(graph);mesh=evaluated.to_mesh()
            ground=min(ground,*(float((evaluated.matrix_world@v.co).z) for v in mesh.vertices));mesh.calc_loop_triangles()
            horse_counts.append(dict(frame=frame,object=animal.name,triangles=len(mesh.loop_triangles)));evaluated.to_mesh_clear()
    for animal,placement in horses:placement.location.z-=ground
    report['horses']=dict(source_triangles=690,retained_original_rig_bones=len(raw_rig.data.bones),source_run_frames=[0,20],
        editable_gallop_frames=[0,12],native_sample_frames=[0,4,8],source_reduction_ratio=.38,
        uniform_ground_correction=-ground,actual_native_phase_counts=horse_counts,license='Quaternius included CC0 archive')
    cart_path=ROOT/'artifacts/cu_chulainn/source_props/lotnik-carriage.blend'
    # The legacy file has corrupt image ID encoding: the library catalog
    # decodes every ID before selecting objects. Read exact audited derivative
    # mesh records instead, without mutating the source or losing any chosen
    # vertices/faces/UV loops/material indices/transforms.
    extracted=ROOT/'artifacts/cu_chulainn/source_props/lotnik-selected-parts.json'
    extraction=json.loads(extracted.read_text())
    if extraction['source_sha256']!=hashlib.sha256(cart_path.read_bytes()).hexdigest() or extraction['source_saved'] is not False:
        raise ValueError('Selected actual carriage mesh provenance differs')
    selected=['Cube','Cube.004','Cube.001','Circle.000','Circle.003'];parts={}
    for name in selected:
        record=extraction['parts'][name];mesh=bpy.data.meshes.new('CuSource_'+record['source_mesh_name'])
        mesh.from_pydata(record['vertices'],[],record['faces']);mesh.update()
        for poly,index in zip(mesh.polygons,record['material_indices']):poly.material_index=index
        for label,values in record['uv_layers'].items():
            uv=mesh.uv_layers.new(name=label)
            if len(values)!=len(uv.data):raise ValueError('Source UV loop identity differs')
            for loop,value in zip(uv.data,values):loop.uv=value
        original=bpy.data.objects.new(name,mesh);original.matrix_world=Matrix(record['matrix_world']);parts[name]=original
    wood=material('CuChariotAuthoredWood',(.25,.11,.035,1));bronze=material('CuChariotAuthoredBronze',(.58,.34,.095,1))
    adapted=[]
    def part(name,original,target,radii=None,wheel=False):
        obj=original.copy();obj.data=original.data.copy();obj.name=name;vehicle.objects.link(obj);obj.parent=root;obj.matrix_parent_inverse=Matrix.Identity(4)
        world=[original.matrix_world@v.co for v in original.data.vertices]
        low=Vector(tuple(min(p[i] for p in world) for i in range(3)));high=Vector(tuple(max(p[i] for p in world) for i in range(3)))
        center=(low+high)/2
        if wheel:
            radius=max(math.hypot(p.x-center.x,p.z-center.z) for p in world);rotation=Matrix.Rotation(-math.pi/2,3,'Z')
            points=[rotation@((p-center)*(.32/radius)) for p in world]
        else:
            # Rotate source cart-long X into forward -Y, source width Y into X.
            points=[Vector(((p.y-center.y)/(high.y-low.y)*2*radii[0],-(p.x-center.x)/(high.x-low.x)*2*radii[1],
                            (p.z-center.z)/(high.z-low.z)*2*radii[2])) for p in world]
        for vertex,point in zip(obj.data.vertices,points):vertex.co=point
        obj.matrix_basis=Matrix.Translation(target);obj.data.materials.clear();obj.data.materials.append(wood);obj.data.materials.append(bronze)
        for face in obj.data.polygons:face.material_index=1 if wheel and sum(obj.data.vertices[v].co.y**2+obj.data.vertices[v].co.z**2 for v in face.vertices)/len(face.vertices)>.32*.32*.75 else 0
        if wheel:
            reduction=obj.modifiers.new('Actual-source wheel native reduction','DECIMATE');reduction.ratio=.55;reduction.use_collapse_triangulate=True
            obj.rotation_mode='XYZ'
            for frame,angle in ((0,0),(12,2*math.pi)):
                obj.rotation_euler.x=angle;obj.keyframe_insert('rotation_euler',frame=frame,index=0)
            action=obj.animation_data.action;action.name='CUPROP_WHEEL_ROLL_'+name[-1];action.use_fake_user=True
            for curve in action_curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
                curve.modifiers.new('CYCLES')
        obj['cu_native_prop']='wheel' if wheel else 'chassis';obj['cu_source_part']=original.name
        adapted.append(dict(object=obj.name,source_part=original.name,kind=obj['cu_native_prop'],new_finish='explicit original wood/bronze; original source wood pixels unavailable'))
        return obj
    part('CuChariotPlatform',parts['Cube'],Vector((0,0,.32)),(.45,.35,.025))
    part('CuChariotAxle',parts['Cube.004'],Vector((0,.02,.32)),(.53,.035,.04))
    part('CuChariotFrontRail',parts['Cube.001'],Vector((0,-.34,.48)),(.45,.025,.135))
    for side,sign in (('L',1),('R',-1)):
        part('CuChariotSideRail.'+side,parts['Cube.001'],Vector((sign*.44,0,.48)),(.025,.32,.135))
        part('CuChariotShaft.'+side,parts['Cube.004'],Vector((sign*.22,-.77,.39)),(.022,.49,.025))
        part('CuChariotWheel.'+side,parts['Circle.003' if sign>0 else 'Circle.000'],Vector((sign*.50,.02,.32)),wheel=True)
    part('CuChariotYoke',parts['Cube.004'],Vector((0,-.78,.74)),(.56,.025,.025))
    report['chariot']=dict(source='Lotnik CC0 carriage geometry, selected wheel/axle/board surfaces',
        selected_source_mesh_extraction_sha256=hashlib.sha256(extracted.read_bytes()).hexdigest(),
        adaptation='Two-wheel open platform and shafts; not a four-wheel wagon or historical reconstruction',parts=adapted,
        missing_original_wood_images=True,finish_authorship='Original bronze/wood flat materials for adapted props')
    # Raw cart archive remains intact outside Git. Remove unlinked imported raw
    # objects; only the explicitly adapted surface copies join this scene.
    for obj in parts.values():bpy.data.objects.remove(obj,do_unlink=True)
    # A deliberately longer charge-only lance derives its actual source
    # surfaces from the preserved authored spear. The baseline spear object,
    # weights, material slots and native rest geometry stay byte-for-byte.
    spear=bpy.data.objects['CuChulainnVisualSpear'];lance=spear.copy();lance.data=spear.data.copy()
    lance.name='CuChulainnMountedLance';vehicle.objects.link(lance)
    grip=rig.data.bones['hand.R'].head_local+Vector((0,-.018,0))
    for vertex in lance.data.vertices:vertex.co.z=grip.z+(vertex.co.z-grip.z)*1.25
    lance['cu_native_prop']='mounted_lance';lance['visual_prop']='mounted_lance'
    lance['source_kind']='Original authored spear surface derivative, axial factor1.25 for charge-only reach'
    spear.hide_render=True
    # Readable rider pose; gameplay world translation will be native-owned.
    scene.frame_set(0);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    rig.pose.bones['pelvis'].location.z=.30;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];spine.matrix=Matrix.Translation(spine.head)@Matrix.Rotation(.65,4,'X')@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0)
    bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        hand=rig.pose.bones['hand.'+side]
        rotation=(Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'X')).to_quaternion()@hand.bone.matrix_local.to_quaternion() if side=='R' else hand.matrix.to_quaternion()
        _pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,(sign*.22,-.62 if side=='R' else -.31,1.32 if side=='R' else 1.40),(sign,.25,-.4),rotation)
        foot=rig.pose.bones['foot.'+side]
        _pose_two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,(sign*.14,.04,.40),(sign*.15,-1,.1),foot.bone.matrix_local.to_quaternion())
    head=rig.pose.bones['head'];head.matrix=Matrix.LocRotScale(head.head,Matrix.Rotation(.15,4,'X').to_quaternion()@head.bone.matrix_local.to_quaternion(),(1,1,1));head.location=(0,0,0)
    bpy.context.view_layer.update();poses={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    preview=bpy.data.actions.new('CU_PREVIEW_MOUNT');preview.use_fake_user=True;rig.animation_data.action=preview
    for frame in (0,36):
        scene.frame_set(frame)
        for bone in rig.pose.bones:
            bone.matrix_basis=poses[bone.name];bone.rotation_mode='XYZ';bone.keyframe_insert('rotation_euler',frame=frame)
            if bone.name=='pelvis':bone.keyframe_insert('location',frame=frame)
    body=bpy.data.objects['CuChulainnOriginalWarrior'];feet={}
    for side in ('L','R'):
        group=body.vertex_groups['foot.'+side].index
        feet[side]=[v.index for v in body.data.vertices if any(g.group==group and g.weight>.999 for g in v.groups)]
        if not feet[side]:raise ValueError('Actual native weighted boot vertices absent')
    contacts=[];minimum_lead=1e9
    for frame in range(37):
        scene.frame_set(frame);graph=bpy.context.evaluated_depsgraph_get();evaluated=body.evaluated_get(graph);mesh=evaluated.to_mesh()
        boot={side:[evaluated.matrix_world@mesh.vertices[i].co for i in indices] for side,indices in feet.items()}
        row=dict(frame=frame,boot_soles={side:min(v.z for v in points) for side,points in boot.items()},deck_top=.345)
        for side,points in boot.items():
            if abs(row['boot_soles'][side]-.345)>.012 or any(abs(p.x)>.45 or abs(p.y)>.35 for p in points):
                raise ValueError('Actual mounted sole/deck contact or platform containment differs: '+str(row))
        evaluated.to_mesh_clear();leading=1e9
        for horse,unused in horses:
            evaluated=horse.evaluated_get(graph);mesh=evaluated.to_mesh()
            leading=min(leading,*(float((evaluated.matrix_world@v.co).y) for v in mesh.vertices));evaluated.to_mesh_clear()
        evaluated=lance.evaluated_get(graph);mesh=evaluated.to_mesh()
        tip=min(float((evaluated.matrix_world@v.co).y) for v in mesh.vertices);evaluated.to_mesh_clear()
        row.update(leading_actual_horse_surface_y=leading,lance_tip_y=tip,tip_forward_margin=leading-tip)
        minimum_lead=min(minimum_lead,row['tip_forward_margin']);contacts.append(row)
    if minimum_lead<.15:raise ValueError('Charge-only lance tip fails to lead actual posed horse surfaces')
    report['mounted_fit']=dict(all_source_frames=contacts,minimum_tip_lead_authoring=minimum_lead,
        baseline_spear_preserved=True,charge_only_lance_axial_factor=1.25,
        maximum_sole_deck_error_authoring=max(abs(r['boot_soles'][side]-.345) for r in contacts for side in ('L','R')))
    if before!=snapshot(originals,rig):raise ValueError('Vehicle author changed preserved warrior, spear/shield or native rest rig')
    after,_=export_action(profile,rig,bpy.data.actions['CUCHULAINN_IDLE'],loop=True)
    if after!=idle:raise ValueError('Vehicle author changed original owned idle bytes')
    scene.frame_set(0);report.update(original_warrior_mesh_props_rest_rig_idle_exact=True,
        actor_body_status='original recorded Irish-warrior baseline; no human game mesh acquired',native_anchor='immutable created root engine4',
        ground_physics_not_authored=True,weapon_mechanics='not yet installed; prototype fitted review only')
    scene['cu_vehicle_source_report']=json.dumps(report);scene.frame_start=0;scene.frame_end=36
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report.update(status='fitted_vehicle_source_review_pending',candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())
    ERROR[1].write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=report['source_sha256']:raise ValueError('Canonical original source changed')
    print(json.dumps({k:v for k,v in report.items() if k not in ('chariot','horses')}))


if __name__=='__main__':
    try:main()
    except BaseException as error:
        if ERROR:
            report,path=ERROR;report.update(status='source_candidate_failed_no_install',error=dict(type=type(error).__name__,message=str(error)))
            path.write_text(json.dumps(report,indent=2)+'\n')
        raise
