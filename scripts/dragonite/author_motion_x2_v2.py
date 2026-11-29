"""Fresh source96/48 takes with actual x2 Main-derived runtime metadata.

Original scene, meshes, source27,32 source-space bones and old Actions remain
references. The native profile is authoritative, not old Blender attributes.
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import motion_x2_support_v2 as X
from scripts.dragonite import motion_support as S
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.preview_runtime_texture256 import geometry


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1','Coordinator sole existing resource helper required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('candidate','native-audit','views','root-review','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=False)
    result = dict(pass_all=False,source_only=True,installed=False,actual_native_motion578_positive=None)
    def save():D.write(a.output/'authoring.json',result)
    try:
        X.require_frozen(a.readiness)
        fit,old,proof = X.require_neutral(a.candidate,a.native_audit,a.views,a.root_review)
        bpy.ops.wm.open_mainfile(filepath=old['candidate'],load_ui=False)
        actor,rig = bpy.data.objects['DragoniteNativeFit256_CANDIDATE'],bpy.data.objects['DragoniteNativeRig32']
        original,reference = bpy.data.objects['DragoniteOriginalWiiU'],bpy.data.objects['DragoniteSourceRig27']
        original_geometry,actor_geometry = S.digest(geometry(original,reference)),S.digest(geometry(actor,rig))
        original_actions = S.actions_record(bpy)
        packed = {im.name:hashlib.sha256(im.packed_file.data).hexdigest()for im in bpy.data.images if im.packed_file}
        D.need(len(rig.data.bones) == 32 and len(reference.data.bones) == 27 and
               len(actor.data.vertices) == 785 and len(actor.data.polygons) == 1554 and
               len(set(fit['vertex_runtime_owners'])) == 24,'All original source32/27/785/1554/24 required')
        # New custom metadata is explicitly linked to the actual own Main.
        # Source edit-bone frames/geometry are not rescaled or overwritten.
        metadata = dict(schema='dragonite-x2-matched-native-source-metadata-v1',
            Main_sha256=proof['main_sha256'],character_sha256=proof['character_sha256'],
            profile_sha256=proof['profile_sha256'],native_joint_attributes=fit['native_joint_attributes'],
            model_units_factor=2.,default_Size=1.25,old_scene_native_metadata_not_authoritative=True)
        rig['dragonite_matched_x2_native_contract'] = json.dumps(metadata,sort_keys=True)
        rig.animation_data_create();bpy.context.scene.render.fps=60;bpy.context.scene.render.fps_base=1.
        conversion = np.asarray(fit['authoring_to_runtime']);inverse = np.linalg.inv(conversion)
        axis = conversion[:3,:3]/fit['uniform_native_units_per_source_unit']
        helpers = {r['index']for r in fit['joints']if r['original_carrier_index']in(5,14,27)}
        rest = {r['name']:rig.data.bones[r['name']].matrix_local.copy()for r in fit['joints']}
        for slot,clip in X.CLIPS.items():
            D.need(clip['action'] not in bpy.data.actions,'Never replace existing source Action')
            action = bpy.data.actions.new(clip['action']);action.use_fake_user=True
            action['provenance'] = 'Original Dragonite96/48 source design; explicit x2 runtime units; no donor motion'
            action['native_motion_flags']=0;action['duration_ticks']=clip['duration'];action['native_ordinary_entry_count']=30
            rig.animation_data.action=action
            for tick in range(clip['duration']+1):
                source_targets=[]
                for native in X.desired(old,slot,tick):
                    source=np.eye(4);source[:3,:3]=axis.T@native[:3,:3];source[:3,3]=(inverse@np.r_[native[:3,3],1])[:3]
                    source_targets.append(Matrix(source.tolist()))
                for row in fit['joints']:
                    index,name,parent=row['index'],row['name'],row['parent'];bone=rig.pose.bones[name]
                    if index in helpers:bone.matrix_basis=Matrix.Identity(4);continue
                    base=rest[name]if parent is None else source_targets[parent]@rest[fit['joints'][parent]['name']].inverted()@rest[name]
                    bone.rotation_mode='QUATERNION';bone.matrix_basis=base.inverted()@source_targets[index]
                    for field in ('location','rotation_quaternion','scale'):bone.keyframe_insert(field,frame=tick,group=name)
                bpy.context.view_layer.update()
            curves=list(action.fcurves)if action.is_action_legacy else[c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
            for curve in curves:
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            if slot=='WALK':
                action.pose_markers.new('L_CONTACT').frame=0;action.pose_markers.new('R_CONTACT').frame=24
            action.pose_markers.new('LOOP').frame=clip['duration']
        rig.animation_data.action=bpy.data.actions[X.CLIPS['IDLE']['action']]
        if rig.animation_data.action.slots:rig.animation_data.action_slot=rig.animation_data.action.slots[0]
        bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
        D.need(S.digest(geometry(original,reference)) == original_geometry and S.digest(geometry(actor,rig)) == actor_geometry,
               'Source author changed source geometry/UV/normals/weights/bind frames')
        actions=S.actions_record(bpy)
        source=a.output/'dragonite-x2-idle-walk-source-CANDIDATE.blend'
        bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(source.resolve()),relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(source.resolve()),load_ui=False)
        actor,rig=bpy.data.objects['DragoniteNativeFit256_CANDIDATE'],bpy.data.objects['DragoniteNativeRig32']
        D.need(S.actions_record(bpy) == actions and
            S.digest(geometry(bpy.data.objects['DragoniteOriginalWiiU'],bpy.data.objects['DragoniteSourceRig27'])) == original_geometry and
            S.digest(geometry(actor,rig)) == actor_geometry and json.loads(rig['dragonite_matched_x2_native_contract']) == metadata and
            all(hashlib.sha256(bpy.data.images[n].packed_file.data).hexdigest() == h for n,h in packed.items()),
            'Saved/readback x2 source lost original art/rig/Actions/images or actual Main metadata')
        (a.output/'animations').mkdir();clips={}
        for slot,row in X.CLIPS.items():
            binary,report=S.write_clip(bpy,rig,fit,bpy.data.actions[row['action']],row['duration'])
            path=a.output/'animations'/(slot+'.bin');path.write_bytes(binary)
            clips[slot]=dict(action=row['action'],sha256=D.sha(path),bytes=len(binary),report=report,
                helper_rest_contract='Actual x2 descriptor rest; original1x helper reference unchanged elsewhere')
        D.need(all(S.actions_record(bpy).get(n) == h for n,h in original_actions.items()),'Source author changed an original Action')
        X.require_frozen(a.readiness)
        result.update(pass_all=True,candidate=str(source.resolve()),candidate_sha256=D.sha(source),fit_RAW=json.dumps(fit,indent=2)+'\n',
            matched_profile_sha256=proof['profile_sha256'],matched_Main_sha256=proof['main_sha256'],matched_character_sha256=proof['character_sha256'],
            actual_neutral_candidate_sha256=X.ACTUAL_X2_CANDIDATE_SHA256,actual_native785_sha256=X.ACTUAL_X2_NATIVE785_SHA256,
            actual_root8review_sha256=X.ACTUAL_ROOT_X2_VIEWS_REVIEW_SHA256,original_source_fit_sha256=D.FIT,
            original27_reference_geometry_sha256=original_geometry,fitted785_1554_UV_normals24owners_geometry_sha256=actor_geometry,
            preserved_reference_Actions=original_actions,all_Actions=actions,new_clips=clips,
            original_and_reviewed_packed_images=packed,native_metadata=metadata,
            source_vertices=785,source_faces=1554,source_reference_bones=27,native_descriptor_frames=32,
            ordinary_animation_entry_order=S.traversal(fit),default_actor_Size=1.25,source_fps=60,
            helper_sha256=D.sha(__file__),source_motion578_and_actual_native_player_not_accepted=True)
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
