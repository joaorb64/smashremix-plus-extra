"""Read-only8/160/10 native crouch endpoint contract on photographic63.

This is a decoded-data inspection, not a native callback/physics execution or
source-crouch acceptance. The original acquired photographic source stays exact.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from tests.blitz_mips import CompiledRom,symbols
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT
import jointanim as JA
import shieldpose as SP
from scripts.rodman import visual_contract as V
from scripts.rodman.inspect_regular_A_contract import QUALIFICATION,ROM,SYMBOLS

REFERENCE='ae1b86b7ae634f58aa7123830d5c5bcb79e3ac00ca626ebf323028da280df33e'
SLOTS={'CROUCH_DOWN':(0x1C,8,False),'CROUCH_WAIT':(0x1D,160,True),'CROUCH_UP':(0x1E,10,False)}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();capture,out=a.capture.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,CPU_executed=False,Blender_executed=False,source_saved=False,source_or_crouch_pose_accepted=False)
    def save():(out/'crouch-source-contract.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        package=ROOT/'extra_characters/Rodman';visual,_=V.guard(package);before=V.inventory(package);qualification=read(capture/'visual-qualification.json');build=read(capture/'build.json');reference=read(a.reference)
        if sha(capture/'visual-qualification.json')!=QUALIFICATION or not qualification['all_gates_passed']or before!=qualification['raw_captured_inputs']or before!=V.inventory(capture/'source-inputs')or before!=build['source63_RAW']:raise ValueError('Actual qualified photographic63 subject required')
        if sha(a.reference)!=REFERENCE or not reference['pass_all']or reference['all63_RAW']!=before or reference['source_sha256']!=V.SOURCE or(sha(build['rom']),sha(build['symbols']))!=(ROM,SYMBOLS):raise ValueError('Exact actual13-row metadata and081437 ROM/symbols required')
        rom=CompiledRom(build['rom']);labels=symbols(build['symbols']);character=labels['Character.RODMAN_character_struct'];own=rom.fighter_id(character);table=SSBtbl.fromROM(N64(rom.data));parameter=rom.word(character+0x64);profile=read(package/'profile.json');main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        if own!=int(build['fighter_id'],16):raise ValueError('Actual own fighter identity changed')
        f=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);h=f.details['hi'];g,_=MF.decode_model(f,h['joints'],h['mobjs'],[(j.index,j.dl)for j in h['joints']])
        if len(g.tris)!=1992:raise ValueError('Actual current photographic1992-face actor required')
        points=np.asarray([c[1]for t in g.tris for c in t.corners],float);owners=np.asarray([c[0]for t in g.tris for c in t.corners],int);decoded={};rows=[]
        def fill_actual_NULL_rest(d,binary,head):
            array,_=FT.pointer_array(binary,head);nulls=[]
            for i in range(25):
                name=SP.joint_name(i+4)
                if name not in d['values']:
                    if array[i]is not None:raise ValueError('NonNULL actual native script failed to decode: '+name)
                    rest=JA.rest_values(h['joints'][i]);d['values'][name]={k:[rest[k]]*d['frames']for k in('rx','ry','rz','tx','ty','tz','sx','sy','sz')};nulls.append(i+4)
            return nulls
        for slot,(action,duration,loop)in SLOTS.items():
            old=next(r for r in reference['rows']if r['slot']==slot);words=struct.unpack('>5I',rom.block(0x80128DD8+action*20,20));file,event,flags=struct.unpack('>3I',rom.block(parameter+(words[0]>>22)*12,12));entry=table[file];binary=bytes(entry.extract('data'));d=FT.load(f,binary,entry.tbl,flags)
            if(d['frames']-1,d['loop'],d['entries'],flags)!=(duration,loop,25,0)or FT.joint_order(f,flags)!=list(range(4,29))or hashlib.sha256(binary).hexdigest()!=old['native_binary_sha256']or list(words[1:])!=old['native_callbacks']or event!=old['events']:raise ValueError('Actual crouch duration/order/callback/event/native-reference bytes changed: '+slot)
            nulls=fill_actual_NULL_rest(d,binary,entry.tbl);decoded[slot]=d
            rows.append(dict(slot=slot,action=action,duration=duration,loop=loop,flags=flags,entries=25,native_reference_sha256=old['native_binary_sha256'],native_callbacks=list(words[1:]),event=event,
                actual_NULL_scripts_using_native_descriptor_rest_engine_ids=nulls,complete_native_integer_local_TRS=[[d['values'][SP.joint_name(i+4)][k][tick]for i in range(25)for k in('rx','ry','rz','tx','ty','tz','sx','sy','sz')]for tick in range(duration+1)]))
        idle_binary=(package/'animations/IDLE.bin').read_bytes();decoded['IDLE']=FT.load(f,idle_binary,0,1);fill_actual_NULL_rest(decoded['IDLE'],idle_binary,0)
        def world(slot,tick):
            d=decoded[slot];worlds=[]
            for j in profile['joints'][:25]:
                values=d['values'][SP.joint_name(j['index']+4)];v=[values[k][tick]for k in('rx','ry','rz','tx','ty','tz','sx','sy','sz')];m=np.eye(4);m[:3,:3]=MF.rot_zyx(*v[:3])@np.diag(v[6:]);m[:3,3]=v[3:6];worlds.append(m if j['parent']is None else worlds[j['parent']]@m)
            posed=np.empty_like(points)
            for owner in set(owners.tolist()):
                ids=np.where(owners==owner)[0];posed[ids]=(points[ids]@worlds[owner][:3,:3].T+worlds[owner][:3,3])*size
            return worlds,posed
        selected=[('IDLE',0),('CROUCH_DOWN',0),('CROUCH_DOWN',8),('CROUCH_WAIT',0),('CROUCH_WAIT',160),('CROUCH_UP',0),('CROUCH_UP',10)];poses={key:world(*key)for key in selected};endpoints=[]
        for key,(m,q)in poses.items():
            feet={side:float(q[np.where(owners==owner)[0],1].min())for side,owner in(('L',19),('R',24))}
            endpoints.append(dict(slot=key[0],tick=key[1],whole_native_foot_volume_soles=feet,maximum_absolute_native_foot_sole=max(map(abs,feet.values())),body_floor=float(q[:,1].min()),pelvis_world=(m[1][:3,3]*size).tolist(),head_world=(m[8][:3,3]*size).tolist()))
        joins=[]
        for left,right in[(('IDLE',0),('CROUCH_DOWN',0)),(('CROUCH_DOWN',8),('CROUCH_WAIT',0)),(('CROUCH_WAIT',0),('CROUCH_WAIT',160)),(('CROUCH_WAIT',0),('CROUCH_UP',0)),(('CROUCH_UP',10),('IDLE',0))]:
            am,aq=poses[left];bm,bq=poses[right];error=np.linalg.norm(aq-bq,axis=1);index=int(error.argmax());joins.append(dict(left=left,right=right,whole_actor_vertex_delta=float(error.max()),worst_owner=profile['joints'][int(owners[index])]['name'],pelvis_delta=float(np.linalg.norm(am[1][:3,3]-bm[1][:3,3])*size),hand_origin_delta={side:float(np.linalg.norm(am[i][:3,3]-bm[i][:3,3])*size)for side,i in(('L',6),('R',12))}))
        down=next(r for r in reference['rows']if r['slot']=='DOWN_TILT')
        result.update(pass_all=True,qualified63_receipt_sha256=QUALIFICATION,native_metadata_sha256=REFERENCE,rom_sha256=ROM,symbols_sha256=SYMBOLS,fighter_id=hex(own),source_sha256=V.SOURCE,all63_RAW=before,all21_reference_Actions=reference['all21_reference_Actions'],all12_current_native_clips=reference['all12_native_clips'],actual_body_faces=1992,default_size_applied_once=size,native_pose_rows=rows,native_integer_pose_count=181,native_engine_joint_order=list(range(4,29)),channel_order=['rx','ry','rz','tx','ty','tz','sx','sy','sz'],endpoint_geometry=endpoints,endpoint_joins=joins,
            prospective_owned_source_contract=dict(new_Actions=['RODMAN_CROUCH_DOWN','RODMAN_CROUCH_WAIT','RODMAN_CROUCH_UP'],native_actions=[28,29,30],durations=[8,160,10],loops=[False,True,False],native_callbacks_events_and_shared_rows_unchanged=True,current_corrected_IDLE0_entry_exit_required=True,all_current_source21_native12_assets_and63_preserved=True,tilt25_study_remains_separate_until_accepted_exact_Action_append=True,DownTilt=dict(action=201,duration=31,flags=0,native_reference_sha256=down['native_binary_sha256'],start_end_must_match_accepted_owned_CROUCH_WAIT0=True),
                source_design='Separate original basketball defensive crouch, lower pelvis using actual fixed-length source hips/knees/ankles while both actual shoe soles remain planted; retain chosen photographic body/rig and all21 references',
                endpoint_choices_not_yet_accepted=True,source_body_hand_and_prop_changes_must_be_declared=True,source_native_full_unchanged_bounds_required=['TOTAL2','motion2','rigid.003','grounded absolute/delta sole2','source shoulder.05','native shoulder2','original hurt descriptors and qualified12 envelope'],
                next_heavy_step='Blender read-only feasibility/posed source measurement against these actual native8/160/10 references; no source save or endpoint adoption until measured',
                required_full_movies='9+161+11=181 source and181 actual packed integer images including finite terminals;160-loop duplicate endpoint excluded only from timed GIF after actual geometry identity'),
            helper_sha256=sha(__file__),boundaries=['Native TRS and seven decoded model endpoints only; no MIPS constructor/input/terrain/physics execution','Endpoint errors diagnose inherited poses on the current photographic model; pass_all means inspection integrity, not crouch quality or acceptance','All original source21/native12/current63 and independent four-tilt study remain untouched; no bound or gameplay changes'])
        if V.inventory(package)!=before:raise ValueError('Read-only crouch contract changed current63')
        save();print(json.dumps(dict(pass_all=True,native_poses=181,endpoint_joins=5,source_saved=False,crouch_accepted=False)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
