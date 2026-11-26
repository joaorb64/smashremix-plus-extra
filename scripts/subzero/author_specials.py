"""Six original owned FK Actions on the exact selected MK4-derived ninja."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz.create_actions import _pose_two_link
from scripts.subzero.special_data import SPECIALS,BASELINE_SCENE,markers
from scripts.subzero.source_contract import snapshot as complete_snapshot,compare as compare_complete,retain_original_ids


def snapshot(rig):
    meshes=[]
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        meshes.append(dict(name=obj.name,matrix=[list(r)for r in obj.matrix_world],vertices=[list(v.co)for v in obj.data.vertices],
            faces=[(list(p.vertices),p.material_index)for p in obj.data.polygons],
            weights=[[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in obj.data.vertices],
            uvs={layer.name:[list(v.uv)for v in layer.data]for layer in obj.data.uv_layers},materials=[m.name for m in obj.data.materials]))
    return dict(meshes=meshes,bones=[(b.name,b.parent.name if b.parent else None,[list(r)for r in b.matrix_local])for b in rig.data.bones],
        images=[(i.name,hashlib.sha256(i.packed_file.data).hexdigest())for i in bpy.data.images if i.packed_file])


def curves(action):return [(c.data_path,c.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation)for k in c.keyframe_points])for c in _curves(action)]


def scalar(t,knots):
    for (a,x),(b,y)in zip(knots,knots[1:]):
        if a<=t<=b:w=(t-a)/(b-a);w=w*w*(3-2*w);return x+(y-x)*w
    return knots[0][1] if t<knots[0][0] else knots[-1][1]


def leg(rig,side,target,foot_rotation=None):
    """Fixed native two-link leg/ankle reach; no scale, pivot or source edits."""
    upper,lower,end=(rig.pose.bones[n+'.'+side]for n in ('thigh','shin','foot'));start=upper.head.copy()
    length0=(lower.bone.head_local-upper.bone.head_local).length;length1=(end.bone.head_local-lower.bone.head_local).length
    delta=Vector(target)-start;direction=delta.normalized();distance=min((length0+length1)*.9998,max(abs(length0-length1)+.0002,delta.length))
    target=start+direction*distance;along=(length0**2-length1**2+distance**2)/(2*distance);height=math.sqrt(max(0,length0**2-along**2))
    pole=Vector((.2 if side=='L' else -.2,-1,.1));bend=pole-direction*pole.dot(direction)
    if bend.length<1e-6:raise ValueError('Singular owned leg pole')
    knee=start+direction*along+bend.normalized()*height
    for bone,tip,reference in ((upper,knee,lower.bone.head_local-upper.bone.head_local),(lower,target,end.bone.head_local-lower.bone.head_local)):
        bpy.context.view_layer.update();rest=bone.bone.matrix_local.to_quaternion()
        rotation=reference.normalized().rotation_difference((tip-bone.head).normalized())@rest
        bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1)
    bpy.context.view_layer.update();end.matrix=Matrix.LocRotScale(end.head,foot_rotation or end.bone.matrix_local.to_quaternion(),(1,1,1))
    end.location=(0,0,0);end.scale=(1,1,1);bpy.context.view_layer.update()


def foot_clouds(rig):
    """Exact original rigid foot surface in bone-local coordinates, without edits."""
    result={side:[]for side in ('L','R')}
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        for vertex in obj.data.vertices:
            owners=[obj.vertex_groups[g.group].name for g in vertex.groups if g.weight>.999]
            for side in result:
                name='foot.'+side
                if name in owners:result[side].append(rig.data.bones[name].matrix_local.inverted()@rig.matrix_world.inverted()@obj.matrix_world@vertex.co)
    if any(not cloud for cloud in result.values()):raise ValueError('Original rigid boot surface unavailable')
    return result


def pose(rig,slot,tick,boots):
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();row=SPECIALS[slot];duration=row['duration'];rest={b.name:b.head_local.copy()for b in rig.data.bones}
    weight=1.;strike=0.;crouch=.04;slide=slot=='SLIDE_GROUND'
    if slide:weight=scalar(tick,[(0,0),(6,1),(18,1),(duration,0)]);crouch=.59*weight
    elif slot=='SLIDE_AIR_WHIFF':weight=math.sin(math.pi*tick/duration)**2;crouch=.02*weight
    elif slot.startswith('USP_'):
        weight=scalar(tick,[(0,0),(4,1),(duration,1)]);strike=scalar(tick,[(0,0),(6,0),(8,1),(14,1),(30,0),(duration,0)])
        crouch=.04*weight+.04*scalar(tick,[(0,0),(4,1),(6,0),(duration,0)])-.025*strike
    elif slot=='LANDING_SPECIAL':weight=scalar(tick,[(0,1),(4,1),(duration,0)]);crouch=.04*weight+.06*scalar(tick,[(0,0),(3,1),(duration,0)])
    if weight<1e-10:return
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];rotation=Matrix.Rotation(.20*weight if slide else -.08*strike,4,'X')@Matrix.Rotation(-.14*weight if slide else .03*weight,4,'Z')
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        hand=rig.pose.bones['hand.'+side]
        if slide:target=Vector((sign*.24,-.13,.90))
        elif side=='R':target=Vector((-.25,-.12,1.32)).lerp(Vector((-.22,-.31,2.08)),strike)
        else:target=Vector((.25,-.15,1.40))
        _pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,rest[hand.name].lerp(target,weight),(sign,.25,-.4),hand.bone.matrix_local.to_quaternion())
    targets={}
    for side in ('L','R'):
        target=rest['foot.'+side].copy()
        foot=rig.data.bones['foot.'+side];rotation=foot.matrix_local.to_quaternion()
        if slide:
            target.y+=(-.88 if side=='R' else .12)*weight
            if side=='R':rotation=(Matrix.Rotation(-.30*weight,4,'X').to_quaternion()@rotation)
        elif slot=='SLIDE_AIR_WHIFF':target.z+=.04*weight
        elif slot.startswith('USP_'):target.z+=.08*strike
        # Preserve the original sole plane under the toe-up rotation. A <5mm
        # ankle clearance removes source shin-cap penetration during crouches;
        # packed proof still independently enforces the original 2-native limit.
        baseline=min((foot.matrix_local@p).z for p in boots[side])
        posed=min((rotation@p).z+rest['foot.'+side].z for p in boots[side])
        clearance=.004*math.sin(math.pi*weight/2)
        if slide and side=='L':clearance+=.001*math.sin(math.pi*weight)**2
        target.z+=baseline-posed+clearance
        targets[side]=target;leg(rig,side,target,rotation)
    return targets


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    ap.add_argument('--reference-candidate',type=Path)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath);source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
    args.output=args.output.resolve();args.evidence_dir=args.evidence_dir.resolve();reference={};reference_curves={};reference_sha=None
    if source_sha!=BASELINE_SCENE or args.output.exists():raise ValueError('Exact reviewed source and fresh ignored candidate required')
    package=ROOT/'extra_characters/SubZero';profile=load_profile(package/'profile.json');rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    if args.reference_candidate:
        args.reference_candidate=args.reference_candidate.resolve();reference_sha=hashlib.sha256(args.reference_candidate.read_bytes()).hexdigest()
        bpy.ops.wm.open_mainfile(filepath=str(args.reference_candidate),load_ui=False);reference_rig=bpy.data.objects['HumanoidRig']
        for slot,row in SPECIALS.items():
            action=bpy.data.actions['SUBZERO_'+slot];data,unused=export_action(profile,reference_rig,action,loop=row.get('loop',False))
            reference[slot]=hashlib.sha256(data).hexdigest();reference_curves[slot]=curves(action)
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    complete_before=complete_snapshot();retained=retain_original_ids()
    before=snapshot(rig);old={a.name:curves(a)for a in bpy.data.actions};encoded={}
    for slot in ('IDLE','ICE_SHOT_GROUND','ICE_SHOT_AIR'):
        data,unused=export_action(profile,rig,bpy.data.actions['SUBZERO_'+slot],loop=slot=='IDLE')
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Existing reviewed native clip differs: '+slot)
        encoded[slot]=hashlib.sha256(data).hexdigest()
    rig.animation_data.action=None;scene.render.fps=60;reports={};allposes={};feet=[];boots=foot_clouds(rig)
    for slot,row in SPECIALS.items():
        rig.animation_data.action=None;poses=[]
        for tick in range(row['duration']+1):
            scene.frame_set(tick);targets=pose(rig,slot,tick,boots);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            if targets:
                grounded=slot in ('SLIDE_GROUND','LANDING_SPECIAL')or slot=='USP_GROUND'and tick<6
                if grounded:
                    error=max((rig.pose.bones['foot.'+s].head-targets[s]).length for s in ('L','R'))
                    feet.append(dict(slot=slot,tick=tick,actual_joint_target_error_m=error))
                    if error>.006:raise ValueError('Source planted foot misses exact owned target: '+str(feet[-1]))
        allposes[slot]=poses;action=bpy.data.actions.new('SUBZERO_'+slot);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for tick,matrices in enumerate(poses):
            scene.frame_set(tick)
            for bone in rig.pose.bones:bone.matrix_basis=matrices[bone.name]
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ'
                bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');previous[bone.name]=bone.rotation_euler.copy()
                bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        for name,tick in markers(slot).items():action.pose_markers.new(name).frame=tick
        for curve in _curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        data,report=export_action(profile,rig,action,loop=row.get('loop',False));reports[slot]=dict(report=report,markers=[(m.name,m.frame)for m in action.pose_markers],sha256=hashlib.sha256(data).hexdigest())
    transitions=[]
    for a,ta,b,tb in [('USP_GROUND',38,'FALL_SPECIAL',0),('USP_AIR',38,'FALL_SPECIAL',0),('FALL_SPECIAL',0,'FALL_SPECIAL',24),('FALL_SPECIAL',0,'LANDING_SPECIAL',0)]:
        error=max(abs(allposes[a][ta][n][r][c]-allposes[b][tb][n][r][c])for n in allposes[a][ta]for r in range(4)for c in range(4));transitions.append(dict(first=[a,ta],second=[b,tb],max_matrix_error=error))
        if error>2e-5:raise ValueError('Actual owned phase boundary differs: '+str(transitions[-1]))
    for slot in ('SLIDE_GROUND','SLIDE_AIR_WHIFF','LANDING_SPECIAL'):
        error=max(abs(m[r][c]-float(r==c))for m in allposes[slot][-1].values()for r in range(4)for c in range(4))
        if error>2e-5:raise ValueError('Rest endpoint differs: '+str((slot,error)))
    if snapshot(rig)!=before or any(curves(bpy.data.actions[n])!=v for n,v in old.items()):raise ValueError('Reviewed acquired body/pixels/rest/old Action curves changed')
    for slot,digest in encoded.items():
        data,unused=export_action(profile,rig,bpy.data.actions['SUBZERO_'+slot],loop=slot=='IDLE')
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Reviewed three native clips changed')
    report=dict(source=str(source),source_sha256=source_sha,actual_body_material_uv_pixels_weights_rest_exact=True,original_actions_exact=list(old),original_native_bytes=encoded,
        actions=reports,ground_joint_guides=feet,phase_boundaries=transitions,source_game_motion_supplied=False,
        adaptation='Original Smash FK/timing: classic low Slide DownB; physical rising palm UpB, no MK4 recovery or animation claim',
        native_world_motion_omitted=True,source_asset_search='Selected MK4 OBJ/MTL/PNG and MKX visual-guide archives contain no rig/motion. Public MK4 tools/decomp research is PC-focused; no verified compatible N64 source motion acquired.')
    for slot,digest in reference.items():
        if reports[slot]['sha256']!=digest or curves(bpy.data.actions['SUBZERO_'+slot])!=reference_curves[slot]:raise ValueError('Retention-only candidate changed reviewed new Action: '+slot)
    if compare_complete(complete_before,complete_snapshot()):raise ValueError('Full original shader/art/unused-ID contract changed in memory')
    report.update(retained_zero_user_ids=retained,original_contract_sha256=hashlib.sha256(json.dumps(complete_before,sort_keys=True).encode()).hexdigest(),
        reference_candidate_sha256=reference_sha,all_six_reference_clips_exact=bool(reference))
    scene['subzero_original_source_contract']=json.dumps(complete_before)
    scene['subzero_special_authoring']=json.dumps(report);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True);args.evidence_dir.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    bpy.ops.wm.open_mainfile(filepath=str(args.output),load_ui=False)
    differences=compare_complete(complete_before,complete_snapshot())
    if differences:raise ValueError('Actual saved/reloaded original source contract differs: '+json.dumps(differences))
    rig=bpy.data.objects['HumanoidRig']
    for slot,entry in reports.items():
        data,unused=export_action(profile,rig,bpy.data.actions['SUBZERO_'+slot],loop=SPECIALS[slot].get('loop',False))
        if hashlib.sha256(data).hexdigest()!=entry['sha256']:raise ValueError('Saved/reloaded new native Action differs: '+slot)
    report['saved_reload_full_source_guard_passed']=True
    if hashlib.sha256(source.read_bytes()).hexdigest()!=source_sha:raise ValueError('Canonical reviewed source changed')
    report['candidate_sha256']=hashlib.sha256(args.output.read_bytes()).hexdigest();(args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(output=str(args.output),new_actions=len(reports),original_three_exact=True)))


if __name__=='__main__':main()
