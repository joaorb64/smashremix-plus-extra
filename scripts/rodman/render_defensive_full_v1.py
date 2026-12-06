"""Full213 source/packed crouch29 previews after strict840, source-only.

Original Rodman renderer math; four new clocks and explicit loop EOF policy.
Both views retain every integer pose; timed GIFs omit Wait duplicateEOF only.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.rodman import visual_contract as V
sys.path.insert(0,str(ROOT/'artifacts/rodman/defensive-neck-local-preparation-v2/proposed/scripts/rodman'))
import defensive_data_v2 as D
from defensive_data_v2 import TAKES as TILTS


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
contacts=D.contacts


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',type=Path,required=True);p.add_argument('--mode',choices=('source','packed'),required=True);p.add_argument('--study',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--audit-sha256',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--view',choices=('front','side','three-quarter'),required=True);p.add_argument('--sequence',choices=('all','contacts'),required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else None);study,out=a.study.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    D.guard_readiness(a.readiness)
    result=dict(pass_all=False,records=[],source_saved=False)
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        if any(re.fullmatch('[0-9a-f]{64}',h)is None for h in(a.source_sha256,a.author_sha256,a.audit_sha256)):raise ValueError('Actual source/author/audit64 identities required')
        package=ROOT/'extra_characters/Rodman';visual,_=V.guard(package);before=V.inventory(package);author=read(study/'authoring.json');audit=read(a.audit);source=Path(author['candidate'])
        if sha(source)!=a.source_sha256 or author['candidate_sha256']!=a.source_sha256 or sha(study/'authoring.json')!=a.author_sha256 or sha(a.audit)!=a.audit_sha256 or not author['pass_all']or not author['source_only']or author['source_Actions']!=33 or author['canonical63_RAW']!=before:raise ValueError('Actual completed33-Action source/current63 required')
        if audit.get('schema')!='rodman-defensive-source33-full840-v1'or not audit.get('full840_completed')or not audit['pass_all']or not audit['constant_Wait641_channels_exact']or(audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])!=(840,9240,9)or audit['source_sha256']!=a.source_sha256 or audit['authoring_sha256']!=a.author_sha256 or audit['retained1780_geometry_sha256']!=V.GEOMETRY or audit['all63_RAW']!=before:raise ValueError('Same-source complete strict840 and retained1780 required')
        for slot in TILTS:
            if sha(study/'animations'/(slot+'.bin'))!=audit['native_binary_sha256'][slot]or audit['native_binary_sha256'][slot]!=author['new_animation_reports'][slot]['sha256']:raise ValueError('Actual audited new binary changed: '+slot)
        profile=read(package/'profile.json')
        result.update(mode=a.mode,source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,audit_sha256=a.audit_sha256,helper_sha256=sha(__file__),source_fps=60,view=a.view,sequence=a.sequence,actual_body_faces=1992,actual_retained_ball_faces=224,held_ball_visible=False,actual_model_sha256=sha(package/'character.bin'),native_binary_sha256=audit['native_binary_sha256'],all63_RAW=before,
            boundaries=['Actual source33 or independently parsed packed25 body nodes; source actor and actual current photographic1992-face body only',
                'Ball is hidden for all new tilts, matching existing native prop ownership; no projectile or world simulation',
                'Source camera uses unlit Linear texture surfaces; packed CPU raster uses actual RGBA16 nearest texels; no cross-camera pixel equality or VI/GPU claim',
                'Native input, File constructors, physical hitboxes, victim damage, terrain and manual gameplay remain separate'])
        if a.mode=='source':
            import bpy
            from mathutils import Matrix,Vector
            from scripts.rodman.author_kit import assets,action_record,digest
            from scripts.render_action_preview import use_native_unlit_surfaces
            bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
            expected={**author['all25_reference_Actions'],**author['new4_Actions']}
            if len(bpy.data.actions)!=29 or {x.name:digest(action_record(x))for x in bpy.data.actions}!=expected or digest(assets(rig))!=author['original_source_assets_sha256']:raise ValueError('Saved29 original photograph/rig/Actions changed')
            ball=bpy.data.objects['Rodman_basketball'];ball.hide_render=True;meshes=[o for o in scene.objects if o.type=='MESH'and o!=ball]
            def assign(slot,tick):
                rig.animation_data.action=None
                for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
                action=bpy.data.actions[TILTS[slot]['action']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            for o in list(scene.objects):
                if o.type in('CAMERA','LIGHT'):bpy.data.objects.remove(o,do_unlink=True)
            use_native_unlit_surfaces(meshes);scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=2;scene.render.threads_mode='FIXED';scene.render.threads=2
            scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.fps=60;scene.render.fps_base=1;scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
            points=[]
            for slot,row in TILTS.items():
                for tick in sorted(set(range(row['duration']+1))|set(contacts(row))):
                    assign(slot,tick);graph=bpy.context.evaluated_depsgraph_get()
                    for o in meshes:
                        e=o.evaluated_get(graph);points.extend(e.matrix_world@Vector(q)for q in e.bound_box)
            low=Vector(tuple(min(q[i]for q in points)for i in range(3)));high=Vector(tuple(max(q[i]for q in points)for i in range(3)));center=(low+high)/2;direction=Vector({'front':(0,-6,0),'side':(6,0,0),'three-quarter':(3,-6,0)}[a.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[(q-center).dot(right)for q in points];ys=[(q-center).dot(up)for q in points];scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.3
            bpy.ops.object.camera_add(location=center+direction*max(6,scale*3));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
            result['camera']=dict(center=list(center),direction=list(direction),orthographic_scale=scale,fixed_for_all4=True)
            def render(slot,tick,path):
                assign(slot,tick);scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);return {}
        else:
            import numpy as np
            import model_files as MF
            import figatree as FT
            import shieldpose as SP
            from PIL import Image,ImageDraw
            from scripts.blitz_humanoid.animation import CHANNELS,decode_tracks,unpack_pose
            from scripts.rodman.render_kit_packed import raster
            f=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);h=f.details['hi'];geometry,_=MF.decode_model(f,h['joints'],h['mobjs'],[(j.index,j.dl)for j in h['joints']])
            if len(geometry.tris)!=1992:raise ValueError('Actual retained photographic actor topology required')
            mats={};tiles={}
            for key,d in geometry.materials.items():
                if not d['tex_on']:mats[key]=None;continue
                w,ht=MF.texture_dimensions(d['size'],d['wrap']);fmt,bits=d['tile']
                if(fmt,bits)!=(0,2)or d['img']is None or not 1<=w*ht<=2048:raise ValueError('Actual native photograph RGBA16 tile contract changed')
                mats[key]=MF.decode_texture(f.char,d['img'],fmt,bits,w,ht,d['pal']);tiles[d['img']]=dict(width=w,height=ht,sha256=hashlib.sha256(f.char[d['img']:d['img']+w*ht*2]).hexdigest())
            points=np.asarray([c[1]for t in geometry.tris for c in t.corners],float);owners=np.asarray([c[0]for t in geometry.tris for c in t.corners],int);colors=[np.asarray([c[4]for c in t.corners],float)for t in geometry.tris];uv=[np.asarray([(c[3][0]-t.tile_ul[0],c[3][1]-t.tile_ul[1])for c in t.corners],float)for t in geometry.tris];textures=[mats[t.material]for t in geometry.tris];tracks={};independent_rows=0
            for slot,row in TILTS.items():
                data=(study/'animations'/(slot+'.bin')).read_bytes();tracks[slot]=decode_tracks(data,26);independent=FT.load(f,data,0,1)
                if independent['frames']!=row['duration']+1 or independent['loop']!=row['loop']or independent['entries']!=26:raise ValueError('Actual new native25/unused29 clock changed')
                for tick in range(row['duration']+1):
                    for i in range(25):
                        v=independent['values'][SP.joint_name(i+4)]
                        if max(abs(v[k][tick]-x)for k,x in zip(CHANNELS,unpack_pose(tracks[slot][i].sample(tick))))>1e-9:raise ValueError('Independent native parser differs')
                        independent_rows+=1
            def cloud(slot,tick):
                worlds=[]
                for j in profile['joints']:
                    v=unpack_pose(tracks[slot][j['index']].sample(tick));m=np.eye(4);m[:3,:3]=MF.rot_zyx(*v[:3])@np.diag(v[6:]);m[:3,3]=v[3:6];worlds.append(m if j['parent']is None else worlds[j['parent']]@m)
                q=np.empty_like(points)
                for owner in set(owners.tolist()):
                    ids=np.where(owners==owner)[0];q[ids]=(points[ids]@worlds[owner][:3,:3].T+worlds[owner][:3,3])*audit['default_size_applied_once']
                if a.view=='three-quarter':
                    c,s=2/np.sqrt(5),1/np.sqrt(5);q=q@np.asarray([[c,0,-s],[0,1,0],[s,0,c]]).T
                return q
            def fingerprint(q):return hashlib.sha256(q.astype('>f8').tobytes()).hexdigest()
            fingerprints={};low=np.full(3,np.inf);high=np.full(3,-np.inf)
            for slot,row in TILTS.items():
                for tick in sorted(set(range(row['duration']+1))|set(contacts(row))):
                    q=cloud(slot,tick);low=np.minimum(low,q.min(axis=0));high=np.maximum(high,q.max(axis=0));fingerprints[slot,tick]=fingerprint(q)
            for slot,tick in [*reversed(list(fingerprints)),*fingerprints]:
                if fingerprint(cloud(slot,tick))!=fingerprints[slot,tick]:raise ValueError('Scrambled/repeated native cloud changed')
            result.update(original_RGBA16_tiles=list(tiles.values()),independent_integer_decoder_rows=independent_rows,all_family_clouds_repeat_exact=True,camera=dict(low=low.tolist(),high=high.tolist(),fixed_for_all4=True))
            def render(slot,tick,path,early_z=True):
                q=cloud(slot,tick)
                if fingerprint(q)!=fingerprints[slot,tick]:raise ValueError('Render-time native cloud differs')
                rows=[(tri,colors[i],uv[i],textures[i])for i,tri in enumerate(q.reshape((-1,3,3)))];margin=raster(rows,path,(2,1,0)if a.view=='side'else(0,1,2),low,high,'Rodman '+slot+' / '+str(tick)+' / actual packed',early_z)
                with Image.open(path)as im:
                    im=im.convert('RGB');d=ImageDraw.Draw(im);d.rectangle((0,355,383,383),fill=(29,36,47));d.text((8,355),'Actual packed photographic body / no held ball',fill=(200,210,225));d.text((8,369),'World movement, contact, VI/GPU omitted',fill=(180,195,210));im.save(path)
                return dict(margin_pixels=margin)
        for slot,row in TILTS.items():
            frames=[];ticks=range(row['duration']+1)if a.sequence=='all'else contacts(row)
            for tick in ticks:
                path=out/(slot.lower()+'-'+str(len(result['records'])).zfill(4)+'.png');extras=render(slot,tick,path);frame=dict(action=row['action'],slot=slot,tick=tick,duration_ticks=row['duration'],view=a.mode+'-'+a.view,image=path.name,sha256=sha(path),held_ball_visible=False,**extras);frames.append(frame);result['records'].append(frame);save()
        if a.mode=='packed':
            first=result['records'][0];repeat=out/'repeat-first-no-earlyZ.png';render(first['slot'],first['tick'],repeat,False)
            if sha(repeat)!=first['sha256']:raise ValueError('Actual first raster differs without early-Z')
            result['first_raster_without_earlyZ_exact']=True
            if a.sequence=='contacts':
                board=Image.new('RGB',(7*160,4*190),(24,30,40));draw=ImageDraw.Draw(board)
                for i,r in enumerate(result['records']):
                    with Image.open(out/r['image'])as im:thumb=im.convert('RGB');thumb.thumbnail((160,160))
                    x,y=(i%7)*160,(i//7)*190;board.paste(thumb,(x+(160-thumb.width)//2,y));draw.text((x+4,y+163),r['slot']+' '+str(r['tick']),fill='white')
                board.save(out/'all28-packed-front-RAW.png');result['all28_contact_board_sha256']=sha(out/'all28-packed-front-RAW.png')
        required=213 if a.sequence=='all'else 28
        if len(result['records'])!=required or V.inventory(package)!=before or sha(source)!=a.source_sha256:raise ValueError('Complete read-only213/full or28/contact frames required')
        if a.sequence=='all':
            for slot,row in TILTS.items():
                manifest=dict(pass_all=True,source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,audit_sha256=a.audit_sha256,source_fps=60,duration_ticks=row['duration'],loop=row['loop'],mode=a.mode,frames=[r for r in result['records']if r['slot']==slot])
                (out/(slot.lower()+'-movie.json')).write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
        result.update(pass_all=True,frame_count=required,all_source63_unchanged=True);save();print(json.dumps(dict(pass_all=True,mode=a.mode,frames=required,view=a.view,sequence=a.sequence)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
