"""Measure actual saved cleaver center against the native hand-local muzzle."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.signature_data import align_projectile_source


def derive(profile,rig,stage=None):
    if stage:
        manifest=json.loads((stage/'source-manifest.json').read_text());alignment=manifest['projectile_source']
        return Vector(alignment['native_hand_local_muzzle']),Vector(alignment['unscaled_hand_center_model_native']),alignment
    obj=bpy.data.objects['DrMundoBonesawSource'];mesh=obj.data
    triangles=[[(tuple(round(v*333.333333333) for v in mesh.vertices[i].co),(255,255,255,255))
                for i in polygon.vertices] for polygon in mesh.polygons]
    _,alignment=align_projectile_source(triangles)
    projectile_center=Vector(alignment['source_grip_center_native'])
    rotation=Matrix(alignment['model_to_projectile_rotation'])
    model_center=rotation.inverted()@projectile_center
    hand=next(j['index'] for j in profile['joints'] if j['name']=='hand.R')
    rest_native=runtime_world_matrices(profile)[hand]
    local=rest_native.to_3x3().inverted()@model_center
    return local,model_center,alignment


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--blend',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--profile',type=Path,default=ROOT/'extra_characters/DrMundo/profile.json')
    p.add_argument('--stage',type=Path,help='Use exact emitted actor-scaled WP center and generated unscaled muzzle')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=args.blend.resolve();digest=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig']
    profile=load_profile(args.profile);local,model_center,alignment=derive(profile,rig,args.stage)
    actor_size=alignment.get('default_fighter_size',1.0)
    if args.stage:
        from scripts.drmundo.audit_visual_chain import audit
        chain_proof=audit(args.stage,args.profile)
    else:chain_proof=None
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inverse=conversion.inverted()
    hand=rig.data.bones['hand.R'];rest_center=hand.head_local+inverse.to_3x3()@model_center
    native_rest=runtime_world_matrices(profile)[next(j['index'] for j in profile['joints'] if j['name']=='hand.R')]
    samples=[]
    for slot in ('BONESAW_GROUND','BONESAW_AIR'):
        rig.animation_data.action=bpy.data.actions['DRMUNDO_'+slot]
        for frame in (0,6,10,12,14,19,28,46):
            bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
            deformation=rig.pose.bones['hand.R'].matrix@hand.matrix_local.inverted()
            held_center=conversion@(deformation@rest_center)
            zero_muzzle=conversion@rig.pose.bones['hand.R'].head
            native_pose=conversion@deformation@inverse@native_rest
            derived_muzzle=native_pose@local
            error=(held_center-derived_muzzle).length
            if error>1e-3:raise ValueError('Derived muzzle does not match actual held source center')
            for facing in (-1,1):
                stage=Matrix.Rotation(facing*math.pi/2,3,'Y')
                held_stage=stage@held_center*actor_size;derived_stage=stage@derived_muzzle*actor_size;zero_stage=stage@zero_muzzle*actor_size
                xy_error=(Vector(held_stage[:2])-Vector(derived_stage[:2])).length
                samples.append(dict(slot=slot,frame=frame,facing=facing,held_center_model_native=list(held_center),
                    held_center_stage_native=list(held_stage),zero_local_muzzle_stage_native=list(zero_stage),
                    zero_local_muzzle_native=list(zero_muzzle),zero_local_center_error_native=(held_center-zero_muzzle).length,
                    derived_local_muzzle_native=list(derived_muzzle),derived_stage_native=list(derived_stage),
                    derived_stage_xy_error_native=xy_error,derived_error_native=error))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError('Cast audit changed source')
    args.output=args.output.resolve();args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(blend_sha256=digest,source='actual saved projectile mesh and hand rest/pose matrices',
        proposed_local_point=list(local),source_grip_to_center_model_native=list(model_center),alignment=alignment,
        default_topn_scale=actor_size,actual_native_visual_chain=chain_proof,
        muzzle_is_unscaled_hand_local_and_native_transform_applies_topn_once=True,
        samples=samples,native_projectile_depth_forced_to_stage_plane_zero=True,
        timing_velocity_damage_unchanged=True,installed=False,live_gameplay_verified=False),indent=2)+'\n')
    print(json.dumps(dict(proposed_native_hand_local_point=list(local),zero_muzzle_center_distance_native=model_center.length)))


if __name__=='__main__':main()
