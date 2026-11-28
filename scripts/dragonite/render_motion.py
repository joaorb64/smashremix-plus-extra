"""Full timed saved-source/decoded-position front/side loop studies.

The decoded view uses actual ordinary30 BINs and the audited int16 position
study. It is not an emitted native display/cache/material or hardware render.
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
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import motion_support as S
from scripts.dragonite.motion_data import CLIPS
from scripts.dragonite.audit_motion import transform


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for n in('study','audit','output'):p.add_argument('--'+n,type=Path,required=True)
    for n in('source-sha256','author-sha256','audit-sha256'):p.add_argument('--'+n,required=True)
    p.add_argument('--mode',choices=('source','decoded-position'),required=True);p.add_argument('--view',choices=('front','side'),required=True)
    p.add_argument('--diagnostic-rejected-study',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study,out=a.study.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,source_saved=False,mode=a.mode,view=a.view,frames=[],native_GPU_or_emitted_model_verified=False)
    def save():(out/'preview.json').write_bytes(S.encode(result))
    try:
        author=json.loads((study/'authoring.json').read_bytes());audit=json.loads(a.audit.read_bytes());fit=json.loads(author['fit_RAW'])
        if (S.sha(study/'authoring.json')!=a.author_sha256 or S.sha(a.audit)!=a.audit_sha256 or S.sha(author['candidate'])!=a.source_sha256
                or author['candidate_sha256']!=a.source_sha256 or audit['source_sha256']!=a.source_sha256 or audit['author_sha256']!=a.author_sha256
                or not author['pass_all']or audit['actual_quarter_rows']!=578):raise ValueError('Actual saved-source/full578 same-source audit required')
        if not audit['pass_all']and not a.diagnostic_rejected_study:raise ValueError('Rejected full audit may render only as explicitly labeled diagnostic evidence')
        positions=a.audit.parent/'fitted-native-position-study.json'
        if S.sha(positions)!=audit['fitted_position_study_sha256']:raise ValueError('Actual audited int16 fitted position study changed')
        payload=json.loads(positions.read_bytes());bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
        actor=bpy.data.objects['DragoniteNativeFit256_CANDIDATE'];rig=bpy.data.objects['DragoniteNativeRig32'];scene=bpy.context.scene
        if S.actions_record(bpy)!=author['all_Actions']:raise ValueError('Actual saved source Actions changed')
        for obj in list(scene.objects):
            if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
        conversion=np.asarray(fit['authoring_to_runtime']);inverse=np.linalg.inv(conversion);axis=conversion[:3,:3]/fit['uniform_native_units_per_source_unit']
        local=np.asarray(payload['all785_native_int16_positions'],float);owners=np.asarray(payload['all785_runtime_owners'],int)
        corners=np.asarray(payload['source_corner_normals'],float);corner_owners=owners[np.asarray([loop.vertex_index for loop in actor.data.loops],int)]
        display=actor
        if a.mode=='decoded-position':
            display=actor.copy();display.data=actor.data.copy();display.name='DragoniteDecodedPositionStudy_ONLY';scene.collection.objects.link(display)
            display.parent=None;display.matrix_world=Matrix.Identity(4);display.modifiers.clear();actor.hide_render=True
        points=np.asarray([tuple(actor.matrix_world@v.co)for v in actor.data.vertices]);lo,hi=points.min(0),points.max(0);center=Vector(((lo+hi)/2).tolist());extent=float(np.ptp(points,axis=0).max())
        scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=False;scene.cycles.max_bounces=2
        scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=640;scene.render.resolution_y=544;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
        if scene.world is None:scene.world=bpy.data.worlds.new('DragoniteMotionStudyWorld')
        scene.world.color=(.15,.15,.15)
        data=bpy.data.cameras.new('DragoniteMotionFixedCamera');camera=bpy.data.objects.new('DragoniteMotionFixedCamera',data);scene.collection.objects.link(camera);scene.camera=camera
        direction=Vector((0,-1,0)if a.view=='front'else(1,0,0));camera.location=center+direction*extent*5;camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
        data.type='ORTHO';data.ortho_scale=extent*1.35;data.clip_end=extent*40
        lamp_data=bpy.data.lights.new('DragoniteMotionLight','AREA');lamp=bpy.data.objects.new('DragoniteMotionLight',lamp_data);scene.collection.objects.link(lamp)
        lamp.location=center+Vector((2,-3,4))*extent;lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler();lamp_data.energy=1500*extent*extent;lamp_data.shape='DISK';lamp_data.size=extent*4
        for slot,row in CLIPS.items():
            action=bpy.data.actions[row['action']];binary=study/'animations'/(slot+'.bin')
            if S.sha(binary)!=author['new_clips'][slot]['sha256']:raise ValueError('Actual source-exported native BIN changed')
            tracks=S.decode_clip(binary.read_bytes(),30)
            for tick in range(row['duration']+1):
                S.frames(bpy,rig,fit,action,tick)
                if a.mode=='decoded-position':
                    world=S.decoded_worlds(fit,tracks,tick);native=transform(local,owners,world);source=native@inverse[:3,:3].T+inverse[:3,3]
                    for vertex,position in zip(display.data.vertices,source):vertex.co=position.tolist()
                    normals=np.empty_like(corners)
                    for owner in set(corner_owners):
                        ids=np.flatnonzero(corner_owners==owner);bind=np.asarray(fit['joints'][owner]['bind_world_native'])[:3,:3]
                        change=axis.T@np.linalg.inv(world[owner][:3,:3]).T@bind.T@axis
                        normals[ids]=corners[ids]@change.T;normals[ids]/=np.linalg.norm(normals[ids],axis=1)[:,None]
                    display.data.normals_split_custom_set(normals.tolist());display.data.update();bpy.context.view_layer.update()
                path=out/(slot.lower()+'-%04d.png'%tick);scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
                result['frames'].append(dict(slot=slot,tick=tick,path=str(path),image=path.name,action=row['action']+'-'+a.mode,
                                             view=a.view,sha256=S.sha(path),full_loop_endpoint=tick==row['duration']))
            clip_proof=dict(pass_all=True,source_fps=60,source_sha256=a.source_sha256,duration_ticks=row['duration'],loop=True,
                            frames=[r for r in result['frames']if r['slot']==slot],mode=a.mode,view=a.view,
                            source_motion_audit_passed=audit['pass_all'],diagnostic_rejected_study=not audit['pass_all'],native_GPU_or_emitted_model_verified=False)
            (out/(slot.lower()+'-preview.json')).write_bytes(S.encode(clip_proof))
            save()
        if len(result['frames'])!=146 or S.sha(author['candidate'])!=a.source_sha256:raise ValueError('All146 raw frames and unchanged saved source required')
        result.update(pass_all=True,source_sha256=a.source_sha256,author_sha256=a.author_sha256,audit_sha256=a.audit_sha256,
                      source_fps=60,default_actor_Size_for_audit=2.5,all146_RAW_frames=True,full_loop_endpoints_included=True,
                      source_motion_audit_passed=audit['pass_all'],diagnostic_rejected_study=not audit['pass_all'],
                      source_512_and_reviewed256_image_hashes=author['original_and_reviewed_packed_images'],
                      helper_sha256=S.sha(__file__),boundary='CPU Cycles/source256 material; decoded ordinary30/int16 position representation only, no actual emitted cache/material/File or GPU filtering proof')
        save();print(json.dumps(dict(pass_all=True,RAW_frames=146,mode=a.mode,view=a.view,source_native_study_accepted=audit['pass_all'])))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
