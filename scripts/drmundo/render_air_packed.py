"""Actual5295 native vertices/UV/RGBA16 with copied hidden roots exactly once.

Prospective owned body decoding plus recorded native hidden/TRS observations;
world movement, terrain, native VI and full prospective body execution are not
claimed by this raster. Source skin correspondence is a separate strict audit.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.drmundo.air_data import SLOTS
from scripts.drmundo.air_layout import split_body
from scripts.drmundo.native_recovery import local,triangles
from scripts.drmundo.render_motions_packed import render
PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--native-phase',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--sequence',choices=('contacts','all',*SLOTS),required=True);p.add_argument('--view',choices=('front','side'),default='side');p.add_argument('--slots',nargs='+',choices=SLOTS);a=p.parse_args();folder=a.study_dir.resolve();output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Preserve earlier actual packed renders')
    if a.slots and(a.sequence not in('contacts','all')or len(a.slots)!=len(set(a.slots))):raise ValueError('Unique --slots may filter contacts/all only')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));audit=json.loads(a.audit.read_text(encoding='utf-8'));phase=json.loads(a.native_phase.read_text(encoding='utf-8'));reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'))
    if not audit['pass_all']or audit['source_sha256']!=sha(author['candidate'])or sha(author['candidate'])!=author['candidate_sha256']or sha(a.native_phase)!=author['native_phase_sha256']or sha(a.reference_dir/'reference.json')!=author['reference_sha256']or not phase['pass_all']or any(sha(PACKAGE/n)!=h for n,h in author['baseline239_files'].items()):raise ValueError('Exact source/full audit/native root/reference/239 baseline required')
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']]);expected=Counter();actual=Counter()
    for joint in detail['joints']:
        if joint.dl is None or fighter.char[joint.dl]==0xDF:continue
        expected.update((joint.index,tuple((tuple(q),tuple(c))for q,c in tri))for tri in triangles(fighter.char,joint.dl,profile['donor']['character']['table_head']))
    for tri in geometry.tris:actual[tri.joint,tuple((tuple(c[1]),tuple(c[4]))for c in tri.corners)]+=1
    if len(geometry.tris)!=5295 or actual!=expected or sha(PACKAGE/'character.bin')!=audit['model_sha256']:raise ValueError('Actual5295 native face/color walker identity differs')
    materials={};tiles={}
    for key,desc in geometry.materials.items():
        if not desc['tex_on']:materials[key]=None;continue
        width,height=MF.texture_dimensions(desc['size'],desc['wrap']);fmt,bits=desc['tile'];offset=desc['img']
        if (fmt,bits)!=(0,2)or offset is None or not 1<=width*height<=2048:raise ValueError('Actual native RGBA16 source tile contract differs')
        materials[key]=MF.decode_texture(fighter.char,offset,fmt,bits,width,height,desc['pal']);tiles[offset]=dict(offset=offset,width=width,height=height,sha256=hashlib.sha256(fighter.char[offset:offset+width*height*2]).hexdigest())
    if len(tiles)!=16:raise ValueError('All16 selected classic source tiles required')
    corners=[c for tri in geometry.tris for c in tri.corners];points=np.asarray([c[1]for c in corners],float);owners=np.asarray([c[0]for c in corners]);groups={i:np.where(owners==i)[0]for i in set(owners.tolist())};colors=[np.asarray([c[4]for c in tri.corners],float)for tri in geometry.tris];uv=[np.asarray([(c[3][0]-tri.tile_ul[0],c[3][1]-tri.tile_ul[1])for c in tri.corners],float)for tri in geometry.tris];surfaces=[materials[tri.material]for tri in geometry.tris]
    specs=author['motion_tuning'];roots={(r['slot'],r['tick']):r for r in phase['root_rows']if r['initial_facing']==1};size=reference['actual_attribute_size'];tracks={};payloads={}
    for slot in SLOTS:
        path=folder/'animations'/f'{slot}.bin';body=folder/'body-animations'/f'{slot}.bin';payloads[slot]=sha(path)
        if payloads[slot]!=author['actions'][slot]['sha256']or sha(body)!=author['actions'][slot]['body_sha256']:raise ValueError('Prospective actual native payload differs: '+slot)
        tracks[slot]=split_body(slot,path.read_bytes(),body.read_bytes(),reference)
    def cloud(slot,tick):
        from scripts.blitz_humanoid.animation import unpack_pose
        matrices=[]
        for j in profile['joints']:
            m=np.asarray(local(unpack_pose(tracks[slot][j['index']].sample(tick))));matrices.append(m if j['parent']is None else matrices[j['parent']]@m)
        root=roots.get((slot,tick));yaw=root['actual_top_yaw']if root else math.pi/2;top=np.asarray(local((0,yaw,0,0,0,0,size,size,size)));hidden=np.asarray(local(root['actual_root_trs']))if root is not None and slot!='RUN_TURN'else np.eye(4);prefix=top@hidden;out=np.empty_like(points)
        for i,indices in groups.items():m=prefix@matrices[i];out[indices]=points[indices]@m[:3,:3].T+m[:3,3]
        # Same projected heading as the fitted source camera: front from+X
        # has right=-Z; side from+Z has right=+X. Depth grows toward viewer.
        return np.column_stack((-out[:,2],out[:,1],out[:,0]))if a.view=='front'else out
    contacts={'RUN_TURN':[0,7,14,19,24,28],'JUMP_SQUAT':[0,3,4,11],'JUMP_F':[0,8,18,27,35],'JUMP_B':[0,8,20,31,40],'AIR_JUMP_F':[0,12,25,38,50],'AIR_JUMP_B':[0,8,17,27,35],'FALL':[0,4,8],'FALL_AERIAL':[0,4,8],'LANDING_LIGHT':[0,3,7,11],'LANDING_HEAVY':[0,3,7,11]};whole=[(slot,t)for slot in SLOTS for t in range(specs[slot]['duration_ticks']+1)];timeline=[(s,t)for s in SLOTS for t in contacts[s]]if a.sequence=='contacts'else whole if a.sequence=='all'else[(a.sequence,t)for t in range(specs[a.sequence]['duration_ticks']+1)];low=np.full(3,np.inf);high=np.full(3,-np.inf);fingerprints={}
    if a.slots:timeline=[(s,t)for s,t in timeline if s in a.slots]
    def digest(q):return hashlib.sha256(q.astype('>f8').tobytes()).hexdigest()
    for slot,tick in whole:
        q=cloud(slot,tick);low=np.minimum(low,q.min(axis=0));high=np.maximum(high,q.max(axis=0));fingerprints[slot,tick]=digest(q)
    for slot,tick in[*reversed(timeline),*timeline]:
        if digest(cloud(slot,tick))!=fingerprints[slot,tick]:raise ValueError('Repeated packed cloud differs')
    def rows_at(slot,tick):
        q=cloud(slot,tick)
        if digest(q)!=fingerprints[slot,tick]:raise ValueError('Render-time packed cloud differs')
        q=q.reshape((-1,3,3));return[(q[i],colors[i],uv[i],surfaces[i])for i in range(5295)]
    def render_at(slot,tick,path,early_z=True):
        margin=render(rows_at(slot,tick),path,(0,1,2),low,high,f'Classic Mundo packed {slot} {tick} / {a.view}',early_z=early_z)
        if margin<40-1e-6:raise ValueError('Actual packed cloud violates fixed40px margin')
        with Image.open(path)as image:picture=image.convert('RGB')
        prefix_label='detached TransN; TopN/size once'if slot=='RUN_TURN'else'Root2 +TopN/size once'if reference['routes'][slot]['hidden_roots']else'ordinary body; TopN/size once'
        draw=ImageDraw.Draw(picture);draw.rectangle((0,picture.height-42,picture.width,picture.height),fill=(29,36,47));draw.text((12,picture.height-32),'Actual5295 / RGBA16 / '+prefix_label,fill=(200,210,225));draw.text((12,picture.height-17),'Actor only; world/terrain/native VI omitted',fill=(180,195,210));picture.save(path);return margin
    output.mkdir(parents=True);records=[];report=dict(pass_all=False,selected_slots=a.slots or list(SLOTS),placeholder_Fall_holds=author['placeholder_Fall_holds'],mode='packed',source=author['candidate'],source_sha256=author['candidate_sha256'],source_audit_sha256=sha(a.audit),native_phase_sha256=sha(a.native_phase),reference_sha256=sha(a.reference_dir/'reference.json'),model_sha256=sha(PACKAGE/'character.bin'),source_fps=60,sequence=a.sequence,view=a.view,records=records,actual_native_faces=5295,actual_held_cleaver_faces=104,original_rgba16_tiles=list(tiles.values()),full_family_camera_pose_count=len(whole),fixed_camera_over_complete_source_sequence=True,camera_cloud_bounds=dict(min=low.tolist(),max=high.tolist()),native_payload_sha256=payloads,source_saved=False,native_world_motion_omitted=True,prospective_body_execution_not_claimed=True,live_gameplay_verified=False)
    def save():(output/'preview-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    save()
    for index,(slot,tick)in enumerate(timeline):
        path=output/f'frame-{index:03}.png';margin=render_at(slot,tick,path);root=roots.get((slot,tick));records.append(dict(frame=index,sequence_tick=index,action=slot,slot=slot,source_frame=tick,image=str(path),sha256=sha(path),margin_pixels=margin,pre_callback_top_yaw=root['actual_top_yaw']if root else math.pi/2,hidden_root_trs=root['actual_root_trs']if root else None,hidden_root_composed_once=bool(root and slot!='RUN_TURN'),transn_detached=slot=='RUN_TURN',default_actor_size_once=size,unused_squat_tail=slot=='JUMP_SQUAT'and tick>=5,resource_only_terminal=bool(root and root.get('terminal_resource_sample_only'))));save()
    repeat=output/'repeat-first.png';render_at(*timeline[0],repeat,early_z=False)
    if sha(repeat)!=records[0]['sha256']:raise ValueError('Actual first raster differs without conservative early-Z')
    if sha(author['candidate'])!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline239_files'].items())or any(sha(folder/'animations'/f'{s}.bin')!=h for s,h in payloads.items()):raise ValueError('Packed preview changed source/canonical/native')
    report.update(pass_all=True,minimum_margin_pixels=min(r['margin_pixels']for r in records),repeated_pose_clouds_exact=True,repeat_first_png_sha256=sha(repeat),conservative_early_z_matches_full_first_frame=True,all_inputs_unchanged=True);save();print(json.dumps(dict(images=len(records),actual_native_faces=5295,minimum_margin_pixels=report['minimum_margin_pixels'])))


if __name__=='__main__':main()
