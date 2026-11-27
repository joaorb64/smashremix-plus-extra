"""Read-only own classic239/43 source and11 native air-route inventory.

No donor importer, source save, native hook or animation binding is invoked.
Resource decoding is a reference; actual hidden topology, clocks/physics and
world composition require the separate own-ROM native phase witness.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.dash_data import native_clip
from scripts.drmundo.native_recovery import local
from tests.blitz_mips import CompiledRom,symbols

PACKAGE=ROOT/'extra_characters/DrMundo'
ROUTES={0x13:'RUN_TURN',0x14:'JUMP_SQUAT',0x15:'SHIELD_JUMP_SQUAT',0x16:'JUMP_F',0x17:'JUMP_B',0x18:'AIR_JUMP_F',0x19:'AIR_JUMP_B',0x1A:'FALL',0x1B:'FALL_AERIAL',0x1F:'LANDING_LIGHT',0x20:'LANDING_HEAVY'}
CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')
QUALIFIED_ROM='cecf492af3cd23e7a4ceb42b57d2a7d4e174e2b3dab2db8c163d309181a702b7'
QUALIFIED_MANIFEST='7fd2a335632ddb400e5cc0e3a8195f153ded5b8656e194db706ea3ec23679dfb'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def root_program(data,start,limit):
    """Trace the actual16-bit program, distinguishing carried span from code."""
    cursor=start;rows=[]
    for unused in range(2048):
        begin=cursor
        if cursor+2>limit:raise ValueError('Hidden program exceeds actual source span')
        word=struct.unpack_from('>H',data,cursor)[0];cursor+=2;op=word>>11;flags=word>>1&1023;toggle=word&1;duration=None
        if op>14:raise ValueError('Unknown hidden opcode '+str((begin,op)))
        if op in(1,2,3,4,5,6,7,8,9,10,11,14)and toggle:
            if cursor+2>limit:raise ValueError('Truncated hidden duration')
            duration=struct.unpack_from('>H',data,cursor)[0];cursor+=2
        if op in(2,3,4,5,6,7,8,9,10):cursor+=flags.bit_count()*(4 if op in(4,5)else 2)
        elif op==12:cursor+=4
        elif op==13:cursor+=2
        if cursor>limit:raise ValueError('Hidden operands exceed actual span')
        row=dict(offset=begin-start,opcode=op,track_flags=flags,duration=duration,bytes=cursor-begin)
        if op==13:row['signed_loop_displacement']=struct.unpack_from('>h',data,cursor-2)[0]
        rows.append(row)
        if op in(0,12,13):return dict(executed_bytes=cursor-start,executed_hex=data[start:cursor].hex(),commands=rows,terminal_kind={0:'END',12:'EXTERNAL_CONTROL',13:'LOOP'}[op],native_execution_pending=True)
    raise ValueError('Hidden program exceeded2048command bound')


def fk(profile,values):
    result=[]
    for joint,value in zip(profile['joints'],values):
        matrix=np.asarray(local(value));result.append(matrix if joint['parent']is None else result[joint['parent']]@matrix)
    return result


def delta(clouds,left,right,size):
    maximum=0.;squared=[]
    for i,points in clouds.items():
        a=points@left[i][:3,:3].T+left[i][:3,3];b=points@right[i][:3,:3].T+right[i][:3,3];errors=np.linalg.norm(a-b,axis=1)*size
        maximum=max(maximum,float(errors.max()));squared.extend(np.square(errors).tolist())
    return dict(maximum_actual_vertex_native=maximum,rms_actual_vertex_native=float(np.sqrt(np.mean(squared))))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);capture=a.capture.resolve();folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Keep all prior reference attempts')
    folder.mkdir(parents=True);result=dict(pass_all=False,routes={},source_saved=False,source_game_motion_claimed=False,native_phase_execution_pending=True)
    def save(): (folder/'reference.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    save()
    try:
        build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'));rom_path=Path(build['rom']);symbol_path=Path(build['symbols'])
        if rom_path.parent.resolve()!=capture or symbol_path.parent.resolve()!=capture or sha(rom_path)!=QUALIFIED_ROM or sha(rom_path)!=build['rom_sha256']or sha(symbol_path)!=build['symbols_sha256']:raise ValueError('Use exact own085217 qualified ROM/symbols')
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'));names=set(manifest['generated_files'])|{'source-manifest.json'};baseline={n:sha(PACKAGE/n)for n in names}
        if len(baseline)!=239 or len(manifest['animations'])!=43 or not manifest.get('own_major_motions')or baseline['source-manifest.json']!=QUALIFIED_MANIFEST or any(sha(capture/'source-inputs'/n)!=h for n,h in baseline.items()):raise ValueError('Qualified239-file/43clip current source differs')
        source=PACKAGE/'drmundo.blend';source_sha=sha(source);profile=load_profile(PACKAGE/'profile.json');rom=CompiledRom(rom_path);labels=symbols(symbol_path);own=labels['Character.DRMUNDO_character_struct'];table=SSBtbl.fromROM(N64(rom.data));main=bytes(table[rom.word(own)].extract('data'));attrs=rom.word(own+0x60);size=struct.unpack_from('>f',main,attrs)[0];moves=bytes(table[rom.word(own+4)].extract('data'))
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        if len(geometry.tris)!=5295:raise ValueError('Actual selected classic5295-face body differs')
        points={}
        for triangle in geometry.tris:
            for corner in triangle.corners:points.setdefault(corner[0],set()).add(tuple(corner[1]))
        clouds={i:np.asarray(sorted(q),float)for i,q in points.items()}
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];before=snapshot();markers={v.name:[[m.name,m.frame]for m in v.pose_markers]for v in bpy.data.actions};bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings'];old_native={}
        if len(before['actions'])!=44 or len(bindings)!=43:raise ValueError('All44 editable Actions/43 bound source clips required')
        for slot,row in bindings.items():
            data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if slot=='DASH_ATTACK':
                old=manifest['dash_authoring'];data=native_clip(data,bytes.fromhex(old['original_root_script_hex']),old['native_reference'])
            if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Protected old source/native differs: '+slot)
            old_native[slot]=hashlib.sha256(data).hexdigest()
        result.update(schema='drmundo-classic-air-source-reference-v1',capture=str(capture),rom_sha256=sha(rom_path),symbols_sha256=sha(symbol_path),canonical239_files=baseline,source_sha256=source_sha,profile_sha256=sha(PACKAGE/'profile.json'),model_sha256=sha(PACKAGE/'character.bin'),actual_native_faces=len(geometry.tris),actual_attribute_size=size,all44_action_curves=before['actions'],all44_pose_markers=markers,all43_original_native_reexports=old_native,actual_attribute_floats={hex(i):struct.unpack_from('>f',main,attrs+i)[0]for i in range(0,0x84,4)})
        anchors={}
        for name,slot,tick in(('owned_idle','IDLE',0),('owned_combat_air','NAIR',0),('owned_combat_air_end','NAIR',manifest['animations']['NAIR']['report']['duration_ticks']),('owned_cleaver_air','BONESAW_AIR',0),('owned_recovery_air','USP_AIR',0),('owned_helpless','FALL_SPECIAL',0)):
            tracks=decode_tracks((PACKAGE/'animations'/f'{slot}.bin').read_bytes(),26);values=[unpack_pose(tracks[i].sample(tick))for i in range(26)];anchors[name]=fk(profile,values)
        result['anchor_source_clips']={n:[m.tolist()for m in w]for n,w in anchors.items()}
        for action,slot in ROUTES.items():
            result['active']=dict(slot=slot,action=action);save();record=[rom.word(0x80128DD8+action*20+i*4)for i in range(5)];index=record[0]>>22;parameter=rom.word(own+0x64)+index*12;file,command,flags=[rom.word(parameter+i*4)for i in range(3)];resource=table[file];data=bytes(resource.extract('data'));order=FT.joint_order(fighter,flags);array,unused=FT.pointer_array(data,resource.tbl);decoded=FT.load(fighter,data,resource.tbl,flags)
            if len(order)!=len(array)or decoded['frames']<1:raise ValueError('Current calibrated native tree/frame metadata differs: '+slot)
            (folder/(slot+'.bin')).write_bytes(data);samples=[];hidden=[]
            for engine in(1,2):
                if engine not in order:continue
                offset=array[order.index(engine)]
                if offset is None:hidden.append(dict(engine_joint=engine,null_script=True));continue
                stop=min([v for v in array if v is not None and v>offset]or[len(data)]);span=data[offset:stop];program=root_program(data,offset,stop);hidden.append(dict(engine_joint=engine,slot=order.index(engine),original_span_hex=span.hex(),original_span_bytes=len(span),original_span_sha256=hashlib.sha256(span).hexdigest(),program=program))
            for tick in sorted({0,max(0,decoded['frames']-1)}):
                values=[]
                for i,joint in enumerate(profile['joints']):
                    bind=joint['bind_local'];rest=(*bind['rotation_radians'],*bind['translation'],*bind['scale']);track=decoded['values'].get(f'joint_{i:02d}',{});locked=bool(profile['engine']['animation_lock_words'][i//32]>>(31-i%32)&1)and not flags&1
                    values.append(rest if locked else tuple(track.get(k,[rest[n]])[min(tick,len(track.get(k,[rest[n]]))-1)]for n,k in enumerate(CHANNELS)))
                world=fk(profile,values);samples.append(dict(frame=tick,body_local_trs=values,body_fk_matrices=[m.tolist()for m in world],versus_owned_body_anchors={n:delta(clouds,world,w,size)for n,w in anchors.items()},hidden_prefix_and_native_world_carrier_deliberately_not_composed=True))
            result['routes'][slot]=dict(action=action,index=index,file_id=file,command=command,flags=flags,callbacks=record[1:],bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),pointer_count=len(array),native_joint_order=order,resource_table_head=resource.tbl,resource_resource_head=resource.res,resource_parser_frames=decoded['frames'],duration_ticks=decoded['frames']-1,loop=decoded['loop'],decoder_note=decoded['note'],hidden_roots=hidden,body_only_samples=samples,original_command_preview_hex=moves[command:min(len(moves),command+80)].hex()if command<len(moves)else None);save()
        squat=result['routes']['JUMP_SQUAT'];shield=result['routes']['SHIELD_JUMP_SQUAT'];result['shared_squat_resource_exact']=all(squat[k]==shield[k]for k in('file_id','flags','sha256','native_joint_order','duration_ticks'))
        if not result['shared_squat_resource_exact']:raise ValueError('Shared squat assumption needs a new measured scope')
        differences=compare(before,snapshot())
        if differences or markers!={v.name:[[m.name,m.frame]for m in v.pose_markers]for v in bpy.data.actions}or sha(source)!=source_sha or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only source/native reference changed protected source: '+str(differences[:2]))
        result.update(pass_all=True,active=None,source_saved=False,canonical239_RAW_unchanged=True,all44_actions_and43_native_clips_preserved=True,ten_clip_eleven_route_scope_measured=True,actual_hidden_clock_facing_pivot_and_phase_proof_pending=True);save();print(json.dumps(dict(pass_all=True,routes=len(result['routes']),source_sha256=source_sha,actual_faces=len(geometry.tris))))
    except BaseException as exc:
        import traceback
        result.update(error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()));save();raise


if __name__=='__main__':main()
