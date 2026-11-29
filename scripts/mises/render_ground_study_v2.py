"""Complete source/actual-packed geometry movies; no source or binding save."""
import argparse
import json
import os
import sys
import traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
from scripts.mises.ground_study_data_v1 import *
from scripts.mises.taunt_scene_v1 import actions,assets
from scripts.mises.native_pose import PackedPose,NativeGeometry
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.animation import pack_pose
from scripts.mises.cubic_interval import BITS


class IntegerTrack:
    def __init__(self,poses):self.poses=poses
    def sample(self,tick):
        need(int(tick)==tick and 0<=tick<len(self.poses),'Full movies require actual integer native ticks')
        return self.poses[int(tick)]


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True)
    p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True)
    p.add_argument('--audit',type=Path,required=True);p.add_argument('--audit-sha256',required=True)
    p.add_argument('--mode',choices=('source','packed'),required=True);p.add_argument('--view',choices=('front','side'),required=True)
    p.add_argument('--slot',choices=tuple(STUDY),required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    SLOT=a.slot;spec=STUDY[SLOT];ACTION=spec['action'];DURATION=spec['duration'];LOOP=spec['loop']
    MARKERS={str(q):q for q in(0,DURATION//4,DURATION//2,DURATION*3//4,DURATION)}
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,records=[],source_saved=False,game_footage=False,unbound_source_only=True)
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=verify_author(a.study_dir,a.source_sha256,a.author_sha256);audit=read(a.audit)
        need(sha(a.audit)==a.audit_sha256 and audit['schema']=='mises-ground7-source-packed-quarter-v1'
            and len(audit['final_hold_rows'])==(0 if LOOP else (DURATION-spec['move_end'])*4+1) and audit['pass_all']and audit['measurements_completed']and(audit['quarter_rows'],audit['join_rows'])==(DURATION*4+1,2) and audit['slot']==SLOT and audit['loop']==LOOP
            and audit['source_sha256']==a.source_sha256 and audit['authoring_sha256']==a.author_sha256,
            'Exact actual full resource quarters source/body/support audit required before full movies')
        bpy.ops.wm.open_mainfile(filepath=str(author['candidate']),load_ui=False)
        scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(TEMPLATE/'profile.json')
        need(scene.render.fps==60 and scene.render.fps_base==1. and len(bpy.data.actions)==32
            and assets()==author['preserved_assets']and all(actions()[n]==v for n,v in author['preserved25_actions'].items())
            and all(actions()[v['action']]==author['clips'][k]['new_action']for k,v in STUDY.items()),'Actual saved29/source25/assets/60Hz required')
        binary=(a.study_dir/'animations'/(SLOT+'.bin')).read_bytes()
        need(sha(a.study_dir/'animations'/(SLOT+'.bin'))==audit['native_format_sha256'],'Actual audit packet changed')
        tracks={}
        for j in range(26):
            pointer=(int.from_bytes(binary[j*4:j*4+4],'big')&65535)*4
            poses,end=FT.simulate16(binary,pointer,DURATION+1)
            need(end==DURATION and len(poses)==DURATION+1,'Independent actual native declared loop/finite integer reader differs')
            tracks[j]=IntegerTrack([pack_pose([pose[b]for b in BITS])for pose in poses])
        solver=PackedPose(rig,profile)if a.mode=='packed'else None
        geometry=NativeGeometry(profile,(TEMPLATE/'character.bin').read_bytes(),rig)if a.mode=='packed'else None
        def pose(tick):
            if solver:
                solver.set(tracks,tick);geometry.check(solver.world,(SLOT,tick))
            else:
                rig.animation_data.action=bpy.data.actions[ACTION];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
                scene.frame_set(tick);bpy.context.view_layer.update()
        for obj in list(scene.objects):
            if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
        for material in bpy.data.materials:
            nodes=material.node_tree.nodes;surface=nodes.get('Principled BSDF');emission=nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value=surface.inputs['Base Color'].default_value[:]
            material.node_tree.links.new(emission.outputs[0],nodes.get('Material Output').inputs['Surface'])
        scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False
        scene.cycles.max_bounces=1;scene.render.threads_mode='FIXED';scene.render.threads=2
        scene.render.resolution_x=320;scene.render.resolution_y=400;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
        scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
        points=[];actual_points=[]
        for tick in range(DURATION+1):
            pose(tick);graph=bpy.context.evaluated_depsgraph_get()
            for obj in scene.objects:
                if obj.type=='MESH':
                    e=obj.evaluated_get(graph);points.extend(e.matrix_world@Vector(v)for v in e.bound_box);mesh=e.to_mesh()
                    actual_points.extend(e.matrix_world@v.co for v in mesh.vertices);e.to_mesh_clear()
        if solver:
            for tick in(DURATION,0,*reversed(list(MARKERS.values())),0):pose(tick)
        camera=bpy.data.objects.new('MisesGroundCamera',bpy.data.cameras.new('MisesGroundCamera'));scene.collection.objects.link(camera)
        camera.data.type='ORTHO';camera.data.sensor_fit='VERTICAL';scene.camera=camera;scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
        direction=Vector((6,-.2,.3)if a.view=='side'else(0,-6,.2)).normalized()
        right=direction.cross(Vector((0,0,1))).normalized();up=right.cross(direction)
        lowh,highh=min(p.dot(right)for p in points),max(p.dot(right)for p in points)
        lowv,highv=min(p.dot(up)for p in points),max(p.dot(up)for p in points)
        center=right*((lowh+highh)/2)+up*((lowv+highv)/2);camera.location=center+direction*8
        camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale=max(highv-lowv,(highh-lowh)*400/320)*1.12;bpy.context.view_layer.update()
        inverse=np.asarray(camera.matrix_world.inverted());cloud=np.asarray(actual_points);local=cloud@inverse[:3,:3].T+inverse[:3,3]
        frame=camera.data.view_frame(scene=scene);minx,maxx=min(v.x for v in frame),max(v.x for v in frame);miny,maxy=min(v.y for v in frame),max(v.y for v in frame)
        pixels=np.stack(((local[:,0]-minx)/(maxx-minx)*320,(local[:,1]-miny)/(maxy-miny)*400),axis=1)
        low,high=pixels.min(0),pixels.max(0);margin=min(*low,320-high[0],400-high[1])
        need(margin>=2 and not np.any(local[:,2]>=0),'Actual full-motion geometry cropped or behind camera')
        for tick in range(DURATION+1):
            pose(tick);path=out/f'mises-ground-study-{SLOT}-{a.mode}-{a.view}-{tick:03d}.png'
            scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
            result['records'].append(dict(slot=SLOT,tick=tick,duration_ticks=DURATION,loop=LOOP,image=path.name,image_sha256=sha(path)));save()
        need(len(result['records'])==DURATION+1 and all(actions()[n]==v for n,v in author['preserved25_actions'].items())
             and all(actions()[v['action']]==author['clips'][k]['new_action']for k,v in STUDY.items())and sha(author['candidate'])==a.source_sha256
             and baseline()[0]==author['protected41_RAW'],'Full resource/source32/prospective41/current27 changed')
        result.update(pass_all=True,source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,audit_sha256=a.audit_sha256,
            slot=SLOT,loop=LOOP,helper_sha256=sha(__file__),source_fps=60,source_fps_base=1.,view=a.view,sequence='all',mode=a.mode,frame_count=DURATION+1,
            actual_geometry_projection=dict(all_integer_samples=DURATION+1,minimum_margin_pixels=float(margin),bounds=dict(min=low.tolist(),max=high.tolist())),
            packed_reconstruction=dict(actual_native_faces=geometry.triangles,maximum_bone_matrix_error=solver.maximum_bone_error,
                maximum_native_vertex_error=geometry.maximum_vertex_error,repeated_scrambled_order_error=geometry.repeat_error)if solver else None,
            shading_approximation=True,GPU_or_live_gameplay_verified=False,
            boundaries=['Source32 and actual native-position geometry for the complete declared ground resource; no input/physics/damage/runtime binding',
                'Existing unlit materials/CPU rendering are offline previews, not RCP or game footage'])
        save();print(json.dumps(dict(pass_all=True,frames=DURATION+1,mode=a.mode,view=a.view)),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
