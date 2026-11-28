"""Fresh original Idle/grounded Walk source study from reviewed own32 fit.

No native/model install, donor absolute motion or callbacks. The saved source
and its original27 reference are read back before ordinary30 clip generation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite.motion_data import CLIPS,desired,traversal,DEFAULT_SIZE,STRIDE,LIFT
from scripts.dragonite import motion_support as S
from scripts.dragonite.preview_runtime_texture256 import geometry


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fit',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);fitdir=a.fit.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,installed=False,native_fighter=False,source_only=True)
    def save():(out/'authoring.json').write_bytes(S.encode(result))
    try:
        fit=json.loads((fitdir/'native-fit-study.json').read_bytes());review=json.loads((fitdir/'root-neutral-visual-review-v1.json').read_bytes())
        if (S.sha(fitdir/'native-fit-study.json')!=S.FIT or S.sha(fitdir/'root-neutral-visual-review-v1.json')!=S.REVIEW
                or not fit['pass_neutral_fit']or not review['accepted_for_bounded_native_motion_and_cache_study']
                or S.sha(fit['candidate'])!=S.NEUTRAL or fit['proposed_default_actor_Size']!=DEFAULT_SIZE):raise ValueError('Actual reviewed native32 neutral fit/defaultSize2.5 required')
        originals={**fit['original_supplied_files'],**fit['donor_pair_sha256']}
        if any(S.sha(n)!=h for n,h in originals.items()):raise ValueError('Preserve every actual supplied source/native guide input')
        bpy.ops.wm.open_mainfile(filepath=fit['candidate'],load_ui=False)
        actor=bpy.data.objects['DragoniteNativeFit256_CANDIDATE'];rig=bpy.data.objects['DragoniteNativeRig32']
        original=bpy.data.objects['DragoniteOriginalWiiU'];reference=bpy.data.objects['DragoniteSourceRig27']
        old_reference=S.digest(geometry(original,reference));old_actor=S.digest(geometry(actor,rig));old_actions=S.actions_record(bpy)
        packed={im.name:hashlib.sha256(im.packed_file.data).hexdigest()for im in bpy.data.images if im.packed_file}
        if len(rig.data.bones)!=32 or len(reference.data.bones)!=27 or len(actor.data.vertices)!=785 or len(actor.data.polygons)!=1554 or len(set(fit['vertex_runtime_owners']))!=24:
            raise ValueError('All32 fitted/27 original frames,24 owners and785/1554 geometry required')
        rig.animation_data_create();bpy.context.scene.render.fps=60;bpy.context.scene.render.fps_base=1.
        conversion=np.asarray(fit['authoring_to_runtime']);inverse=np.linalg.inv(conversion);axis=conversion[:3,:3]/fit['uniform_native_units_per_source_unit']
        helper={r['index']for r in fit['joints']if r['original_carrier_index']in(5,14,27)}
        rest={r['name']:rig.data.bones[r['name']].matrix_local.copy()for r in fit['joints']}
        for slot,clip in CLIPS.items():
            if clip['action']in bpy.data.actions:raise ValueError('Never replace an existing source Action')
            action=bpy.data.actions.new(clip['action']);action.use_fake_user=True
            action['provenance']='Original Dragonite source-derived study; not Wii U supplied motion/Bowser absolute TRS'
            action['native_motion_flags']=0;action['duration_ticks']=clip['duration'];action['native_ordinary_entry_count']=30
            rig.animation_data.action=action
            for tick in range(clip['duration']+1):
                targets=desired(fit,slot,tick)
                source_targets=[]
                for native in targets:
                    source=np.eye(4);source[:3,:3]=axis.T@native[:3,:3];source[:3,3]=(inverse@np.r_[native[:3,3],1])[:3]
                    source_targets.append(Matrix(source.tolist()))
                for row in fit['joints']:
                    i,name,parent=row['index'],row['name'],row['parent'];bone=rig.pose.bones[name]
                    if i in helper:bone.matrix_basis=Matrix.Identity(4);continue
                    target=source_targets[i]
                    if parent is None:base=rest[name]
                    else:
                        parent_name=fit['joints'][parent]['name'];base=source_targets[parent]@rest[parent_name].inverted()@rest[name]
                    bone.rotation_mode='QUATERNION';bone.matrix_basis=base.inverted()@target
                    for field in('location','rotation_quaternion','scale'):bone.keyframe_insert(field,frame=tick,group=name)
                bpy.context.view_layer.update()
            curves=list(action.fcurves)if action.is_action_legacy else[c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
            for curve in curves:
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            for name,frame in([('L_CONTACT',0),('R_CONTACT',clip['duration']/2)]if slot=='WALK'else[]):action.pose_markers.new(name).frame=round(frame)
            action.pose_markers.new('LOOP').frame=clip['duration']
        rig.animation_data.action=bpy.data.actions[CLIPS['IDLE']['action']]
        if rig.animation_data.action.slots:rig.animation_data.action_slot=rig.animation_data.action.slots[0]
        bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
        if S.digest(geometry(original,reference))!=old_reference or S.digest(geometry(actor,rig))!=old_actor:raise ValueError('New takes changed original27/fitted geometry/UV/normals/rigid ownership')
        before_actions=S.actions_record(bpy)
        candidate=out/'dragonite-idle-walk-source-CANDIDATE.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        actor=bpy.data.objects['DragoniteNativeFit256_CANDIDATE'];rig=bpy.data.objects['DragoniteNativeRig32']
        if (S.digest(geometry(bpy.data.objects['DragoniteOriginalWiiU'],bpy.data.objects['DragoniteSourceRig27']))!=old_reference
                or S.digest(geometry(actor,rig))!=old_actor or S.actions_record(bpy)!=before_actions
                or any(hashlib.sha256(bpy.data.images[n].packed_file.data).hexdigest()!=h for n,h in packed.items())):
            raise ValueError('Saved source/readback changed reference/mesh/UV/skin/Actions/original512 or reviewed256 image')
        clips={};(out/'animations').mkdir()
        for slot,row in CLIPS.items():
            binary,report=S.write_clip(bpy,rig,fit,bpy.data.actions[row['action']],row['duration']);(out/'animations'/(slot+'.bin')).write_bytes(binary)
            clips[slot]=dict(action=row['action'],sha256=hashlib.sha256(binary).hexdigest(),bytes=len(binary),report=report)
        if any(S.actions_record(bpy).get(n)!=h for n,h in old_actions.items())or any(S.sha(n)!=h for n,h in originals.items())or S.sha(fit['candidate'])!=S.NEUTRAL:
            raise ValueError('Source-only author/export changed a reference input')
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=S.sha(candidate),fit_sha256=S.FIT,fit_candidate_sha256=S.NEUTRAL,
            fit_review_sha256=S.REVIEW,fit_RAW=(fitdir/'native-fit-study.json').read_bytes().decode(),original27_reference_geometry_sha256=old_reference,
            fitted785_1554_UV_normals24owners_geometry_sha256=old_actor,preserved_reference_Actions=old_actions,all_Actions=before_actions,new_clips=clips,
            original_and_reviewed_packed_images=packed,original_supplied_and_donor_inputs=originals,default_actor_Size=DEFAULT_SIZE,
            source_vertices=785,source_faces=1554,source_reference_bones=27,native_descriptor_frames=32,ordinary_animation_entry_order=traversal(fit),
            native_helper_local_contract_unchanged=True,native_helper_runtime15_NULL_8_31_hidden_absent=True,raw_Bowser_motion_or_callbacks_used=False,
            original_defaults=dict(Idle_duration=96,Walk_duration=48,Walk_stride_native=STRIDE,Walk_lift_native=LIFT,
                                   proposed_world_travel_native_per_tick=2*STRIDE/CLIPS['WALK']['duration'],in_place_animation=True,
                                   actual_game_physics_not_installed=True,open_source_hands=True),
            strict_full_surface_sole_loop_rigidity_and_full_source_native_movie_acceptance_pending=True,helper_sha256=S.sha(__file__),
            support_helper_sha256=S.sha(ROOT/'scripts/dragonite/motion_support.py'),data_helper_sha256=S.sha(ROOT/'scripts/dragonite/motion_data.py'))
        save();print(json.dumps(dict(pass_all=True,new_source_Actions=2,descriptor_frames=32,ordinary_entries=30,installed=False)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
